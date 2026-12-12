#!/usr/bin/env python3
"""Cycle 34 Rust symptom-surface variant pricing (SPEC §12.34).

Doc-alias mining turned out to already be in the adopted Rust
patch (rust_atomize.py captures #[doc(alias=...)]). The priced
lever here is purpose-verb mining: Rust purpose facts start with
a third-person verb ("Sorts the slice...", "Converts a vector
of bytes...") while symptom queries use the base form ("sort",
"convert"). Deterministic rule: for each subject with a purpose
fact, lemmatize the purpose's first word (ies->y, sibilant+es
-> strip es, trailing s -> strip) and register it as an alias
on every fact of that subject, unless it is already a subject
word. Variant A registers every verb; variant B only verbs
whose subject frequency is at most max(30, 0.5% of facts)
(the alias_expand.py owner-frequency rule shape), which drops
flood verbs like "return".

Usage: cycle34_variants.py <in facts.tsv> <outA facts.tsv> <outB facts.tsv>
"""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path


def lemmatize(w):
    if len(w) > 3 and w.endswith("ies"):
        return w[:-3] + "y"
    if re.search(r"(ss|x|z|ch|sh)es$", w):
        return w[:-2]
    if len(w) > 2 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def main():
    rows = []
    for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        while len(f) < 4:
            f.append("")
        rows.append(f)
    verb_of = {}
    for kind, _title, statement, _aliases in rows:
        if kind != "purpose":
            continue
        m = re.match(r"^(\S+) purpose: ([A-Za-z]+)\b", statement)
        if not m:
            continue
        subject = m.group(1)
        if m.group(2).lower() in {"the", "a", "an", "this", "it", "if",
                                  "when", "for", "in", "on", "by", "with",
                                  "as", "at", "to", "of"}:
            continue
        verb = lemmatize(m.group(2).lower())
        subject_words = set(re.split(r"[^A-Za-z]+", subject.lower()))
        if verb not in subject_words and len(verb) >= 3:
            verb_of.setdefault(subject, verb)
    freq = Counter(verb_of.values())
    cap = max(30, int(0.005 * len(rows)))
    print(f"subjects with purpose verb: {len(verb_of)}; "
          f"distinct verbs: {len(freq)}; cap={cap}")
    print("top verbs:", freq.most_common(12))
    for out_path, capped in ((sys.argv[2], False), (sys.argv[3], True)):
        added = 0
        with Path(out_path).open("w", encoding="utf-8") as f:
            for kind, title, statement, aliases in rows:
                subject = statement.split(" ", 1)[0]
                verb = verb_of.get(subject)
                if verb and (not capped or freq[verb] <= cap):
                    reg = f"{subject}={verb}"
                    if reg not in aliases.split(";"):
                        aliases = f"{aliases};{reg}" if aliases else reg
                        added += 1
                f.write("\t".join([kind, title, statement, aliases]) + "\n")
        print(f"{out_path}: alias registrations added to {added} facts")


if __name__ == "__main__":
    main()
