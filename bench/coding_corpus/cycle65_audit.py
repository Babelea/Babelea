#!/usr/bin/env python3
"""Cycle 65 cross-atomizer declaration-shape coverage audit.

Analogues of the C++ silent drops fixed in cycle 64 (declaration
shapes a regex/brace parser rejects or swallows), checked
mechanically on the other atomizers: Java, Go, Rust, Python, C.
Each check enumerates a declaration shape directly from the
pinned source with an independent pattern and asks whether the
adopted patch carries a subject for it. Counts are candidate
populations; examples are printed for manual verification
(owner attribution is approximate where noted).
"""
import ast
import re
from pathlib import Path

ROOT = Path(__file__).parent


def subjects(patch):
    out = set()
    for ln in (ROOT / patch / "facts.tsv").open():
        parts = ln.rstrip("\n").split("\t")
        if len(parts) >= 3:
            out.add(parts[2].split(" ")[0])
    return out


def leaves(subj):
    return {s.rsplit("::", 1)[-1] for s in subj}


def report(lang, shape, found, missing):
    print(f"{lang} {shape}: enumerated={len(found)} missing={len(missing)}")
    for ex in missing[:12]:
        print(f"    MISS {ex}")


# ---------------- Java ----------------
def audit_java():
    subj = subjects("out-java-std")
    leaf = leaves(subj)
    classes = ROOT / "jdk-src/src/java.base/share/classes"
    files = [p for p in sorted(classes.rglob("*.java"))
             if p.name not in ("package-info.java", "module-info.java")
             and ".".join(p.relative_to(classes).parts[:-1]).startswith(
                 ("java.", "javax.", "java", "javax"))]
    # strip comments/strings crudely for shape scans
    def strip(t):
        t = re.sub(r"/\*.*?\*/", " ", t, flags=re.S)
        t = re.sub(r"//[^\n]*", " ", t)
        t = re.sub(r'"(?:\\.|[^"\\])*"', '""', t)
        return t
    # (a) public field whose type has a comma inside generics
    found, missing = [], []
    pat = re.compile(
        r"\bpublic\s+(?:static\s+|final\s+|volatile\s+|transient\s+)*"
        r"[\w.]+\s*<[^;{}()]*,[^;{}()]*>\s*(?:\[\]\s*)?"
        r"([A-Za-z_$][\w$]*)\s*(?:=|;)")
    for p in files:
        t = strip(p.read_text(errors="ignore"))
        for m in pat.finditer(t):
            owner = p.stem
            found.append((owner, m.group(1)))
            if not any(s.endswith(f".{owner}::{m.group(1)}") or
                       s.endswith(f"::{m.group(1)}") and owner in s
                       for s in subj):
                missing.append(f"{p.relative_to(classes)} {owner}.{m.group(1)}")
    report("java", "public field, comma in generic type", found, missing)
    # (b) annotation elements with default
    found, missing = [], []
    pat = re.compile(r"^\s*(?:[\w.<>\[\]]+\s+)([A-Za-z_$][\w$]*)\s*\(\s*\)"
                     r"\s+default\b", re.M)
    for p in files:
        t = strip(p.read_text(errors="ignore"))
        if "@interface" not in t:
            continue
        for m in pat.finditer(t):
            found.append((p.stem, m.group(1)))
            if not any(s.endswith(f".{p.stem}::{m.group(1)}") for s in subj):
                missing.append(f"{p.relative_to(classes)} {p.stem}.{m.group(1)}")
    report("java", "annotation element with default", found, missing)
    # (c) record components whose type has a comma in generics
    found, missing = [], []
    pat = re.compile(r"\brecord\s+([A-Za-z_$][\w$]*)\s*(?:<[^>]*>)?\s*"
                     r"\(([^()]*(?:\([^()]*\)[^()]*)*)\)")
    for p in files:
        t = strip(p.read_text(errors="ignore"))
        for m in pat.finditer(t):
            for comp in m.group(2).split(","):
                cm = re.search(r"<[^>]*$", comp)  # comma split inside <>
                if cm:
                    found.append((m.group(1), comp.strip()))
                    missing.append(
                        f"{p.relative_to(classes)} record {m.group(1)} "
                        f"component-split: {comp.strip()[:60]}")
                    break
    report("java", "record component, comma in generic type", found, missing)
    # (d) public method with parenthesized annotation in params
    found, missing = [], []
    pat = re.compile(
        r"\bpublic\s+(?:[\w<>\[\].,? ]+?)\s+([A-Za-z_$][\w$]*)\s*"
        r"\([^()]*@[A-Za-z_$][\w$.]*\s*\(")
    for p in files:
        t = strip(p.read_text(errors="ignore"))
        for m in pat.finditer(t):
            if m.group(1) in ("if", "for", "while", "return", "new"):
                continue
            found.append((p.stem, m.group(1)))
            if not any(s.endswith(f"::{m.group(1)}") and p.stem in s
                       for s in subj):
                missing.append(f"{p.relative_to(classes)} {p.stem}.{m.group(1)}")
    report("java", "method, annotation-with-parens in params", found, missing)
    # (e) enum constants with class bodies: NAME(...) { or NAME {
    found, missing = [], []
    for p in files:
        t = strip(p.read_text(errors="ignore"))
        em = re.search(r"\benum\s+([A-Za-z_$][\w$]*)[^{]*\{", t)
        if not em:
            continue
        body = t[em.end():]
        # constants region ends at first ';' at depth 0 (approx: first ';')
        semi = body.find(";")
        region = body[:semi] if semi != -1 else body[:2000]
        for m in re.finditer(r"(?:^|,)\s*(?:@[\w.]+(?:\([^)]*\))?\s*)*"
                             r"([A-Z][A-Z0-9_]*)\s*(?:\([^)]*\))?\s*\{",
                             region):
            found.append((em.group(1), m.group(1)))
            if not any(s.endswith(f".{em.group(1)}::{m.group(1)}")
                       for s in subj):
                missing.append(f"{p.relative_to(classes)} "
                               f"{em.group(1)}.{m.group(1)}")
    report("java", "enum constant with class body", found, missing)


# ---------------- Go ----------------
def audit_go():
    subj = subjects("out-go-std")
    src = ROOT / "go-src/src"
    files = []
    for p in sorted(src.rglob("*.go")):
        rel = p.relative_to(src)
        if any(x in ("testdata", "vendor", "internal", "cmd")
               or x.startswith((".", "_")) for x in rel.parts):
            continue
        if p.stem.endswith("_test"):
            continue
        # same linux/amd64 build-constraint + filename filters as
        # go_atomize (experiment-gated packages are out of scope)
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "go_atomize", ROOT / "go_atomize.py")
        ga = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ga)
        if not ga.file_ok(p) or not ga.build_ok(
                p.read_text(errors="ignore")):
            continue
        files.append((p, "/".join(rel.parts[:-1])))
    # (a) multi-name top-level var/const: var A, B ...
    for kw in ("var", "const"):
        found, missing = [], []
        pat = re.compile(rf"^{kw}\s+([A-Z]\w*(?:\s*,\s*[A-Z]\w*)+)\b", re.M)
        for p, pkg in files:
            for m in pat.finditer(p.read_text(errors="ignore")):
                for name in re.split(r"\s*,\s*", m.group(1)):
                    found.append((pkg, name))
                    if f"{pkg}::{name}" not in subj:
                        missing.append(f"{pkg}::{name} ({p.name})")
        report("go", f"multi-name top-level {kw}", found, missing)
    # (b) multi-name grouped spec / struct field: indented "A, B Type"
    found, missing = [], []
    pat = re.compile(r"^\t([A-Z]\w*(?:\s*,\s*[A-Z]\w*)+)\s+[\w.*\[\]]", re.M)
    for p, pkg in files:
        for m in pat.finditer(p.read_text(errors="ignore")):
            for name in re.split(r"\s*,\s*", m.group(1)):
                found.append((pkg, name))
                if not any(s.startswith(pkg) and s.endswith(f"::{name}")
                           for s in subj):
                    missing.append(f"{pkg} ..::{name} ({p.name})")
    report("go", "multi-name grouped/field spec", found, missing)
    # (c) generic type alias / generic func already captured by name;
    # check exported generic funcs and types by leaf presence
    found, missing = [], []
    pat = re.compile(r"^(?:func|type)\s+([A-Z]\w*)\s*\[", re.M)
    for p, pkg in files:
        for m in pat.finditer(p.read_text(errors="ignore")):
            found.append((pkg, m.group(1)))
            if f"{pkg}::{m.group(1)}" not in subj:
                missing.append(f"{pkg}::{m.group(1)} ({p.name})")
    report("go", "generic func/type decl", found, missing)


# ---------------- Python ----------------
def audit_python():
    subj = subjects("out-python-stdlib")
    stdlib = ROOT / "typeshed-src/stdlib"
    # (a) public class-body Assign (no annotation): enum members,
    # class constants. (b) tuple assignment targets top/class level.
    found_a, missing_a, found_b, missing_b = [], [], [], []
    for p in sorted(stdlib.rglob("*.pyi")):
        rel = p.relative_to(stdlib)
        if any(x.startswith("_") for x in rel.parts):
            continue
        mod = ".".join(rel.parts[:-1] + (rel.stem,)) \
            if rel.name != "__init__.pyi" else ".".join(rel.parts[:-1])
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        def walk(body, chain):
            for node in body:
                if isinstance(node, ast.ClassDef):
                    if not node.name.startswith("_"):
                        walk(node.body, chain + [node.name])
                elif isinstance(node, ast.Assign):
                    for t in node.targets:
                        if isinstance(t, ast.Tuple):
                            for e in t.elts:
                                if isinstance(e, ast.Name) and \
                                        not e.id.startswith("_"):
                                    found_b.append((mod, chain, e.id))
                                    s = (f"{mod}::{e.id}" if not chain else
                                         f"{mod}.{'.'.join(chain)}::{e.id}")
                                    if s not in subj:
                                        missing_b.append(s)
                        elif isinstance(t, ast.Name) and chain and \
                                not t.id.startswith("_") and \
                                t.id != "__all__":
                            found_a.append((mod, chain, t.id))
                            s = f"{mod}.{'.'.join(chain)}::{t.id}"
                            if s not in subj:
                                missing_a.append(s)
                elif isinstance(node, ast.If):
                    walk(node.body, chain)
                    walk(node.orelse, chain)
        walk(tree.body, [])
    report("python", "class-body plain Assign (enum member/const)",
           found_a, missing_a)
    report("python", "tuple assignment target", found_b, missing_b)


# ---------------- C ----------------
def audit_c():
    subj = subjects("out-c-musl")
    leaf = leaves(subj)
    inc = ROOT / "musl-src/include"
    headers = sorted(inc.rglob("*.h"))
    # (a) enum constants (public, non-underscore) inside enum { ... }
    found, missing = [], []
    for p in headers:
        t = re.sub(r"/\*.*?\*/", " ", p.read_text(errors="ignore"),
                   flags=re.S)
        for em in re.finditer(r"\benum\s*(?:[A-Za-z_]\w*)?\s*\{([^}]*)\}", t):
            for part in em.group(1).split(","):
                m = re.match(r"\s*([A-Za-z_]\w*)", part)
                if m and not m.group(1).startswith("_"):
                    found.append((str(p.relative_to(inc)), m.group(1)))
                    if m.group(1) not in leaf:
                        missing.append(f"{p.relative_to(inc)} {m.group(1)}")
    report("c", "enum constant", found, missing)
    # (b) multi-declarator extern / typedef
    found, missing = [], []
    for p in headers:
        t = re.sub(r"/\*.*?\*/", " ", p.read_text(errors="ignore"),
                   flags=re.S)
        for m in re.finditer(r"\b(?:extern|typedef)\b[^;{}()]*?"
                             r"([A-Za-z_]\w*)\s*,\s*([A-Za-z_]\w*)\s*;",
                             t):
            for name in m.groups():
                if name.startswith("_"):
                    continue
                found.append((str(p.relative_to(inc)), name))
                if name not in leaf:
                    missing.append(f"{p.relative_to(inc)} {name}")
    report("c", "multi-declarator extern/typedef", found, missing)
    # (c) typedef array / function type
    found, missing = [], []
    for p in headers:
        t = re.sub(r"/\*.*?\*/", " ", p.read_text(errors="ignore"),
                   flags=re.S)
        for m in re.finditer(r"\btypedef\b[^;{}]*?\b([A-Za-z_]\w*)\s*"
                             r"(?:\[[^\]]*\]|\([^)]*\))\s*;", t):
            name = m.group(1)
            if name.startswith("_") or name in ("struct", "union", "enum"):
                continue
            found.append((str(p.relative_to(inc)), name))
            if name not in leaf:
                missing.append(f"{p.relative_to(inc)} {name}")
    report("c", "typedef array/function type", found, missing)
    # (d) _Capital macros
    found, missing = [], []
    for p in headers:
        for m in re.finditer(r"^#define\s+(_[A-Z]\w*)", p.read_text(
                errors="ignore"), re.M):
            found.append((str(p.relative_to(inc)), m.group(1)))
            if m.group(1) not in leaf and not m.group(1).endswith(("_H", "_HPP")):
                missing.append(f"{p.relative_to(inc)} {m.group(1)}")
    report("c", "_Capital macro (guards excluded)", found, missing)


# ---------------- Rust ----------------
def audit_rust():
    subj = subjects("out-rust-std")
    leaf = leaves(subj)
    import glob
    libs = glob.glob(str(Path.home() /
                         ".rustup/toolchains/*/lib/rustlib/src/rust/library"))
    if not libs:
        print("rust: rust-src not found")
        return
    lib = Path(libs[0])
    files = []
    for crate in ("core", "alloc", "std"):
        for p in sorted((lib / crate / "src").rglob("*.rs")):
            if "tests" in p.parts:
                continue
            files.append(p)
    # (a) #[macro_export] macro_rules names
    found, missing = [], []
    for p in files:
        t = p.read_text(errors="ignore")
        for m in re.finditer(r"#\[macro_export[^\]]*\][^;{]*?"
                             r"macro_rules!\s*([A-Za-z_]\w*)", t, re.S):
            found.append(m.group(1))
            if m.group(1) + "!" not in leaf:
                missing.append(f"{p.name} macro {m.group(1)}!")
    report("rust", "#[macro_export] macro_rules", found, missing)
    # (b) pub use ... as Renamed (renamed re-export)
    found, missing = [], []
    for p in files:
        for m in re.finditer(r"^\s*pub\s+use\s+[\w:{}* ]+?\bas\s+"
                             r"([A-Za-z_]\w*)\s*;", p.read_text(
                                 errors="ignore"), re.M):
            if m.group(1).startswith("_"):
                continue
            found.append(m.group(1))
            if m.group(1) not in leaf:
                missing.append(f"{p.name} pub use as {m.group(1)}")
    report("rust", "pub use renamed re-export", found, missing)
    # (c) pub static mut
    found, missing = [], []
    for p in files:
        for m in re.finditer(r"^\s*pub\s+static\s+mut\s+([A-Za-z_]\w*)",
                             p.read_text(errors="ignore"), re.M):
            found.append(m.group(1))
            if m.group(1) not in leaf:
                missing.append(f"{p.name} static mut {m.group(1)}")
    report("rust", "pub static mut", found, missing)
    # (d) pub union fields / pub(crate) excluded by design; check
    # associated consts in traits (const NAME: in trait body is
    # handled); check `pub const fn` leaf presence sample shape
    found, missing = [], []
    for p in files:
        for m in re.finditer(r"^\s*pub\s+(?:const\s+)?(?:unsafe\s+)?"
                             r"(?:async\s+)?fn\s+([A-Za-z_]\w*)",
                             p.read_text(errors="ignore"), re.M):
            found.append(m.group(1))
    print(f"rust pub fn shape enumerated={len(found)} "
          f"(leaf-missing incl. unstable/private-mod: "
          f"{sum(1 for n in found if n not in leaf)})")


if __name__ == "__main__":
    audit_java()
    audit_go()
    audit_python()
    audit_c()
    audit_rust()
