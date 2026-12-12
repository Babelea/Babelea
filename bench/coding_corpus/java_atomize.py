#!/usr/bin/env python3
"""Atomize the Java standard library (java.base) into a patch.

Cycle 37 (SPEC §12.37). Source: openjdk/jdk src/java.base at a
pinned tag (GPL-2.0 WITH Classpath-exception-2.0;
fetch_java_std.py). License-safe split, recorded separately:
only factual API structure is extracted -- kind, signature and
deprecated facts from declarations. Javadoc prose (purpose
facts, the symptom surface in other patches) is NOT extracted;
whether GPL+CE prose may be atomized into the corpus is a held
license decision (same status as MDN CC-BY-SA), not taken here.

Deterministic brace-tracking parser over public types and their
public members (interface members count as public). Subject
convention, fixed before the gold sets were sealed:
`package::Type` for top-level types, `package.Type::member`
for members (nested types: `package.Outer::Inner`, their
members `package.Outer.Inner::member`); constructors are
`package.Type::Type`. Dotted-surface aliases (`java.util.
ArrayList`, `ArrayList.add`, `java.util.ArrayList.add`) are
registered at atomize time (cycle-35 rule).

Usage: java_atomize.py <jdk-src> <out_dir> <version>
"""
import hashlib
import json
import re
import sys
from pathlib import Path

MODS = {"public", "private", "protected", "static", "final",
        "abstract", "synchronized", "native", "strictfp",
        "transient", "volatile", "default", "sealed", "non-sealed"}
TYPE_RE = re.compile(
    r"^(?P<mods>(?:[\w@.()\"', =]+?\s+)?)"
    r"(?P<kind>class|interface|enum|record|@interface)\s+"
    r"(?P<name>[A-Za-z_$][\w$]*)")
# name(params) at end of a declaration head
KEYWORDS = {"else", "if", "for", "while", "return", "new",
            "switch", "case", "default", "try", "catch", "finally",
            "do", "throw", "this", "super", "instanceof"}
# Cycle 65: params may contain a parenthesized annotation
# (@SuppressWarnings("removal") SecurityManager sm -- System.
# setSecurityManager was silently absent), and annotation
# elements may carry a default (@Deprecated.since/forRemoval).
CALL_RE = re.compile(r"(?P<name>[A-Za-z_$][\w$]*)\s*"
                     r"\((?P<params>(?:[^()]|\([^()]*\))*)\)\s*"
                     r"(?:throws\s+[\w.,\s]+)?"
                     # default value is a constant expression, never
                     # a declaration: excluding "(" and type words
                     # keeps @SuppressWarnings("") default void
                     # sort(...) matching sort, not the annotation.
                     r"(?:default\s+(?![\w.]+\s+[\w$]+\s*\()"
                     r"[^(){};]+)?$")


def split_top_commas(s):
    """Split on commas outside <>, (), [] (cycle 65: a field or
    record component whose generic type contains a comma --
    Map<String, String> SHORT_IDS -- was split inside the type
    and silently dropped)."""
    parts, depth, cur = [], 0, ""
    for ch in s:
        if ch in "<([":
            depth += 1
        elif ch in ">)]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    parts.append(cur)
    return [norm(p) for p in parts]


def strip_source(text):
    """Remove comments, strings, char literals, text blocks.

    Single left-to-right scan (cycle 48): the previous regex
    pipeline stripped text blocks before comments, so a triple-quote
    example inside javadoc (String.java) opened a phantom text
    block that swallowed every declaration until the next triple quote
    and unbalanced brace depth -- String.repeat/format/valueOf/
    toCharArray/transform/chars and Collections.reverse were
    absent from the patch for this reason. A lexer that knows
    whether it is inside a comment, string, char literal, or
    text block cannot make that mistake.
    """
    out = []
    i, n = 0, len(text)
    paren = 0
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j == -1 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            out.append(" ")
            i = n if j == -1 else j + 2
        elif text.startswith('"""', i):
            j = i + 3
            while j < n and not text.startswith('"""', j):
                j += 2 if text[j] == "\\" else 1
            out.append('""')
            i = min(j + 3, n)
        elif text[i] in "\"'":
            quote = text[i]
            j = i + 1
            while j < n and text[j] != quote:
                j += 2 if text[j] == "\\" else 1
            out.append(quote * 2)
            i = min(j + 1, n)
        else:
            c = text[i]
            if c == "(":
                paren += 1
            elif c == ")":
                paren = max(0, paren - 1)
            elif c in "{}" and paren > 0:
                # Annotation array values (@SuppressWarnings({"a"}))
                # are not blocks; blanking them keeps the annotated
                # declaration in one chunk (cycle 48:
                # Collections.reverse was absent for this reason).
                c = " "
            out.append(c)
            i += 1
    return "".join(out)


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


class Patch:
    def __init__(self):
        self.facts = []
        self.seen = set()
        self.subjects = set()
        self.stats = {"deprecated": 0, "types": 0, "members": 0,
                      "inherited": 0}
        # subject -> {name, pkg, public, super, members:[...]}
        self.types = {}

    def add(self, kind, title, statement, subject):
        statement = norm(statement)
        if not statement.endswith("."):
            statement += "."
        key = (kind, statement)
        if key in self.seen:
            return
        self.seen.add(key)
        self.subjects.add(subject)
        alias_words = subject.replace("::", " ").replace(".", " ").split()
        forms = [" ".join(alias_words)]
        if "::" in subject:
            left, right = subject.split("::", 1)
            forms.append(f"{left}.{right}")
            forms.append(f"{left.rsplit('.', 1)[-1]}.{right}")
        else:
            forms.append(subject)
            forms.append(subject.rsplit(".", 1)[-1])
        alias = ";".join(f"{subject}={f}" for f in dict.fromkeys(forms))
        self.facts.append((kind, title, statement, alias))

    def emit(self, title, subject, kind_word, signature, owner_desc,
             deprecated):
        self.add("kind", title, f"{subject} is a {kind_word} {owner_desc}",
                 subject)
        if signature:
            self.add("signature", title,
                     f"{subject} signature: {signature}", subject)
        if deprecated:
            self.stats["deprecated"] += 1
            self.add("deprecated", title, f"{subject} is deprecated",
                     subject)


def split_mods(head):
    """Leading modifier/annotation words of a declaration head."""
    mods = []
    rest = head
    while True:
        m = re.match(r"(@[\w.]+(?:\([^)]*\))?|[\w-]+)\s+", rest)
        if not m:
            break
        w = m.group(1)
        if w.startswith("@") or w in MODS:
            mods.append(w)
            rest = rest[m.end():]
        else:
            break
    return mods, rest


def parse_file(patch, path, pkg, title):
    text = strip_source(path.read_text(errors="ignore"))
    # Token stream of code chunks split by braces/semicolons at
    # any depth; declarations are the chunk before { or ;.
    tokens = re.split(r"([{};])", text)
    stack = []  # (name, kind, subject, body_depth, public, enum_open)
    depth = 0
    buf = ""
    for tok in tokens:
        if tok not in ("{", "}", ";"):
            buf += tok
            continue
        head = norm(buf)
        buf = ""
        if tok == "}":
            depth -= 1
            while stack and stack[-1][3] > depth:
                stack.pop()
            continue
        member_depth = len(stack)  # declarations live at this depth
        if depth == member_depth and head:
            handle_decl(patch, head, tok, stack, pkg, title)
        if tok == "{":
            depth += 1
            # handle_decl may have pushed a type with body_depth
            # == depth (set there from len(stack)+1 pre-push).


def handle_decl(patch, head, term, stack, pkg, title):
    # Drop package/import statements.
    if head.startswith(("package ", "import ")):
        return
    parent = stack[-1] if stack else None
    mods, rest = split_mods(head)
    deprecated = any(m.startswith("@Deprecated") for m in mods)
    public = "public" in mods or (parent is not None
                                   and parent[1] in ("interface",
                                                     "@interface")
                                   and "private" not in mods)
    # Enum constants: bare identifiers (optional args/annotations)
    # before the first ';' inside an enum body.
    if parent is not None and parent[1] == "enum" and parent[5]:
        # Cycle 65: constants with class bodies
        # (AccessFlag.PUBLIC(...) { ... }, Locale.IsoCountryCode.
        # PART1_ALPHA2 { ... }) were dropped: the body braces
        # are blanked inside the argument parens or terminate
        # the head chunk at "{", and ";" chunks inside the body
        # closed the constants region. While the constants
        # region is open, only constants can appear at member
        # depth; the region ends at the first member declaration
        # (modifier-led or type-led head), which falls through.
        first = re.sub(r"^(?:@[\w.]+(?:\([^)]*\))?\s*)+", "", head)
        # Cycle 66: a switch label inside a constant class body
        # (AccessFlag.SYNTHETIC's `default -> ...`) is a body
        # fragment, not a member declaration; `default` is in
        # MODS for interface default methods, so the label form
        # closed the constants region and dropped every later
        # constant (ANNOTATION/ENUM/MANDATED/MODULE). Keyword-led
        # heads never start a member declaration, and a
        # `default ->`/`default :` head is a label, not a
        # default method.
        body_fragment = bool(first.split()) and (
            first.split()[0] in KEYWORDS - {"default"}
            or re.match(r"default\s*(?:->|:)", first))
        if first.split() and not body_fragment and (
                first.split()[0] in MODS
                or TYPE_RE.match(head)
                or TYPE_RE.match(first)):
            stack[-1] = parent[:5] + (False,)
        else:
            parts = [p for p in (p.strip().lstrip(")},").strip()
                                 for p in split_top_commas(head)) if p]
            # A pure constants list: every part is NAME or
            # NAME(args). Otherwise the chunk carries a constant
            # class body; only its leading name is a constant
            # (body statements must not mint subjects).
            pure = bool(parts) and all(re.match(r"(?:@[\w.]+(?:\([^)]*\))?\s*)*"
                                r"[A-Za-z_$][\w$]*\s*(?:\(.*\))?$",
                                p, flags=re.S) for p in parts if p)
            # Every part whose leading token is NAME( or a bare
            # NAME is a constant start (a bodyless constant may
            # precede a bodied one in the same chunk: SUPER(...),
            # OPEN(... { ... }); body fragments start with a
            # keyword, a dotted name, or NAME followed by an
            # operator/type, none of which match.
            for part in parts:
                m = re.match(r"(?:@[\w.]+(?:\([^)]*\))?\s*)*"
                             r"([A-Za-z_$][\w$]*)\s*(?:\(|$)", part)
                if m and m.group(1) not in KEYWORDS \
                        and m.group(1) not in MODS:
                    subj = f"{parent[2].replace('::', '.')}::{m.group(1)}"
                    if subj not in patch.subjects:
                        patch.emit(title, subj, "enum constant", "",
                                   f"of the {parent[0]} enum in package {pkg}.",
                                   deprecated)
                        patch.stats["members"] += 1
            if pure and term == ";":
                # Constants list proper ends here; what follows
                # (constructor, fields, methods) is members.
                stack[-1] = parent[:5] + (False,)
            return
    tm = TYPE_RE.match(head) or TYPE_RE.match(rest)
    if tm and term == "{":
        name, kind = tm.group("name"), tm.group("kind")
        kind_word = {"@interface": "annotation"}.get(kind, kind)
        if parent is None:
            subject = f"{pkg}::{name}"
            owner_desc = f"in package {pkg}."
        else:
            subject = f"{parent[2].replace('::', '.')}::{name}"
            owner_desc = f"nested in {parent[2]} in package {pkg}."
        is_public = public and (parent is None or parent[4])
        if is_public:
            sig = re.sub(r"\s*\{?$", "", head)
            patch.emit(title, subject, kind_word, sig, owner_desc,
                       deprecated)
            patch.stats["types"] += 1
            if kind == "record":
                m = re.search(r"\((.*)\)\s*(?:implements\b.*)?$", head)
                if m:
                    for comp in split_top_commas(m.group(1)):
                        comp = norm(comp)
                        cm = re.match(r"(?:@[\w.]+(?:\([^)]*\))?\s*)*"
                                      r"(.+?)\s+([A-Za-z_$][\w$]*)$", comp)
                        if cm:
                            subj = f"{subject.replace('::', '.')}::{cm.group(2)}"
                            patch.emit(title, subj, "record component",
                                       comp,
                                       f"of the {name} record in package {pkg}.",
                                       False)
        sup = re.search(r"\bextends\s+([\w.]+)", head)
        patch.types[subject] = {
            "name": name, "pkg": pkg, "public": is_public,
            "super": sup.group(1) if sup else None, "members": []}
        stack.append((name, kind, subject, len(stack) + 1, is_public,
                      kind == "enum"))
        return
    if parent is None or not public:
        return
    # Member of a type: method / constructor / field. Members of
    # non-public types are recorded but not emitted; they surface
    # only as inherited members of a public subtype (cycle 48:
    # StringBuilder.length is declared on the package-private
    # AbstractStringBuilder and was absent from the patch).
    owner_subject = parent[2].replace("::", ".")
    owner_desc = f"of the {parent[0]} {parent[1]} in package {pkg}."
    # Field with initializer: cut at top-level '='. An '=' inside
    # an annotation (@Deprecated(since="17")) is not an
    # initializer (cycle 65: setSecurityManager was dropped).
    eq, _depth = -1, 0
    for _i, _ch in enumerate(head):
        if _ch in "(<[":
            _depth += 1
        elif _ch in ")>]":
            _depth = max(0, _depth - 1)
        elif _ch == "=" and _depth == 0:
            eq = _i
            break
    call = CALL_RE.search(head)
    if call and (eq == -1 or call.start() < eq) \
            and not re.search(r"\bnew\s*$", head[:call.start()]):
        name = call.group("name")
        before = norm(head[:call.start()])
        _, before_rest = split_mods(before)
        if name == parent[0] and not before_rest:
            kind_word = "constructor"
        elif before_rest:
            kind_word = "method"
        else:
            return
        subj = f"{owner_subject}::{name}"
        if parent[2] in patch.types and kind_word != "constructor":
            patch.types[parent[2]]["members"].append(
                (name, kind_word, head, title, deprecated))
        if parent[4]:
            patch.emit(title, subj, kind_word, head, owner_desc,
                       deprecated)
            patch.stats["members"] += 1
        return
    if term == ";":
        decl = head[:eq] if eq != -1 else head
        # Possibly several fields: Type a, b; (top-level commas
        # only -- cycle 65 generic-comma fix).
        parts = split_top_commas(decl)
        first = re.match(r"(?:@[\w.]+(?:\([^)]*\))?\s*)*"
                         r"(?:[\w-]+\s+)*(.+?)\s+([A-Za-z_$][\w$]*)"
                         r"(\[\])*$", parts[0])
        if not first or first.group(1) in ("return", "throw"):
            return
        names = [first.group(2)]
        for p in parts[1:]:
            m = re.match(r"([A-Za-z_$][\w$]*)(\[\])*$", p)
            if m:
                names.append(m.group(1))
        for name in names:
            subj = f"{owner_subject}::{name}"
            if parent[2] in patch.types:
                patch.types[parent[2]]["members"].append(
                    (name, "field", decl, title, deprecated))
            if parent[4]:
                patch.emit(title, subj, "field", decl, owner_desc,
                           deprecated)
                patch.stats["members"] += 1


def emit_inherited(patch):
    """Public members inherited from a non-public supertype.

    A public type whose superclass is not public (so the
    superclass has no subjects of its own) exposes those members
    under its own subject; a public superclass already carries
    its members, and duplicating them under every subtype would
    flood the patch, so the walk stops there.
    """
    by_name = {}
    for subj, t in patch.types.items():
        by_name.setdefault(t["name"], []).append(subj)

    def resolve(t):
        sup = t["super"]
        if not sup:
            return None
        simple = sup.rsplit(".", 1)[-1]
        cands = by_name.get(simple, [])
        same_pkg = [c for c in cands
                    if patch.types[c]["pkg"] == t["pkg"]]
        if len(same_pkg) == 1:
            return same_pkg[0]
        return cands[0] if len(cands) == 1 else None

    for subj, t in sorted(patch.types.items()):
        if not t["public"]:
            continue
        owner = subj.replace("::", ".")
        seen_names = {m[0] for m in t["members"]}
        cur, hops = t, 0
        while hops < 8:
            sup_subj = resolve(cur)
            if sup_subj is None:
                break
            sup = patch.types[sup_subj]
            if sup["public"]:
                break
            for name, kind_word, sig, title, dep in sup["members"]:
                if name in seen_names:
                    continue
                seen_names.add(name)
                patch.emit(
                    title, f"{owner}::{name}", kind_word, sig,
                    f"inherited by the {t['name']} class in "
                    f"package {t['pkg']}.", dep)
                patch.stats["inherited"] += 1
            cur, hops = sup, hops + 1


def main():
    src, out_dir, version = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    classes = src / "src/java.base/share/classes"
    patch = Patch()
    files = 0
    for path in sorted(classes.rglob("*.java")):
        rel = path.relative_to(classes)
        if rel.name in ("package-info.java", "module-info.java"):
            continue
        pkg = ".".join(rel.parts[:-1])
        if not pkg.startswith(("java.", "javax.")) and pkg not in ("java", "javax"):
            continue
        files += 1
        parse_file(patch, path, pkg, str(rel))
    emit_inherited(patch)
    out_dir.mkdir(parents=True, exist_ok=True)
    facts_text = "".join("\t".join(f) + "\n" for f in patch.facts)
    (out_dir / "facts.tsv").write_text(facts_text)
    kinds = {}
    for k, *_ in patch.facts:
        kinds[k] = kinds.get(k, 0) + 1
    manifest = {
        "patch": f"coding-java-std-{version}",
        "source": "openjdk/jdk src/java.base (GPL-2.0 WITH "
                  "Classpath-exception-2.0); structure/signatures "
                  "only, javadoc purpose prose held (license decision)",
        "version": version,
        "facts": len(patch.facts),
        "facts_sha256": hashlib.sha256(facts_text.encode()).hexdigest(),
        "stats": {"files": files, "subjects": len(patch.subjects),
                  **patch.stats},
        "kinds": kinds,
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
