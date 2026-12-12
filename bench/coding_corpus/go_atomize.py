#!/usr/bin/env python3
"""Atomize the Go standard library into a Babelea coding patch.

Cycle 35 (SPEC §12.35). Source: golang/go src/ at a pinned tag
(BSD-3-Clause; fetch_go_std.py). Deterministic line/brace parser
over exported top-level declarations plus exported struct fields
and interface methods; doc comments supply purpose/deprecated
facts. Build constraints are evaluated for linux/amd64 (filename
GOOS/GOARCH suffixes + //go:build lines); internal packages,
vendored code, tests and testdata are excluded (not public API
surface). Subject convention, fixed before the gold sets were
sealed: `package/path::Name` for top-level names,
`package/path.Type::Member` for methods/fields.

Usage: go_atomize.py <go-src/src> <out_dir> <version>
"""
import hashlib
import json
import re
import sys
from pathlib import Path

GOOS = {"aix", "android", "darwin", "dragonfly", "freebsd", "hurd",
        "illumos", "ios", "js", "linux", "nacl", "netbsd", "openbsd",
        "plan9", "solaris", "wasip1", "windows", "zos"}
GOARCH = {"386", "amd64", "arm", "arm64", "loong64", "mips", "mipsle",
          "mips64", "mips64le", "ppc64", "ppc64le", "riscv64", "s390x",
          "wasm"}
TRUE_TAGS = {"linux", "amd64", "unix", "cgo", "go1.27"}


def build_ok(text: str) -> bool:
    for line in text.splitlines()[:40]:
        m = re.match(r"//go:build\s+(.+)$", line.strip())
        if m:
            expr = m.group(1)
            expr = re.sub(r"[A-Za-z0-9_.]+",
                          lambda mm: str(mm.group(0) in TRUE_TAGS
                                         or (mm.group(0) not in GOOS
                                             and mm.group(0) not in GOARCH
                                             and not mm.group(0).startswith(
                                                 ("go1.", "goexperiment."))
                                             and mm.group(0) not in
                                             {"race", "msan", "asan",
                                              "boringcrypto"})),
                          expr)
            expr = expr.replace("&&", " and ").replace("||", " or ")
            expr = re.sub(r"!(?!=)", " not ", expr)
            try:
                return bool(eval(expr, {"__builtins__": {}}, {}))
            except Exception:
                return True
        if line.startswith("package "):
            break
    return True


def file_ok(path: Path) -> bool:
    stem = path.stem
    if stem.endswith("_test"):
        return False
    parts = stem.split("_")
    for p in parts[1:]:
        if p in GOOS and p != "linux":
            return False
        if p in GOARCH and p != "amd64":
            return False
    return True


def exported(name: str) -> bool:
    return bool(name) and name[0].isupper()


def clean_doc(lines):
    """Doc comment lines -> (purpose, deprecated_text or None)."""
    text = []
    for ln in lines:
        s = re.sub(r"^// ?", "", ln).rstrip()
        text.append(s)
    # Split paragraphs.
    paras, cur = [], []
    for s in text:
        if s.strip():
            cur.append(s.strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    purpose = ""
    deprecated = None
    for p in paras:
        if p.startswith("Deprecated:"):
            deprecated = p[len("Deprecated:"):].strip()
        elif not purpose and not p.startswith("[") and "```" not in p:
            purpose = p
    purpose = re.sub(r"\[([A-Za-z0-9_./]+)\]", r"\1", purpose)
    if len(purpose) > 400:
        purpose = purpose[:400].rsplit(" ", 1)[0] + "."
    if deprecated and len(deprecated) > 300:
        deprecated = deprecated[:300].rsplit(" ", 1)[0] + "."
    return purpose, deprecated


def balance_delta(s: str) -> int:
    s = re.sub(r"`[^`]*`", "", s)
    s = re.sub(r'"(?:\\.|[^"\\])*"', '""', s)
    s = re.sub(r"'(?:\\.|[^'\\])'", "''", s)
    s = re.sub(r"//.*$", "", s)
    return s.count("{") - s.count("}")


class Patch:
    def __init__(self):
        self.facts = []          # (kind, title, statement, alias)
        self.seen = set()
        self.subjects = set()
        self.stats = {"deprecated": 0, "purpose": 0}

    def add(self, kind, title, statement, subject):
        statement = re.sub(r"\s+", " ", statement).strip()
        if not statement.endswith("."):
            statement += "."
        key = (kind, statement)
        if key in self.seen:
            return
        self.seen.add(key)
        self.subjects.add(subject)
        alias_words = subject.replace("::", " ").replace(".", " ") \
            .replace("/", " ").split()
        alias = f"{subject}={' '.join(alias_words)}"
        # Dotted-surface aliases (cycle 35): Go users write
        # `strings.Contains`, and o200k tokenizes `.Contains` as
        # one token distinct from `::Contains` (statement) and
        # ` Contains` (spaced alias), so a named query shared
        # only one content token with its gold fact and the
        # relevance gate emptied the pack (11/24 -> 17/24 with
        # these registered; named 4/8 -> 8/8, constraint
        # 6/8 -> 8/8, fresh symptom unchanged 3/8). Register
        # `package.Name`, plus `Type.Member` for members.
        if "::" in subject:
            left, right = subject.split("::", 1)
            pkg = left.split("/")[-1]
            forms = [f"{pkg}.{right}"]
            if "." in pkg:
                forms.append(f"{pkg.rsplit('.', 1)[-1]}.{right}")
            alias = ";".join([alias] + [f"{subject}={d}" for d in forms])
        self.facts.append((kind, title, statement, alias))
        if kind in self.stats:
            self.stats[kind] += 1

    def emit(self, title, subject, kind_word, signature, doc_lines,
             owner_desc):
        self.add("kind", title,
                 f"{subject} is a {kind_word} {owner_desc}", subject)
        if signature:
            self.add("signature", title,
                     f"{subject} signature: {signature}", subject)
        purpose, deprecated = clean_doc(doc_lines)
        if purpose:
            self.add("purpose", title, f"{subject} purpose: {purpose}",
                     subject)
        if deprecated is not None:
            self.add("deprecated", title,
                     f"{subject} is deprecated. {deprecated}", subject)


FUNC_RE = re.compile(
    r"^func\s+(?:\(([^)]*)\)\s*)?([A-Za-z_][A-Za-z0-9_]*)")
TYPE_RE = re.compile(r"^type\s+([A-Za-z_][A-Za-z0-9_]*)")
VARCONST_RE = re.compile(r"^(var|const)\s+([A-Za-z_][A-Za-z0-9_]*)")


def recv_type(recv: str) -> str:
    # "b *Builder" / "Builder" / "s *Set[T]" -> Builder / Set
    toks = recv.replace("*", " ").split()
    if not toks:
        return ""
    t = toks[-1]
    return re.sub(r"\[.*$", "", t)


def collect_decl(lines, i):
    """Return (decl_text, next_i): lines from i until brace balance
    returns to 0 after opening, or a blank/next top-level line for
    brace-less declarations."""
    out = []
    depth = 0
    started = False
    while i < len(lines):
        ln = lines[i]
        out.append(ln)
        d = balance_delta(ln)
        depth += d
        if "{" in re.sub(r"`[^`]*`|\"(?:\\.|[^\"\\])*\"", "", ln):
            started = True
        i += 1
        if started and depth <= 0:
            break
        if not started:
            # Brace-less: continue while parens unbalanced or line
            # ends with a continuation-ish token.
            joined = " ".join(out)
            par = joined.count("(") - joined.count(")")
            brk = joined.count("[") - joined.count("]")
            if par <= 0 and brk <= 0 and not ln.rstrip().endswith((",", "|")):
                break
    return out, i


EMBED_RE = re.compile(
    r"^\*?([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Z][A-Za-z0-9_]*)?)"
    r"(?:\[.*\])?$")


def embedded_subject(code, pkg, imports):
    """Cycle 52: an embedded field / embedded interface line is a
    single type token (`Reader`, `*Writer`, `sort.Interface`,
    `pkg.Type[T]`). Resolve it to the embedded type's subject
    (`io::Reader`, `sort::Interface`) via the file's imports;
    return None for non-embedding lines, unexported embedded
    types (their members are not in the patch) and interface
    type-set elements (`~int`, unions, `comparable`)."""
    m = EMBED_RE.match(code)
    if not m:
        return None
    name = m.group(1)
    if "." in name:
        alias, type_name = name.split(".", 1)
        path = imports.get(alias)
        if not path:
            return None
        return f"{path}::{type_name}"
    if not exported(name):
        return None
    return f"{pkg}::{name}"


def parse_members(patch, title, pkg, type_name, decl_lines, kind_word,
                  imports=None):
    """Exported struct fields / interface methods of a type decl,
    plus embedding edges (cycle 52) as kind facts on the child
    type: `io::ReadWriter embeds io::Reader.`"""
    subject_owner = f"{pkg}.{type_name}"
    in_body = False
    depth = 0
    doc = []
    for ln in decl_lines:
        stripped = ln.strip()
        d = balance_delta(ln)
        if not in_body:
            if "{" in ln:
                in_body = True
                depth = d
            continue
        if depth == 1 and stripped.startswith("//"):
            doc.append(stripped)
            continue
        if depth == 1 and stripped and not stripped.startswith("}"):
            code = re.sub(r"`[^`]*`", "", stripped)
            code = re.sub(r"//.*$", "", code).strip()
            emb = embedded_subject(code, pkg, imports or {})
            if emb:
                child = f"{pkg}::{type_name}"
                patch.add("kind", title,
                          f"{child} embeds {emb}.", child)
            elif kind_word == "struct":
                # Cycle 65: multi-name fields (`Min, Max Point`,
                # `R, G, B, A uint8`) were silently dropped by the
                # single-name field pattern (72 field instances).
                m = re.match(r"^([A-Z][A-Za-z0-9_]*(?:\s*,\s*"
                             r"[A-Z][A-Za-z0-9_]*)*)\s+(.+)$", code)
                if m and not code.startswith(("func", "type")):
                    typ = m.group(2).strip()
                    for name in re.split(r"\s*,\s*", m.group(1)):
                        subj = f"{subject_owner}::{name}"
                        patch.emit(title, subj, "field", f"{name} {typ}",
                                   doc, f"of the {type_name} struct in package {pkg}.")
            elif kind_word == "interface":
                m = re.match(r"^([A-Z][A-Za-z0-9_]*)\s*(\(.*)$", code)
                if m:
                    name = m.group(1)
                    subj = f"{subject_owner}::{name}"
                    patch.emit(title, subj, "method",
                               f"{name}{m.group(2).strip()}", doc,
                               f"of the {type_name} interface in package {pkg}.")
            doc = []
        depth += d
        if depth <= 0:
            break


def parse_grouped(patch, title, pkg, decl_lines, kw, imports=None):
    """type/var/const ( ... ) grouped specs at depth 1."""
    depth = 0
    doc = []
    i = 0
    while i < len(decl_lines):
        ln = decl_lines[i]
        stripped = ln.strip()
        if depth == 0:
            depth += balance_delta(ln)
            i += 1
            continue
        if depth == 1 and stripped.startswith("//"):
            doc.append(stripped)
            i += 1
            continue
        if depth == 1 and stripped and not stripped.startswith(")"):
            # Collect this spec (may span lines / contain braces).
            spec, j = collect_decl(decl_lines, i)
            # collect_decl stops at brace balance of the spec; for a
            # struct spec inside a group depth returns via braces.
            text = " ".join(s.strip() for s in spec)
            text = re.sub(r"//.*$", "", text).strip()
            m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\b\s*(.*)$", text)
            # Cycle 65: multi-name grouped var/const specs
            # (`A, B = 1, 2`) -- emit every name, not just the
            # spec as a whole. Type specs are always single-name.
            multi = None
            if kw != "type":
                multi = re.match(
                    r"^([A-Z][A-Za-z0-9_]*(?:\s*,\s*[A-Z][A-Za-z0-9_]*)+)"
                    r"\b\s*(.*)$", text)
            if multi:
                rest = multi.group(2).strip()
                sig = re.sub(r"=.*$", "", f"{kw} {rest}").strip()
                for name in re.split(r"\s*,\s*", multi.group(1)):
                    patch.emit(title, f"{pkg}::{name}", kw,
                               f"{kw} {name} {rest.split('=')[0].strip()}"
                               .strip(), doc, f"in package {pkg}.")
            elif m and exported(m.group(1)):
                name, rest = m.group(1), m.group(2).strip()
                subj = f"{pkg}::{name}"
                if kw == "type":
                    kind_word = ("struct" if rest.startswith("struct")
                                 or " struct " in f" {rest} " else
                                 "interface" if "interface" in rest.split("{")[0]
                                 else "type")
                    sig = re.sub(r"\{.*$", "", f"type {name} {rest}").strip()
                    patch.emit(title, subj, kind_word, sig, doc,
                               f"in package {pkg}.")
                    if kind_word in ("struct", "interface"):
                        parse_members(patch, title, pkg, name, spec,
                                      kind_word, imports)
                else:
                    sig = re.sub(r"=.*$", "", f"{kw} {name} {rest}").strip()
                    patch.emit(title, subj, kw, sig, doc,
                               f"in package {pkg}.")
            doc = []
            # Advance past spec lines, tracking group depth.
            for s in spec:
                depth += balance_delta(s)
            i = j
            continue
        depth += balance_delta(ln)
        i += 1


def parse_file(patch, path: Path, pkg: str, title: str):
    text = path.read_text(errors="ignore")
    if not build_ok(text):
        return False
    lines = text.splitlines()
    imports = {}
    for ln in lines:
        m = re.match(r'^\s*(?:import\s+)?(?:([A-Za-z_][A-Za-z0-9_]*)\s+)?"([^"]+)"\s*$', ln)
        if m and (ln.startswith("import") or ln.startswith(("\t", " "))):
            alias, path = m.group(1), m.group(2)
            if alias in (".", "_"):
                continue
            imports[alias or path.rsplit("/", 1)[-1]] = path
        if re.match(r"^(func|type|var|const)\b", ln):
            break
    i = 0
    doc = []
    while i < len(lines):
        ln = lines[i]
        stripped = ln.strip()
        if stripped.startswith("//") and not ln.startswith((" ", "\t")):
            if not stripped.startswith("//go:"):
                doc.append(stripped)
            i += 1
            continue
        if not stripped:
            doc = []
            i += 1
            continue
        if ln.startswith((" ", "\t")):
            i += 1
            continue
        m = FUNC_RE.match(ln)
        if m:
            decl, i = collect_decl(lines, i)
            recv, name = m.group(1), m.group(2)
            header = " ".join(s.strip() for s in decl)
            header = re.sub(r"\{.*$", "", header).strip()
            header = re.sub(r"//.*$", "", header).strip()
            if recv:
                rt = recv_type(recv)
                if exported(name) and exported(rt):
                    subj = f"{pkg}.{rt}::{name}"
                    patch.emit(title, subj, "method", header, doc,
                               f"of the {rt} type in package {pkg}.")
            elif exported(name):
                subj = f"{pkg}::{name}"
                patch.emit(title, subj, "function", header, doc,
                           f"in package {pkg}.")
            doc = []
            continue
        m = TYPE_RE.match(ln)
        if m:
            decl, i = collect_decl(lines, i)
            name = m.group(1)
            if exported(name):
                text_join = " ".join(s.strip() for s in decl)
                head = re.sub(r"\{.*$", "", text_join).strip()
                kind_word = ("struct" if re.search(r"\bstruct\b", head)
                             else "interface"
                             if re.search(r"\binterface\b", head)
                             else "type")
                subj = f"{pkg}::{name}"
                patch.emit(title, subj, kind_word, head, doc,
                           f"in package {pkg}.")
                if kind_word in ("struct", "interface"):
                    parse_members(patch, title, pkg, name, decl, kind_word,
                                  imports)
            doc = []
            continue
        if re.match(r"^type\s*\(", ln):
            decl, i = collect_decl(lines, i)
            parse_grouped(patch, title, pkg, decl, "type", imports)
            doc = []
            continue
        m = VARCONST_RE.match(ln)
        if m:
            decl, i = collect_decl(lines, i)
            kw, name = m.group(1), m.group(2)
            # Cycle 65: `var A, B = ...` multi-name form.
            names = [name]
            mm = re.match(r"^(?:var|const)\s+([A-Z][A-Za-z0-9_]*"
                          r"(?:\s*,\s*[A-Z][A-Za-z0-9_]*)+)\b", ln)
            if mm:
                names = re.split(r"\s*,\s*", mm.group(1))
            for name in names:
                if exported(name):
                    text_join = " ".join(s.strip() for s in decl)
                    sig = re.sub(r"=.*$", "", text_join).strip()
                    sig = re.sub(r"\{.*$", "", sig).strip()
                    subj = f"{pkg}::{name}"
                    patch.emit(title, subj, kw, sig, doc,
                               f"in package {pkg}.")
            doc = []
            continue
        if re.match(r"^(var|const)\s*\(", ln):
            kw = ln.split("(")[0].strip()
            decl, i = collect_decl(lines, i)
            parse_grouped(patch, title, pkg, decl, kw)
            doc = []
            continue
        # package clause / imports / other top-level: skip block.
        if stripped.startswith("import"):
            _, i = collect_decl(lines, i)
        else:
            i += 1
        doc = []
    return True


def main():
    src, out_dir, version = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    patch = Patch()
    files = used = skipped_build = 0
    for path in sorted(src.rglob("*.go")):
        rel = path.relative_to(src)
        parts = rel.parts
        if any(p in ("testdata", "vendor", "internal", "cmd") or
               p.startswith((".", "_")) for p in parts):
            continue
        if not file_ok(path):
            continue
        pkg = "/".join(parts[:-1])
        if not pkg:
            continue
        files += 1
        if parse_file(patch, path, pkg, str(rel)):
            used += 1
        else:
            skipped_build += 1
    out_dir.mkdir(parents=True, exist_ok=True)
    facts_text = "".join("\t".join(f) + "\n" for f in patch.facts)
    (out_dir / "facts.tsv").write_text(facts_text)
    kinds = {}
    for k, *_ in patch.facts:
        kinds[k] = kinds.get(k, 0) + 1
    manifest = {
        "patch": f"coding-go-std-{version}",
        "source": "golang/go src/ (BSD-3-Clause)",
        "version": version,
        "target": {"goos": "linux", "goarch": "amd64"},
        "facts": len(patch.facts),
        "facts_sha256": hashlib.sha256(facts_text.encode()).hexdigest(),
        "stats": {"files": files, "files_used": used,
                  "skipped_build_tags": skipped_build,
                  "subjects": len(patch.subjects),
                  "purpose": patch.stats["purpose"],
                  "deprecated": patch.stats["deprecated"]},
        "kinds": kinds,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
