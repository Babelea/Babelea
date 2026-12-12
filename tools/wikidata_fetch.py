#!/usr/bin/env python3
"""Fetch the Babelea production-library batch from Wikidata.

Route (all public, rate-limit friendly, sequential):
  1. Selection: SPARQL over the public QLever Wikidata endpoint,
     entities ordered by sitelink count descending. Sitelink count is
     a domain-neutral importance signal (how many Wikimedia wikis link
     the entity). The official WDQS endpoints time out on a global
     sitelink sort (measured 2026-12-10: HTTP 500 at the 60 s limit on
     both query.wikidata.org and query-main.wikidata.org), so the
     ranking is taken from QLever's index of the same CC0 data; the
     entity content itself is fetched from the official API below.
  2. Content: the official Wikidata Action API (wbgetentities),
     batches of 50 ids, one request at a time with a pause between
     calls. No maxlag (read-only batch; see wbgetentities).
  3. Conversion: a fixed set of widely used properties (chosen by
     global usage, not by domain) is rendered into one atomic English
     statement per claim value, one statement per line. The Rust side
     (examples/production_ingest.rs) ingests that file through the
     ordinary write-time pipeline.

Batch 2 route (--route sparql): claims are extracted SPARQL-side,
filtered to the same property set, with one fixed-predicate query
per (500-entity chunk, property) — a single all-property query
exceeds the public QLever endpoint's per-query cost limit
(measured 2026-12-10). Labels and qualifier counts are fetched as
separate fixed-predicate queries. Each batch is a patch: applying
it replaces the previous patch (SPEC §11 patch model).

Batch 3 (--route sparql): temporal qualifiers are placed, not
dropped. For entity-valued claims the fixed-predicate queries also
fetch the P580 (start) / P582 (end) / P585 (point in time)
qualifier values with their precisions, and the converter renders
them as a trailing validity clause on the statement — "(from
1940 to 1944)", "(from 1945)", "(until 1944)", "(on 1889-05-06)" —
which the Rust ingest places into the fact's validity interval
(SPEC §11.6). Placement is mechanical: qualifier values are
structured time data, resolved at the statement's stated
precision. Qualifiers of any other property, and all qualifiers
on date-valued claims, are still dropped and counted.

Outputs (in --outdir):
  entities.jsonl   raw fetched entities (API route; provenance)
  rows.jsonl.gz    raw statement rows (SPARQL route; provenance)
  statements.txt   one atomic statement per line
  aliases.jsonl    Japanese alias registrations per statement
                   line (SPARQL route; SPEC §11.7)
  manifest.json    counts for every stage, incl. skip reasons
"""

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter

USER_AGENT = "BabeleaBot/0.1 (Babelea production library ingest measurement)"
# The endpoint moved hosts (the cs.uni-freiburg.de URL now answers
# POST with a 308 to qlever.dev; measured 2026-12-10).
QLEVER_ENDPOINT = "https://qlever.dev/api/wikidata"
WIKIDATA_API = "https://www.wikidata.org/w/api.php"

# Properties rendered in batch 1. Selection criterion: globally most
# used, domain-neutral properties (identity, classification, place,
# time, person basics, work basics). Value types handled in batch 1:
# wikibase-entityid and time. Everything else is counted as skipped.
ENTITY_PROPS = {
    "P31": "instance_of",
    "P17": "country",
    "P27": "citizenship",
    "P36": "capital",
    "P37": "official_language",
    "P19": "place_of_birth",
    "P20": "place_of_death",
    "P50": "author",
    "P106": "occupation",
    "P131": "located_in",
    "P159": "headquarters",
    "P170": "creator",
    "P495": "country_of_origin",
}
TIME_PROPS = {
    "P569": "date_of_birth",
    "P570": "date_of_death",
    "P571": "inception",
    "P577": "publication_date",
}
MAX_VALUES_PER_PROPERTY = 10


def http_get_json(url, headers, timeout=120, retries=3):
    """GET JSON with polite retry on transient errors. Returns (data, bytes)."""
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8")), len(raw)
        except Exception as e:  # noqa: BLE001 - report and retry transient failures
            last = e
            code = getattr(e, "code", None)
            if code not in (429, 500, 502, 503, 504) and attempt == 0 and code is not None:
                raise
            time.sleep(5 * (attempt + 1))
    raise last


def select_top_by_sitelinks(limit, offset=0):
    """Top entities by sitelink count via QLever SPARQL."""
    query = (
        "PREFIX wikibase: <http://wikiba.se/ontology#>\n"
        "SELECT ?item ?sitelinks WHERE { ?item wikibase:sitelinks ?sitelinks }\n"
        f"ORDER BY DESC(?sitelinks) LIMIT {limit} OFFSET {offset}"
    )
    url = QLEVER_ENDPOINT + "?" + urllib.parse.urlencode({"query": query})
    headers = {"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"}
    data, nbytes = http_get_json(url, headers)
    out = []
    for b in data["results"]["bindings"]:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        out.append((qid, int(b["sitelinks"]["value"])))
    return out, nbytes


def wbgetentities(ids, props):
    """One wbgetentities call (<=50 ids), official API, maxlag set."""
    # No maxlag: this is a read-only batch fetch, and maxlag=5 was
    # measured to reject persistently under ordinary replication lag
    # (2026-12-10). Freshness to the second is not a requirement for a
    # knowledge batch; the batch's recorded_at marks its vintage.
    params = {
        "action": "wbgetentities",
        "ids": "|".join(ids),
        "props": props,
        "languages": "en",
        "format": "json",
    }
    url = WIKIDATA_API + "?" + urllib.parse.urlencode(params)
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    data, nbytes = http_get_json(url, headers)
    err = data.get("error")
    if err:
        raise RuntimeError(f"wbgetentities error: {err}")
    return data.get("entities", {}), nbytes


def batched(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i : i + n]


def http_post_sparql(query, timeout=180, retries=3):
    """POST a SPARQL query to QLever. Returns (data, bytes)."""
    body = urllib.parse.urlencode({"query": query}).encode("utf-8")
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/sparql-results+json",
        "Content-Type": "application/x-www-form-urlencoded",
    }
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(QLEVER_ENDPOINT, data=body, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8")), len(raw)
        except Exception as e:  # noqa: BLE001 - retry transient failures
            last = e
            code = getattr(e, "code", None)
            if code not in (429, 500, 502, 503, 504) and attempt == 0 and code is not None:
                raise
            time.sleep(5 * (attempt + 1))
    raise last


SPARQL_PREFIXES = (
    "PREFIX wd: <http://www.wikidata.org/entity/>\n"
    "PREFIX p: <http://www.wikidata.org/prop/>\n"
    "PREFIX ps: <http://www.wikidata.org/prop/statement/>\n"
    "PREFIX psv: <http://www.wikidata.org/prop/statement/value/>\n"
    "PREFIX pqv: <http://www.wikidata.org/prop/qualifier/value/>\n"
    "PREFIX wikibase: <http://wikiba.se/ontology#>\n"
    "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
    "PREFIX skos: <http://www.w3.org/2004/02/skos/core#>\n"
)

# Temporal qualifier properties placed into fact validity (batch 3).
# These are the qualifier properties whose values are validity
# bounds of the claim itself; everything else a qualifier can say
# (reason, method, sourcing, "of", applies-to-part, ...) is not a
# validity interval and stays unplaced.
TEMPORAL_QUALIFIERS = {"P580": "start", "P582": "end", "P585": "point"}

RANK_PREFERENCE = {
    "http://wikiba.se/ontology#PreferredRank": 0,
    "http://wikiba.se/ontology#NormalRank": 1,
    "http://wikiba.se/ontology#DeprecatedRank": 2,
}


def _values_clause(qids):
    return " ".join(f"wd:{q}" for q in qids)


def sparql_prop_rows(qids, pid, kind):
    """Statements of one property for one chunk of entities.

    One fixed-predicate query per (chunk, property). Measured
    reason for this shape (2026-12-10): a single query spanning all
    properties — whether via variable predicates bound by VALUES or
    via a 13-branch UNION — exceeds the public QLever endpoint's
    per-query cost limit (HTTP 429; the error body reports a sort
    timeout), while each fixed-predicate query answers in ~1 s.
    Only the batch's property set is transferred — unlike
    wbgetentities, which returns every claim of every entity.
    """
    if kind == "entity":
        body = (
            "SELECT ?item ?stmt ?rank ?val "
            "?startTime ?startPrec ?endTime ?endPrec ?pointTime ?pointPrec WHERE {\n"
            f"  VALUES ?item {{ {_values_clause(qids)} }}\n"
            f"  ?item p:{pid} ?stmt . ?stmt wikibase:rank ?rank .\n"
            f"  OPTIONAL {{ ?stmt ps:{pid} ?val . FILTER(isIRI(?val)) }}\n"
            "  OPTIONAL { ?stmt pqv:P580 ?sv . ?sv wikibase:timeValue ?startTime ; "
            "wikibase:timePrecision ?startPrec . }\n"
            "  OPTIONAL { ?stmt pqv:P582 ?ev . ?ev wikibase:timeValue ?endTime ; "
            "wikibase:timePrecision ?endPrec . }\n"
            "  OPTIONAL { ?stmt pqv:P585 ?pv . ?pv wikibase:timeValue ?pointTime ; "
            "wikibase:timePrecision ?pointPrec . }\n"
            "}"
        )
    else:
        body = (
            "SELECT ?item ?stmt ?rank ?time ?prec WHERE {\n"
            f"  VALUES ?item {{ {_values_clause(qids)} }}\n"
            f"  ?item p:{pid} ?stmt . ?stmt wikibase:rank ?rank .\n"
            f"  OPTIONAL {{ ?stmt psv:{pid} ?vnode . ?vnode wikibase:timeValue ?time ; "
            "wikibase:timePrecision ?prec . }\n"
            "}"
        )
    data, nbytes = http_post_sparql(SPARQL_PREFIXES + body)
    rows = []
    for b in data["results"]["bindings"]:
        row = {
            "qid": b["item"]["value"].rsplit("/", 1)[-1],
            "prop": pid,
            "rank": b["rank"]["value"],
            "stmt": b["stmt"]["value"],
            "item_label": None,
            "value_label": None,
            "nqual": 0,
        }
        if kind == "entity":
            val = b.get("val")
            row["value_qid"] = val["value"].rsplit("/", 1)[-1] if val else None
            row["time"] = None
            row["precision"] = None
            for which, tkey, pkey in (
                ("start", "startTime", "startPrec"),
                ("end", "endTime", "endPrec"),
                ("point", "pointTime", "pointPrec"),
            ):
                if tkey in b and pkey in b:
                    row[f"qual_{which}"] = (b[tkey]["value"], int(b[pkey]["value"]))
                else:
                    row[f"qual_{which}"] = None
        else:
            row["value_qid"] = None
            row["time"] = b["time"]["value"] if "time" in b else None
            row["precision"] = int(b["prec"]["value"]) if "prec" in b else None
        rows.append(row)
    return rows, nbytes


def sparql_labels(qids):
    """English labels for a set of entities, one fixed-predicate query."""
    if not qids:
        return {}, 0
    query = SPARQL_PREFIXES + (
        "SELECT ?item ?label WHERE {\n"
        f"  VALUES ?item {{ {_values_clause(qids)} }}\n"
        '  ?item rdfs:label ?label . FILTER(LANG(?label) = "en")\n'
        "}"
    )
    data, nbytes = http_post_sparql(query)
    out = {}
    for b in data["results"]["bindings"]:
        out[b["item"]["value"].rsplit("/", 1)[-1]] = b["label"]["value"]
    return out, nbytes


def sparql_labels_lang(qids, lang="ja"):
    """Labels and aliases in one language for a set of entities.

    Returns {qid: {"label": str|None, "aliases": [str, ...]}} —
    the label, the skos:altLabel aliases, and the language's
    Wikipedia article title (sitelink) as a further alias. This
    is the cross-lingual bridge of SPEC §11.7: Wikidata's labels are
    themselves multilingual structured data, so the Japanese surface
    forms of an entity are fetched mechanically — no translation
    model is involved anywhere in the pipeline.
    """
    if not qids:
        return {}, 0
    query = SPARQL_PREFIXES + (
        "SELECT ?item ?label ?alt WHERE {\n"
        f"  VALUES ?item {{ {_values_clause(qids)} }}\n"
        f'  OPTIONAL {{ ?item rdfs:label ?label . FILTER(LANG(?label) = "{lang}") }}\n'
        f'  OPTIONAL {{ ?item skos:altLabel ?alt . FILTER(LANG(?alt) = "{lang}") }}\n'
        "}"
    )
    data, nbytes = http_post_sparql(query)
    out = {}
    for b in data["results"]["bindings"]:
        qid = b["item"]["value"].rsplit("/", 1)[-1]
        entry = out.setdefault(qid, {"label": None, "aliases": []})
        if "label" in b:
            entry["label"] = b["label"]["value"]
        if "alt" in b:
            alt = b["alt"]["value"]
            if alt not in entry["aliases"]:
                entry["aliases"].append(alt)
    return out, nbytes


def api_sitelink_titles(qids, lang="ja", pause=0.6):
    """The language's Wikipedia article titles for a set of
    entities, via the official API (wbgetentities, props=sitelinks,
    sitefilter=<lang>wiki), in batches of 50.

    The article title is a third mechanical surface form, and often
    the most query-natural one: labels keep older transliterations
    (Odisha's ja label is オリッサ州) where the article title uses
    the current one (オディシャ州). QLever's public graph does not
    expose schema:about sitelink triples (measured 2026-12-10:
    zero bindings for items known to have jawiki articles), so
    titles come from the API route instead. Returns
    ({qid: title}, bytes).
    """
    import re

    site = f"{lang}wiki"
    out = {}
    total = 0
    # Only QID-shaped ids name entities; statement rows can carry
    # value-node hashes in the value slot, which the API rejects
    # wholesale (one bad id fails the whole batch request).
    qids = [q for q in qids if re.fullmatch(r"Q[0-9]+", q or "")]

    def fetch(chunk):
        params = {
            "action": "wbgetentities",
            "ids": "|".join(chunk),
            "props": "sitelinks",
            "sitefilter": site,
            "format": "json",
        }
        url = WIKIDATA_API + "?" + urllib.parse.urlencode(params)
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        data, nbytes = http_get_json(url, headers)
        if data.get("error"):
            return None, nbytes
        return data.get("entities", {}), nbytes

    for chunk in batched(qids, 50):
        ents, nbytes = fetch(chunk)
        total += nbytes
        if ents is None and len(chunk) > 1:
            # One bad id in the batch: retry singly, skipping it.
            ents = {}
            for qid in chunk:
                one, nb = fetch([qid])
                total += nb
                if one:
                    ents.update(one)
        for qid, ent in (ents or {}).items():
            title = (ent.get("sitelinks", {}).get(site) or {}).get("title")
            if title:
                # Drop a trailing disambiguation parenthetical.
                if title.endswith(")") and " (" in title:
                    title = title[: title.rindex(" (")]
                out[qid] = title
        time.sleep(pause)
    return out, total


def merge_sitelink_titles(ja, titles):
    """Append article titles to the alias lists of a
    `sparql_labels_lang` result. Returns how many titles were new
    surface forms (not already the label or an alias)."""
    added = 0
    for qid, title in titles.items():
        entry = ja.setdefault(qid, {"label": None, "aliases": []})
        if title != entry["label"] and title not in entry["aliases"]:
            entry["aliases"].append(title)
            added += 1
    return added


def sparql_qualifier_counts(stmt_iris):
    """Qualifier counts for a set of statement IRIs (VALUES-bound,
    so the variable-predicate scan touches only those statements)."""
    if not stmt_iris:
        return {}, 0
    svals = " ".join(f"<{s}>" for s in stmt_iris)
    query = SPARQL_PREFIXES + (
        "SELECT ?stmt (COUNT(DISTINCT ?qual) AS ?nqual) WHERE {\n"
        f"  VALUES ?stmt {{ {svals} }}\n"
        "  ?stmt ?pq ?qual . "
        'FILTER(STRSTARTS(STR(?pq), "http://www.wikidata.org/prop/qualifier/"))\n'
        "} GROUP BY ?stmt"
    )
    data, nbytes = http_post_sparql(query)
    out = {}
    for b in data["results"]["bindings"]:
        out[b["stmt"]["value"]] = int(b["nqual"]["value"])
    return out, nbytes


def render_time_literal(time_str, precision):
    """Adapt a SPARQL xsd:dateTime literal to render_time's input."""
    if time_str is None or precision is None:
        return None, "bce_or_unparsed_time"
    if time_str.startswith("-"):
        return None, "bce_or_unparsed_time"
    return render_time({"time": "+" + time_str, "precision": precision})


def render_qualifier_text(time_str, precision):
    """Render a SPARQL qualifier time value as clause date text
    (YYYY-MM-DD / YYYY-MM / YYYY, by precision), or (None, reason).
    Mirrors render_time's precision and CE-only rules."""
    if time_str is None or precision is None:
        return None, "bce_or_unparsed_time"
    if time_str.startswith("-"):
        return None, "bce_or_unparsed_time"
    rendered, reason = render_time({"time": "+" + time_str, "precision": precision})
    if rendered is None:
        return None, reason
    return rendered[1], None


def merge_stmt_rows(group):
    """Collapse SPARQL rows to one record per statement.

    The pqv OPTIONALs multiply rows when a statement carries
    several temporal qualifier values; the merged record keeps the
    first value of each qualifier property and the set of all
    distinct values (for placement accounting).
    """
    by_stmt = {}
    order = []
    for row in group:
        rec = by_stmt.get(row["stmt"])
        if rec is None:
            rec = dict(row)
            rec["temporal_values"] = {"start": set(), "end": set(), "point": set()}
            by_stmt[row["stmt"]] = rec
            order.append(rec)
        for which in ("start", "end", "point"):
            v = row.get(f"qual_{which}")
            if v is not None:
                rec["temporal_values"][which].add(v)
                if rec.get(f"qual_{which}") is None:
                    rec[f"qual_{which}"] = v
    return order


def build_validity_clause(rec, stats):
    """Render one merged record's temporal qualifiers as a validity
    clause ("from A to B" / "from A" / "until B" / "on P"), or
    (None, placed) when nothing placeable remains. `placed` counts
    the distinct qualifier values the clause carries; a point in
    time next to a range is shadowed by the range and does not
    count as placed.
    """
    placed = 0
    start = end = point = None
    for which in ("start", "end", "point"):
        v = rec.get(f"qual_{which}")
        if v is None:
            continue
        text, reason = render_qualifier_text(v[0], v[1])
        if text is None:
            stats[f"temporal_qualifier_values_unplaced_{reason}"] += 1
            continue
        if which == "start":
            start = text
        elif which == "end":
            end = text
        else:
            point = text
        placed += 1
    if start is not None or end is not None:
        if point is not None:
            placed -= 1
            stats["temporal_qualifier_values_shadowed_by_range"] += 1
        if start is not None and end is not None:
            return f"from {start} to {end}", placed
        if start is not None:
            return f"from {start}", placed
        return f"until {end}", placed
    if point is not None:
        return f"on {point}", placed
    return None, placed


def convert_sparql_rows(rows, qids, stats, ja=None, prop_ja=None):
    """Render SPARQL statement rows to atomic statements.

    Mirrors the API route's conversion (same templates, caps, and
    skip accounting), except that claim order within one
    (entity, property) is rank-preference then label order —
    SPARQL result order is not the API's claim order. Temporal
    qualifiers of entity-valued claims are placed as a trailing
    validity clause (batch 3, SPEC §11.6); placement accounting is
    kept per claim in `qual_ledger` as (qualifier values on the
    claim, temporal values placed).

    When `ja` is given ({qid: {"label", "aliases"}} from
    `sparql_labels_lang`), a third return value carries, parallel
    to `statements`, the alias registrations for each statement:
    (English entity surface as rendered, Japanese surface form)
    pairs for the subject entity and, for entity-valued claims,
    the value entity (SPEC §11.7). The statements themselves are
    unchanged — aliases live only in the sidecar.
    """
    statements = []
    alias_pairs = []
    per_property = Counter()

    def ja_pairs(en_label, qid):
        if not ja or qid not in ja:
            return []
        entry = ja[qid]
        texts = []
        for t in [entry.get("label")] + list(entry.get("aliases") or []):
            if t and t != en_label and t not in texts:
                texts.append(t)
        return [(en_label, t) for t in texts]

    def prop_pairs(pid):
        # Property-label registrations, keyed by the property id
        # itself (never an entity surface, so the Rust side adds
        # the tokens to the index surface only). A Japanese query's
        # predicate word (首都, 公用語, 職業) matches the property's
        # Japanese label on exactly the facts asserted through
        # that property — the mechanical counterpart of the English
        # frame words the statements already carry.
        if not prop_ja or pid not in prop_ja:
            return []
        entry = prop_ja[pid]
        texts = []
        for t in [entry.get("label")] + list(entry.get("aliases") or []):
            if t and t not in texts:
                texts.append(t)
        return [(pid, t) for t in texts]
    labels = {}
    for row in rows:
        if row["item_label"]:
            labels[row["qid"]] = row["item_label"]
    clean_labels = {}
    for qid, lab in labels.items():
        clean = sanitize_label(lab)
        if clean != lab:
            stats["labels_sanitized"] += 1
        clean_labels[qid] = clean

    by_key = {}
    qids_in_rows = set()
    for row in rows:
        by_key.setdefault((row["qid"], row["prop"]), []).append(row)
        qids_in_rows.add(row["qid"])
    qual_ledger = []
    seen_entities = set()
    for qid in qids:
        subj = clean_labels.get(qid)
        if subj is None:
            if qid in qids_in_rows:
                stats["entities_without_en_label"] += 1
            else:
                stats["entities_without_statements"] += 1
            continue
        seen_entities.add(qid)
        if ". " in subj or "!" in subj or "?" in subj:
            stats["labels_with_sentence_punctuation"] += 1
        for pid, kind in {**ENTITY_PROPS, **TIME_PROPS}.items():
            group = merge_stmt_rows(by_key.get((qid, pid), []))
            group = sorted(
                group,
                key=lambda r: (
                    RANK_PREFERENCE.get(r["rank"], 1),
                    r.get("value_label") or r.get("time") or "",
                ),
            )
            emitted = 0
            for row in group:
                if row["rank"].endswith("DeprecatedRank"):
                    stats["claims_skipped_deprecated"] += 1
                    continue
                stats["claims_seen"] += 1
                if row["nqual"]:
                    stats["claims_with_qualifiers_ignored"] += 1
                ledger_idx = len(qual_ledger)
                qual_ledger.append([row["nqual"], 0])
                tvals = row.get("temporal_values") or {}
                n_temporal = sum(len(s) for s in tvals.values())
                stats["temporal_qualifier_values_seen"] += n_temporal
                if n_temporal:
                    stats["claims_with_temporal_qualifiers"] += 1
                if pid in ENTITY_PROPS:
                    if row["value_qid"] is None:
                        stats["claims_skipped_novalue"] += 1
                        continue
                    if emitted >= MAX_VALUES_PER_PROPERTY:
                        stats["claims_skipped_value_cap"] += 1
                        continue
                    vlabel = row["value_label"]
                    if not vlabel:
                        stats["claims_skipped_missing_value_label"] += 1
                        continue
                    clean_v = sanitize_label(vlabel)
                    if clean_v != vlabel:
                        stats["labels_sanitized"] += 1
                    stmt_text = render_entity_statement(kind, subj, clean_v)
                    clause, placed = build_validity_clause(row, stats)
                    if clause:
                        stmt_text = stmt_text[:-1] + f" ({clause})."
                        stats["statements_with_validity_clause"] += 1
                    qual_ledger[ledger_idx][1] = placed
                    statements.append(stmt_text)
                    alias_pairs.append(
                        ja_pairs(subj, qid)
                        + ja_pairs(clean_v, row["value_qid"])
                        + prop_pairs(pid)
                    )
                else:
                    if row["time"] is None:
                        stats["claims_skipped_novalue"] += 1
                        continue
                    if emitted >= MAX_VALUES_PER_PROPERTY:
                        stats["claims_skipped_value_cap"] += 1
                        continue
                    rendered, reason = render_time_literal(row["time"], row["precision"])
                    if rendered is None:
                        stats[f"claims_skipped_{reason}"] += 1
                        continue
                    prep, when = rendered
                    statements.append(render_time_statement(kind, subj, prep, when))
                    alias_pairs.append(ja_pairs(subj, qid) + prop_pairs(pid))
                emitted += 1
                per_property[pid] += 1
    for nqual, placed in qual_ledger:
        stats["temporal_qualifier_values_placed"] += placed
        if nqual > placed:
            stats["claims_with_qualifiers_still_dropped"] += 1
        elif nqual > 0:
            stats["claims_with_qualifiers_fully_placed"] += 1
    stats["entities_with_statements"] = len(seen_entities)
    if ja is not None:
        stats["ja_entities_covered"] = sum(
            1 for e in ja.values() if e.get("label") or e.get("aliases")
        )
        stats["alias_pairs_emitted"] = sum(len(p) for p in alias_pairs)
        import re as _re

        stats["alias_pairs_property"] = sum(
            1
            for p in alias_pairs
            for (surface, _t) in p
            if _re.fullmatch(r"P[0-9]+", surface)
        )
        stats["statements_with_aliases"] = sum(1 for p in alias_pairs if p)
    return statements, per_property, alias_pairs


def en_label(entity):
    lab = entity.get("labels", {}).get("en")
    return lab["value"] if lab else None


# Abbreviations whose period must not survive into a statement: the
# Rust sentence atomizer splits at ". ", so a label like "St. Louis"
# or "U.S. state" would fragment one statement into broken facts
# (batch 1: 90 lines, 1.5%). The fix lives on this conversion side,
# not in the atomizer: the atomizer's one-sentence-one-fact rule is
# general ingest behaviour for arbitrary text, while label
# punctuation is a property of this data source. Sanitizing here
# keeps the blast radius to Wikidata labels only.
_ABBREVIATIONS = (
    "St|Mt|Ft|Dr|Mr|Mrs|Ms|Prof|Sr|Jr|Gen|Sen|Rep|Gov|Lt|Col|Sgt|Capt|"
    "Rev|Hon|No|vs|etc|approx"
)
_ABBREV_RE = None
_INITIALISM_RE = None
_LOWER_INITIALISM_RE = None


def sanitize_label(label):
    """Remove periods that would read as sentence boundaries."""
    import re

    global _ABBREV_RE, _INITIALISM_RE, _LOWER_INITIALISM_RE
    if _ABBREV_RE is None:
        _ABBREV_RE = re.compile(r"\b(" + _ABBREVIATIONS + r")\.(?=\s|$)")
        _INITIALISM_RE = re.compile(r"(?:\b[A-Z]\.)+")
        _LOWER_INITIALISM_RE = re.compile(r"(?:\b[a-z]\.){2,}")
    out = _INITIALISM_RE.sub(lambda m: m.group(0).replace(".", ""), label)
    out = _LOWER_INITIALISM_RE.sub(lambda m: m.group(0).replace(".", ""), out)
    out = _ABBREV_RE.sub(r"\1", out)
    return out


def render_time(value):
    """Render a Wikidata time value. Returns (prep, text) or a skip reason."""
    t = value.get("time", "")
    precision = value.get("precision", 0)
    if not t.startswith("+"):
        return None, "bce_or_unparsed_time"
    body = t[1:].split("T")[0]
    parts = body.split("-")
    try:
        year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    except (ValueError, IndexError):
        return None, "bce_or_unparsed_time"
    if precision >= 11 and month and day:
        return ("on", f"{year:04d}-{month:02d}-{day:02d}"), None
    if precision == 10 and month:
        return ("in", f"{year:04d}-{month:02d}"), None
    if precision == 9:
        return ("in", f"{year:04d}"), None
    return None, "low_precision_time"


def article(label):
    return "an" if label[:1].lower() in "aeiou" else "a"


def render_entity_statement(kind, subj, val):
    if kind == "instance_of":
        return f"{subj} is {article(val)} {val}."
    if kind == "country":
        return f"{subj} is located in {val}."
    if kind == "citizenship":
        return f"{subj} is a citizen of {val}."
    if kind == "capital":
        return f"The capital of {subj} is {val}."
    if kind == "official_language":
        return f"The official language of {subj} is {val}."
    if kind == "place_of_birth":
        return f"{subj} was born in {val}."
    if kind == "place_of_death":
        return f"{subj} died in {val}."
    if kind == "author":
        return f"The author of {subj} is {val}."
    if kind == "occupation":
        return f"{subj}'s occupation is {val}."
    if kind == "located_in":
        return f"{subj} is located in {val}."
    if kind == "headquarters":
        return f"{subj} is headquartered in {val}."
    if kind == "creator":
        return f"{subj} was created by {val}."
    if kind == "country_of_origin":
        return f"The country of origin of {subj} is {val}."
    raise ValueError(kind)


def render_time_statement(kind, subj, prep, when):
    if kind == "date_of_birth":
        return f"{subj} was born {prep} {when}."
    if kind == "date_of_death":
        return f"{subj} died {prep} {when}."
    if kind == "inception":
        return f"{subj} was founded {prep} {when}."
    if kind == "publication_date":
        return f"{subj} was published {prep} {when}."
    raise ValueError(kind)


def run_sparql_route(qids, sitelinks_of, stats, args):
    """Batch 2 route: property-filtered statement extraction via
    QLever SPARQL. Only the batch's 17 properties (plus English
    labels and qualifier counts) cross the wire, instead of every
    claim of every entity. Returns (statements, per_property)."""
    import gzip
    import os

    rows = []
    ja_all = {}
    titles_all = {}
    fetch_bytes = 0
    n_requests = 0
    t0 = time.time()
    for chunk in batched(qids, 500):
        chunk_rows = []
        for pid in ENTITY_PROPS:
            got, nbytes = sparql_prop_rows(chunk, pid, "entity")
            chunk_rows.extend(got)
            fetch_bytes += nbytes
            n_requests += 1
            time.sleep(args.pause)
        for pid in TIME_PROPS:
            got, nbytes = sparql_prop_rows(chunk, pid, "time")
            chunk_rows.extend(got)
            fetch_bytes += nbytes
            n_requests += 1
            time.sleep(args.pause)
        # Labels for the chunk's subjects and for every referenced
        # value entity, in the same fixed-predicate shape.
        value_qids = sorted(
            {r["value_qid"] for r in chunk_rows if r.get("value_qid")} - set(chunk)
        )
        labels, nbytes = sparql_labels(chunk)
        fetch_bytes += nbytes
        n_requests += 1
        time.sleep(args.pause)
        for sub in batched(value_qids, 500):
            more, nbytes = sparql_labels(sub)
            labels.update(more)
            fetch_bytes += nbytes
            n_requests += 1
            time.sleep(args.pause)
        # Japanese labels/aliases for subjects and values: the
        # cross-lingual alias registrations of SPEC §11.7.
        for sub in batched(list(chunk) + value_qids, 500):
            more, nbytes = sparql_labels_lang(sub)
            ja_all.update(more)
            fetch_bytes += nbytes
            n_requests += 1
            time.sleep(args.pause)
        titles, nbytes = api_sitelink_titles(
            list(chunk) + value_qids, pause=args.pause
        )
        titles_all.update(titles)
        fetch_bytes += nbytes
        n_requests += (len(chunk) + len(value_qids) + 49) // 50
        # Qualifier counts for the chunk's statements.
        stmt_iris = [r["stmt"] for r in chunk_rows]
        quals = {}
        for sub in batched(stmt_iris, 1500):
            more, nbytes = sparql_qualifier_counts(sub)
            quals.update(more)
            fetch_bytes += nbytes
            n_requests += 1
            time.sleep(args.pause)
        for r in chunk_rows:
            r["item_label"] = labels.get(r["qid"])
            if r.get("value_qid"):
                r["value_label"] = labels.get(r["value_qid"])
            r["nqual"] = quals.get(r["stmt"], 0)
        rows.extend(chunk_rows)
    stats["entity_fetch_seconds"] = round(time.time() - t0, 2)
    stats["entity_fetch_bytes"] = fetch_bytes
    stats["sparql_requests"] = n_requests
    stats["statement_rows"] = len(rows)
    stats["entities_fetched"] = len({r["qid"] for r in rows})

    with gzip.open(
        os.path.join(args.outdir, "rows.jsonl.gz"), "wt", encoding="utf-8"
    ) as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    merge_sitelink_titles(ja_all, titles_all)
    prop_ja, pbytes = sparql_labels_lang(sorted({**ENTITY_PROPS, **TIME_PROPS}))
    fetch_bytes += pbytes
    n_requests += 1
    t0 = time.time()
    statements, per_property, alias_pairs = convert_sparql_rows(
        rows, qids, stats, ja=ja_all, prop_ja=prop_ja
    )
    stats["conversion_seconds"] = round(time.time() - t0, 2)
    return statements, per_property, alias_pairs


def write_aliases(path, alias_pairs):
    """Write the alias sidecar: one JSON array per statement line,
    aligned 1:1 with statements.txt. Each entry is a list of
    [entity surface, alias text] pairs (empty when the statement's
    entities have no Japanese label or alias)."""
    with open(path, "w", encoding="utf-8") as f:
        for pairs in alias_pairs:
            f.write(json.dumps(pairs, ensure_ascii=False) + "\n")


def run_from_rows(args):
    """Offline alias pass over an existing SPARQL-route band dir.

    Reads the band's rows.jsonl.gz (the exact rows its statements
    were converted from), fetches only the missing piece — Japanese
    labels and aliases for every subject and value entity — and
    re-runs the conversion with them. The regenerated statements
    must equal the band's statements.txt exactly (the conversion is
    deterministic and the rows are unchanged); the pass writes
    aliases.jsonl next to it and records the alias stats in the
    band's manifest.json under "aliases_ja". This is how the
    batch-2 artifacts gained their alias sidecar without a second
    full fetch (SPEC §11.7).
    """
    import gzip
    import os

    band = args.from_rows
    with gzip.open(
        os.path.join(band, "rows.jsonl.gz"), "rt", encoding="utf-8"
    ) as f:
        rows = [json.loads(line) for line in f if line.strip()]
    with open(os.path.join(band, "manifest.json"), encoding="utf-8") as f:
        manifest = json.load(f)
    limit = manifest["selection"]["limit"]
    offset = manifest["selection"]["offset"]

    selection, _ = select_top_by_sitelinks(limit, offset)
    qids = [q for q, _ in selection]

    need = set(qids) | {r["value_qid"] for r in rows if r.get("value_qid")}
    ja = {}
    nbytes_total = 0
    for sub in batched(sorted(need), 500):
        more, nbytes = sparql_labels_lang(sub)
        ja.update(more)
        nbytes_total += nbytes
        time.sleep(args.pause)
    titles, tbytes = api_sitelink_titles(sorted(need), pause=args.pause)
    nbytes_total += tbytes
    titles_added = merge_sitelink_titles(ja, titles)
    prop_ja, pbytes = sparql_labels_lang(
        sorted({**ENTITY_PROPS, **TIME_PROPS})
    )
    nbytes_total += pbytes

    stats = Counter()
    statements, _per_property, alias_pairs = convert_sparql_rows(
        rows, qids, stats, ja=ja, prop_ja=prop_ja
    )
    existing = (
        open(os.path.join(band, "statements.txt"), encoding="utf-8")
        .read()
        .splitlines()
    )
    if statements != existing:
        ndiff = sum(1 for a, b in zip(statements, existing) if a != b) + abs(
            len(statements) - len(existing)
        )
        print(
            f"ERROR: regenerated statements differ from statements.txt "
            f"({ndiff} lines); aliases.jsonl NOT written",
            file=sys.stderr,
        )
        return 1
    write_aliases(os.path.join(band, "aliases.jsonl"), alias_pairs)
    manifest["aliases_ja"] = {
        "route": "sparql_labels_lang over the band's existing rows (offline pass), "
        "plus jawiki sitelink titles via the official API",
        "entities_queried": len(need),
        "fetch_bytes": nbytes_total,
        "ja_entities_covered": stats["ja_entities_covered"],
        "sitelink_titles_found": len(titles),
        "sitelink_titles_added_as_aliases": titles_added,
        "alias_pairs_emitted": stats["alias_pairs_emitted"],
        "alias_pairs_property": stats["alias_pairs_property"],
        "statements_with_aliases": stats["statements_with_aliases"],
        "statements_total": len(statements),
        "format": "aliases.jsonl: one JSON array per statements.txt line; "
        "entries are [entity surface, Japanese alias] pairs, plus "
        "[property id, Japanese property label] pairs",
    }
    with open(os.path.join(band, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print(
        json.dumps(
            {
                "band": band,
                "statements": len(statements),
                "statements_match_existing": True,
                "ja_entities_covered": stats["ja_entities_covered"],
                "alias_pairs_emitted": stats["alias_pairs_emitted"],
                "statements_with_aliases": stats["statements_with_aliases"],
            },
            indent=1,
        )
    )
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--selection-limit", type=int, default=1200)
    ap.add_argument(
        "--selection-offset",
        type=int,
        default=0,
        help="start the sitelink ranking at this offset (band-wise runs)",
    )
    ap.add_argument("--outdir", default="bench/production")
    ap.add_argument("--pause", type=float, default=0.6, help="seconds between API calls")
    ap.add_argument(
        "--route",
        choices=["api", "sparql"],
        default="api",
        help="api: wbgetentities full claims (batch 1); sparql: property-filtered SPARQL extraction (batch 2)",
    )
    ap.add_argument(
        "--from-rows",
        default=None,
        metavar="BAND_DIR",
        help="offline alias pass: regenerate a band's aliases.jsonl from its rows.jsonl.gz (SPEC §11.7)",
    )
    args = ap.parse_args()

    import os

    if args.from_rows:
        return run_from_rows(args)

    os.makedirs(args.outdir, exist_ok=True)
    stats = Counter()
    t_start = time.time()

    # --- 1. selection -------------------------------------------------
    t0 = time.time()
    selection, sel_bytes = select_top_by_sitelinks(
        args.selection_limit, args.selection_offset
    )
    stats["selection_seconds"] = round(time.time() - t0, 2)
    stats["selection_bytes"] = sel_bytes
    stats["selected_entities"] = len(selection)
    sitelinks_of = dict(selection)
    qids = [q for q, _ in selection]

    if args.route == "sparql":
        statements, per_property, alias_pairs = run_sparql_route(
            qids, sitelinks_of, stats, args
        )
        stats["statements_emitted"] = len(statements)
        stats["total_seconds"] = round(time.time() - t_start, 2)
        with open(os.path.join(args.outdir, "statements.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(statements) + "\n")
        write_aliases(os.path.join(args.outdir, "aliases.jsonl"), alias_pairs)
        manifest = {
            "source": "Wikidata (CC0)",
            "route": "sparql (QLever property-filtered statement extraction)",
            "selection": {
                "criterion": "sitelink count, descending (domain-neutral importance)",
                "route": "QLever public SPARQL endpoint (WDQS global sort times out)",
                "limit": args.selection_limit,
                "offset": args.selection_offset,
                "top": [{"qid": q, "sitelinks": sitelinks_of[q]} for q, _ in selection[:20]],
                "sitelinks_min_in_batch": selection[-1][1] if selection else None,
                "sitelinks_max_in_batch": selection[0][1] if selection else None,
            },
            "properties": {**ENTITY_PROPS, **TIME_PROPS},
            "max_values_per_property": MAX_VALUES_PER_PROPERTY,
            "stats": dict(stats),
            "per_property_statements": dict(per_property),
        }
        with open(os.path.join(args.outdir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=1)
        print(json.dumps({"stats": dict(stats), "per_property": dict(per_property)}, indent=1))
        return 0

    # --- 2. fetch entities (API route) --------------------------------
    entities = {}
    fetch_bytes = 0
    t0 = time.time()
    for chunk in batched(qids, 50):
        got, nbytes = wbgetentities(chunk, "labels|aliases|claims")
        fetch_bytes += nbytes
        for qid, ent in got.items():
            if "missing" in ent:
                stats["entities_missing"] += 1
                continue
            entities[qid] = ent
        time.sleep(args.pause)
    stats["entity_fetch_seconds"] = round(time.time() - t0, 2)
    stats["entity_fetch_bytes"] = fetch_bytes
    stats["entities_fetched"] = len(entities)

    with open(os.path.join(args.outdir, "entities.jsonl"), "w", encoding="utf-8") as f:
        for qid in qids:
            if qid in entities:
                f.write(json.dumps(entities[qid], ensure_ascii=False) + "\n")

    # --- 3. fetch labels for claim values -----------------------------
    value_qids = set()
    for ent in entities.values():
        for pid in ENTITY_PROPS:
            for claim in ent.get("claims", {}).get(pid, []):
                if claim.get("rank") == "deprecated":
                    continue
                snak = claim.get("mainsnak", {})
                if snak.get("snaktype") != "value":
                    continue
                dv = snak.get("datavalue", {})
                if dv.get("type") == "wikibase-entityid":
                    value_qids.add(dv["value"]["id"])
    value_qids -= set(entities)
    labels = {}
    for qid, ent in entities.items():
        lab = en_label(ent)
        if lab:
            clean = sanitize_label(lab)
            if clean != lab:
                stats["labels_sanitized"] += 1
            labels[qid] = clean
    label_bytes = 0
    t0 = time.time()
    for chunk in batched(sorted(value_qids), 50):
        got, nbytes = wbgetentities(chunk, "labels")
        label_bytes += nbytes
        for qid, ent in got.items():
            lab = en_label(ent)
            if lab:
                clean = sanitize_label(lab)
                if clean != lab:
                    stats["labels_sanitized"] += 1
                labels[qid] = clean
        time.sleep(args.pause)
    stats["value_label_fetch_seconds"] = round(time.time() - t0, 2)
    stats["value_label_fetch_bytes"] = label_bytes
    stats["value_entities_referenced"] = len(value_qids)
    stats["value_entities_labeled"] = len([q for q in value_qids if q in labels])

    # --- 4. conversion -------------------------------------------------
    statements = []
    per_property = Counter()
    t0 = time.time()
    for qid in qids:
        ent = entities.get(qid)
        if ent is None:
            continue
        subj = labels.get(qid)
        if not subj:
            stats["entities_without_en_label"] += 1
            continue
        if ". " in subj or "!" in subj or "?" in subj:
            stats["labels_with_sentence_punctuation"] += 1
        claims = ent.get("claims", {})
        for pid, kind in {**ENTITY_PROPS, **TIME_PROPS}.items():
            values = claims.get(pid, [])
            emitted = 0
            for claim in values:
                if claim.get("rank") == "deprecated":
                    stats["claims_skipped_deprecated"] += 1
                    continue
                stats["claims_seen"] += 1
                if claim.get("qualifiers"):
                    stats["claims_with_qualifiers_ignored"] += 1
                snak = claim.get("mainsnak", {})
                if snak.get("snaktype") != "value":
                    stats["claims_skipped_novalue"] += 1
                    continue
                if emitted >= MAX_VALUES_PER_PROPERTY:
                    stats["claims_skipped_value_cap"] += 1
                    continue
                dv = snak.get("datavalue", {})
                dtype = dv.get("type")
                if pid in ENTITY_PROPS:
                    if dtype != "wikibase-entityid":
                        stats[f"claims_skipped_type_{dtype}"] += 1
                        continue
                    vlabel = labels.get(dv["value"]["id"])
                    if not vlabel:
                        stats["claims_skipped_missing_value_label"] += 1
                        continue
                    statements.append(render_entity_statement(kind, subj, vlabel))
                else:
                    if dtype != "time":
                        stats[f"claims_skipped_type_{dtype}"] += 1
                        continue
                    rendered, reason = render_time(dv["value"])
                    if rendered is None:
                        stats[f"claims_skipped_{reason}"] += 1
                        continue
                    prep, when = rendered
                    statements.append(render_time_statement(kind, subj, prep, when))
                emitted += 1
                per_property[pid] += 1
    stats["conversion_seconds"] = round(time.time() - t0, 2)
    stats["statements_emitted"] = len(statements)
    stats["total_seconds"] = round(time.time() - t_start, 2)

    with open(os.path.join(args.outdir, "statements.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(statements) + "\n")

    manifest = {
        "source": "Wikidata (CC0)",
        "selection": {
            "criterion": "sitelink count, descending (domain-neutral importance)",
            "route": "QLever public SPARQL endpoint (WDQS global sort times out)",
            "limit": args.selection_limit,
            "top": [{"qid": q, "sitelinks": sitelinks_of[q]} for q, _ in selection[:20]],
            "sitelinks_min_in_batch": selection[-1][1] if selection else None,
            "sitelinks_max_in_batch": selection[0][1] if selection else None,
        },
        "properties": {**ENTITY_PROPS, **TIME_PROPS},
        "max_values_per_property": MAX_VALUES_PER_PROPERTY,
        "stats": dict(stats),
        "per_property_statements": dict(per_property),
    }
    with open(os.path.join(args.outdir, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)

    print(json.dumps({"stats": dict(stats), "per_property": dict(per_property)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
