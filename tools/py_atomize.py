#!/usr/bin/env python3
"""Python AST atomizer (cycle 22, SPEC §12.22; mentions facts
cycle 25, §12.25): deterministic atomization of Python source
into the same relation-fact schema as the Rust scanner
(`src/code.rs`, §12.21) — defined-in, signature, purpose
(docstring), calls / called-by, test-covers, imports, inherits,
has-field, has-variant (Enum members), module-doc, mentions
(top-16 distinctive body identifiers per symbol, by idf over
symbol units; the §12.24 body-identifier surface, measured
in-pack in §12.25; `--no-mentions` disables it).

Uses only the stdlib `ast` module: an exact tree, no execution,
no imports of the target code. Symbols are named by qualified
path with `::` separators (`email::message::Message::get_payload`)
so the existing qualified-path entity typing applies unchanged;
the bare name, its spaced form, and the dotted Python form
(`Message.get_payload`, `email.message.Message.get_payload`) are
aliases (index surface only), because Python issues write dotted
names, never `::` paths.

Call resolution is conservative and every call site is accounted
for in the stats by the rule that resolved it or the reason it
did not resolve:

- bare name: same-module definition, imported name (import map,
  including relative imports and module-level assignment aliases),
  then a corpus-unique function/class name;
- `self.m()` / `cls.m()`: own class, then its resolved ancestors;
- `super().m()`: resolved ancestors;
- `ClassName.m()` / `module.ClassName.m()` / `module.func()`:
  head resolved through the import map or same-module symbols;
- receiver inference: `x = SomeClass()` then `x.m()`, parameter
  annotations `def f(x: SomeClass)`, and `self.attr = SomeClass()`
  in any method then `self.attr.m()` (single consistent type only;
  conflicting assignments drop the inference);
- corpus-unique method-name fallback for unknown receivers,
  guarded by a builtin-method stoplist (list/dict/str/io/regex
  method names never fire it: `.append()` on an unknown receiver
  is a list, not the one corpus class defining `append`).
  Unguarded it added 389 sites on the email corpus, mostly
  builtin-method calls; guarded, 93 sites whose sampled edges
  were 30/30 correct (§12.22). `--no-unique-method` disables it.

Unresolved sites are classified (builtin, external import,
ambiguous name, unknown receiver, unknown attribute chain,
local callable) so the dynamic-dispatch limit is a number, not
an adjective. Nested functions are not symbols (their calls are
attributed to the enclosing function); nested classes are.
Class units for the raw baseline are the class header + docstring
(the analogue of a Rust struct item: methods are separate units).

Output (deterministic: files sorted, source order, facts
deduplicated by statement):
- facts.tsv: kind \\t title(file) \\t statement \\t aliases
  where aliases is `surface=alias;surface=alias` (may be empty);
- units.jsonl: {"file", "symbol", "text"} raw-code units;
- symbols.tsv: qualified \\t kind \\t file \\t line \\t name;
- stats printed to stdout as JSON.

Usage:
  py_atomize.py <root> <out_dir> [--no-unique-method]
                [--no-receiver-inference] [--no-mentions]
                [relpath ...]
With no relpaths, every *.py under <root> except __pycache__.
"""
import ast
import builtins
import collections
import json
import math
import re
import sys
from pathlib import Path

BUILTINS = set(dir(builtins))
# Public method names of builtin container/string types: an unknown
# receiver calling `.append()`/`.items()`/`.encode()` is almost
# always a list/dict/str, even when exactly one corpus class
# defines a method of that name. The unique-method fallback must
# not fire on these (measured §12.22: unguarded, most sampled
# fallback edges were builtin-method calls).
BUILTIN_METHODS = set()
for _t in (list, dict, str, set, bytes, bytearray, frozenset, tuple):
    BUILTIN_METHODS |= {n for n in dir(_t) if not n.startswith("_")}
import io as _io
for _t in (_io.IOBase, _io.TextIOBase, _io.BufferedIOBase, _io.RawIOBase,
           type(re.compile(""))):
    BUILTIN_METHODS |= {n for n in dir(_t) if not n.startswith("_")}


def collapse(s):
    return " ".join(s.split())


def truncate(s, maxlen):
    if len(s) <= maxlen:
        return s
    cut = s[:maxlen]
    p = cut.rfind(" ")
    return cut[:p] if p > maxlen // 2 else cut


def doc_sentence(doc):
    """First sentence of a docstring, cleaned for statement use."""
    if not doc:
        return None
    text = collapse(doc)
    # RST roles :class:`X` / :meth:`X` -> X; double backticks -> text.
    text = re.sub(r":[a-z]+:`([^`]*)`", r"\1", text)
    text = text.replace("``", "").replace("`", "")
    # First sentence: '. ' not after a digit or single capital (e.g.).
    end = len(text)
    for m in re.finditer(r"\.( |$)", text):
        i = m.start()
        prev = text[i - 1] if i else ""
        if prev.isdigit():
            continue
        if i >= 2 and text[i - 2] == " " and prev.isupper():
            continue
        end = i
        break
    s = truncate(text[:end].strip().rstrip("."), 240)
    return s or None


def spaced_name(name):
    # snake_case -> words; CamelCase -> words; acronym runs stay
    # together (CFWSList -> "cfws list", not "c f w s list").
    out = []
    for i, c in enumerate(name):
        if c == "_":
            out.append(" ")
        elif c.isupper() and i > 0 and out and out[-1] != " " and (
                not name[i - 1].isupper()
                or (i + 1 < len(name) and name[i + 1].islower())):
            out.append(" ")
            out.append(c.lower())
        else:
            out.append(c.lower())
    return collapse("".join(out))


def module_of(relpath):
    """email/mime/text.py -> email::mime::text; email/__init__.py -> email."""
    parts = list(Path(relpath).parts)
    parts[-1] = parts[-1][:-3]  # strip .py
    if parts[-1] == "__init__":
        parts.pop()
    return "::".join(parts) if parts else "__init__"


def dotted(qualified):
    return qualified.replace("::", ".")


# Body-identifier mentions facts (cycle 25, §12.25; surface
# measured under BM25 in §12.24): one fact per symbol naming the
# top-16 distinctive identifier parts of its unit text, ranked by
# idf over symbol units. Identifier parts are snake_case /
# CamelCase splits, lowercased, length >= 3, minus a small
# keyword/builtin stoplist — exactly the §12.24 simulation's
# definition, with a deterministic (-idf, name) tie-break where
# the simulation's set order was unspecified. The unit text is
# the raw-baseline unit (function/method source incl. docstring;
# class header + docstring; constant assignment), so a mentions
# fact is a pure function of units.jsonl. Purpose facts are
# absent for ~60% of symbols (§12.22); mentions give those
# symbols a body-vocabulary surface an issue can match.
MENTIONS_STOP = set(
    "self cls return if else elif for while import from class def "
    "None True False and or not in is as with try except raise pass "
    "lambda yield print len range type str int list dict set".split())
MENTIONS_TOP = 16


def body_identifier_parts(text):
    ids = set()
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
        for part in re.split(r"_|(?<=[a-z])(?=[A-Z])", w):
            p = part.lower()
            if len(p) >= 3 and p not in MENTIONS_STOP:
                ids.add(p)
    return ids


def mentions_top(unit_texts):
    """Per-unit top-16 distinctive identifier parts (idf-ranked)."""
    per_unit = [body_identifier_parts(t) for t in unit_texts]
    df = collections.Counter()
    for ids in per_unit:
        df.update(ids)
    n = len(unit_texts)
    return [sorted(ids,
                   key=lambda p: (-math.log(1 + n / (1 + df[p])), p)
                   )[:MENTIONS_TOP]
            for ids in per_unit]


class Symbol:
    __slots__ = ("qualified", "name", "kind", "file", "line",
                 "signature", "doc", "is_test", "node", "owner",
                 "bases", "unit_text")

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)


class FileInfo:
    def __init__(self, relpath, src):
        self.relpath = relpath
        self.src = src
        self.module = module_of(relpath)
        self.tree = ast.parse(src)
        self.module_doc = doc_sentence(ast.get_docstring(self.tree))
        # local name -> ("module", dotted_module) |
        #               ("symbol", dotted_module, orig_name)
        self.imports = {}
        self.import_facts = []  # dotted paths as written/resolved
        self.symbols = []       # Symbol, source order
        self.by_name = {}       # top-level name -> Symbol
        self.alias_assign = {}  # name -> qualified symbol (resolved later)
        self.is_test_file = (
            "/tests/" in f"/{relpath}" or relpath.startswith("tests/")
            or Path(relpath).name.startswith("test_")
            or Path(relpath).name.endswith("_test.py"))


def resolve_relative(fi, level, module):
    """Dotted absolute module for a relative import."""
    pkg = fi.module.split("::")
    # __init__ module is the package itself; other modules drop leaf.
    if not fi.relpath.endswith("__init__.py"):
        pkg = pkg[:-1]
    if level > 1:
        pkg = pkg[:-(level - 1)] if level - 1 <= len(pkg) else []
    parts = pkg + (module.split(".") if module else [])
    return ".".join(parts)


def collect_imports(fi):
    for node in fi.tree.body:
        if isinstance(node, ast.Import):
            for a in node.names:
                fi.import_facts.append(a.name)
                if a.asname:
                    fi.imports[a.asname] = ("module", a.name)
                else:
                    head = a.name.split(".")[0]
                    fi.imports.setdefault(head, ("module", head))
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level:
                mod = resolve_relative(fi, node.level, mod)
            for a in node.names:
                if a.name == "*":
                    continue
                fi.import_facts.append(f"{mod}.{a.name}" if mod else a.name)
                fi.imports[a.asname or a.name] = ("symbol", mod, a.name)


def signature_of(node):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        decos = []
        for d in node.decorator_list:
            try:
                decos.append("@" + ast.unparse(d).split("(")[0])
            except Exception:
                pass
        args = ast.unparse(node.args)
        ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
        kw = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
        return truncate(collapse(
            " ".join(decos + [f"{kw} {node.name}({args}){ret}"])), 220)
    if isinstance(node, ast.ClassDef):
        bases = [ast.unparse(b) for b in node.bases]
        bases += [f"{k.arg}={ast.unparse(k.value)}" for k in node.keywords]
        inner = f"({', '.join(bases)})" if bases else ""
        return truncate(collapse(f"class {node.name}{inner}"), 220)
    return node.name


def class_header_unit(fi, node):
    """Class decorators + header + docstring lines (raw unit)."""
    lines = fi.src.splitlines()
    start = node.lineno
    if node.decorator_list:
        start = min(d.lineno for d in node.decorator_list)
    end = node.lineno
    # Header may span lines until the line ending with ':' at the
    # class indent; docstring extends the unit.
    for i in range(node.lineno - 1, min(len(lines), node.lineno + 10)):
        end = i + 1
        if lines[i].rstrip().endswith(":"):
            break
    if (node.body and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)):
        end = max(end, node.body[0].end_lineno)
    return "\n".join(lines[start - 1:end])


def collect_symbols(fi):
    def add(node, owner_q, owner_name):
        kind = ("class" if isinstance(node, ast.ClassDef)
                else "method" if owner_q else "function")
        qualified = (f"{owner_q}::{node.name}" if owner_q
                     else f"{fi.module}::{node.name}")
        is_test = (fi.is_test_file or node.name.startswith("test_")
                   or (owner_name or "").startswith("Test"))
        if isinstance(node, ast.ClassDef):
            unit = class_header_unit(fi, node)
        else:
            unit = ast.get_source_segment(fi.src, node) or ""
            if node.decorator_list:
                lines = fi.src.splitlines()
                dstart = min(d.lineno for d in node.decorator_list)
                unit = "\n".join(lines[dstart - 1:node.lineno - 1]) + "\n" + unit
        sym = Symbol(
            qualified=qualified, name=node.name, kind=kind,
            file=fi.relpath, line=node.lineno,
            signature=signature_of(node),
            doc=doc_sentence(ast.get_docstring(node)),
            is_test=is_test, node=node, owner=owner_q,
            bases=[], unit_text=unit)
        fi.symbols.append(sym)
        if owner_q is None:
            fi.by_name.setdefault(node.name, sym)
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef,
                                      ast.ClassDef)):
                    add(child, qualified, node.name)
        return sym

    for node in fi.tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef,
                              ast.ClassDef)):
            add(node, None, None)
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name.isupper() and len(name) > 1:
                # Module constant.
                try:
                    val = truncate(collapse(ast.unparse(node.value)), 80)
                except Exception:
                    val = ""
                sym = Symbol(
                    qualified=f"{fi.module}::{name}", name=name,
                    kind="constant", file=fi.relpath, line=node.lineno,
                    signature=truncate(f"{name} = {val}", 220),
                    doc=None, is_test=fi.is_test_file, node=node,
                    owner=None, bases=[],
                    unit_text=ast.get_source_segment(fi.src, node) or "")
                fi.symbols.append(sym)
                fi.by_name.setdefault(name, sym)
            elif isinstance(node.value, (ast.Name, ast.Attribute)):
                # Assignment alias, e.g. Charset = _charset.Charset.
                fi.alias_assign[name] = node.value


class Atomizer:
    def __init__(self, files, unique_method=True, receiver_inference=True,
                 mentions=True):
        self.unique_method = unique_method
        self.receiver_inference = receiver_inference
        self.mentions = mentions
        self.fis = []
        for relpath, src in files:
            try:
                fi = FileInfo(relpath, src)
            except SyntaxError:
                continue
            collect_imports(fi)
            collect_symbols(fi)
            self.fis.append(fi)
        self.symbols = [s for fi in self.fis for s in fi.symbols]
        self.by_qualified = {}
        for s in self.symbols:
            self.by_qualified.setdefault(s.qualified, s)
        self.fn_by_name = {}
        self.method_by_name = {}
        self.class_by_name = {}
        for s in self.symbols:
            table = {"function": self.fn_by_name, "method": self.method_by_name,
                     "class": self.class_by_name}.get(s.kind)
            if table is not None:
                table.setdefault(s.name, []).append(s.qualified)
        # module dotted -> FileInfo
        self.module_fi = {dotted(fi.module): fi for fi in self.fis}
        # Resolve assignment aliases to qualified symbols.
        for fi in self.fis:
            for name, expr in fi.alias_assign.items():
                q = self.resolve_expr_symbol(fi, expr)
                if q:
                    fi.imports.setdefault(
                        name, ("qualified", q))
        # Resolve class bases (inherits).
        for fi in self.fis:
            for s in fi.symbols:
                if s.kind == "class":
                    for base in s.node.bases:
                        q = self.resolve_expr_symbol(fi, base)
                        s.bases.append((ast.unparse(base), q))
        self.facts = []       # (kind, title, statement, aliases)
        self.seen = set()
        self.counts = {}
        self.call_sites = 0
        self.resolved_sites = 0
        self.rule_counts = {}
        self.unresolved_counts = {}
        self.edges = []       # (caller_q, callee_q, caller_is_test, file)
        self.edge_seen = set()

    # ---------- resolution helpers ----------
    def symbol_in_module(self, dotted_module, name):
        q = dotted_module.replace(".", "::") + "::" + name
        return q if q in self.by_qualified else None

    def resolve_expr_symbol(self, fi, expr):
        """Qualified symbol for a Name/Attribute expression, or None.
        Used for bases, assignment aliases, annotations."""
        if isinstance(expr, ast.Name):
            if expr.id in fi.by_name:
                return fi.by_name[expr.id].qualified
            imp = fi.imports.get(expr.id)
            if imp:
                if imp[0] == "symbol":
                    return self.symbol_in_module(imp[1], imp[2])
                if imp[0] == "qualified":
                    return imp[1]
            cands = self.class_by_name.get(expr.id, [])
            if len(cands) == 1:
                return cands[0]
            return None
        if isinstance(expr, ast.Attribute):
            chain = []
            cur = expr
            while isinstance(cur, ast.Attribute):
                chain.append(cur.attr)
                cur = cur.value
            if not isinstance(cur, ast.Name):
                return None
            chain.reverse()
            head = cur.id
            imp = fi.imports.get(head)
            if imp and imp[0] == "module":
                mod = imp[1]
                # Longest module prefix, rest is symbol path.
                for take in range(len(chain), -1, -1):
                    cand_mod = mod + ("." + ".".join(chain[:take]) if take else "")
                    rest = chain[take:]
                    if cand_mod in self.module_fi:
                        if not rest:
                            return None  # a module, not a symbol
                        q = cand_mod.replace(".", "::") + "::" + "::".join(rest)
                        return q if q in self.by_qualified else None
                return None
            if imp and imp[0] == "symbol":
                q = self.symbol_in_module(imp[1], imp[2])
                if q:
                    q2 = q + "::" + "::".join(chain)
                    return q2 if q2 in self.by_qualified else None
                return None
            if head in fi.by_name:
                q = fi.by_name[head].qualified + "::" + "::".join(chain)
                return q if q in self.by_qualified else None
            return None
        if isinstance(expr, ast.Subscript):  # Generic[X], list[X]
            return self.resolve_expr_symbol(fi, expr.value)
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            name = expr.value.split(".")[-1].strip("[] ")
            cands = self.class_by_name.get(name, [])
            return cands[0] if len(cands) == 1 else None
        return None

    def ancestors(self, class_q):
        """Resolved ancestor class qualified names, BFS order."""
        out, seen, queue = [], {class_q}, [class_q]
        while queue:
            cur = queue.pop(0)
            sym = self.by_qualified.get(cur)
            if sym is None:
                continue
            for _written, q in sym.bases:
                if q and q not in seen:
                    seen.add(q)
                    out.append(q)
                    queue.append(q)
        return out

    def method_on(self, class_q, name):
        """Method `name` on class or its resolved ancestors."""
        for cq in [class_q] + self.ancestors(class_q):
            q = f"{cq}::{name}"
            if q in self.by_qualified:
                return q
        return None

    # ---------- fact minting ----------
    def push(self, kind, statement, file, subject=None):
        statement = collapse(statement)
        if statement in self.seen:
            return
        self.seen.add(statement)
        self.counts[kind] = self.counts.get(kind, 0) + 1
        aliases = [(file, file)]
        if subject is not None:
            aliases.append((subject.qualified, subject.name))
            spaced = spaced_name(subject.name)
            if spaced != subject.name.lower():
                aliases.append((subject.qualified, spaced))
            # Dotted Python forms: Class.method and full dotted path.
            parts = subject.qualified.split("::")
            if len(parts) >= 2:
                aliases.append((subject.qualified, ".".join(parts[-2:])))
            aliases.append((subject.qualified, dotted(subject.qualified)))
        aliases = list(dict.fromkeys(aliases))
        self.facts.append((kind, file, statement, aliases))

    # ---------- call resolution ----------
    def resolve_call(self, fi, caller, func, var_types, attr_types):
        """(callee_qualified, rule) or (None, unresolved_reason)."""
        if isinstance(func, ast.Name):
            name = func.id
            if name in fi.by_name:
                return fi.by_name[name].qualified, "bare-same-module"
            imp = fi.imports.get(name)
            if imp:
                if imp[0] == "symbol":
                    q = self.symbol_in_module(imp[1], imp[2])
                    return (q, "bare-import") if q else (None, "external-import")
                if imp[0] == "qualified":
                    return imp[1], "bare-import"
                return None, "external-import"
            if name in var_types and var_types[name] is None:
                return None, "local-callable"
            cands = (self.fn_by_name.get(name, [])
                     + self.class_by_name.get(name, []))
            if len(cands) == 1:
                return cands[0], "bare-unique"
            if len(cands) > 1:
                return None, "ambiguous-name"
            if name in BUILTINS:
                return None, "builtin"
            return None, "unknown-name"
        if isinstance(func, ast.Attribute):
            attr = func.attr
            recv = func.value
            # self.m() / cls.m()
            if isinstance(recv, ast.Name) and recv.id in ("self", "cls") \
                    and caller.owner:
                q = self.method_on(caller.owner, attr)
                if q:
                    return q, "self-method"
                return None, "self-method-unresolved"
            # super().m()
            if isinstance(recv, ast.Call) and isinstance(recv.func, ast.Name) \
                    and recv.func.id == "super" and caller.owner:
                for cq in self.ancestors(caller.owner):
                    q = f"{cq}::{attr}"
                    if q in self.by_qualified:
                        return q, "super-method"
                return None, "super-method-unresolved"
            # self.attr.m() with inferred attr type
            if self.receiver_inference and isinstance(recv, ast.Attribute) \
                    and isinstance(recv.value, ast.Name) \
                    and recv.value.id == "self" and caller.owner:
                tq = attr_types.get((caller.owner, recv.attr))
                if tq:
                    q = self.method_on(tq, attr)
                    if q:
                        return q, "self-attr-inferred"
            # x.m() with inferred / annotated receiver type
            if self.receiver_inference and isinstance(recv, ast.Name) \
                    and var_types.get(recv.id):
                q = self.method_on(var_types[recv.id], attr)
                if q:
                    return q, "receiver-inferred"
                return None, "receiver-inferred-no-method"
            # ClassName.m() / module.func() / module.Class.m()
            q = self.resolve_expr_symbol(fi, func)
            if q:
                return q, "qualified-attr"
            # Head is an imported module/class but target unknown.
            head = recv
            while isinstance(head, ast.Attribute):
                head = head.value
            if isinstance(head, ast.Name) and head.id in fi.imports:
                return None, "external-attr"
            if self.unique_method and attr not in BUILTIN_METHODS:
                cands = self.method_by_name.get(attr, [])
                if len(cands) == 1:
                    return cands[0], "unique-method-fallback"
                if len(cands) > 1:
                    return None, "ambiguous-method"
            return None, "unknown-receiver"
        return None, "dynamic-callable"

    def infer_types(self, fi, caller):
        """var name -> class qualified (or None = local callable),
        from parameter annotations and `x = SomeClass()` assignments.
        Conflicting class assignments drop to None."""
        var_types = {}
        node = caller.node
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            for a in list(args.posonlyargs) + list(args.args) + list(args.kwonlyargs):
                if a.annotation is not None:
                    q = self.resolve_expr_symbol(fi, a.annotation)
                    if q and self.by_qualified[q].kind == "class":
                        var_types[a.arg] = q
            for sub in ast.walk(node):
                if isinstance(sub, ast.Assign) and len(sub.targets) == 1 \
                        and isinstance(sub.targets[0], ast.Name):
                    name = sub.targets[0].id
                    tq = None
                    if isinstance(sub.value, ast.Call):
                        cq, _rule = self.resolve_call(
                            fi, caller, sub.value.func, {}, {})
                        if cq and self.by_qualified[cq].kind == "class":
                            tq = cq
                    if name in var_types and var_types[name] != tq:
                        var_types[name] = None
                    elif name not in var_types:
                        var_types[name] = tq
        return var_types

    def collect_attr_types(self):
        """(owner class q, attr) -> class q from self.attr = SomeClass()."""
        attr_types = {}
        if not self.receiver_inference:
            return attr_types
        for fi in self.fis:
            for s in fi.symbols:
                if s.kind != "method" or not s.owner:
                    continue
                for sub in ast.walk(s.node):
                    if isinstance(sub, ast.Assign) and len(sub.targets) == 1 \
                            and isinstance(sub.targets[0], ast.Attribute) \
                            and isinstance(sub.targets[0].value, ast.Name) \
                            and sub.targets[0].value.id == "self" \
                            and isinstance(sub.value, ast.Call):
                        cq, _ = self.resolve_call(
                            fi, s, sub.value.func, {}, {})
                        if cq and self.by_qualified[cq].kind == "class":
                            key = (s.owner, sub.targets[0].attr)
                            if key in attr_types and attr_types[key] != cq:
                                attr_types[key] = None
                            else:
                                attr_types.setdefault(key, cq)
        return {k: v for k, v in attr_types.items() if v}

    # ---------- main ----------
    def run(self, doc=True, calls=True):
        attr_types = self.collect_attr_types()
        for fi in self.fis:
            if doc and fi.module_doc:
                self.push("module-doc",
                          f"{fi.relpath} purpose: {fi.module_doc}.",
                          fi.relpath)
            for imp in fi.import_facts:
                self.push("imports", f"{fi.relpath} imports {imp}.",
                          fi.relpath)
            for s in fi.symbols:
                self.push("defined-in",
                          f"{s.qualified} is defined in {s.file} at line "
                          f"{s.line} as a {s.kind}.", s.file, s)
                self.push("signature",
                          f"{s.qualified} signature: {s.signature}.",
                          s.file, s)
                if doc and s.doc:
                    self.push("purpose", f"{s.qualified} purpose: {s.doc}.",
                              s.file, s)
                if s.kind == "class":
                    for written, q in s.bases:
                        shown = q if q else written
                        self.push("inherits",
                                  f"{s.qualified} inherits {shown}.",
                                  s.file, s)
                    self._class_fields(fi, s)
                if calls and s.kind in ("function", "method"):
                    self._calls(fi, s, attr_types)
        for caller_q, callee_q, is_test, file in self.edges:
            caller = self.by_qualified.get(caller_q)
            callee = self.by_qualified.get(callee_q)
            if is_test:
                self.push("test-covers", f"{caller_q} covers {callee_q}.",
                          file, caller)
            self.push("calls", f"{caller_q} calls {callee_q}.", file, caller)
            callee_file = callee.file if callee else file
            self.push("called-by", f"{callee_q} is called by {caller_q}.",
                      callee_file, callee)
        if self.mentions:
            # Appended last: a pure addition, existing fact order
            # (and therefore every pre-cycle-25 pack input prefix)
            # is unchanged.
            tops = mentions_top([s.unit_text for s in self.symbols])
            for s, top in zip(self.symbols, tops):
                if top:
                    self.push("mentions",
                              f"{s.qualified} mentions {' '.join(top)}.",
                              s.file, s)
        return self

    def _class_fields(self, fi, s):
        is_enum = any(w.split(".")[-1] in ("Enum", "IntEnum", "Flag",
                                           "IntFlag", "StrEnum")
                      for w, _q in s.bases)
        fields = {}  # name -> type text or None
        for child in s.node.body:
            if isinstance(child, ast.AnnAssign) \
                    and isinstance(child.target, ast.Name):
                fields.setdefault(child.target.id,
                                  truncate(collapse(ast.unparse(child.annotation)), 60))
            elif isinstance(child, ast.Assign):
                for t in child.targets:
                    if isinstance(t, ast.Name):
                        if is_enum and not t.id.startswith("_"):
                            self.push("has-variant",
                                      f"{s.qualified} has variant {t.id}.",
                                      s.file, s)
                        else:
                            fields.setdefault(t.id, None)
        # self.x assignments in methods (fields of instances).
        for m in fi.symbols:
            if m.owner == s.qualified and m.kind == "method":
                for sub in ast.walk(m.node):
                    targets = []
                    if isinstance(sub, ast.Assign):
                        targets = sub.targets
                    elif isinstance(sub, ast.AnnAssign):
                        targets = [sub.target]
                    for t in targets:
                        if isinstance(t, ast.Attribute) \
                                and isinstance(t.value, ast.Name) \
                                and t.value.id == "self":
                            fields.setdefault(t.attr, None)
        for name in sorted(fields):
            ty = fields[name]
            stmt = (f"{s.qualified} has field {name} of type {ty}."
                    if ty else f"{s.qualified} has field {name}.")
            self.push("has-field", stmt, s.file, s)

    def _calls(self, fi, caller, attr_types):
        var_types = self.infer_types(fi, caller) \
            if self.receiver_inference else {}
        for sub in ast.walk(caller.node):
            if not isinstance(sub, ast.Call):
                continue
            self.call_sites += 1
            callee_q, rule = self.resolve_call(
                fi, caller, sub.func, var_types, attr_types)
            if callee_q:
                self.resolved_sites += 1
                self.rule_counts[rule] = self.rule_counts.get(rule, 0) + 1
                if callee_q != caller.qualified and \
                        (caller.qualified, callee_q) not in self.edge_seen:
                    self.edge_seen.add((caller.qualified, callee_q))
                    self.edges.append((caller.qualified, callee_q,
                                       caller.is_test, caller.file))
            else:
                self.unresolved_counts[rule] = \
                    self.unresolved_counts.get(rule, 0) + 1

    def stats(self):
        return {
            "files": len(self.fis),
            "lines": sum(len(fi.src.splitlines()) for fi in self.fis),
            "symbols": len(self.symbols),
            "facts": len(self.facts),
            "counts": dict(sorted(self.counts.items())),
            "call_sites": self.call_sites,
            "resolved_sites": self.resolved_sites,
            "resolved_rate": round(self.resolved_sites / self.call_sites, 4)
            if self.call_sites else 0,
            "call_edges": len(self.edges),
            "rules": dict(sorted(self.rule_counts.items(),
                                 key=lambda kv: -kv[1])),
            "unresolved": dict(sorted(self.unresolved_counts.items(),
                                      key=lambda kv: -kv[1])),
            "purpose_coverage": f"{sum(1 for s in self.symbols if s.doc)}"
                                f"/{len(self.symbols)}",
        }


def main(argv):
    root = Path(argv[1])
    out_dir = Path(argv[2])
    unique_method = "--no-unique-method" not in argv
    receiver = "--no-receiver-inference" not in argv
    mentions = "--no-mentions" not in argv
    relpaths = [a for a in argv[3:] if not a.startswith("--")]
    if not relpaths:
        relpaths = sorted(
            str(p.relative_to(root)) for p in root.rglob("*.py")
            if "__pycache__" not in p.parts)
    files = [(rel, (root / rel).read_text(errors="replace"))
             for rel in relpaths]
    atom = Atomizer(files, unique_method=unique_method,
                    receiver_inference=receiver,
                    mentions=mentions).run()
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "facts.tsv", "w") as f:
        for kind, title, statement, aliases in atom.facts:
            alias_str = ";".join(f"{s}={a}" for s, a in aliases)
            f.write(f"{kind}\t{title}\t{statement}\t{alias_str}\n")
    with open(out_dir / "units.jsonl", "w") as f:
        for s in atom.symbols:
            f.write(json.dumps({"file": s.file, "symbol": s.qualified,
                                "text": s.unit_text}) + "\n")
    with open(out_dir / "symbols.tsv", "w") as f:
        for s in atom.symbols:
            f.write(f"{s.qualified}\t{s.kind}\t{s.file}\t{s.line}\t{s.name}\n")
    with open(out_dir / "edges.tsv", "w") as f:
        for caller, callee, is_test, file in atom.edges:
            f.write(f"{caller}\t{callee}\t{int(is_test)}\t{file}\n")
    print(json.dumps(atom.stats(), indent=1))


if __name__ == "__main__":
    main(sys.argv)
