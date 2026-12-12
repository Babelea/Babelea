#!/usr/bin/env python3
"""Deterministic Python stdlib atomizer (cycle 34, SPEC §12.34).

Structure (subjects, signatures, kinds, deprecations) comes from
typeshed stdlib stubs (Apache-2.0, pinned commit in manifest);
purpose facts come from CPython docstrings via runtime
introspection of the pinned interpreter (PSF license), because
typeshed stubs carry no docstrings. Version/platform guards in
stubs are evaluated for the target (CPython 3.12, linux);
unevaluable conditions include both branches and exact duplicate
facts are dropped. Private modules (any path component starting
with `_`) are not emitted as their own surface, but public
re-exports from them are followed (`hashlib::sha256` from
`_hashlib`, `os.path::*` from `posixpath` via star import):
the patch covers the surface as users import it. Re-export rule:
`from X import Y as Z` (typeshed's explicit re-export form),
names listed in the importing module's `__all__`, and star
imports expanded through the target's `__all__`. Submodule
re-exports are skipped. Modules whose import has side effects
are never imported for docstrings.

Subject convention (uniform, fixed before gold queries were
sealed): top-level names `module::name` (function, class, or
variable alike), members `module.Class::method`; builtins drop
the module prefix (`len`, `str::join`). facts.tsv schema matches
ts_atomize.py: kind \t title(stub path) \t statement \t aliases.

Usage: python_atomize.py <typeshed_stdlib_dir> <out_dir>
"""
import ast
import hashlib
import importlib
import json
import re
import sys
from pathlib import Path

TARGET_VERSION = (3, 12)
TARGET_PLATFORM = "linux"
NO_IMPORT = {
    "antigravity", "this", "__hello__", "__phello__", "turtle",
    "turtledemo", "idlelib", "tkinter", "test", "lib2to3.tests",
}

facts = []          # (kind, title, statement, subject)
subjects = {}       # subject -> (module, attr_chain) for docstring lookup
stats = {"files": 0, "skipped_private_files": 0, "subjects": 0,
         "purpose_found": 0, "purpose_missing": 0, "deprecated": 0,
         "reexports": 0, "reexports_unresolved": 0}
MODULES = {}        # module -> {"defs": {name: node}, "all": [...], "title": str, "body": [...]}


def _cmp(a, op, b):
    if isinstance(op, ast.Eq):
        return a == b
    if isinstance(op, ast.NotEq):
        return a != b
    if isinstance(op, ast.Lt):
        return a < b
    if isinstance(op, ast.LtE):
        return a <= b
    if isinstance(op, ast.Gt):
        return a > b
    if isinstance(op, ast.GtE):
        return a >= b
    if isinstance(op, ast.In):
        return a in b
    if isinstance(op, ast.NotIn):
        return a not in b
    return None


def eval_guard(node):
    """Evaluate a stub `if` condition for the target; None = unknown."""
    if isinstance(node, ast.BoolOp):
        vals = [eval_guard(v) for v in node.values]
        if isinstance(node.op, ast.And):
            return False if False in vals else (True if all(v is True for v in vals) else None)
        return True if True in vals else (False if all(v is False for v in vals) else None)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        v = eval_guard(node.operand)
        return None if v is None else not v
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        left, op, right = node.left, node.ops[0], node.comparators[0]
        src = ast.unparse(left)
        if src in ("sys.version_info", "sys.version_info[:2]"):
            try:
                want = ast.literal_eval(right)
            except Exception:
                return None
            if isinstance(want, int):
                want = (want,)
            return _cmp(TARGET_VERSION[: len(want)], op, tuple(want))
        if src == "sys.platform":
            try:
                want = ast.literal_eval(right)
            except Exception:
                return None
            return _cmp(TARGET_PLATFORM, op, want)
    return None


def body_items(body):
    for node in body:
        if isinstance(node, ast.If):
            v = eval_guard(node.test)
            if v is True:
                yield from body_items(node.body)
            elif v is False:
                yield from body_items(node.orelse)
            else:
                yield from body_items(node.body)
                yield from body_items(node.orelse)
        else:
            yield node


def spaced(subject):
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", subject)
    s = s.replace("::", " ").replace(".", " ").replace("_", " ")
    return re.sub(r"\s+", " ", s).strip()


def subject_of(module, owner_chain, name):
    if module == "builtins":
        return f"{'.'.join(owner_chain)}::{name}" if owner_chain else name
    if owner_chain:
        return f"{module}.{'.'.join(owner_chain)}::{name}"
    return f"{module}::{name}"


def add(kind, title, statement, subject):
    facts.append((kind, title, statement, subject))


def register(subject, module, chain):
    if subject not in subjects:
        subjects[subject] = (module, chain)
        stats["subjects"] += 1


def decorator_names(node):
    out = []
    for d in node.decorator_list:
        if isinstance(d, ast.Name):
            out.append((d.id, None))
        elif isinstance(d, ast.Attribute):
            out.append((d.attr, None))
        elif isinstance(d, ast.Call):
            f = d.func
            name = f.id if isinstance(f, ast.Name) else getattr(f, "attr", "")
            msg = None
            if d.args and isinstance(d.args[0], ast.Constant):
                msg = str(d.args[0].value)
            out.append((name, msg))
    return out


def signature(node, drop_first):
    args = node.args
    parts = []
    pos = list(args.posonlyargs) + list(args.args)
    defaults = [None] * (len(pos) - len(args.defaults)) + list(args.defaults)
    pairs = list(zip(pos, defaults))
    dropped = bool(drop_first and pairs and pairs[0][0].arg in ("self", "cls"))
    if dropped:
        pairs = pairs[1:]
    n_posonly = len(args.posonlyargs) - (1 if dropped and args.posonlyargs else 0)
    for i, (a, d) in enumerate(pairs):
        s = a.arg
        if a.annotation is not None:
            s += f": {ast.unparse(a.annotation)}"
        if d is not None:
            s += f" = {ast.unparse(d)}"
        parts.append(s)
        if i == n_posonly - 1 and n_posonly > 0:
            parts.append("/")
    if args.vararg is not None:
        s = "*" + args.vararg.arg
        if args.vararg.annotation is not None:
            s += f": {ast.unparse(args.vararg.annotation)}"
        parts.append(s)
    elif args.kwonlyargs:
        parts.append("*")
    for a, d in zip(args.kwonlyargs, args.kw_defaults):
        s = a.arg
        if a.annotation is not None:
            s += f": {ast.unparse(a.annotation)}"
        if d is not None:
            s += f" = {ast.unparse(d)}"
        parts.append(s)
    if args.kwarg is not None:
        s = "**" + args.kwarg.arg
        if args.kwarg.annotation is not None:
            s += f": {ast.unparse(args.kwarg.annotation)}"
        parts.append(s)
    ret = f" -> {ast.unparse(node.returns)}" if node.returns is not None else ""
    return f"({', '.join(parts)}){ret}"


def emit_deprecated(node, title, subject):
    for d, msg in decorator_names(node):
        if d == "deprecated":
            stats["deprecated"] += 1
            add("deprecated", title,
                f"{subject} is deprecated" + (f": {msg}." if msg else "."),
                subject)


def emit_function(node, module, owner_chain, title, name=None):
    name = name or node.name
    if name.startswith("_") and not (name.startswith("__") and name.endswith("__")):
        return
    subject = subject_of(module, owner_chain, name)
    register(subject, module, owner_chain + [name])
    dec_names = [d for d, _ in decorator_names(node)]
    if owner_chain:
        kind_word = "property" if "property" in dec_names else \
            f"method of the {'.'.join(owner_chain)} class"
    else:
        kind_word = "function"
    if "classmethod" in dec_names:
        kind_word = "class " + kind_word
    if "staticmethod" in dec_names:
        kind_word = "static " + kind_word
    if isinstance(node, ast.AsyncFunctionDef):
        kind_word = "async " + kind_word
    add("kind", title, f"{subject} is a {kind_word}.", subject)
    sig = signature(node, drop_first=bool(owner_chain))
    add("signature", title, f"{subject} signature: {name}{sig}.", subject)
    emit_deprecated(node, title, subject)


def emit_class(node, module, owner_chain, title, name=None):
    name = name or node.name
    if name.startswith("_"):
        return
    chain = owner_chain + [name]
    subject = subject_of(module, owner_chain, name)
    register(subject, module, chain)
    bases = [ast.unparse(b) for b in node.bases]
    base_txt = f" inheriting from {', '.join(bases)}" if bases else ""
    add("kind", title, f"{subject} is a class{base_txt}.", subject)
    emit_deprecated(node, title, subject)
    for item in body_items(node.body):
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            emit_function(item, module, chain, title)
        elif isinstance(item, ast.ClassDef):
            emit_class(item, module, chain, title)
        elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            emit_variable(item.target.id, item.annotation, module, chain, title)
        elif isinstance(item, ast.Assign):
            # Cycle 65 coverage fix: plain class-body assignment is
            # how typeshed declares enum members and class
            # constants (signal.Signals.SIGINT, re.RegexFlag.
            # IGNORECASE, calendar.Month.JANUARY); only AnnAssign
            # was emitted, so 455 subjects were silently absent.
            for t in item.targets:
                if isinstance(t, ast.Name):
                    emit_class_assign(t.id, item.value, bases, module,
                                      chain, title)


def emit_class_assign(name, value, bases, module, owner_chain, title):
    if name.startswith("_"):
        return
    subject = subject_of(module, owner_chain, name)
    register(subject, module, owner_chain + [name])
    base_names = {b.rsplit(".", 1)[-1] for b in bases}
    if base_names & {"Enum", "IntEnum", "StrEnum", "Flag", "IntFlag"}:
        kind_word = f"enum member of the {owner_chain[-1]} enum"
    else:
        kind_word = f"class variable of the {owner_chain[-1]} class"
    add("kind", title, f"{subject} is a {kind_word}.", subject)
    try:
        val = ast.unparse(value)
    except Exception:
        val = ""
    if val and len(val) <= 80:
        add("signature", title, f"{subject} signature: {name} = {val}.",
            subject)


def emit_variable(name, annotation, module, owner_chain, title):
    if name.startswith("_"):
        return
    subject = subject_of(module, owner_chain, name)
    register(subject, module, owner_chain + [name])
    ann = f" of type {ast.unparse(annotation)}" if annotation is not None else ""
    add("kind", title, f"{subject} is a variable{ann}.", subject)


def emit_def(node, module, title, name):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        emit_function(node, module, [], title, name=name)
    elif isinstance(node, ast.ClassDef):
        emit_class(node, module, [], title, name=name)
    elif isinstance(node, ast.AnnAssign):
        emit_variable(name, node.annotation, module, [], title)
    elif isinstance(node, ast.Assign):
        emit_variable(name, None, module, [], title)


def index_module(path, stdlib_dir):
    rel = path.relative_to(stdlib_dir)
    parts = list(rel.parts)
    mod_parts = parts[:-1] if parts[-1] == "__init__.pyi" else \
        parts[:-1] + [parts[-1][:-4]]
    module = ".".join(mod_parts)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    defs = {}
    all_names = []
    body = list(body_items(tree.body))
    for item in body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            defs.setdefault(item.name, []).append(item)
        elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            defs.setdefault(item.target.id, []).append(item)
        elif isinstance(item, ast.Assign):
            for t in item.targets:
                if isinstance(t, ast.Name):
                    defs.setdefault(t.id, []).append(item)
                    if t.id == "__all__":
                        try:
                            all_names = list(ast.literal_eval(item.value))
                        except Exception:
                            pass
    MODULES[module] = {"defs": defs, "all": all_names,
                       "title": str(rel), "body": body,
                       "private": any(p.startswith("_") for p in mod_parts)}


def resolve_reexport(src_module, src_name, dst_module, dst_name, title, depth=0):
    """Emit dst_module::dst_name from src_module's definition of src_name."""
    if depth > 4 or dst_name.startswith("_"):
        return
    info = MODULES.get(src_module)
    if info is None:
        stats["reexports_unresolved"] += 1
        return
    nodes = info["defs"].get(src_name)
    if not nodes:
        # Maybe src_module itself re-exports it; follow one more hop.
        for item in info["body"]:
            if isinstance(item, ast.ImportFrom):
                for a in item.names:
                    if (a.asname or a.name) == src_name and a.name != "*":
                        target = resolve_import_module(src_module, item)
                        if target:
                            resolve_reexport(target, a.name, dst_module,
                                             dst_name, title, depth + 1)
                            return
        stats["reexports_unresolved"] += 1
        return
    stats["reexports"] += 1
    for node in nodes:
        emit_def(node, dst_module, title, dst_name)


def resolve_import_module(current_module, node):
    if node.level == 0:
        return node.module
    pkg = current_module.split(".")
    # current_module may be a package (__init__) or a module; typeshed
    # relative imports in a package's __init__ resolve against itself,
    # in a plain module against its package. Both cases: drop
    # (level - 1) components from the package path, where the package
    # path is current_module if it is a package else its parent.
    is_pkg = MODULES.get(current_module, {}).get("title", "").endswith("__init__.pyi")
    base = pkg if is_pkg else pkg[:-1]
    if node.level > 1:
        base = base[: -(node.level - 1)]
    parts = base + ([node.module] if node.module else [])
    return ".".join(parts) if parts else None


VERSION_RANGES = {}


def load_versions(stdlib_dir):
    """typeshed VERSIONS: module -> (min, max|None) Python versions."""
    path = stdlib_dir / "VERSIONS"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].strip()
        if not line or ": " not in line:
            continue
        name, rng = line.split(": ", 1)
        lo, _, hi = rng.partition("-")
        def parse(v):
            return tuple(int(x) for x in v.split(".")) if v else None
        VERSION_RANGES[name] = (parse(lo), parse(hi))


def module_in_target(module):
    """False when typeshed VERSIONS says the module does not exist
    in the target Python (e.g. distutils ends at 3.11). Submodules
    inherit the nearest listed ancestor's range."""
    parts = module.split(".")
    for i in range(len(parts), 0, -1):
        rng = VERSION_RANGES.get(".".join(parts[:i]))
        if rng:
            lo, hi = rng
            if lo and TARGET_VERSION < lo:
                return False
            if hi and TARGET_VERSION > hi:
                return False
            return True
    return True


def process_module(module):
    info = MODULES[module]
    if info["private"]:
        stats["skipped_private_files"] += 1
        return
    if not module_in_target(module):
        stats["skipped_version_files"] = stats.get("skipped_version_files", 0) + 1
        return
    stats["files"] += 1
    title = info["title"]
    for item in info["body"]:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            emit_function(item, module, [], title)
        elif isinstance(item, ast.ClassDef):
            emit_class(item, module, [], title)
        elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            emit_variable(item.target.id, item.annotation, module, [], title)
        elif isinstance(item, ast.Assign):
            for t in item.targets:
                if isinstance(t, ast.Name) and t.id != "__all__":
                    emit_variable(t.id, None, module, [], title)
        elif isinstance(item, ast.ImportFrom):
            src = resolve_import_module(module, item)
            if not src:
                continue
            for a in item.names:
                if a.name == "*":
                    src_info = MODULES.get(src)
                    names = src_info["all"] if src_info else []
                    if not names and src_info:
                        names = [n for n in src_info["defs"]
                                 if not n.startswith("_")]
                    for n in names:
                        resolve_reexport(src, n, module, n, title)
                else:
                    dst = a.asname or a.name
                    if a.asname is not None or dst in info["all"]:
                        if f"{src}.{a.name}" in MODULES and \
                                a.name not in MODULES.get(src, {}).get("defs", {}):
                            continue  # submodule re-export, skipped
                        resolve_reexport(src, a.name, module, dst, title)


def clean_doc(doc):
    if not isinstance(doc, str) or not doc.strip():
        return None
    para = doc.strip().split("\n\n")[0]
    para = re.sub(r"\s+", " ", para).strip()
    para = para.replace("``", "")
    para = re.sub(r":\w+:`([^`]+)`", r"\1", para)
    para = para.replace("`", "")
    if len(para) > 400:
        cut = para[:400]
        para = cut[: cut.rfind(". ") + 1] if ". " in cut else cut
    if len(para) < 8:
        return None
    if not para.endswith("."):
        para += "."
    return para


def add_purposes():
    modules = {}
    title_of = {}
    for _k, title, _s, subject in facts:
        title_of.setdefault(subject, title)
    for subject, (module, chain) in sorted(subjects.items()):
        top = module.split(".")[0]
        doc = None
        if top not in NO_IMPORT and module not in NO_IMPORT:
            if module not in modules:
                try:
                    modules[module] = importlib.import_module(module)
                except Exception:
                    modules[module] = None
            obj = modules[module]
            try:
                for attr in chain:
                    obj = getattr(obj, attr)
                if isinstance(obj, property):
                    obj = obj.fget
                doc = getattr(obj, "__doc__", None)
            except Exception:
                doc = None
        purpose = clean_doc(doc)
        if purpose:
            stats["purpose_found"] += 1
            add("purpose", title_of[subject],
                f"{subject} purpose: {purpose}", subject)
        else:
            stats["purpose_missing"] += 1


def main():
    stdlib_dir = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    load_versions(stdlib_dir)
    for path in sorted(stdlib_dir.rglob("*.pyi")):
        if "@tests" in path.parts:
            continue
        index_module(path, stdlib_dir)
    for module in sorted(MODULES):
        process_module(module)
    add_purposes()
    seen = set()
    rows = []
    for kind, title, statement, subject in facts:
        if (kind, statement) in seen:
            continue
        seen.add((kind, statement))
        alias = spaced(subject)
        aliases = f"{subject}={alias}" if alias != subject else ""
        rows.append((kind, title, statement, aliases))
    out = out_dir / "facts.tsv"
    with out.open("w", encoding="utf-8") as f:
        for kind, title, statement, aliases in rows:
            statement = statement.replace("\t", " ").replace("\n", " ")
            f.write(f"{kind}\t{title}\t{statement}\t{aliases}\n")
    commit = None
    try:
        import subprocess
        commit = subprocess.run(
            ["git", "-C", str(stdlib_dir.parent), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10).stdout.strip() or None
    except Exception:
        pass
    manifest = {
        "patch": "coding-python-stdlib-v3.12",
        "structure_source": "python/typeshed stdlib stubs (Apache-2.0)",
        "typeshed_commit": commit,
        "purpose_source": f"CPython {sys.version.split()[0]} docstrings (PSF)",
        "target": {"python": ".".join(map(str, TARGET_VERSION)),
                   "platform": TARGET_PLATFORM},
        "facts": len(rows),
        "facts_sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        "stats": stats,
        "kinds": {k: sum(1 for r in rows if r[0] == k)
                  for k in sorted({r[0] for r in rows})},
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
