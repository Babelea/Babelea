#!/usr/bin/env python3
"""TypeScript lib .d.ts atomizer (cycle 30, SPEC §12.30; DOM
surface cycle 31, §12.31).

Deterministic atomization of the ECMAScript core lib files
(es5 + es2015..es2025) and the generated DOM lib file
(dom.generated.d.ts; Apache-2.0, pinned tag via
fetch_ts_lib.py) into the same relation-fact schema as the Rust
scanner (`src/code.rs`, §12.21) and the Python atomizer
(`tools/py_atomize.py`, §12.22): kind / signature / purpose /
parameter / returns / deprecated / throws / extends facts.

Symbols are named by qualified path with `::` separators
(`Promise::all`, `Array::map`, `Intl::NumberFormat::format`) so
the existing qualified-path entity typing applies unchanged; the
dotted JavaScript form (`Promise.all`, `Array.prototype.map` for
instance members) and the spaced form (`array map`) are aliases
(index surface only), because JavaScript questions write dotted
names, never `::` paths. Static members come from the
`XConstructor` interface (ES) or the constructor-object var
`declare var X: { new(): X; ... }` (DOM) and are filed under
`X`; instance members under the defining interface name
(inheritance is stated by extends facts, not by refiling); the
kind fact says which. The ECMAScript version is read off the
lib file name (es2023.array.d.ts -> ECMAScript 2023) and stated
in the kind fact: availability-by-version is the constraint a
reader most often needs and the one the signature does not
carry. The DOM file has no per-API version, so its kind facts
state the surface ("in the DOM API") instead. MDN purpose
boilerplate ("The x() method of the Y interface ...") and `**`
bold are stripped (§12.31); ES output is byte-identical with
and without those rules.

Overloads mint one signature fact each (identical statements
deduplicated); JSDoc purpose/parameter/returns/deprecated/
throws facts attach to the symbol, not the overload, and
deduplicate across overloads that repeat the same JSDoc.

Output (deterministic: files sorted, source order, facts
deduplicated by statement):
- facts.tsv: kind \\t title(file) \\t statement \\t aliases
  where aliases is `surface=alias;surface=alias` (may be empty);
- stats printed to stdout as JSON.

Usage: ts_atomize.py <lib_dir> <out_dir>
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

LIB_DIR = Path(sys.argv[1])
OUT_DIR = Path(sys.argv[2])
OUT_DIR.mkdir(parents=True, exist_ok=True)

facts = []          # (kind, title, statement, aliases_str)
seen = set()
stats = Counter()


def spaced(name: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.replace("_", " ").lower()


def clean(text: str) -> str:
    text = re.sub(r"\[MDN Reference\]\([^)]*\)", "", text)  # DOM trailer
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)   # md links
    text = text.replace("`", "")
    text = text.replace("**", "")  # MDN bold (cycle 31; ES has none)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def truncate(text: str, n: int) -> str:
    if len(text) <= n:
        return text
    cut = text[:n].rsplit(" ", 1)[0]
    return cut + " ..."


def aliases_for(subject: str, dotted: list[str]) -> str:
    parts = subject.split("::")
    cands = list(dotted)
    if len(parts) >= 2:
        cands.append(f"{parts[-2]} {spaced(parts[-1])}")
    out = []
    for c in cands:
        if c and c != subject and f"{subject}={c}" not in out:
            out.append(f"{subject}={c}")
    return ";".join(out)


kind_seen = set()


def emit(kind: str, title: str, statement: str, aliases: str = ""):
    statement = statement.strip()
    if kind == "kind":
        # Interface merging redeclares the same symbol in later lib
        # files; keep only the earliest version's kind fact per
        # (subject, category). Signature facts still accumulate.
        m = re.match(r"^(\S+) is an? ((?:\w+ ){0,2}\w+) (?:of|since|in)", statement)
        if m:
            key = (m.group(1), m.group(2))
            if key in kind_seen:
                stats["kind_deduped"] += 1
                return
            kind_seen.add(key)
    if not statement.endswith("."):
        statement += "."
    if statement in seen:
        stats["deduped"] += 1
        return
    seen.add(statement)
    facts.append((kind, title, statement, aliases))
    stats[f"fact:{kind}"] += 1


# ---------- JSDoc ----------
def parse_jsdoc(raw: str | None) -> dict:
    doc = {"desc": "", "params": [], "returns": "", "deprecated": None,
           "throws": []}
    if not raw:
        return doc
    body = raw[3:-2] if raw.startswith("/**") else raw
    lines = []
    for ln in body.splitlines():
        ln = ln.strip()
        if ln.startswith("*"):
            ln = ln[1:].strip()
        lines.append(ln)
    desc_lines, tag, buf = [], None, []

    def flush():
        if tag is None:
            return
        text = clean(" ".join(buf))
        if tag == "param":
            m = re.match(r"(\S+)\s*-?\s*(.*)", text)
            if m:
                doc["params"].append((m.group(1), m.group(2)))
        elif tag in ("returns", "return"):
            doc["returns"] = text
        elif tag == "deprecated":
            doc["deprecated"] = text
        elif tag == "throws":
            doc["throws"].append(text)

    for ln in lines:
        m = re.match(r"@(\w+)\s*(.*)", ln)
        if m and m.group(1) in ("param", "returns", "return",
                                "deprecated", "throws", "example",
                                "link", "linkcode", "typescript"):
            flush()
            tag, buf = m.group(1), [m.group(2)]
        elif tag is None:
            desc_lines.append(ln)
        else:
            buf.append(ln)
    flush()
    desc = " ".join(desc_lines)
    desc = desc.split("```")[0]
    doc["desc"] = clean(desc)
    return doc


def first_sentence(desc: str) -> str:
    m = re.match(r"^(.*?\.)(?=\s|$)", desc)
    return m.group(1) if m else desc


BOILERPLATE = re.compile(
    r"^The (\S+?)(?:\(\))? (?:read-only )?"
    r"(?:method|property|constructor|event) of the \w+ interface,? (.*)$")


def emit_doc_facts(subject: str, title: str, doc: dict, aliases: str):
    if doc["desc"]:
        desc = first_sentence(doc["desc"])
        # MDN purpose boilerplate (cycle 31, DOM lib): "The x()
        # method of the Y interface ..." restates the subject
        # prefix and floods seed matching with generic words in a
        # 30k-fact store; strip it when the named token is this
        # fact's own member. ES purpose text never matches.
        m = BOILERPLATE.match(desc)
        if m and m.group(1) == subject.split("::")[-1]:
            desc = m.group(2)[:1].upper() + m.group(2)[1:]
        emit("purpose", title,
             f"{subject} purpose: {desc.rstrip('.')}",
             aliases)
    for name, text in doc["params"]:
        if text:
            emit("parameter", title,
                 f"{subject} parameter {name}: {truncate(text, 300).rstrip('.')}",
                 aliases)
    if doc["returns"]:
        emit("returns", title,
             f"{subject} returns: {truncate(doc['returns'], 300).rstrip('.')}",
             aliases)
    if doc["deprecated"] is not None:
        note = truncate(doc["deprecated"], 300).rstrip(".")
        # Boilerplate note repeated verbatim on 38 subjects: its
        # rare tokens (legacy/browser/compatibility) rank every
        # deprecated fact above the gold purpose fact for any
        # browser-compatibility-worded query (cycle 70, fresh6
        # 5/8 -> 7/8). Normalize to the bare form, keeping a
        # trailing replacement sentence when present.
        boiler = "A legacy feature for browser compatibility"
        if note == boiler:
            note = ""
        elif note.startswith(boiler + ". "):
            note = note[len(boiler) + 2:]
        emit("deprecated", title,
             f"{subject} is deprecated" + (f": {note}" if note else ""),
             aliases)
    for text in doc["throws"]:
        emit("throws", title,
             f"{subject} throws: {truncate(text, 300).rstrip('.')}", aliases)


# ---------- scanner ----------
BLOCK_RE = re.compile(
    r"^(?:declare\s+)?(?:abstract\s+)?(interface|namespace|class)\s+"
    r"([A-Za-z_$][\w$]*)")
GLOBAL_RE = re.compile(r"^declare\s+global$")


def scan_items(text: str):
    """Yield (jsdoc_raw|None, header, body|None, line_no).

    body is the brace-block content for interface/namespace/class/
    global declarations, None for `;`-terminated declarations.
    Line comments are skipped; strings and template literals are
    tracked so `;`/`{` inside them do not split declarations.
    """
    i, n, line = 0, len(text), 1
    jsdoc = None
    while i < n:
        # skip whitespace and comments, remembering the last JSDoc
        while i < n:
            c = text[i]
            if c in " \t\r":
                i += 1
            elif c == "\n":
                line += 1
                i += 1
            elif text.startswith("//", i):
                j = text.find("\n", i)
                i = n if j < 0 else j
            elif text.startswith("/*", i):
                j = text.find("*/", i)
                j = n - 2 if j < 0 else j
                raw = text[i:j + 2]
                if raw.startswith("/**"):
                    jsdoc = raw
                line += raw.count("\n")
                i = j + 2
            elif c == ";":
                i += 1
            else:
                break
        if i >= n:
            break
        start_line = line
        start = i
        depth_paren = depth_brack = depth_brace = 0
        in_str = None
        header_end = None
        body = None
        while i < n:
            c = text[i]
            if in_str:
                if c == "\\":
                    i += 2
                    continue
                if c == in_str:
                    in_str = None
                if c == "\n":
                    line += 1
                i += 1
                continue
            if text.startswith("//", i):
                j = text.find("\n", i)
                i = n if j < 0 else j
                continue
            if text.startswith("/*", i):
                j = text.find("*/", i)
                j = n - 2 if j < 0 else j
                line += text[i:j + 2].count("\n")
                i = j + 2
                continue
            if c in "\"'`":
                in_str = c
            elif c == "\n":
                line += 1
            elif c == "(":
                depth_paren += 1
            elif c == ")":
                depth_paren -= 1
            elif c == "[":
                depth_brack += 1
            elif c == "]":
                depth_brack -= 1
            elif c == "{":
                if depth_paren == 0 and depth_brack == 0 and depth_brace == 0:
                    header = text[start:i]
                    hclean = re.sub(r"/\*.*?\*/", " ", header, flags=re.S)
                    hclean = re.sub(r"\s+", " ", hclean).strip()
                    if BLOCK_RE.match(hclean) or GLOBAL_RE.match(hclean):
                        header_end = i
                        # find matching close brace
                        j, d, s2 = i, 0, None
                        while j < n:
                            cj = text[j]
                            if s2:
                                if cj == "\\":
                                    j += 2
                                    continue
                                if cj == s2:
                                    s2 = None
                            elif text.startswith("//", j):
                                k = text.find("\n", j)
                                j = n if k < 0 else k
                                continue
                            elif text.startswith("/*", j):
                                k = text.find("*/", j)
                                k = n - 2 if k < 0 else k
                                line += text[j:k + 2].count("\n")
                                j = k + 2
                                continue
                            elif cj in "\"'`":
                                s2 = cj
                            elif cj == "{":
                                d += 1
                            elif cj == "}":
                                d -= 1
                                if d == 0:
                                    break
                            elif cj == "\n":
                                line += 1
                            j += 1
                        body = text[i + 1:j]
                        i = j + 1
                        break
                depth_brace += 1
            elif c == "}":
                depth_brace -= 1
            elif c == ";" and depth_paren == 0 and depth_brack == 0 \
                    and depth_brace == 0:
                header_end = i
                i += 1
                break
            i += 1
        if header_end is None:
            header_end = i
        header = text[start:header_end]
        header = re.sub(r"/\*.*?\*/", " ", header, flags=re.S)
        header = re.sub(r"\s+", " ", header).strip()
        if header:
            yield jsdoc, header, body, start_line
        jsdoc = None


# ---------- declaration handling ----------
def version_of(fname: str) -> str:
    """Availability phrase for kind facts, read off the file name.

    ES leaf files carry an introduction version (approximation,
    §12.30); the generated DOM file has no per-API version, so
    its kind facts state the surface instead of inventing one.
    """
    m = re.match(r"es(5|20\d\d)\b", fname)
    if m:
        return f"since ECMAScript {m.group(1)}"
    if fname.startswith("dom."):
        return "in the DOM API"
    if fname.startswith("webworker."):
        return "in the WebWorker API"
    return "in the TypeScript lib"


def split_owner(owner_parts: list[str]):
    """(subject_parts, is_static): XConstructor members file under X."""
    if owner_parts and owner_parts[-1].endswith("Constructor") \
            and len(owner_parts[-1]) > len("Constructor"):
        return owner_parts[:-1] + [owner_parts[-1][:-len("Constructor")]], True
    return owner_parts, False


def dotted_forms(subject_parts: list[str], is_static: bool,
                 member: str | None) -> list[str]:
    base = ".".join(subject_parts)
    if member is None:
        return [base]
    if is_static:
        return [f"{base}.{member}"]
    return [f"{base}.prototype.{member}", f"{base}.{member}"]


MEMBER_METHOD = re.compile(
    r"^(?:readonly\s+)?([A-Za-z_$][\w$]*)\??\s*(?:<.*>)?\s*\(")
MEMBER_PROP = re.compile(
    r"^(readonly\s+)?([A-Za-z_$][\w$]*)\??\s*:\s*(.+)$")
MEMBER_SYMBOL = re.compile(r"^\[Symbol\.([A-Za-z_$][\w$]*)\]\s*(?:<.*>)?\s*\(")
MEMBER_INDEX = re.compile(r"^(?:readonly\s+)?\[([A-Za-z_$][\w$]*)\s*:\s*([^\]]+)\]\s*:\s*(.+)$")


def handle_member(header, jsdoc, owner_parts, title, version):
    subj_parts, is_static = split_owner(owner_parts)
    owner = "::".join(subj_parts)
    doc = parse_jsdoc(jsdoc)
    kind_word = "static" if is_static else "instance"

    def member_facts(name, kind_label, signature=None):
        subject = f"{owner}::{name}"
        aliases = aliases_for(subject,
                              dotted_forms(subj_parts, is_static, name))
        emit("kind", title,
             f"{subject} is {'an' if kind_word=='instance' else 'a'} {kind_word} {kind_label} of "
             f"{'.'.join(subj_parts)} {version}", aliases)
        if signature:
            emit("signature", title,
                 f"{subject} signature: {truncate(signature, 400)}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
        stats["members"] += 1

    h = re.sub(r"^abstract\s+", "", header)
    if h.startswith("new ") or h.startswith("new<") \
            or h.startswith("new(") or h == "new":
        # construct signature: subject is the type itself
        subject = owner
        aliases = aliases_for(subject, dotted_forms(subj_parts, True, None))
        emit("signature", title,
             f"{subject} constructor signature: {truncate(h, 400)}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
        stats["members"] += 1
        return
    if h.startswith("(") or h.startswith("<"):
        subject = owner
        aliases = aliases_for(subject, dotted_forms(subj_parts, True, None))
        emit("signature", title,
             f"{subject} call signature: {truncate(h, 400)}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
        stats["members"] += 1
        return
    m = re.match(r"^(get|set)\s+([A-Za-z_$][\w$]*)\s*\(", h)
    if m:
        member_facts(m.group(2), "accessor property", h)
        return
    m = MEMBER_SYMBOL.match(h)
    if m:
        member_facts(f"Symbol.{m.group(1)}", "method", h)
        return
    m = re.match(r"^readonly\s+\[Symbol\.([A-Za-z_$][\w$]*)\]\s*:", h)
    if m:
        member_facts(f"Symbol.{m.group(1)}", "readonly property", h)
        return
    m = MEMBER_INDEX.match(h)
    if m:
        subject = owner
        aliases = aliases_for(subject, dotted_forms(subj_parts, True, None))
        emit("index-signature", title,
             f"{subject} index signature: {truncate(h, 400)}", aliases)
        stats["members"] += 1
        return
    m = MEMBER_METHOD.match(h)
    if m and not h.startswith("readonly"):
        member_facts(m.group(1), "method", h)
        return
    m = re.match(r'^(readonly\s+)?"([^"]+)"\??\s*:\s*(.+)$', h)
    if m:
        label = "readonly property" if m.group(1) else "property"
        member_facts(m.group(2), label, h)
        return
    m = re.match(r"^(\d+)\s*:\s*(.+)$", h)
    if m:
        member_facts(m.group(1), "property", h)
        return
    m = MEMBER_PROP.match(h)
    if m:
        label = "readonly property" if m.group(1) else "property"
        member_facts(m.group(2), label, h)
        return
    stats["unparsed_member"] += 1
    if stats["unparsed_member"] <= 200:
        print("UNPARSED MEMBER", title, h[:160], file=sys.stderr)


def handle_block(header, body, jsdoc, prefix, title, version):
    doc = parse_jsdoc(jsdoc)
    if GLOBAL_RE.match(header):
        walk(body, prefix, title, version)
        return
    m = BLOCK_RE.match(header)
    if not m:
        stats["unparsed_block"] += 1
        print("UNPARSED BLOCK", title, header[:160], file=sys.stderr)
        return
    kind, name = m.group(1), m.group(2)
    parts = prefix + [name]
    subject = "::".join(parts)
    aliases = aliases_for(subject, [".".join(parts)])
    if kind == "namespace":
        emit("kind", title,
             f"{subject} is a namespace {version}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
        walk(body, parts, title, version)
        return
    # interface / class
    subj_parts, is_ctor = split_owner(parts)
    display = "::".join(subj_parts)
    daliases = aliases_for(display, [".".join(subj_parts)])
    if not is_ctor:
        label = "class" if kind == "class" else "interface"
        emit("kind", title,
             f"{subject} is an {label} {version}"
             if label == "interface" else
             f"{subject} is a {label} {version}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
    else:
        emit_doc_facts(display, title, doc, daliases)
    ext = re.search(r"\bextends\s+(.+)$", header)
    if ext and not is_ctor:
        for base in re.split(r",(?![^<]*>)", ext.group(1)):
            base = base.strip()
            base_name = re.match(r"([A-Za-z_$][\w$.]*)", base)
            if base_name:
                emit("extends", title,
                     f"{subject} extends {base_name.group(1)}", aliases)
    for mjsdoc, mheader, mbody, _line in scan_items(body):
        if mbody is not None:
            handle_block(mheader, mbody, mjsdoc, parts, title, version)
        else:
            handle_member(mheader, mjsdoc, parts, title, version)



def match_type_alias(h):
    m = re.match(r"^(?:declare\s+)?type\s+([A-Za-z_$][\w$]*)\s*", h)
    if not m:
        return None
    i = m.end()
    if i < len(h) and h[i] == "<":
        depth = 0
        while i < len(h):
            if h.startswith("=>", i):
                i += 1
            elif h[i] == "<":
                depth += 1
            elif h[i] == ">":
                depth -= 1
                if depth == 0:
                    i += 1
                    break
            i += 1
    m2 = re.match(r"\s*=\s*(.+)$", h[i:])
    if not m2:
        return None
    return m.group(1), m2.group(1)

def split_top_level(s: str, sep: str = ";") -> list[str]:
    """Split on sep at bracket depth 0 (strings tracked)."""
    out, buf = [], []
    depth = {"(": 0, "[": 0, "{": 0, "<": 0}
    close = {")": "(", "]": "[", "}": "{", ">": "<"}
    in_str = None
    i = 0
    while i < len(s):
        c = s[i]
        if in_str:
            buf.append(c)
            if c == "\\" and i + 1 < len(s):
                buf.append(s[i + 1])
                i += 1
            elif c == in_str:
                in_str = None
        elif c in "\"'`":
            in_str = c
            buf.append(c)
        elif s.startswith("=>", i):
            buf.append("=>")
            i += 1
        elif c in depth:
            depth[c] += 1
            buf.append(c)
        elif c in close:
            depth[close[c]] = max(0, depth[close[c]] - 1)
            buf.append(c)
        elif c == sep and not any(depth.values()):
            out.append("".join(buf))
            buf = []
        else:
            buf.append(c)
        i += 1
    if buf:
        out.append("".join(buf))
    return [p.strip() for p in out if p.strip()]


def handle_decl(header, jsdoc, prefix, title, version):
    doc = parse_jsdoc(jsdoc)
    h = re.sub(r"^abstract\s+", "", header)
    if prefix:
        # declaration inside a namespace
        handle_member_or_ns_decl(h, doc, prefix, title, version)
        return
    m = re.match(r"^(?:declare\s+)?(var|const|let)\s+([A-Za-z_$][\w$]*)\s*:\s*(.+)$", h)
    if m:
        name, ty = m.group(2), m.group(3)
        aliases = aliases_for(name, [])
        if ty.startswith("{") and ty.endswith("}"):
            # DOM constructor-object form (cycle 31): the generated
            # DOM lib declares `declare var X: { prototype: X;
            # new(...): X; readonly CONST: 1; ... }` where the ES
            # lib uses an XConstructor interface. Members file as
            # statics of X via the same split_owner rule; member
            # JSDoc inside the object type was stripped with the
            # header comments, so these facts are kind/signature
            # only.
            members = split_top_level(ty[1:-1])
            has_new = any(re.match(r"new\s*(?:<|\()", mb) for mb in members)
            emit("kind", title,
                 f"{name} is a global "
                 f"{'constructor ' if has_new else ''}variable {version}",
                 aliases)
            emit_doc_facts(name, title, doc, aliases)
            for mb in members:
                if re.match(r"prototype\s*:", mb):
                    continue
                handle_member(mb, None, [name + "Constructor"],
                              title, version)
            stats["globals"] += 1
            stats["object_vars"] += 1
            return
        emit("kind", title,
             f"{name} is a global variable of type {truncate(ty, 200)} "
             f"{version}", aliases)
        emit_doc_facts(name, title, doc, aliases)
        stats["globals"] += 1
        return
    m = re.match(r"^(?:declare\s+)?function\s+([A-Za-z_$][\w$]*)\s*(?:<.*>)?\s*\(", h)
    if m:
        name = m.group(1)
        aliases = aliases_for(name, [spaced(name)])
        emit("kind", title,
             f"{name} is a global function {version}", aliases)
        emit("signature", title,
             f"{name} signature: {truncate(h[len('declare function '):], 400)}",
             aliases)
        emit_doc_facts(name, title, doc, aliases)
        stats["globals"] += 1
        return
    m = match_type_alias(h)
    if m:
        name, rhs = m
        aliases = aliases_for(name, [])
        emit("kind", title,
             f"{name} is a type alias {version}", aliases)
        emit("signature", title,
             f"{name} type alias: {truncate(rhs, 400)}", aliases)
        emit_doc_facts(name, title, doc, aliases)
        stats["type_aliases"] += 1
        return
    if h.startswith("export"):
        stats["export_skipped"] += 1
        return
    stats["unparsed_decl"] += 1
    if stats["unparsed_decl"] <= 200:
        print("UNPARSED DECL", title, h[:160], file=sys.stderr)


def handle_member_or_ns_decl(h, doc, prefix, title, version):
    m = re.match(r"^(?:declare\s+)?(var|const|let)\s+([A-Za-z_$][\w$]*)\s*:\s*(.+)$", h)
    if m:
        parts = prefix + [m.group(2)]
        subject = "::".join(parts)
        aliases = aliases_for(subject, [".".join(parts)])
        emit("kind", title,
             f"{subject} is a variable of type {truncate(m.group(3), 200)} "
             f"{version}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
        stats["globals"] += 1
        return
    m = re.match(r"^(?:declare\s+)?function\s+([A-Za-z_$][\w$]*)\s*(?:<.*>)?\s*\(", h)
    if m:
        parts = prefix + [m.group(1)]
        subject = "::".join(parts)
        aliases = aliases_for(subject, [".".join(parts)])
        emit("kind", title,
             f"{subject} is a function {version}", aliases)
        emit("signature", title,
             f"{subject} signature: {truncate(h, 400)}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
        stats["globals"] += 1
        return
    m = match_type_alias(h)
    if m:
        parts = prefix + [m[0]]
        subject = "::".join(parts)
        aliases = aliases_for(subject, [".".join(parts)])
        emit("kind", title,
             f"{subject} is a type alias {version}", aliases)
        emit("signature", title,
             f"{subject} type alias: {truncate(m[1], 400)}", aliases)
        emit_doc_facts(subject, title, doc, aliases)
        stats["type_aliases"] += 1
        return
    stats["unparsed_ns_decl"] += 1
    if stats["unparsed_ns_decl"] <= 200:
        print("UNPARSED NS DECL", title, h[:160], file=sys.stderr)


def walk(text, prefix, title, version):
    for jsdoc, header, body, _line in scan_items(text):
        if body is not None:
            handle_block(header, body, jsdoc, prefix, title, version)
        else:
            handle_decl(header, jsdoc, prefix, title, version)


def file_order(p: Path):
    m = re.match(r"es(5|20\d\d)", p.name)
    return (int(m.group(1)) if m else 9999, p.name)


files = sorted(LIB_DIR.glob("*.d.ts"), key=file_order)
for f in files:
    walk(f.read_text(), [], f.name, version_of(f.name))
    stats["files"] += 1

with open(OUT_DIR / "facts.tsv", "w") as out:
    for kind, title, statement, aliases in facts:
        out.write(f"{kind}\t{title}\t{statement}\t{aliases}\n")
stats["facts_total"] = len(facts)
stats["statement_chars"] = sum(len(s) for _, _, s, _ in facts)
print(json.dumps(dict(sorted(stats.items())), indent=1))
