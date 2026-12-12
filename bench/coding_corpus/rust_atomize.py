#!/usr/bin/env python3
"""Rust std atomizer (cycle 32, SPEC §12.32).

Deterministic atomization of the Rust standard library source
(rustup `rust-src` component for the pinned toolchain, crates
core/alloc/std; MIT OR Apache-2.0) into the same relation-fact
schema as ts_atomize.py: kind / signature / purpose / panics /
safety / deprecated / extends / implements facts, output as
facts.tsv (kind \\t title(file) \\t statement \\t aliases).

Why not the existing Rust scanner (src/code.rs, §12.21) or
rustdoc JSON: the scanner mints repo-localization facts
(defined-in with line numbers, calls, mentions, imports,
private items) — the wrong fact families for an API-knowledge
patch — and rustdoc JSON needs a nightly toolchain, which is
not installed. This is a bench-side scanner over the official
source instead, mirroring ts_atomize.py's role for .d.ts.

Public-API gate: an item is minted only when it carries
#[stable(...)] (or #[deprecated], which implies formerly
stable), or inherits stability from its enclosing impl/trait/
struct/enum frame; #[unstable] always excludes. Negative impls
(`impl !Send for Rc`) mint does-not-implement facts without a
stability attribute, since they are part of the public
contract and carry none. Macro-generated items (most primitive
methods, e.g. u32::wrapping_add) are not expanded and are
counted as macro invocations, not minted — a recorded coverage
limit. Re-export paths are not chased: types file under their
bare name (Vec, Mutex), methods under Owner::method ([T] files
as slice::method), free items under <file-module>::name with
generic file stems (functions.rs) replaced by the parent
directory (thread::spawn). Same-named types in different
modules therefore share a subject; the title carries the file.

Usage: rust_atomize.py <library_dir> <out_dir> [version]
  library_dir contains core/src, alloc/src, std/src.
"""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

LIB = Path(sys.argv[1])
OUT = Path(sys.argv[2])
VERSION = sys.argv[3] if len(sys.argv) > 3 else "1.100.1"
OUT.mkdir(parents=True, exist_ok=True)

facts = []
seen = set()
stats = Counter()
manifest_files = {}


def spaced(name: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.replace("_", " ").lower()


def clean_doc(text: str) -> str:
    text = re.sub(r"\[`([^`]+)`\]\[[^\]]*\]", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[`([^`]+)`\]", r"\1", text)
    text = text.replace("`", "").replace("**", "").replace("*", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def first_para(doc_lines):
    """First paragraph of a doc comment, plus Panics/Safety paras."""
    paras, cur = [], []
    for ln in doc_lines:
        if ln.strip() == "":
            if cur:
                paras.append(cur)
                cur = []
        else:
            cur.append(ln)
    if cur:
        paras.append(cur)
    purpose = panics = safety = None
    section = None
    for para in paras:
        head = para[0].strip()
        if head.startswith("#"):
            section = head.lstrip("# ").strip().lower()
            rest = para[1:]
            if section in ("panics", "safety") and rest:
                txt = clean_doc(" ".join(rest))
                if section == "panics" and panics is None:
                    panics = txt
                if section == "safety" and safety is None:
                    safety = txt
            continue
        if section in ("panics", "safety"):
            txt = clean_doc(" ".join(para))
            if section == "panics" and panics is None:
                panics = txt
            if section == "safety" and safety is None:
                safety = txt
            section = None
            continue
        if purpose is None and section is None:
            purpose = clean_doc(" ".join(para))
    return purpose, panics, safety


def sentence(text: str, cap: int = 320) -> str:
    text = text.strip()
    if len(text) > cap:
        cut = text.rfind(". ", 0, cap)
        text = text[: cut + 1] if cut > 80 else text[:cap].rstrip() + "."
    if text and not text.endswith((".", "!", "?")):
        text += "."
    return text


def emit(kind, title, statement, subject, doc_aliases=()):
    statement = re.sub(r"\s+", " ", statement).strip()
    if statement in seen or len(statement) < 8:
        return
    seen.add(statement)
    stats[kind] += 1
    aliases = []
    if "::" in subject:
        owner, member = subject.rsplit("::", 1)
        aliases.append(f"{subject}={owner} {spaced(member)}")
    for a in doc_aliases:
        a = a.strip()
        if a and all(not x.endswith("=" + a) for x in aliases):
            aliases.append(f"{subject}={a}")
    facts.append((kind, title, statement, ";".join(aliases)))


def blank_source(src: str) -> str:
    """Blank comments and string/char literal contents, preserving
    byte length and newlines (same contract as src/code.rs)."""
    out = list(src)
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        two = src[i:i + 2]
        if two == "//":
            j = src.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif two == "/*":
            depth, j = 1, i + 2
            while j < n and depth:
                if src[j:j + 2] == "/*":
                    depth += 1
                    j += 2
                elif src[j:j + 2] == "*/":
                    depth -= 1
                    j += 2
                else:
                    j += 1
            for k in range(i, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif c == '"' or (c == "r" and re.match(r'r#*"', src[i:i + 8])):
            if c == "r":
                m = re.match(r'(r)(#*)"', src[i:i + 8])
                hashes = m.group(2)
                end = '"' + hashes
                j = src.find(end, i + len(m.group(0)))
                j = n if j < 0 else j + len(end)
            else:
                j = i + 1
                while j < n:
                    if src[j] == "\\":
                        j += 2
                        continue
                    if src[j] == '"':
                        j += 1
                        break
                    j += 1
            for k in range(i, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j
        elif c == "'" and re.match(r"'(\\.|[^'\\])'", src[i:i + 6]):
            j = i + len(re.match(r"'(\\.|[^'\\])'", src[i:i + 6]).group(0))
            for k in range(i, j):
                out[k] = " "
            i = j
        else:
            i += 1
    return "".join(out)


GENERIC_STEMS = {"mod", "lib", "functions", "current", "builder",
                 "scoped", "join_handle", "id"}


def module_prefix(crate: str, rel: Path) -> str:
    parts = list(rel.parts)
    stem = Path(parts[-1]).stem
    dirs = parts[:-1]
    if stem in GENERIC_STEMS:
        return dirs[-1] if dirs else crate
    return stem


def strip_generics(s: str) -> str:
    s = s.strip()
    # Remove a leading <...> balanced group (impl generics).
    if s.startswith("<"):
        depth = 0
        for i, c in enumerate(s):
            if c == "<":
                depth += 1
            elif c == ">":
                depth -= 1
                if depth == 0:
                    return s[i + 1:].strip()
    return s


def split_top(s: str, sep: str):
    parts, depth, cur, i = [], 0, "", 0
    while i < len(s):
        if depth == 0 and s.startswith(sep, i):
            parts.append(cur)
            cur = ""
            i += len(sep)
            continue
        c = s[i]
        if c in "<([":
            depth += 1
        elif c in ">)]":
            depth = max(0, depth - 1)
        cur += c
        i += 1
    parts.append(cur)
    return parts


def owner_name(type_text: str):
    t = type_text.strip()
    t = re.sub(r"\bwhere\b.*$", "", t).strip()
    if t.startswith("[") and t.endswith("]"):
        return "slice"
    t = strip_generics(t.split("<")[0].strip()) if "<" in t else t
    t = t.strip().lstrip("&").strip()
    t = re.sub(r"^(mut|dyn|impl)\s+", "", t)
    if not re.fullmatch(r"[A-Za-z_][\w]*(::[A-Za-z_][\w]*)*", t):
        return None
    name = t.rsplit("::", 1)[-1]
    # Blanket impls over a generic parameter (impl<I: Iterator>
    # ... for I) and Self are not API owners; their methods
    # duplicate the trait declaration facts.
    if len(name) == 1 and name.isupper() or name == "Self":
        return None
    return name


def trait_name(trait_text: str):
    t = trait_text.strip()
    neg = t.startswith("!")
    t = t.lstrip("!").strip()
    t = t.split("<")[0].strip()
    if not re.fullmatch(r"[A-Za-z_][\w]*(::[A-Za-z_][\w]*)*", t):
        return None, neg
    return t.rsplit("::", 1)[-1], neg


STABLE_RE = re.compile(r'(?<!un)stable\(feature\s*=\s*"[^"]*"(?:\s*,\s*since\s*=\s*"([^"]*)")?')
UNSTABLE_RE = re.compile(r'\bunstable\(feature')
DEPRECATED_RE = re.compile(r'#\[deprecated(?:\(([^)]*)\)|\s*=\s*"([^"]*)")?\]')


def attr_info(attrs):
    joined = " ".join(attrs)
    m = STABLE_RE.search(joined)
    since = m.group(1) if m else None
    stable = m is not None
    unstable = UNSTABLE_RE.search(joined) is not None
    dep = DEPRECATED_RE.search(joined)
    dep_note = None
    if dep:
        inner = dep.group(1) or dep.group(2) or ""
        nm = re.search(r'note\s*=\s*"([^"]*)"', inner)
        dep_note = nm.group(1) if nm else (inner.strip() or None)
    doc_aliases = re.findall(r'doc\(alias\s*=\s*"([^"]*)"\)', joined)
    cfg_test = bool(re.search(r'#\[cfg\(test\)\]', joined))
    return stable, since, unstable, dep is not None, dep_note, doc_aliases, cfg_test


def since_clause(since):
    # Not "since Rust {since}": putting the language name in every
    # kind/implements fact makes it a candidate-flood token for
    # any symptom query that names the language (cycle 32 v1:
    # symptom reach 2/8). The patch identity carries the language.
    if since and since not in ("TBD",):
        return f" since version {since}"
    return " in the standard library"


def mint_item(title, subject, kind_word, header, doc, attrs,
              owner_word=None):
    """kind + signature + purpose/panics/safety/deprecated facts."""
    stable, since, unstable, dep, dep_note, doc_aliases, _ = attr_info(attrs)
    if owner_word:
        art = "an" if kind_word[0] in "aeiou" else "a"
        kind_stmt = (f"{subject} is {art} {kind_word} of {owner_word}"
                     f"{since_clause(since)}.")
    else:
        kind_stmt = f"{subject} is a {kind_word}{since_clause(since)}."
    emit("kind", title, kind_stmt, subject, doc_aliases)
    sig = re.sub(r"\s+", " ", header).strip()
    # Inline field/parameter attributes (tuple-struct fields,
    # variant payloads, generic params) survive into the header
    # with string values blanked: `Reverse<T>(#[stable(feature
    # = , since = )] pub T)` (86 signatures, cycle-49 audit).
    # Strip balanced #[...] spans; a signature never legitimately
    # contains one.
    while "#[" in sig:
        i = sig.index("#[")
        depth, j = 0, i + 1
        while j < len(sig):
            if sig[j] == "[":
                depth += 1
            elif sig[j] == "]":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        sig = re.sub(r"\s+", " ", sig[:i] + sig[j + 1:]).strip()
    sig = re.sub(r"\s+where\b.*$", "", sig)
    sig = sig.rstrip("{;").strip()
    if len(sig) <= 300:
        emit("signature", title, f"{subject} signature: {sig}.",
             subject, doc_aliases)
    purpose, panics, safety = first_para(doc)
    if purpose and len(purpose) >= 12:
        emit("purpose", title,
             f"{subject} purpose: {sentence(purpose)}", subject, doc_aliases)
    if panics:
        emit("panics", title,
             f"{subject} panics: {sentence(panics)}", subject, doc_aliases)
    if safety:
        emit("safety", title,
             f"{subject} safety: {sentence(safety)}", subject, doc_aliases)
    if dep:
        note = f": {sentence(dep_note)}" if dep_note else "."
        emit("deprecated", title, f"{subject} is deprecated{note}",
             subject, doc_aliases)


ITEM_KINDS = {"struct": "struct", "enum": "enum", "union": "union",
              "trait": "trait", "type": "type alias"}


def process_file(crate, rel, src):
    title = f"{crate}/src/{rel.as_posix()}"
    blanked = blank_source(src)
    orig_lines = src.splitlines()
    blank_lines = blanked.splitlines()
    prefix = module_prefix(crate, rel)
    frames = []  # dict(kind,name,trait,stable,body_depth,skip)
    depth = 0
    pending_doc, pending_attrs = [], []
    header = None          # accumulated header text (blanked)
    header_depth = 0
    header_doc, header_attrs = [], []
    attr_open = None       # accumulating a multi-line attribute
    attr_balance = 0

    def context():
        return frames[-1] if frames else None

    def in_skip():
        return any(f["skip"] or f["kind"] in ("fn", "block", "macro")
                   for f in frames)

    for idx, bline in enumerate(blank_lines):
        oline = orig_lines[idx] if idx < len(orig_lines) else ""
        while frames and depth < frames[-1]["body_depth"]:
            frames.pop()
        stripped = bline.strip()
        ostr = oline.strip()
        ddelta = bline.count("{") - bline.count("}")

        if header is None and attr_open is not None:
            attr_open.append(oline)
            attr_balance += bline.count("[") - bline.count("]")
            if attr_balance <= 0:
                pending_attrs.append(" ".join(a.strip() for a in attr_open))
                attr_open = None
            depth += ddelta
            continue
        if header is None and not in_skip():
            if ostr.startswith("///") and not ostr.startswith("////"):
                pending_doc.append(ostr[3:].lstrip(" "))
                depth += ddelta
                continue
            if ostr.startswith("#[") and not ostr.startswith("#!["):
                if bline.count("[") > bline.count("]"):
                    attr_open = [oline]
                    attr_balance = bline.count("[") - bline.count("]")
                else:
                    pending_attrs.append(ostr)
                depth += ddelta
                continue
            if stripped == "":
                depth += ddelta
                continue
        if in_skip() or (context() and context()["kind"] in ("fn", "block")):
            if stripped and not ostr.startswith(("///", "#[")):
                pending_doc, pending_attrs = [], []
            depth += ddelta
            continue
        if header is None and stripped.startswith("}"):
            pending_doc, pending_attrs = [], []
            depth += ddelta
            continue
        if header is None:
            header, header_doc, header_attrs = "", pending_doc, pending_attrs
            header_depth = depth
            pending_doc, pending_attrs = [], []
        header += " " + stripped
        depth += ddelta
        # Terminator check on the accumulated header.
        h = header.strip()
        paren = h.count("(") - h.count(")")
        bracket = h.count("[") - h.count("]")
        ctx = context()
        term = None
        if paren <= 0 and bracket <= 0:
            if h.endswith("{") or ("{" in h and h.rstrip().endswith("}")):
                term = "{"
            elif h.endswith(";"):
                term = ";"
            elif h.endswith(",") and ctx and ctx["kind"] in ("struct", "enum", "union"):
                term = ","
            elif h.endswith("}") and ctx and ctx["kind"] in ("struct", "enum"):
                term = "{"
        if term is None:
            if len(h) > 4000:  # runaway (macro body etc.): drop
                stats["runaway_header"] += 1
                header = None
                frames.append({"kind": "block", "name": None, "trait": None,
                               "stable": False, "body_depth": depth,
                               "skip": True})
            continue
        doc, attrs = header_doc, header_attrs
        header = None
        classify(title, prefix, h, term, doc, attrs, ctx, frames, depth,
                 header_depth)


def classify(title, prefix, h, term, doc, attrs, ctx, frames, depth,
             depth_before=0):
    stable, since, unstable, dep, dep_note, doc_aliases, cfg_test = \
        attr_info(attrs)
    ctx_kind = ctx["kind"] if ctx else None
    ctx_stable = ctx["stable"] if ctx else False
    mintable = (stable or dep or ctx_stable) and not unstable

    def push(kind, name=None, trait=None, frame_stable=False, skip=False):
        # One-line items (impl X {}) end at the starting depth and
        # must not leave a frame that never pops.
        if term == "{" and depth > depth_before:
            frames.append({"kind": kind, "name": name, "trait": trait,
                           "stable": frame_stable, "body_depth": depth,
                           "skip": skip or cfg_test})

    # impl blocks
    m = re.match(r"^(?:unsafe\s+|const\s+)*impl\b(.*)$", h)
    if m and ctx_kind in (None, "mod"):
        rest = strip_generics(m.group(1).strip().rstrip("{").strip())
        parts = split_top(rest, " for ")
        if len(parts) == 2:
            tr, neg = trait_name(parts[0])
            owner = owner_name(parts[1])
        else:
            tr, neg, owner = None, False, owner_name(rest)
        if owner and tr and (stable or neg) and not unstable:
            if neg:
                emit("implements", title,
                     f"{owner} does not implement {tr}.", owner)
            else:
                emit("implements", title,
                     f"{owner} implements {tr}{since_clause(since)}.", owner)
        push("impl", name=owner, trait=tr,
             frame_stable=stable and not unstable,
             skip=owner is None)
        return
    # macro_rules / macro invocation at item level
    if re.match(r"^macro_rules!", h) or re.match(r"^[A-Za-z_][\w:]*!\s*[\(\{\[]", h):
        stats["macro_invocation"] += 1
        # Cycle 65 coverage fix: a #[macro_export] macro_rules
        # definition IS a public API item (println!, vec!,
        # format!, panic!, assert_eq!, matches!, todo!,
        # thread_local!); only macro-generated items are
        # unexpanded. Mint stable, non-hidden exported macros
        # under their written form `name!`.
        mm = re.match(r"^macro_rules!\s*([A-Za-z_]\w*)", h)
        joined_attrs = " ".join(attrs)
        if mm and "macro_export" in joined_attrs and stable \
                and not unstable and "doc(hidden" not in joined_attrs:
            mint_item(title, f"{mm.group(1)}!", "macro",
                      f"macro_rules! {mm.group(1)}", doc, attrs)
            stats["macro_minted"] += 1
        push("macro", skip=True)
        return
    # modules
    m = re.match(r"^(pub(?:\([^)]*\))?\s+)?mod\s+([A-Za-z_]\w*)", h)
    if m and ctx_kind in (None, "mod"):
        push("mod", name=m.group(2), skip=cfg_test)
        return
    # trait definition
    m = re.match(r"^pub\s+(?:unsafe\s+|const\s+|auto\s+)*trait\s+([A-Za-z_]\w*)(.*)$", h)
    if m and ctx_kind in (None, "mod"):
        name, rest = m.group(1), m.group(2)
        if mintable:
            mint_item(title, name, "trait", h, doc, attrs)
            sup = re.match(r"^(?:<[^>]*>)?\s*:\s*(.+)$",
                           re.sub(r"\bwhere\b.*$", "", rest.rstrip("{").strip()))
            if sup:
                for s in split_top(sup.group(1), " + "):
                    sn, _ = trait_name(s)
                    if sn and sn not in ("Sized",):
                        emit("extends", title, f"{name} extends {sn}.", name)
        push("trait", name=name, frame_stable=stable and not unstable)
        return
    # type definitions at module level
    m = re.match(r"^pub\s+(struct|enum|union|type)\s+([A-Za-z_]\w*)", h)
    if m and ctx_kind in (None, "mod"):
        kind_word, name = ITEM_KINDS[m.group(1)], m.group(2)
        if mintable:
            mint_item(title, name, kind_word, h, doc, attrs)
        push(m.group(1) if m.group(1) in ("struct", "enum", "union") else "block",
             name=name, frame_stable=stable and not unstable,
             skip=not (stable or dep))
        return
    # functions / consts / statics: module level (pub) or impl/trait
    m = re.match(r"^(pub\s+)?(?:const\s+|async\s+|unsafe\s+|extern\s+\"[^\"]*\"\s+)*"
                 r"(fn)\s+([A-Za-z_]\w*)", h) or \
        re.match(r"^(pub\s+)?(const|static)\s+([A-Za-z_]\w*)\s*:", h) or \
        re.match(r"^(pub\s+)(const|static)\s+([A-Za-z_]\w*)", h)
    if m:
        is_pub, what, name = bool(m.group(1)), m.group(2), m.group(3)
        if ctx_kind in (None, "mod"):
            if is_pub and mintable:
                kind_word = {"fn": "function", "const": "constant",
                             "static": "static"}[what]
                mint_item(title, f"{prefix}::{name}", kind_word, h, doc, attrs)
        elif ctx_kind in ("impl", "trait"):
            owner = ctx["name"]
            if owner and mintable and (is_pub or ctx_kind == "trait"
                                       or ctx["trait"]):
                kind_word = {"fn": "method", "const": "associated constant",
                             "static": "associated static"}[what]
                owner_word = (f"the {owner} trait" if ctx_kind == "trait"
                              else owner)
                mint_item(title, f"{owner}::{name}", kind_word, h, doc,
                          attrs, owner_word=owner_word)
        push("fn" if what == "fn" else "block", skip=True)
        return
    # associated type in impl/trait
    m = re.match(r"^(?:pub\s+)?type\s+([A-Za-z_]\w*)", h)
    if m and ctx_kind in ("impl", "trait") and ctx["name"] and mintable:
        mint_item(title, f"{ctx['name']}::{m.group(1)}", "associated type",
                  h, doc, attrs, owner_word=ctx["name"])
        push("block", skip=True)
        return
    # struct field
    if ctx_kind == "struct" and ctx["name"]:
        m = re.match(r"^pub\s+([A-Za-z_]\w*)\s*:", h)
        if m and mintable:
            mint_item(title, f"{ctx['name']}::{m.group(1)}", "field", h,
                      doc, attrs, owner_word=ctx["name"])
        push("block", skip=True)
        return
    # enum variant
    if ctx_kind == "enum" and ctx["name"]:
        m = re.match(r"^([A-Za-z_]\w*)\s*(?:\(|\{|=|,|$)", h)
        if m and mintable and m.group(1) not in ("pub",):
            mint_item(title, f"{ctx['name']}::{m.group(1)}", "variant", h,
                      doc, attrs, owner_word=ctx["name"])
        push("block", skip=True)
        return
    if re.match(r"^pub\s+use\b", h) or re.match(r"^use\b", h):
        stats["use_stmt"] += 1
        return
    stats["unclassified_header"] += 1
    push("block", skip=True)


def main():
    files = []
    for crate in ("core", "alloc", "std"):
        src_dir = LIB / crate / "src"
        for p in sorted(src_dir.rglob("*.rs")):
            rel = p.relative_to(src_dir)
            if "tests" in rel.parts or rel.name in ("lib.miri.rs",
                                                    "attribute_docs.rs",
                                                    "test_helpers.rs"):
                continue
            files.append((crate, rel, p))
    for crate, rel, p in files:
        data = p.read_bytes()
        manifest_files[f"{crate}/src/{rel.as_posix()}"] = {
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        process_file(crate, rel, data.decode("utf-8", "replace"))
    out = OUT / "facts.tsv"
    out.write_text("".join(f"{k}\t{t}\t{s}\t{a}\n" for k, t, s, a in facts))
    subjects = {s.split(" ")[0] for _, _, s, _ in facts}
    print(json.dumps({
        "version": VERSION, "files": len(files),
        "source_bytes": sum(v["bytes"] for v in manifest_files.values()),
        "facts": len(facts), "subjects": len(subjects),
        "by_kind": dict(sorted(stats.items())),
    }, indent=1))
    (OUT / "manifest.json").write_text(json.dumps({
        "patch": f"coding-rust-std-v{VERSION}",
        "source": "rustup rust-src component, library/{core,alloc,std}/src",
        "license": "MIT OR Apache-2.0",
        "version": VERSION, "files": manifest_files,
    }, indent=1))


if __name__ == "__main__":
    main()
