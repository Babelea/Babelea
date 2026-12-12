#!/usr/bin/env python3
"""Cycle 54 Python private-base member coverage (SPEC 12.54).

The atomizer skips private classes entirely (emit_class returns
on a leading underscore), so public members declared only on a
private base are absent from the patch: io.BytesIO.read
(_io._BufferedIOBase), argparse.ArgumentParser.add_argument
(argparse._ActionsContainer), ctypes.c_int.value
(_ctypes._SimpleCData), ipaddress.IPv4Network.hosts
(ipaddress._BaseNetwork). Alias registration (cycles 51/53)
cannot fix this: there is no declaring fact to alias.

This script augments the pre-inheritance patch
(out-python-stdlib-preinh51) with declaring facts for private
classes reachable as a base (directly, or through another
emitted private class) of an emitted public class: one class
kind fact (with its bases, so the cycle-53 transitive alias
walk can traverse it) plus kind/signature facts for its public
non-dunder members, subject `module._Private::member`,
wording mirroring python_atomize.py. No purpose facts.
Private-class resolution from a written base name: same-module
def, else the child's private counterpart module (io -> _io),
else a unique def of that name; ambiguous names are skipped
and counted, never guessed. The priced variant is then
cycle53_python_alias.py trans2 over the augmented patch
(SRC override), so child-owner alias registration is exactly
the adopted cycle-51/53 mechanism.
"""
import ast
import re
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "out-python-stdlib-preinh51" / "facts.tsv"
STUBS = HERE / "typeshed-src" / "stdlib"
OUT = Path(sys.argv[1])


def spaced_subject(subject: str) -> str:
    s = subject.replace("::", " ").replace(".", " ").replace("_", " ")
    return re.sub(r"\s+", " ", s).strip()


def signature(node) -> str:
    args = node.args
    parts = []
    pos = list(args.posonlyargs) + list(args.args)
    defaults = [None] * (len(pos) - len(args.defaults)) + list(args.defaults)
    pairs = list(zip(pos, defaults))
    dropped = bool(pairs and pairs[0][0].arg in ("self", "cls"))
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


def split_bases(text: str):
    parts, depth, cur = [], 0, ""
    for ch in text:
        if ch in "[(":
            depth += 1
        elif ch in "])":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    out = []
    for p in parts:
        p = re.sub(r"\[.*\]$", "", p.strip()).strip()
        if p:
            out.append(p)
    return out


def main() -> None:
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)

    # private class defs in typeshed, merged across version branches
    defs = {}  # (module, name) -> {title, bases, members:[nodes]}
    by_name = defaultdict(set)
    for path in sorted(STUBS.rglob("*.pyi")):
        if "@tests" in path.parts:
            continue
        rel = path.relative_to(STUBS)
        mod = ".".join(rel.with_suffix("").parts)
        if mod.endswith(".__init__"):
            mod = mod[: -len(".__init__")]
        try:
            tree = ast.parse(path.read_text())
        except SyntaxError:
            continue
        def top_level(body):
            for node in body:
                if isinstance(node, (ast.If, ast.Try)):
                    yield from top_level(node.body)
                    yield from top_level(node.orelse)
                    for h in getattr(node, "handlers", []):
                        yield from top_level(h.body)
                else:
                    yield node

        for node in top_level(tree.body):
            if not (isinstance(node, ast.ClassDef)
                    and node.name.startswith("_")
                    and not node.name.startswith("__")):
                continue
            key = (mod, node.name)
            ent = defs.setdefault(key, {"title": str(rel), "bases": [],
                                        "members": []})
            for b in node.bases:
                txt = ast.unparse(b)
                if txt not in ent["bases"]:
                    ent["bases"].append(txt)
            ent["members"].extend(node.body)
            by_name[node.name].add(key)

    def resolve(child_module: str, base: str):
        short = base.rsplit(".", 1)[-1]
        if not (short.startswith("_") and not short.startswith("__")):
            return None
        cands = by_name.get(short, set())
        if not cands:
            return None
        if (child_module, short) in cands:
            return (child_module, short)
        parts = child_module.split(".")
        priv = ".".join(parts[:-1] + ["_" + parts[-1]])
        if (priv, short) in cands:
            return (priv, short)
        if len(cands) == 1:
            return next(iter(cands))
        return "ambiguous"

    # BFS from public class bases in the patch
    queue = []
    for _kind, _title, stmt, _alias in rows:
        m = re.match(r"^(\S+) is a class inheriting from (.+)\.$", stmt)
        if not m:
            continue
        child_module = m.group(1).split("::", 1)[0]
        for base in split_bases(m.group(2)):
            queue.append((child_module, base))
    emitted = {}
    ambiguous = unresolved = 0
    while queue:
        child_module, base = queue.pop()
        key = resolve(child_module, base)
        if key is None:
            continue
        if key == "ambiguous":
            ambiguous += 1
            continue
        if key in emitted:
            continue
        emitted[key] = defs[key]
        for b in defs[key]["bases"]:
            queue.append((key[0], b))

    privmod = {k for k in emitted
               if any(p.startswith("_") for p in k[0].split("."))}
    for k in privmod:
        del emitted[k]
    print(f"private-module classes skipped {len(privmod)} "
          f"({', '.join(f'{m}.{n}' for m, n in sorted(privmod))})")
    new_rows = []
    seen = {(r[0], r[2]) for r in rows}
    member_subjects = 0
    for (mod, name), ent in sorted(emitted.items()):
        title = ent["title"]
        class_subject = f"{mod}::{name}"
        base_txt = (f" inheriting from {', '.join(ent['bases'])}"
                    if ent["bases"] else "")
        cand = [("kind", title,
                 f"{class_subject} is a class{base_txt}.", class_subject)]
        members = set()
        for item in ent["members"]:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if item.name.startswith("_"):
                    continue
                subject = f"{mod}.{name}::{item.name}"
                members.add(item.name)
                decs = [d.id if isinstance(d, ast.Name)
                        else d.attr if isinstance(d, ast.Attribute)
                        else "" for d in item.decorator_list]
                kind_word = "property" if "property" in decs else \
                    f"method of the {name} class"
                if "classmethod" in decs:
                    kind_word = "class " + kind_word
                if "staticmethod" in decs:
                    kind_word = "static " + kind_word
                if isinstance(item, ast.AsyncFunctionDef):
                    kind_word = "async " + kind_word
                cand.append(("kind", title,
                             f"{subject} is a {kind_word}.", subject))
                cand.append(("signature", title,
                             f"{subject} signature: "
                             f"{item.name}{signature(item)}.", subject))
            elif isinstance(item, ast.AnnAssign) \
                    and isinstance(item.target, ast.Name) \
                    and not item.target.id.startswith("_"):
                subject = f"{mod}.{name}::{item.target.id}"
                members.add(item.target.id)
                ann = f" of type {ast.unparse(item.annotation)}" \
                    if item.annotation is not None else ""
                cand.append(("kind", title,
                             f"{subject} is a variable{ann}.", subject))
        member_subjects += len(members)
        for kind, t, stmt, subject in cand:
            if (kind, stmt) in seen:
                continue
            seen.add((kind, stmt))
            # No spaced alias for the private declaring subject:
            # it is never written, and its spaced tokens (text /
            # io / base) displaced an in-set symptom pack in
            # pricing (17/24 -> 16/24, restored by blanking).
            # Written child-owner forms come from the cycle-53
            # alias registration over this augmented patch.
            new_rows.append([kind, t, stmt, ""])

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in rows + new_rows))
    print(f"private classes emitted {len(emitted)} "
          f"({', '.join(f'{m}.{n}' for m, n in sorted(emitted))})")
    print(f"member subjects {member_subjects}, new facts {len(new_rows)}, "
          f"total {len(rows) + len(new_rows)} "
          f"(was {len(rows)}); ambiguous base edges skipped {ambiguous}")


if __name__ == "__main__":
    main()
