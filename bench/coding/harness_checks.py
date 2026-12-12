"""Deterministic harness checks for the coding bench (cycle 9,
SPEC §12.9).

Constant preservation: a fix task's intended solution is fully
determined by the broken code's constants plus the spec facts in
the pack, so a numeric literal in the generated code that appears
in none of {broken code, task description, pack} is an invention
— measured cycle 8: rounds=43 / 41 invented to satisfy an
odd-rounds constraint instead of swapping the broken code's
(42, 5) roles. The check is mechanical (AST literals vs a
regex-extracted allowed set); it never consults a model and it
does not judge which constant is right, only that a new one
appeared.

Scope rules, both general:
- Subscript/slice literals are exempt: an index encodes position
  ("the second element" -> [1], "the first" -> [0]), which the
  spec source often states in words, not digits. Call arguments,
  assignments, arithmetic and comparisons are checked — those are
  the spec-bearing positions.
- Magnitudes are compared: the allowed set is extracted from
  text, where "-5" and "5" are the same token shape, and a sign
  flip preserves the constant's identity for this check's
  purpose. Booleans are not numeric constants here.

Known escape, measured: an invented 0 passes when the pack
states a range containing 0 ("from 0 to 255") — the allowed set
is deliberately the union the task defines, so seed=0 inventions
are not flagged (fix2-checksum-swap stage 1). The check catches
inventions outside every stated range, which is the observed
43/41 shape.

On a first flag, the harness adds CONSTANT_NOTE to the next
fresh prompt. The note names no invented value and contains
none of the reader's code, so the fresh-rewrite form (no
anchoring on the reader's misreading) is preserved; it is gated
on the mechanical flag, not given unconditionally.

Measured cycle 9: the generic note alone did not stop the
invention (rounds=43 repeated verbatim at stage 2, and a
bias=0 invention with the preserved constant parked in an
unused variable). A second consecutive flag therefore escalates
to `constant_note_escalated`: it names the invented constants
as forbidden and lists the given constants (broken code + task)
to preserve, with the general repair rule — satisfy argument
constraints by assigning the given constants to the correct
arguments. Naming the invention is negative anchoring, accepted
only at escalation, after the fresh form has had its chance.
"""
import ast
import re

CONSTANT_NOTE = (
    "Constant check: a previous attempt introduced a numeric "
    "constant that appears in neither the task, the broken code, "
    "nor the library notes. Preserve the numeric constants given "
    "in the task and broken code exactly; do not invent new "
    "numeric constants."
)

_NUMBER_RE = re.compile(r"0[xX][0-9a-fA-F]+|\d+(?:\.\d+)?")


def _fmt_numbers(values):
    return ", ".join(str(int(v)) if float(v).is_integer() else str(v)
                     for v in values)


def constant_note_escalated(invented, given):
    """Second-flag note: name the invention, list what to keep."""
    return (
        "Constant check: a previous attempt used numeric "
        f"constant(s) {_fmt_numbers(invented)}, which appear in "
        "neither the task, the broken code, nor the library "
        f"notes. Do not use {_fmt_numbers(invented)}. The given "
        f"numeric constants are {_fmt_numbers(given)}. Preserve "
        "them exactly: satisfy each argument's constraint by "
        "assigning the given constants to the correct arguments, "
        "not by changing a constant's value or adding new ones."
    )


def text_numbers(text):
    """Numeric values mentioned in a text (magnitudes)."""
    out = set()
    for m in _NUMBER_RE.finditer(text or ""):
        tok = m.group(0)
        if tok.lower().startswith("0x"):
            out.add(int(tok, 16))
        elif "." in tok:
            out.add(float(tok))
        else:
            out.add(int(tok))
    return out


def code_numbers(code):
    """Numeric literals in generated code, subscript/slice
    positions exempt (see module docstring). Unparseable code
    yields no literals — the execution judge already fails it,
    and the check must not invent a flag from a parse error."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return set()
    exempt = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript):
            for sub in ast.walk(node.slice):
                exempt.add(id(sub))
    out = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant)
                and isinstance(node.value, (int, float))
                and not isinstance(node.value, bool)
                and id(node) not in exempt):
            out.add(abs(node.value))
    return out


def invented_constants(code, spec_texts, pack_text):
    """Sorted numeric literals in `code` absent from the spec
    texts (broken code + task description) and the pack."""
    allowed = set()
    for text in spec_texts:
        allowed |= text_numbers(text)
    allowed |= text_numbers(pack_text)
    return sorted(code_numbers(code) - allowed)


def _self_test():
    # The measured invention shape: 43 against broken (42, 5).
    assert invented_constants(
        "def solve(data):\n    return quorvex.qv_checksum(data, 43, 5)",
        ["return quorvex.qv_checksum(data, 42, 5)"],
        "qv_checksum returns an integer from zero up to 996 and "
        "every data value must be a byte from 0 to 255.",
    ) == [43]
    # Role swap of the broken constants: no flag.
    assert invented_constants(
        "def solve(data):\n    return quorvex.qv_checksum(data, 5, 42)",
        ["return quorvex.qv_checksum(data, 42, 5)"], "") == []
    # Index literals are structural, not spec constants.
    assert invented_constants(
        "def solve(records):\n    return records[0][1]",
        ["take the second element of every ranked record"], "") == []
    # Hex invention (multi-read's state & 0xFFF shape).
    assert invented_constants(
        "def solve(values):\n    return state & 0xFFF",
        ["return the 12 bit reading of the final state"], "") == [4095]
    # Known escape: 0 inside a pack-stated range is allowed.
    assert invented_constants(
        "def solve(data):\n    return quorvex.qv_checksum(data, 23, 0)",
        ["return quorvex.qv_checksum(data, 23, 7)"],
        "every data value must be a byte from 0 to 255") == []
    # Unparseable code: no flag.
    assert invented_constants("def solve(:", [], "") == []
    note = constant_note_escalated([43], [5, 42])
    assert "43" in note and "5, 42" in note
    print("harness_checks self-test OK")




# ------------------------------------------------------------------
# Cycle 10 (SPEC §12.10): literal/shape preservation — the other
# half of the constant check, plus argument-shape verification.
#
# Measured shapes this catches, all "evidence present, misapplied":
# keep=True / nearest=True (boolean where a string value or no such
# argument is described), an invented string value or keyword name,
# and a single scalar passed where the pack describes a list /
# packet / sequence argument (multi-seal sealing ranked[0][1]).
# The pack-composition variant was measured first and rejected
# (run_cycle10_packvariant.py: multi 3/5 vs 4/5 — seal unchanged,
# window flipped to keep=True), so the check lives in the harness,
# gated on a failed attempt exactly like the constant check: a
# flag can only add a note / one extra fresh retry to an attempt
# that already failed; passing attempts' prompts never change.
#
# Everything is derived mechanically from the pack text and the
# spec texts (broken code + task), no per-task rules:
# - signatures: `name(p1, p2, ...)` facts in the pack;
# - collection parameters: a signature fact whose description
#   mentions a list/packet/sequence/records — the parameters named
#   like collections (packet/data/seq/items/...), both leading
#   parameters for "two lists", else the first parameter;
# - scalar parameters: a signature fact describing "one value";
# - string-enum parameters: "The X argument of f must be the
#   string a or the string b" facts;
# - boolean parameters: "X is True/False" / "X set to True/False"
#   in pack or spec texts;
# - return shapes: "f returns ..." facts, and solve()'s return
#   shape against the task request's return clause ("return
#   only the tag" is one value; "return the list of windows" a
#   collection) — this catches the per-element aggregation
#   shape (seal each element, return a list of tags) that the
#   argument check alone passes once the packet is a list.
# Argument shape is a small AST dataflow: literals, arithmetic and
# double subscripts (x[i][j]) and subscripts of a loop element
# (for r in rows: r[1]) are scalar-shaped; list/tuple/comprehension
# constructions and slices are collection-shaped; names inherit
# their single assignment's shape; anything else is unknown and
# never flagged.
#
# Literal preservation mirrors the numeric rule: a string literal
# in a library-call argument must appear in the spec texts, with
# one enum refinement — if the pack states an enum for that
# parameter and the spec texts mention none of its values, any
# enum value is allowed (the pack is then the determining
# evidence); if the spec texts mention enum value(s), only those
# are preserved values (amber where the broken code says velvet
# is an invention). A boolean literal is allowed only for a
# boolean-described parameter. A keyword name must be a parameter
# of the signature fact in the pack.
#
# Audit (audit_cycle10.py): 140 unique recorded attempts across
# cycles 0/1/2/8/9 + fix extension, checked against the full
# spec corpus as pack (a superset of any real pack): 0/69
# passing attempts flagged, 15/71 failing flagged (shape 6,
# bool 4, return-shape 2, kwarg 2, string 3, enum 1; kinds
# overlap). On the
# cycle-9 lineage with real packs: 0/28 passing, 1/7 failing
# (multi-seal; the other failures are constant-flagged). Both
# pack-variant failures are flagged against their reordered
# packs. Missing signature/enum facts in a real pack are
# escapes, not false flags.
# ------------------------------------------------------------------

_SIG_RE = re.compile(r"\b([a-z]+_[a-z_]+)\(([^)]*)\)")
_COLLECTION_NAMES = {"packet", "data", "seq", "sealed", "items",
                     "records", "values", "left", "right"}


def _signatures(text):
    out = {}
    for m in _SIG_RE.finditer(text or ""):
        params = [p.strip() for p in m.group(2).split(",") if p.strip()]
        if params and all(re.fullmatch(r"[a-z_]+", p) for p in params):
            out.setdefault(m.group(1), params)
    return out


def _collection_params(text):
    out = {}
    for line in (text or "").splitlines():
        m = _SIG_RE.search(line)
        if not m:
            continue
        fn = m.group(1)
        params = [p.strip() for p in m.group(2).split(",")]
        desc = line[m.end():]
        if re.search(r"\btwo lists\b", desc):
            out[fn] = params[:2]
        elif re.search(r"\b(lists?|packet|sequence|records)\b", desc):
            coll = [p for p in params if p in _COLLECTION_NAMES]
            out[fn] = coll or params[:1]
    return out


def _scalar_params(text):
    out = {}
    for line in (text or "").splitlines():
        m = _SIG_RE.search(line)
        if not m:
            continue
        desc = line[m.end():]
        if re.search(r"\bone (integer )?value\b|\bclamps a value\b",
                     desc):
            params = [p.strip() for p in m.group(2).split(",")]
            cand = [p for p in params if p == "value"]
            if cand:
                out[m.group(1)] = cand
    return out


def _enum_params(text):
    out = {}
    for line in (text or "").splitlines():
        m = re.search(r"The (\w+) argument of (\w+) must be (.+)",
                      line)
        if m and "string" in m.group(3):
            body = re.split(r"\bor \w+ raises\b", m.group(3))[0]
            stop = {"the", "string", "strings", "one", "of", "or"}
            out[(m.group(2), m.group(1))] = {
                w for w in re.findall(r"\b[a-z]+\b", body)
                if w not in stop}
    return out


def _bool_params(text):
    return {m.group(1) for m in re.finditer(
        r"\b([a-z_]+) (?:is|set to) (?:True|False)\b", text or "")}


def _return_shapes(text):
    out = {}
    for line in (text or "").splitlines():
        m = re.match(r"([a-z]+_[a-z_]+) returns (.+)", line)
        if m:
            out[m.group(1)] = ("pair"
                               if re.search(r"\bpair\b", m.group(2))
                               else "collection"
                               if re.search(r"\blist\b", m.group(2))
                               else "scalar")
    return out


def _shape_of(node, env, ret_shapes):
    if isinstance(node, ast.Constant):
        return "scalar"
    if isinstance(node, (ast.List, ast.Tuple, ast.ListComp,
                         ast.SetComp, ast.DictComp,
                         ast.GeneratorExp)):
        return "collection"
    if isinstance(node, (ast.BinOp, ast.UnaryOp, ast.BoolOp)):
        return "scalar"
    if isinstance(node, ast.Subscript):
        if isinstance(node.slice, ast.Slice):
            return "collection"
        if isinstance(node.value, ast.Subscript):
            return "scalar"
        if (isinstance(node.value, ast.Name)
                and env.get(node.value.id) == "element"):
            return "scalar"
        return "unknown"
    if isinstance(node, ast.Name):
        shape = env.get(node.id, "unknown")
        return "unknown" if shape == "element" else shape
    if isinstance(node, ast.Call):
        fn = (node.func.attr if isinstance(node.func, ast.Attribute)
              else getattr(node.func, "id", ""))
        if fn in ("list", "tuple", "sorted"):
            return "collection"
        if fn in ("len", "ord", "int", "float", "str", "bool"):
            return "scalar"
        return ret_shapes.get(fn, "unknown")
    if isinstance(node, ast.IfExp):
        a = _shape_of(node.body, env, ret_shapes)
        b = _shape_of(node.orelse, env, ret_shapes)
        return a if a == b else "unknown"
    return "unknown"


def _env_of(tree, ret_shapes):
    """Name -> shape from assignments and loop targets, in source
    order. A loop/comprehension target over anything is an
    'element' (its subscripts are scalar-shaped)."""
    env = {}

    def visit(node):
        for child in ast.iter_child_nodes(node):
            if (isinstance(child, ast.Assign)
                    and len(child.targets) == 1
                    and isinstance(child.targets[0], ast.Name)):
                env[child.targets[0].id] = _shape_of(
                    child.value, env, ret_shapes)
            if isinstance(child, (ast.For, ast.comprehension)):
                tgt = child.target
                if isinstance(tgt, ast.Name):
                    env[tgt.id] = "element"
            visit(child)

    visit(tree)
    return env


def _module_aliases(tree):
    aliases = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                aliases.add(a.asname or a.name.split(".")[0])
    return aliases


def _expected_return_shape(text):
    """Expected solve() return shape from the applicable task
    request's return clause, or None. "return only the tag" /
    "return the cipher" -> scalar; "return the list of windows"
    / "return the windows" -> collection; "return it" / "return
    the result" / no return clause (fix tasks) -> unknown."""
    clauses = re.findall(r"return ([^.;]+)", (text or "").lower())
    if not clauses:
        return None
    words = re.findall(r"[a-z]+", clauses[-1])
    if not words or words[0] in ("it", "the") and len(words) == 1:
        return None
    if words[0] == "it":
        return None
    # Head noun phrase only: stop at "of" ("return the checksum
    # of the cipher byte values" returns a scalar).
    head = []
    for w in words:
        if w == "of":
            break
        head.append(w)
    if "pair" in head:
        return "pair"
    nouns = [w for w in head if w not in ("only", "the", "a", "an")]
    if not nouns or nouns[-1] in ("result", "it"):
        return None
    if any(w in ("list", "windows", "records", "items", "values")
           for w in nouns):
        return "collection"
    if nouns[-1].endswith("s"):
        return "collection"
    return "scalar"


def _return_shapes_of_code(tree, env, ret_shapes):
    shapes = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "solve":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) and sub.value is not None:
                    shape = _shape_of(sub.value, env, ret_shapes)
                    if shape in ("scalar", "collection", "pair"):
                        shapes.add(shape)
    return shapes


# ------------------------------------------------------------------
# Cycle 13 (SPEC §12.13): return-element shape + rival-name flag.
#
# Return-element shape: the cycle-12 residual (rank-seal-list)
# returned a collection, as asked, whose elements were seal
# pairs where the task asks for a sealed *byte* list — one level
# below the return-shape check. The expected element shape is
# derived mechanically from the return clause ("list of X",
# "<scalar noun> list", a plural head noun) mapped through a
# small noun-shape table; anything unmapped is unknown and never
# flagged. The actual element shape is a dataflow over the
# returned expression: comprehension/list element shapes,
# append/extend accumulation, tuple-unpacking and constant
# indexing of a pair-returning call whose components the pack
# describes ("returns a pair of the sealed byte list and an
# integer tag" -> (collection of scalars, scalar)), and
# collection-returning calls whose pack fact describes their
# elements ("returns a list of lists"). Unknown elements never
# flag, and one correctly-shaped return among several suppresses
# the flag (the return-shape check's leniency).
#
# Rival-name flag: a module-qualified call to a name the pack
# supplied for a *different* library (sunder_dedup called as
# quorvex.sunder_dedup) is known, so unknown-fn cannot catch it.
# The established naming is derived mechanically: a naming-
# convention fact in the pack/spec ("Every quorvex function
# name starts with the prefix qv_") when present, else the
# dominant name prefix among distinct structured names in
# pack+spec (at least 3 distinct names and at least 3x the
# runner-up prefix). A known name whose prefix is not
# established but whose suffix is shared with an established
# name (sunder_dedup against qv_dedup) is a rival; calling it
# on the target module in a single-library-import context (or
# importing it from the target module) flags. A deliberate
# import of another library is not flagged by the dominant
# route. This is defence in depth behind the cycle-12 pack-side
# rival exclusion, for ordinary-packed distractor names.
# ------------------------------------------------------------------

_ELEMENT_SCALAR_NOUNS = {"byte", "bytes", "value", "values",
                         "integer", "integers", "character",
                         "characters", "tag", "tags", "number",
                         "numbers"}
_ELEMENT_COLLECTION_NOUNS = {"window", "windows", "record",
                             "records", "list", "lists",
                             "packet", "packets", "sequence",
                             "sequences"}
_ELEMENT_PAIR_NOUNS = {"pair", "pairs"}


def _noun_shape(word):
    if word in _ELEMENT_SCALAR_NOUNS:
        return "scalar"
    if word in _ELEMENT_COLLECTION_NOUNS:
        return "collection"
    if word in _ELEMENT_PAIR_NOUNS:
        return "pair"
    return None


def _expected_element_shape(text):
    """Expected element shape of a collection return, from the
    return clause, or None (unknown / not a collection)."""
    if _expected_return_shape(text) != "collection":
        return None
    clauses = re.findall(r"return ([^.;]+)", (text or "").lower())
    if not clauses:
        return None
    words = re.findall(r"[a-z]+", clauses[-1])
    if "list" in words:
        i = words.index("list")
        if i + 1 < len(words) and words[i + 1] == "of":
            # The element phrase ends at the next "of": in
            # "the list of the last element of every window"
            # the elements are elements, not windows — taking
            # the second phrase's noun false-flagged a passing
            # fresh attempt (cycle 14). No mapped noun in the
            # element phrase is unknown, never a flag.
            for w in words[i + 2:]:
                if w == "of":
                    break
                shape = _noun_shape(w)
                if shape:
                    return shape
            return None
        if i > 0:
            # "the sealed byte list": the noun before "list"
            # names the element; an adjective ("merged list")
            # does not.
            return _noun_shape(words[i - 1])
        return None
    head = []
    for w in words:
        if w == "of":
            break
        head.append(w)
    nouns = [w for w in head if w not in ("only", "the", "a", "an")]
    return _noun_shape(nouns[-1]) if nouns else None


def _phrase_shape(phrase):
    """(shape, element_shape) for a return-description phrase
    such as "the sealed byte list" or "an integer tag"."""
    words = re.findall(r"[a-z]+", phrase.lower())
    if any(w in ("list", "lists", "packet", "sequence")
           for w in words):
        elem = None
        for w in words:
            if w in ("byte", "bytes", "value", "values"):
                elem = "scalar"
            elif w in ("windows", "records", "lists"):
                elem = "collection"
        return ("collection", elem or "unknown")
    return ("scalar", "unknown")


def _return_components(text):
    """fn -> (shape, element_shape, components|None) from
    "fn returns ..." pack facts. Components is the pair's
    [(shape, element), (shape, element)] when described."""
    out = {}
    for line in (text or "").splitlines():
        m = re.match(r"([a-z]+_[a-z_]+) returns (.+)", line)
        if not m:
            continue
        body = m.group(2)
        pair = re.search(r"\bpair of (.+?) and (.+?)(?:\.|$)",
                         body)
        if pair:
            comps = [_phrase_shape(pair.group(1)),
                     _phrase_shape(pair.group(2))]
            out[m.group(1)] = ("pair", "unknown", comps)
        elif re.search(r"\blist of (lists|windows|records)\b",
                       body):
            out[m.group(1)] = ("collection", "collection", None)
        else:
            shape, elem = _phrase_shape(body)
            out[m.group(1)] = (shape, elem, None)
    return out


def _shape2_of(node, env, ret_comp):
    """(shape, element_shape, components) dataflow; shape in
    scalar/collection/pair/element/unknown, element_shape in
    scalar/collection/pair/unknown."""
    unknown = ("unknown", "unknown", None)
    if isinstance(node, ast.Constant):
        return ("scalar", "unknown", None)
    if isinstance(node, (ast.List, ast.Tuple)):
        elems = {_shape2_of(e, env, ret_comp)[0]
                 for e in node.elts
                 if not isinstance(e, ast.Starred)}
        elem = elems.pop() if len(elems) == 1 else "unknown"
        if isinstance(node, ast.Tuple) and len(node.elts) == 2:
            comps = [_shape2_of(e, env, ret_comp)[:2]
                     for e in node.elts]
            return ("pair", "unknown", comps)
        return ("collection", elem, None)
    if isinstance(node, (ast.ListComp, ast.SetComp,
                         ast.GeneratorExp)):
        return ("collection",
                _shape2_of(node.elt, env, ret_comp)[0], None)
    if isinstance(node, ast.DictComp):
        return ("collection", "unknown", None)
    if isinstance(node, ast.BinOp):
        a = _shape2_of(node.left, env, ret_comp)
        b = _shape2_of(node.right, env, ret_comp)
        if isinstance(node.op, ast.Add) and \
                "collection" in (a[0], b[0]):
            elem = a[1] if a[1] == b[1] else "unknown"
            return ("collection", elem, None)
        return ("scalar", "unknown", None)
    if isinstance(node, (ast.UnaryOp, ast.BoolOp)):
        return ("scalar", "unknown", None)
    if isinstance(node, ast.Subscript):
        base = _shape2_of(node.value, env, ret_comp)
        if isinstance(node.slice, ast.Slice):
            return ("collection", base[1], None)
        if base[0] == "pair" and base[2] \
                and isinstance(node.slice, ast.Constant) \
                and node.slice.value in (0, 1):
            shape, elem = base[2][node.slice.value]
            return (shape, elem, None)
        if isinstance(node.value, ast.Subscript):
            return ("scalar", "unknown", None)
        if base[0] == "element":
            return ("scalar", "unknown", None)
        if base[0] == "collection" and base[1] != "unknown":
            return (base[1], "unknown", None)
        return unknown
    if isinstance(node, ast.Name):
        return env.get(node.id, unknown)
    if isinstance(node, ast.Call):
        fn = (node.func.attr if isinstance(node.func, ast.Attribute)
              else getattr(node.func, "id", ""))
        if fn in ("list", "tuple", "sorted") and node.args:
            inner = _shape2_of(node.args[0], env, ret_comp)
            return ("collection", inner[1], None)
        if fn in ("len", "ord", "int", "float", "str", "bool"):
            return ("scalar", "unknown", None)
        if fn == "join":
            return ("scalar", "unknown", None)
        if fn in ret_comp:
            return ret_comp[fn]
        return unknown
    if isinstance(node, ast.IfExp):
        a = _shape2_of(node.body, env, ret_comp)
        b = _shape2_of(node.orelse, env, ret_comp)
        return a if a[:2] == b[:2] else unknown
    return unknown


def _env2_of(tree, ret_comp):
    """Name -> (shape, element, components), merging
    conflicting assignments to unknown. Append/extend
    accumulation sets the element shape of a collection name."""
    env = {}

    def merge(name, value):
        old = env.get(name)
        if old is None:
            env[name] = value
        elif old[:2] != value[:2]:
            # A collection built by appends keeps its element
            # shape over the empty-list initialisation.
            if old[0] == "collection" and value[0] == "collection":
                elem = old[1] if old[1] != "unknown" else value[1]
                if old[1] != "unknown" and value[1] != "unknown" \
                        and old[1] != value[1]:
                    elem = "unknown"
                env[name] = ("collection", elem, None)
            else:
                env[name] = ("unknown", "unknown", None)

    def visit(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Assign) \
                    and len(child.targets) == 1:
                tgt = child.targets[0]
                if isinstance(tgt, ast.Name):
                    merge(tgt.id,
                          _shape2_of(child.value, env, ret_comp))
                elif isinstance(tgt, (ast.Tuple, ast.List)):
                    value = _shape2_of(child.value, env, ret_comp)
                    for i, elt in enumerate(tgt.elts):
                        if isinstance(elt, ast.Name):
                            if value[0] == "pair" and value[2] \
                                    and i < len(value[2]):
                                shape, elem = value[2][i]
                                merge(elt.id, (shape, elem, None))
                            else:
                                merge(elt.id,
                                      ("unknown", "unknown", None))
            if isinstance(child, ast.AugAssign) \
                    and isinstance(child.target, ast.Name) \
                    and isinstance(child.op, ast.Add):
                merge(child.target.id,
                      _shape2_of(child.value, env, ret_comp))
            if isinstance(child, (ast.For, ast.comprehension)):
                if isinstance(child.target, ast.Name):
                    env[child.target.id] = ("element", "unknown",
                                            None)
            if isinstance(child, ast.Call) \
                    and isinstance(child.func, ast.Attribute) \
                    and isinstance(child.func.value, ast.Name) \
                    and child.args:
                name = child.func.value.id
                if child.func.attr == "append":
                    elem = _shape2_of(child.args[0], env,
                                      ret_comp)[0]
                    merge(name, ("collection", elem, None))
                elif child.func.attr == "extend":
                    elem = _shape2_of(child.args[0], env,
                                      ret_comp)[1]
                    merge(name, ("collection", elem, None))
            visit(child)

    visit(tree)
    return env


def _return_element_shapes(tree, env, ret_comp):
    shapes = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "solve":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) \
                        and sub.value is not None:
                    shape, elem, _ = _shape2_of(sub.value, env,
                                                ret_comp)
                    if shape == "collection" \
                            and elem in ("scalar", "collection",
                                         "pair"):
                        shapes.add(elem)
    return shapes


def _rival_flags(tree, spec_text, pack_text):
    known = set(re.findall(r"[a-z]+_[a-z_]+",
                           (pack_text or "") + "\n" + spec_text))
    convention = re.search(
        r"[Ee]very (\w+) function name starts with the prefix "
        r"(\w+_)", (pack_text or "") + "\n" + spec_text)
    library = None
    if convention:
        library = convention.group(1)
        established = {convention.group(2).rstrip("_")}
    else:
        by_prefix = {}
        for name in known:
            by_prefix.setdefault(name.split("_", 1)[0],
                                 set()).add(name)
        ranked = sorted(by_prefix.items(),
                        key=lambda kv: -len(kv[1]))
        if not ranked or len(ranked[0][1]) < 3 or (
                len(ranked) > 1
                and len(ranked[0][1]) < 3 * len(ranked[1][1])):
            return []
        established = {ranked[0][0]}
    suffixes = {name.split("_", 1)[1] for name in known
                if name.split("_", 1)[0] in established}

    def is_rival(fn):
        if fn not in known or "_" not in fn:
            return False
        prefix, suffix = fn.split("_", 1)
        return prefix not in established and suffix in suffixes

    # Imported modules: alias -> module base name.
    modules = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                modules[a.asname or a.name.split(".")[0]] = \
                    a.name.split(".")[0]
    flags = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                if is_rival(a.name) and (
                        library is None
                        or node.module.split(".")[0] == library):
                    flags.append(a.name)
        if not isinstance(node, ast.Call) \
                or not isinstance(node.func, ast.Attribute) \
                or not isinstance(node.func.value, ast.Name):
            continue
        fn = node.func.attr
        if not is_rival(fn):
            continue
        module = modules.get(node.func.value.id)
        if module is None:
            continue
        if library is not None:
            if module != library:
                continue
        elif len(set(modules.values())) != 1:
            # Dominant route: only a single-library context
            # makes a rival name on that module a misattribution
            # rather than a deliberate second library.
            continue
        flags.append(fn)
    out = []
    for fn in flags:
        prefix, suffix = fn.split("_", 1)
        est = sorted(established)[0]
        out.append({
            "kind": "rival-fn", "fn": fn, "param": None,
            "detail": f"{fn} belongs to a different library "
                      f"than the {est}_{suffix} the notes "
                      f"describe for this task; use only the "
                      f"target library's functions"})
    return out


def _only_component_list(text):
    """True when the return clause selects one component list:
    "return only the sealed byte list" (singular list). A plural
    element clause ("return only the quantized values") does
    not select a component and returns False."""
    clauses = re.findall(r"return ([^.;]+)", (text or "").lower())
    if not clauses:
        return False
    words = re.findall(r"[a-z]+", clauses[-1])
    return "only" in words and "list" in words


def _returns_whole_call_elements(tree, known_fns):
    """True when a returned collection is accumulated from whole
    library-call results: appended call results (or names
    assigned from one call, not unpacked/indexed), a
    comprehension of calls, or a list literal of calls."""
    assigned_call = {}
    appends = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) \
                and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            assigned_call[node.targets[0].id] = \
                _is_known_call(node.value, known_fns)
        if isinstance(node, ast.Call) \
                and isinstance(node.func, ast.Attribute) \
                and node.func.attr in ("append", "extend") \
                and isinstance(node.func.value, ast.Name) \
                and node.args:
            appends.setdefault(node.func.value.id,
                               []).append(node.args[0])

    def whole(node):
        if _is_known_call(node, known_fns):
            return True
        return isinstance(node, ast.Name) \
            and assigned_call.get(node.id, False)

    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) \
                or node.name != "solve":
            continue
        for sub in ast.walk(node):
            if not isinstance(sub, ast.Return) \
                    or sub.value is None:
                continue
            value = sub.value
            if isinstance(value, (ast.ListComp, ast.SetComp,
                                  ast.GeneratorExp)) \
                    and whole(value.elt):
                return True
            if isinstance(value, (ast.List, ast.Tuple)) \
                    and value.elts \
                    and all(whole(e) for e in value.elts):
                return True
            if isinstance(value, ast.Name) \
                    and any(whole(a)
                            for a in appends.get(value.id, [])):
                return True
    return False


def _only_component(text):
    """True when the return clause selects one named component:
    "return only the sealed byte list", "return only the tag".
    A plural head ("only the quantized values") selects no
    component of a single result."""
    clauses = re.findall(r"return ([^.;]+)", (text or "").lower())
    if not clauses:
        return False
    words = re.findall(r"[a-z]+", clauses[-1])
    if "only" not in words:
        return False
    nouns = [w for w in words if w not in ("only", "the", "a", "an")]
    return bool(nouns) and not nouns[-1].endswith("s")


def _returns_whole_call(tree, known_fns):
    """True when solve returns a whole library-call result
    directly or through a name assigned from one call (not
    unpacked or indexed)."""
    assigned_call = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) \
                and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            assigned_call[node.targets[0].id] = \
                _is_known_call(node.value, known_fns)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "solve":
            for sub in ast.walk(node):
                if isinstance(sub, ast.Return) \
                        and sub.value is not None:
                    if _is_known_call(sub.value, known_fns):
                        return True
                    if isinstance(sub.value, ast.Name) \
                            and assigned_call.get(sub.value.id):
                        return True
    return False


def _is_known_call(node, known_fns):
    if not isinstance(node, ast.Call):
        return False
    fn = (node.func.attr if isinstance(node.func, ast.Attribute)
          else getattr(node.func, "id", ""))
    return fn in known_fns


def literal_shape_flags(code, spec_texts, pack_text,
                        return_text=None):
    """Flags for invented literals / argument names and for
    argument shapes contradicting the pack's signature facts.
    Each flag: {kind, fn, param, detail}. Unparseable code yields
    no flags (the execution judge already fails it)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    sigs = _signatures(pack_text)
    coll = _collection_params(pack_text)
    scal = _scalar_params(pack_text)
    enums = _enum_params(pack_text)
    ret_shapes = _return_shapes(pack_text)
    spec_text = "\n".join(spec_texts)
    bools = _bool_params(spec_text + "\n" + (pack_text or ""))
    allowed_words = set(re.findall(r"[a-z]+", spec_text.lower()))
    env = _env_of(tree, ret_shapes)
    aliases = _module_aliases(tree)
    # Cycle 11: function names the evidence actually names
    # (signatures in pack or spec texts). A module-qualified
    # call to anything else (quorvex.merge for qv_merge, after
    # a repack dropped the signature fact) is an invention.
    known_fns = set(re.findall(r"[a-z]+_[a-z_]+",
                               (pack_text or "") + "\n" + spec_text))
    flags = []
    # A bare library call discards a described return value
    # (sealing, then inventing the tag by another call).
    for node in ast.walk(tree):
        if (isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and isinstance(node.value.func.value, ast.Name)
                and node.value.func.value.id in aliases
                and node.value.func.attr in known_fns):
            flags.append({
                "kind": "discarded", "fn": node.value.func.attr,
                "param": None,
                "detail": f"the result of {node.value.func.attr} "
                          f"was discarded; the notes describe "
                          f"it returning a value the task needs"})
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Attribute):
            # Library call: module-qualified, or a name the pack
            # gives a signature for. Other attribute calls
            # (list.append, str.join, ...) are not checked.
            if (not isinstance(node.func.value, ast.Name)
                    or (node.func.value.id not in aliases
                        and node.func.attr not in sigs)):
                continue
            fn = node.func.attr
        elif isinstance(node.func, ast.Name) and node.func.id in sigs:
            fn = node.func.id
        else:
            continue
        if (isinstance(node.func, ast.Attribute)
                and fn not in known_fns and not fn[:1].isupper()):
            flags.append({"kind": "unknown-fn", "fn": fn,
                          "param": None,
                          "detail": f"{fn} is not a function name "
                                    f"in the task, the broken "
                                    f"code, or the library notes"})
        params = sigs.get(fn, [])
        args = [(params[i] if i < len(params) else None, a)
                for i, a in enumerate(node.args)]
        args += [(k.arg, k.value) for k in node.keywords if k.arg]
        for pname, arg in args:
            if pname is not None and params and pname not in params:
                flags.append({"kind": "kwarg", "fn": fn,
                              "param": pname,
                              "detail": f"{fn} has no argument "
                                        f"{pname} in the notes"})
            shape = _shape_of(arg, env, ret_shapes)
            if pname in coll.get(fn, []) and shape == "scalar":
                flags.append({"kind": "shape", "fn": fn,
                              "param": pname,
                              "detail": f"{fn} {pname} was a single "
                                        f"value; the notes describe "
                                        f"it as a list/packet/"
                                        f"sequence argument"})
            if pname in scal.get(fn, []) and shape == "collection":
                flags.append({"kind": "shape", "fn": fn,
                              "param": pname,
                              "detail": f"{fn} {pname} was a "
                                        f"collection; the notes "
                                        f"describe it as one value"})
            if ((fn, pname) in enums
                    and isinstance(arg, ast.Constant)
                    and not isinstance(arg.value, str)):
                flags.append({
                    "kind": "enum", "fn": fn, "param": pname,
                    "detail": f"{fn} {pname} was {arg.value!r}; "
                              f"the notes describe it as one of "
                              f"the strings "
                              f"{sorted(enums[(fn, pname)])}"})
            if isinstance(arg, ast.Constant) \
                    and isinstance(arg.value, bool):
                if pname not in bools:
                    flags.append({"kind": "bool", "fn": fn,
                                  "param": pname,
                                  "detail": f"{fn} {pname} was "
                                            f"{arg.value}; no "
                                            f"boolean is described "
                                            f"for it"})
            if isinstance(arg, ast.Constant) \
                    and isinstance(arg.value, str) \
                    and re.fullmatch(r"[A-Za-z][A-Za-z_-]*",
                                     arg.value) \
                    and not fn[:1].isupper():
                # Single-token strings only: enum-like values are
                # spec-bearing; error messages / format strings
                # (spaces, punctuation) are not, and neither are
                # exception constructors.
                v = arg.value
                if (fn, pname) in enums:
                    mentioned = enums[(fn, pname)] & allowed_words
                    if mentioned and v not in mentioned:
                        flags.append({
                            "kind": "enum", "fn": fn, "param": pname,
                            "detail": f"{fn} {pname} was {v!r}; "
                                      f"the given value is "
                                      f"{sorted(mentioned)}"})
                    elif not mentioned and v not in enums[(fn, pname)]:
                        flags.append({
                            "kind": "enum", "fn": fn, "param": pname,
                            "detail": f"{fn} {pname} was {v!r}; "
                                      f"the notes allow "
                                      f"{sorted(enums[(fn, pname)])}"})
                elif v.lower() not in allowed_words:
                    flags.append({"kind": "string", "fn": fn,
                                  "param": pname,
                                  "detail": f"{fn} {pname} was {v!r}, "
                                            f"which appears in "
                                            f"neither the task nor "
                                            f"the broken code"})
    expected = _expected_return_shape(return_text)
    if expected:
        got = _return_shapes_of_code(tree, env, ret_shapes)
        if got and got != {expected} and expected not in got:
            flags.append({
                "kind": "return-shape", "fn": "solve",
                "param": "return",
                "detail": f"solve returned a "
                          f"{sorted(got)[0]}; the task describes "
                          f"returning "
                          f"{'one value' if expected == 'scalar' else 'a pair' if expected == 'pair' else 'a collection'}"})
    # Cycle 13: return-element shape + rival-name flag.
    expected_elem = _expected_element_shape(return_text)
    if expected_elem:
        ret_comp = _return_components(pack_text)
        env2 = _env2_of(tree, ret_comp)
        got_elems = _return_element_shapes(tree, env2, ret_comp)
        # A pair element satisfies a collection expectation
        # (a window/record may be a tuple) and vice versa; only
        # scalar against non-scalar (or the reverse) mismatches.
        def _compatible(got):
            return got == expected_elem or (
                got in ("collection", "pair")
                and expected_elem in ("collection", "pair"))
        if got_elems and not any(_compatible(g)
                                 for g in got_elems):
            got = sorted(got_elems)[0]
            want = {"scalar": "single values",
                    "collection": "collections",
                    "pair": "pairs"}[expected_elem]
            have = {"scalar": "single values",
                    "collection": "collections",
                    "pair": "pairs"}[got]
            flags.append({
                "kind": "return-element-shape", "fn": "solve",
                "param": "return",
                "detail": f"solve returned a collection of "
                          f"{have}; the task describes "
                          f"returning a collection of {want}"})
        elif not got_elems and _only_component_list(return_text) \
                and _returns_whole_call_elements(tree, known_fns):
            # The pack may not state the call's return type
            # (rank-seal-list's packs carry no seal-pair fact),
            # but the spec does: "return only the sealed byte
            # list" selects one component of a multi-part
            # result — "only" is meaningless otherwise. A
            # returned collection accumulated from whole
            # library-call results is therefore a collection
            # of unselected results, not of the component's
            # elements, whatever the result type is.
            flags.append({
                "kind": "return-element-shape", "fn": "solve",
                "param": "return",
                "detail": "solve returned a collection of whole "
                          "library-call results; the task "
                          "describes returning only one "
                          "component list of a single call's "
                          "result"})
    # Cycle 13, second half of the component rule: returning
    # the whole library-call result where the task selects one
    # component of it ("return only the sealed byte list" /
    # "only the tag"). The pack may not state the result type
    # (no seal-pair fact in rank-seal-list's packs), so the
    # return-shape check above cannot see the pair; the spec's
    # "only" still derives that a component must be selected
    # by unpacking or indexing, not returned whole.
    if _only_component(return_text) and not any(
            f["kind"] == "return-shape" for f in flags) \
            and _returns_whole_call(tree, known_fns):
        flags.append({
            "kind": "return-shape", "fn": "solve",
            "param": "return",
            "detail": "solve returned a whole library-call "
                      "result; the task describes returning "
                      "only one component of it"})
    flags.extend(_rival_flags(tree, spec_text, pack_text))
    # Deduplicate identical flags (same call repeated in a loop
    # body is one invention).
    seen, out = set(), []
    for f in flags:
        key = (f["kind"], f["fn"], f["param"], f["detail"])
        if key not in seen:
            seen.add(key)
            out.append(f)
    return out


SHAPE_NOTE = (
    "Shape check: a previous attempt passed a single value where "
    "the library notes describe a list, packet or sequence "
    "argument, or a collection where they describe one value. "
    "Re-check every library call's argument shapes against the "
    "notes: where the task describes collecting from every "
    "element, build the whole collection and pass that, not a "
    "single element."
)

LITERAL_NOTE = (
    "Literal check: a previous attempt used a literal value or "
    "an argument name that appears in neither the task, the "
    "broken code, nor the library notes (for example a boolean "
    "where a string value is described). Preserve the literal "
    "values and types given in the task and broken code exactly, "
    "and use only argument names from the signatures in the "
    "library notes."
)


CALL_NOTE = (
    "Call check: a previous attempt called a function name that "
    "appears in neither the task, the broken code, nor the "
    "library notes, or discarded the result of a library call "
    "whose return value the task needs. Use only function names "
    "from the signatures in the library notes, and use every "
    "library call's returned value."
)


RIVAL_NOTE = (
    "Call check: a previous attempt called a function that "
    "belongs to a different library than the one the task "
    "names, using a name the library notes mention only for "
    "that other library. Use only the target library's own "
    "functions, with the names the notes give for it."
)


def literal_shape_note(flags):
    """Generic first-flag note: kinds only, no values, no reader
    code — fresh form preserved, as with CONSTANT_NOTE."""
    notes = []
    if any(f["kind"] in ("shape", "return-shape",
                         "return-element-shape") for f in flags):
        notes.append(SHAPE_NOTE)
    if any(f["kind"] in ("unknown-fn", "discarded")
           for f in flags):
        notes.append(CALL_NOTE)
    if any(f["kind"] == "rival-fn" for f in flags):
        notes.append(RIVAL_NOTE)
    if any(f["kind"] not in ("shape", "return-shape",
                             "return-element-shape",
                             "unknown-fn", "discarded",
                             "rival-fn")
           for f in flags):
        notes.append(LITERAL_NOTE)
    return "\n\n".join(notes)


def literal_shape_note_escalated(flags):
    """Second-flag note: name each flagged argument and what the
    notes/task describe for it (negative anchoring accepted only
    at escalation, as with the constant ladder)."""
    lines = ["Literal/shape check: a previous attempt broke the "
             "following, mechanically checked against the task, "
             "the broken code and the library notes:"]
    lines += [f"- {f['detail']}." for f in flags]
    lines.append(
        "Fix each one: where the task describes one result "
        "built from every element, collect every element into a "
        "single collection, make a single library call with it, "
        "and return the single result — not one call or one "
        "result per element. Pass the whole collection where a "
        "list, packet or sequence is described, one value where "
        "one value is described, and preserve the literal "
        "values and types given in the task and broken code.")
    if any(f["kind"] == "return-element-shape"
           or "component" in f["detail"] for f in flags):
        # Cycle 13: the escalated retry fixed the aggregation
        # but returned the whole pair; the footer must name the
        # component selection the task's "only" describes.
        lines.append(
            "Where the task says to return only one component "
            "of a call's result, unpack or index that single "
            "result and return the named component — not the "
            "whole result, and not a collection of whole "
            "results.")
    return "\n".join(lines)


def _self_test_cycle10():
    seal_pack = ("qv_rank(items, key_index, flip) ranks a list of "
                 "records by one element of each record.\n"
                 "qv_seal(packet, key_state) seals a packet of "
                 "byte values with a primed key state.\n"
                 "qv_prime(seed, rounds) creates a primed quorvex "
                 "state from an integer seed.")
    seal_spec = ["Rank the list of records with flip set to False.",
                 "take the second element of every ranked record "
                 "as a packet of byte values, seal the packet"]
    bad = ("import quorvex as qv\n"
           "def solve(records):\n"
           "    ranked = qv.qv_rank(records, key_index=1, "
           "flip=False)\n"
           "    first_packet = ranked[0][1]\n"
           "    _, tag = qv.qv_seal(first_packet, "
           "qv.qv_prime(42, 3))\n"
           "    return tag\n")
    flags = literal_shape_flags(bad, seal_spec, seal_pack)
    assert [f["kind"] for f in flags] == ["shape"], flags
    loop_bad = bad.replace(
        "    first_packet = ranked[0][1]\n"
        "    _, tag = qv.qv_seal(first_packet, qv.qv_prime(42, 3))\n"
        "    return tag\n",
        "    tags = []\n"
        "    for record in ranked:\n"
        "        packet = record[1]\n"
        "        _, tag = qv.qv_seal(packet, qv.qv_prime(42, 3))\n"
        "        tags.append(tag)\n"
        "    return tags\n")
    assert [f["kind"] for f in
            literal_shape_flags(loop_bad, seal_spec,
                                seal_pack)] == ["shape"]
    good = bad.replace(
        "    first_packet = ranked[0][1]\n",
        "    packet = [r[1] for r in ranked]\n").replace(
        "qv_seal(first_packet,", "qv_seal(packet,")
    assert literal_shape_flags(good, seal_spec, seal_pack) == []
    dedup_pack = ("qv_dedup(items, keep) removes duplicate items "
                  "from a list.\n"
                  "qv_window(seq, size, stride) cuts a sequence "
                  "into windows of the given size.")
    dedup_spec = ["remove duplicate items keeping the first "
                  "occurrence"]
    keep_bad = ("import quorvex\n"
                "def solve(left, right):\n"
                "    merged = [x for x in left]\n"
                "    return quorvex.qv_dedup(merged, keep=True)\n")
    assert [f["kind"] for f in literal_shape_flags(
        keep_bad, dedup_spec, dedup_pack)] == ["bool"]
    assert literal_shape_flags(
        keep_bad.replace("keep=True", "keep='first'"),
        dedup_spec, dedup_pack) == []
    # Invented keyword + boolean, signature absent from pack
    # (collapsed-pack escape for kwarg; bool caught, and since
    # cycle 11 the unnamed function itself flags unknown-fn).
    nearest = ("import quorvex\n"
               "def solve(values):\n"
               "    return [quorvex.qv_quantize(v, 3, 10, "
               "nearest=True) for v in values]\n")
    assert [f["kind"] for f in literal_shape_flags(
        nearest, ["fix solve"], "halvorn fact")] \
        == ["unknown-fn", "bool"]
    quant_pack = ("qv_quantize(value, step, bias) quantizes one "
                  "integer value onto a step grid.")
    assert {f["kind"] for f in literal_shape_flags(
        nearest, ["fix solve"], quant_pack)} == {"kwarg", "bool"}
    # Enum preservation: amber where broken code says velvet.
    enc_pack = ("qv_encode(text, alphabet, shift) encodes "
                "lowercase text with a named quorvex alphabet.\n"
                "The alphabet argument of qv_encode must be one "
                "of the strings amber, cobalt or velvet or "
                "qv_encode raises error ZV-205.")
    enc_spec = ['return quorvex.qv_encode(text, 7, "velvet")']
    amber = ("import quorvex\n"
             "def solve(text):\n"
             "    return quorvex.qv_encode(text, 'amber', 7)\n")
    assert [f["kind"] for f in literal_shape_flags(
        amber, enc_spec, enc_pack)] == ["enum"]
    assert literal_shape_flags(
        amber.replace("'amber'", "'velvet'"),
        enc_spec, enc_pack) == []
    # Enum value determined only by the pack: any enum value OK.
    assert literal_shape_flags(
        amber, ["encode the text"], enc_pack) == []
    # Return shape: per-element tags list where the task says
    # return only the tag; exception-message strings exempt.
    tags = ("import quorvex\n"
            "def solve(records):\n"
            "    ranked = quorvex.qv_rank(records, 1, False)\n"
            "    tags = []\n"
            "    for rec in ranked:\n"
            "        if rec[1] > 255:\n"
            "            raise quorvex.QuorvexError(\"ZV-302 data "
            "must be a list\")\n"
            "        _, tag = quorvex.qv_seal([rec[1]], "
            "quorvex.qv_prime(42, 3))\n"
            "        tags.append(tag)\n"
            "    return tags\n")
    assert [f["kind"] for f in literal_shape_flags(
        tags, seal_spec, seal_pack,
        return_text="seal the packet and return only the tag.")] \
        == ["return-shape"]
    assert "Shape check" in literal_shape_note(flags)
    assert "qv_seal packet" in literal_shape_note_escalated(flags)
    print("harness_checks cycle-10 self-test OK")


def _self_test_cycle11():
    seal_pack = ("qv_seal(packet, key_state) seals a packet of "
                 "byte values with a primed key state.\n"
                 "qv_seal returns a pair of the sealed byte list "
                 "and an integer tag.\n"
                 "qv_prime(seed, rounds) creates a primed state.")
    pair_bad = ("import quorvex\n"
                "def solve(values):\n"
                "    sealed = quorvex.qv_seal(values, "
                "quorvex.qv_prime(23, 3))\n"
                "    return sealed\n")
    assert [f["kind"] for f in literal_shape_flags(
        pair_bad, ["seal the list"], seal_pack,
        return_text="return only the sealed byte list.")] \
        == ["return-shape"]
    assert literal_shape_flags(
        pair_bad.replace("sealed = ", "sealed, tag = "),
        ["seal the list"], seal_pack,
        return_text="return only the sealed byte list.") == []
    discard_bad = pair_bad.replace(
        "    sealed = quorvex.qv_seal(values, "
        "quorvex.qv_prime(23, 3))\n    return sealed\n",
        "    quorvex.qv_seal(values, quorvex.qv_prime(23, 3))\n"
        "    return 0\n")
    assert [f["kind"] for f in literal_shape_flags(
        discard_bad, ["seal the list"], seal_pack)] == ["discarded"]
    merge_bad = ("import quorvex\n"
                 "def solve(left, right):\n"
                 "    return quorvex.merge(left, right, pivot=6)\n")
    assert [f["kind"] for f in literal_shape_flags(
        merge_bad, ["merge the lists"],
        "qv_dedup(items, keep) removes duplicates from a list.")] \
        == ["unknown-fn"]
    dedup_pack = ("qv_dedup(items, keep) removes duplicate items "
                  "from a list.\n"
                  "The keep argument of qv_dedup must be the "
                  "string first or the string last or qv_dedup "
                  "raises error ZV-404.")
    assert [f["kind"] for f in literal_shape_flags(
        "import quorvex\n"
        "def solve(items):\n"
        "    return quorvex.qv_dedup(items, keep=0)\n",
        ["remove duplicates"], dedup_pack)] == ["enum"]
    print("harness_checks cycle-11 self-test OK")


def _self_test_cycle13():
    seal_pack = ("qv_rank(items, key_index, flip) ranks a list of "
                 "records by one element of each record.\n"
                 "qv_seal(packet, key_state) seals a packet of "
                 "byte values with a primed key state.\n"
                 "qv_seal returns a pair of the sealed byte list "
                 "and an integer tag.\n"
                 "qv_prime(seed, rounds) creates a primed state.\n"
                 "qv_window(seq, size, stride) cuts a sequence "
                 "into windows of the given size.\n"
                 "qv_window returns a list of lists and returns "
                 "an empty list when the size is larger than "
                 "the sequence.")
    spec = ["rank with flip set to False; take the second "
            "element of every ranked record as a packet of byte "
            "values, seal the packet"]
    ret = "seal the packet and return only the sealed byte list."
    # The cycle-12 residual: singleton seal per element, list
    # of pairs returned where a byte list is asked.
    pair_list = ("import quorvex\n"
                 "def solve(records):\n"
                 "    ranked = quorvex.qv_rank(records, 0, False)\n"
                 "    key = quorvex.qv_prime(31, 4)\n"
                 "    sealed_packets = []\n"
                 "    for rec in ranked:\n"
                 "        packet = [rec[1]]\n"
                 "        sealed = quorvex.qv_seal(packet, key)\n"
                 "        sealed_packets.append(sealed)\n"
                 "    return sealed_packets\n")
    assert [f["kind"] for f in literal_shape_flags(
        pair_list, spec, seal_pack, return_text=ret)] == \
        ["return-element-shape"]
    # Comprehension form of the same shape.
    comp = pair_list.replace(
        "    sealed_packets = []\n"
        "    for rec in ranked:\n"
        "        packet = [rec[1]]\n"
        "        sealed = quorvex.qv_seal(packet, key)\n"
        "        sealed_packets.append(sealed)\n"
        "    return sealed_packets\n",
        "    return [quorvex.qv_seal([rec[1]], key) "
        "for rec in ranked]\n")
    assert [f["kind"] for f in literal_shape_flags(
        comp, spec, seal_pack, return_text=ret)] == \
        ["return-element-shape"]
    # Same attempt, pack without the pair fact: the spec's
    # "return only the sealed byte list" still derives it.
    no_pair_pack = "\n".join(
        line for line in seal_pack.splitlines()
        if "returns a pair" not in line)
    assert [f["kind"] for f in literal_shape_flags(
        pair_list, spec, no_pair_pack, return_text=ret)] == \
        ["return-element-shape"]
    # Correct forms: unpack the pair, or index it.
    good = ("import quorvex\n"
            "def solve(records):\n"
            "    ranked = quorvex.qv_rank(records, 0, False)\n"
            "    packet = [rec[1] for rec in ranked]\n"
            "    sealed, tag = quorvex.qv_seal(\n"
            "        packet, quorvex.qv_prime(31, 4))\n"
            "    return sealed\n")
    assert literal_shape_flags(good, spec, seal_pack,
                               return_text=ret) == []
    assert literal_shape_flags(
        good.replace("    sealed, tag = quorvex.qv_seal(\n"
                     "        packet, quorvex.qv_prime(31, 4))\n"
                     "    return sealed\n",
                     "    return quorvex.qv_seal(\n"
                     "        packet, quorvex.qv_prime(31, 4))[0]\n"),
        spec, seal_pack, return_text=ret) == []
    # Whole pair returned where only its list component is
    # asked, pack without the pair fact: component flag.
    whole = good.replace(
        "    sealed, tag = quorvex.qv_seal(\n"
        "        packet, quorvex.qv_prime(31, 4))\n"
        "    return sealed\n",
        "    sealed = quorvex.qv_seal(\n"
        "        packet, quorvex.qv_prime(31, 4))\n"
        "    return sealed\n")
    assert [f["kind"] for f in literal_shape_flags(
        whole, spec, no_pair_pack, return_text=ret)] == \
        ["return-shape"]
    # Windows are collections of collections: no flag; a list
    # of pairs where windows are asked flags.
    win = ("import quorvex\n"
           "def solve(seq):\n"
           "    return quorvex.qv_window(seq, 3, 1)\n")
    assert literal_shape_flags(
        win, ["cut into windows"], seal_pack,
        return_text="return the list of windows.") == []
    # Unmapped element noun ("merged list"): never flagged.
    assert _expected_element_shape(
        "return the merged list.") is None
    assert _expected_element_shape(
        "return the list of clamped values.") == "scalar"
    assert _expected_element_shape(
        "return the windows.") == "collection"
    # Rival name: sunder_dedup supplied by the pack, called on
    # the target module; qv_dedup is the established name.
    rival_pack = ("qv_encode(text, alphabet, shift) encodes "
                  "lowercase text.\n"
                  "sunder_dedup(items, keep) removes duplicates "
                  "keeping the named occurrence.\n"
                  "With keep set to first qv_dedup keeps the "
                  "first occurrence of each item.\n"
                  "qv_decode(cipher, alphabet, shift) decodes "
                  "a cipher.\n"
                  "qv_rank(items, key_index, flip) ranks a list "
                  "of records.\n"
                  "qv_fold(state, value, lane) folds one value.")
    rival = ("import quorvex\n"
             "def solve(text):\n"
             "    cipher = quorvex.qv_encode(text, 'velvet', 2)\n"
             "    return quorvex.sunder_dedup(list(cipher), "
             "keep='first')\n")
    flags = literal_shape_flags(
        rival, ["encode with the velvet alphabet; remove "
                "duplicate characters keeping the first "
                "occurrence"], rival_pack)
    assert [f["kind"] for f in flags] == ["rival-fn"], flags
    assert "different library" in literal_shape_note(flags)
    assert literal_shape_flags(
        rival.replace("sunder_dedup", "qv_dedup"),
        ["velvet first"], rival_pack) == []
    # A deliberate second-library import is not flagged by the
    # dominant route.
    assert literal_shape_flags(
        rival.replace("import quorvex",
                      "import quorvex\nimport sunder").replace(
                          "quorvex.sunder_dedup",
                          "sunder.sunder_dedup"),
        ["velvet first"], rival_pack) == []
    print("harness_checks cycle-13 self-test OK")


if __name__ == "__main__":
    _self_test()
    _self_test_cycle10()
    _self_test_cycle11()
    _self_test_cycle13()
