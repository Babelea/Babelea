#!/usr/bin/env python3
"""Atomize the C++ standard library (libc++ headers) into a patch.

Cycle 38 (SPEC §12.38). Source: llvm/llvm-project libcxx/include
at a pinned tag (Apache-2.0 WITH LLVM-exception;
fetch_cpp_std.py). License split recorded before atomizer work:
libc++ structure AND header doc prose may be atomized under
Apache-2.0 WITH LLVM-exception; libstdc++ (GPL-3.0 WITH
GCC-exception-3.1) is not used, and the C library surface is a
separate future patch. In practice the public headers carry
their API surface as synopsis comment blocks with almost no
purpose prose, so this patch is structure/signature/deprecated
only -- a data fact about the source, not a license hold.

Deterministic parser over the synopsis blocks of the public
(top-level, non-__*) headers: namespace/class scopes by brace
tracking, public members only. Subject convention, fixed
before the gold sets were sealed: `std::name` for namespace
scope names (nested: `std::filesystem::exists`),
`std.vector::push_back` for class members (owner path dotted,
member after ::, mirroring the Java patch), nested class
members `std.chrono.system_clock::now`. Qualified-surface
aliases (`std::vector::push_back`, `vector::push_back`,
`vector.push_back`, spaced form) are registered at atomize
time (cycle-35 rule).

Cycle 68 coverage fix (SPEC §12.68): four headers
(execution, format, print, stop_token) carry their synopsis
in a /* */ block that never says the word "synopsis", so the
block selector dropped them whole -- std::format, std::print
(ostream overload only), std::stop_token and
std::execution::par had no subjects. A block is now also a
synopsis when it opens with a namespace std declaration and
carries declarations; a population audit over all 124 headers
found exactly those four unparsed namespace blocks and no
others, so no previously parsed header changes.

Cycle 64 coverage fix (SPEC §12.64): forward-declared class
templates whose parameter list or requires clause contains
`=`/`(` (enable_if, coroutine_handle, subrange, zip_view,
...), template variables (views::elements), brace-initialized
constexpr objects (defer_lock, in_place, views::empty),
initializer-parenthesized constants (dynamic_extent), and
trailing-`unspecified` typedefs (unordered_set::node_type)
were silently dropped; 76 subjects recovered, 16 junk
subjects (template-parameter names, bare `unspecified`)
removed. Hidden-friend functions remain emitted.

Usage: cpp_atomize.py <libcxx-src> <out_dir> <version>
"""
import hashlib
import json
import re
import sys
from pathlib import Path

IDENT = r"[A-Za-z_]\w*"
NS_RE = re.compile(
    rf"\bnamespace\s+(?:inline\s+)?"
    rf"({IDENT}(?:::(?:inline\s+)?{IDENT})*)\s*$")
CLASS_RE = re.compile(
    rf"\b(class|struct|union|enum(?:\s+class|\s+struct)?)\s+({IDENT})\b")
ACCESS_RE = re.compile(r"\b(public|private|protected)\s*:(?!:)")
FUNC_NAME_RE = re.compile(
    rf"(~?{IDENT}|operator\s*(?:<=>|==|!=|<=|>=|<|>|<<?|>>?|\+|-|\*|/|%|"
    rf"\[\]|\(\)|->\*?|&&?|\|\|?|\^|~|!|=|\+=|-=|\*=|/=|%=|<<=|>>=|&=|\|=|\^=|,))"
    rf"\s*\(")
SKIP_PREFIX = ("friend ", "static_assert", "using namespace")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def clean_decl(decl):
    decl = re.sub(r"//[^\n]*", " ", decl)
    decl = re.sub(r"#.*", " ", decl)
    decl = decl.replace("_LIBCPP_HIDE_FROM_ABI", " ")
    decl = re.sub(r"_LIBCPP_\w+(\([^)]*\))?", " ", decl)
    decl = re.sub(r"\[\[[^\]]*\]\]", " ", decl)
    decl = re.sub(r"\b__\w+__\b", " ", decl)
    return norm(decl).strip(" ;")


class Patch:
    def __init__(self):
        self.facts = []
        self.seen = set()
        self.subjects = set()
        self.stats = {"deprecated": 0, "types": 0, "members": 0,
                      "functions": 0, "variables": 0, "aliases": 0}
        self.type_aliases = []  # (ns_path, alias, target)

    def add(self, kind, title, statement, subject):
        statement = norm(statement)
        if not statement.endswith("."):
            statement += "."
        key = (kind, statement)
        if key in self.seen:
            return
        self.seen.add(key)
        self.subjects.add(subject)
        forms = [subject.replace("::", " ").replace(".", " ")]
        if "::" in subject:
            left, right = subject.rsplit("::", 1)
            owner = left.replace(".", "::")
            forms.append(f"{owner}::{right}")
            forms.append(f"{left}.{right}")
            forms.append(f"{left.rsplit('.', 1)[-1]}::{right}")
            forms.append(f"{left.rsplit('.', 1)[-1]}.{right}")
        alias = ";".join(f"{subject}={f}" for f in dict.fromkeys(forms))
        self.facts.append((kind, title, statement, alias))

    def emit(self, title, subject, kind_word, signature, owner_desc,
             deprecated, stat_key):
        self.add("kind", title, f"{subject} is a {kind_word} {owner_desc}",
                 subject)
        if signature:
            self.add("signature", title,
                     f"{subject} signature: {signature}", subject)
        if deprecated:
            self.stats["deprecated"] += 1
            # Cycle 69: bare deprecated form, matching the Java/
            # Python atomizers. The former "...in the C++ standard
            # library" suffix put rare boilerplate tokens (C++,
            # standard, library) on every deprecated fact, so any
            # query mentioning the C++ standard library ranked
            # deprecated junk above the gold purpose fact
            # (fresh13 base 1/8; SPEC 12.69).
            self.add("deprecated", title,
                     f"{subject} is deprecated", subject)
        self.stats[stat_key] += 1


def strip_template_params(s):
    """Remove template<...> parameter lists (balanced)."""
    out=[]; i=0
    while i < len(s):
        m=re.match(r"template\s*<", s[i:])
        if m:
            depth=0; j=i+m.end()-1
            while j < len(s):
                if s[j]=='<': depth+=1
                elif s[j]=='>':
                    depth-=1
                    if depth==0: break
                j+=1
            i=j+1; out.append(' ')
        else:
            out.append(s[i]); i+=1
    return ''.join(out)


def ns_path(scope):
    # Empty frames are inline/unspecified namespaces (not part of
    # the written name); consecutive duplicates collapse.
    out = []
    for k, n, _a in scope:
        if k == "ns" and n and (not out or out[-1] != n):
            out.append(n)
    return out


def subject_for(scope, name):
    """scope: list of (kind, name) namespace/class frames."""
    ns = ns_path(scope)
    cls = [n for k, n, _a in scope if k == "class"]
    if cls:
        owner = ".".join(ns + cls)
        return f"{owner}::{name}"
    return "::".join(ns + [name]) if ns else name


def owner_desc(scope):
    ns = ns_path(scope)
    cls = [n for k, n, _a in scope if k == "class"]
    if cls:
        return (f"of the {cls[-1]} class in namespace "
                f"{'::'.join(ns) if ns else 'std'}")
    return f"in namespace {'::'.join(ns) if ns else 'std'}"


def parse_synopsis(patch, title, text):
    # Strip // comments first (their semicolons would split the
    # next declaration and misattribute trailing notes like
    # "// deprecated in C++20" to it); a deprecated/removed note
    # on a declaration line is kept as a marker on that line.
    lines = []
    for line in text.splitlines():
        if "//" in line:
            code, comment = line.split("//", 1)
            if "deprecat" in comment.lower() and code.strip():
                code = code.rstrip()
                if code.endswith(";"):
                    code = code[:-1] + " [[deprecated]];"
            line = code
        lines.append(line)
    text = "\n".join(lines)
    # scope frames: [kind, name, access]
    # Some synopses (the stream headers) omit `namespace std`
    # entirely; their declarations are still std names. Seed the
    # implicit scope only for a namespace-less C++ synopsis with
    # class/template declarations -- C compatibility headers
    # (.h, macro lists) list global names and stay scope-less.
    scope = []
    if (not re.search(r"\bnamespace\b", text)
            and not title.endswith(".h")
            and re.search(r"\b(?:class|struct)\s+\w+|\btemplate\s*<",
                          text)):
        scope = [["ns", "std", "public"]]
    buf = ""
    i = 0
    # Split keeping delimiters { } ;
    tokens = re.split(r"([{};])", text)
    for tok in tokens:
        if tok == "{":
            head = clean_decl(buf)
            buf = ""
            m = NS_RE.search(head)
            if m:
                # `inline` and `unspecified` segments are not part
                # of the written name (ranges::inline unspecified
                # is written std::ranges::...); they still open a
                # brace frame, so an all-dropped path pushes one
                # empty frame. Without this the frame fell through
                # to a block frame and its closing brace popped the
                # enclosing std frame, dropping every later free
                # declaration in the synopsis (cycle 49).
                segs = [q.strip() for q in m.group(1).split("::")]
                # An inline-qualified segment (ranges::inline
                # unspecified) is a nested inline namespace written
                # in compressed form: it opens its own frame and is
                # closed by its own } (iterator synopsis `}}`), so
                # frames are pushed ungrouped. A plain path
                # (std::filesystem) is one brace closed by one }.
                inline_seg = any(q.startswith("inline ")
                                 for q in segs)
                parts = []
                for q in segs:
                    q = q[len("inline "):] if q.startswith(
                        "inline ") else q
                    parts.append("" if q == "unspecified" else q)
                if (parts and scope and scope[-1][0] == "ns"
                        and scope[-1][1] == parts[0] and parts[0]):
                    parts = parts[1:] or [""]
                for part in parts:
                    scope.append(["ns", part, "public"])
                if not inline_seg:
                    # mark extra frames so one } pops all
                    scope[-1][2] = f"public:{len(parts)}"
                continue
            m = CLASS_RE.search(strip_template_params(head))
            if m and not head.rstrip().endswith("="):
                kind_word = m.group(1).split()[0]
                name = m.group(2)
                # Hyphenated exposition-only class names
                # (runtime-format-string, range-default-formatter,
                # cycle 68) are not written surface; the frame is
                # private so their members stay suppressed too.
                if strip_template_params(head)[m.end():].lstrip(
                        ).startswith("-"):
                    scope.append(["class", name, "exposition"])
                    continue
                subject = subject_for(scope, name)
                if scope and scope[-1][0] == "class" and scope[-1][2] != "public":
                    scope.append(["class", name, "private"])
                    continue
                patch.emit(title, subject, kind_word, head,
                           owner_desc(scope), "deprecated" in head, "types")
                access = "public" if kind_word in ("struct", "union") else "private"
                scope.append(["class", name, access])
                continue
            # Brace-initialized variable (`inline constexpr
            # defer_lock_t defer_lock{};`, cycle 64): the `{`
            # token would otherwise swallow the declaration into
            # an anonymous frame. A head ending in an identifier
            # with a type/specifier before it, and no parameter
            # list, is a variable; function definitions end in
            # `)` and namespace/class heads matched above.
            vm = re.search(rf"\b({IDENT})\s*$", head)
            if (vm and scope and scope[-1][0] != "block"
                    and not (scope[-1][0] == "class"
                             and scope[-1][2] != "public")
                    and "(" not in head and "=" not in head
                    and len(head.split()) >= 2
                    and not head.startswith(SKIP_PREFIX)
                    and vm.group(1) not in ("struct", "class", "union",
                                            "enum", "namespace",
                                            "unspecified")):
                subject = subject_for(scope, vm.group(1))
                patch.emit(title, subject, "variable", head + "{}",
                           owner_desc(scope), "deprecated" in head,
                           "variables")
            # function body / initializer / enum body: anonymous frame
            scope.append(["block", "", "private"])
        elif tok == "}":
            buf = ""
            if scope:
                frame = scope.pop()
                if frame[0] == "ns" and ":" in frame[2]:
                    extra = int(frame[2].split(":")[1]) - 1
                    for _ in range(extra):
                        if scope:
                            scope.pop()
        elif tok == ";":
            decl_raw = buf
            buf = ""
            handle_decl(patch, title, scope, decl_raw)
        else:
            # access labels inside class scope
            m = ACCESS_RE.search(tok)
            if (m and scope and scope[-1][0] == "class"
                    and scope[-1][2] != "exposition"):
                scope[-1][2] = m.group(1)
                tok = tok[:m.start()] + " " + tok[m.end():]
            buf += tok


def handle_decl(patch, title, scope, decl_raw):
    if not scope or scope[-1][0] == "block":
        return
    if scope[-1][0] == "class" and scope[-1][2] != "public":
        return
    deprecated = "deprecated" in decl_raw
    decl = clean_decl(decl_raw)
    if not decl or len(decl) > 400:
        return
    if decl.startswith(("static_assert", "using namespace")):
        return
    if decl.startswith("friend "):
        # Hidden-friend functions/operators are real written
        # surface (`friend bool operator==(const path&, ...)`
        # is written path::operator==); friend class/struct
        # declarations name another scope and stay skipped.
        decl = decl[len("friend "):]
        if decl.startswith(("class ", "struct ", "union ", "enum ")):
            return
    if decl.startswith("template") and not strip_template_params(decl).strip():
        # bare template head separated from its declaration by ;
        # in the synopsis layout -- rare; skip. A template head
        # with a declaration after it (template variable, cycle
        # 64: `template<size_t N> inline constexpr unspecified
        # elements = unspecified`) is a real declaration.
        return
    # using alias / typedef
    m = re.match(rf"(?:template\s*<.*>\s*)?using\s+({IDENT})\s*=\s*(?:[\w:]+::)?({IDENT})\s*<", decl)
    if m and scope[-1][0] == "ns":
        ns = ".".join(ns_path(scope))
        patch.type_aliases.append((ns, m.group(1), m.group(2)))
    m = re.match(rf"(?:template\s*<.*>\s*)?using\s+({IDENT})\s*=", decl)
    if m:
        subject = subject_for(scope, m.group(1))
        patch.emit(title, subject, "type alias", decl, owner_desc(scope),
                   deprecated, "aliases")
        return
    tm = re.match(rf"typedef\s+(?:[\w:]+::)?({IDENT})\s*<.*>\s*({IDENT})\s*$", decl)
    if tm and scope[-1][0] == "ns":
        ns = ".".join(ns_path(scope))
        patch.type_aliases.append((ns, tm.group(2), tm.group(1)))
    # Synopsis placeholder residue (`typedef unspecified
    # node_type unspecified`, cycle 64): a trailing bare
    # `unspecified` is not the declared name.
    decl_np = re.sub(r"(?:\s+unspecified)+\s*$", "", decl)
    m = re.match(rf"typedef\s+.*?\b({IDENT})\s*$", decl_np)
    if m and "(" not in decl_np:
        subject = subject_for(scope, m.group(1))
        patch.emit(title, subject, "type alias", decl, owner_desc(scope),
                   deprecated, "aliases")
        return
    if decl.startswith("using ") and "=" not in decl:
        return  # using-declaration
    # concept
    m = re.match(rf"(?:template\s*<.*>\s*)?concept\s+({IDENT})\b", decl)
    if m:
        subject = subject_for(scope, m.group(1))
        patch.emit(title, subject, "concept", decl, owner_desc(scope),
                   deprecated, "types")
        return
    # forward-declared class/struct/enum (no body): `class X;`.
    # Parentheses and `=` inside the template parameter list or
    # a requires clause do not disqualify it (cycle 64:
    # `template<class T = void> struct enable_if;`,
    # `requires (!same_as<I, S> && copyable<I>) class
    # common_iterator;` were dropped); the tail after the name
    # must still be empty, `final`, or a base/underlying clause,
    # which excludes elaborated uses in signatures and
    # variables (`void f(class X*)`, `class X* p`).
    m = CLASS_RE.search(strip_template_params(decl))
    if m and not decl.startswith(("using ", "typedef ", "return ")):
        tail = strip_template_params(decl)[m.end():].strip()
        if tail in ("", "final") or tail.startswith(":"):
            subject = subject_for(scope, m.group(2))
            patch.emit(title, subject, m.group(1).split()[0], decl,
                       owner_desc(scope), deprecated, "types")
            return
    # function / method / constructor / destructor / operator.
    # The `=` guard reads the template-stripped body: a default
    # template argument (`template<class U = T> optional
    # &operator=(U&&)`, cycle 64) is not an initializer.
    body = strip_template_params(decl)
    fm = FUNC_NAME_RE.search(body)
    if fm and "=" not in body[:fm.start()]:
        name = re.sub(r"\s+", "", fm.group(1)) if fm.group(1).startswith("operator") else fm.group(1)
        # A hyphen-adjacent name is part of an exposition-only
        # hyphenated placeholder (runtime-format-string(...),
        # cycle 68), not a written function name. Parameter
        # placeholders (format-string<Args...>) do not touch the
        # declared name and stay.
        if ((fm.start() > 0 and body[fm.start() - 1] == "-")
                or body[fm.start() + len(fm.group(1)):].startswith("-")):
            return
        if name in ("if", "while", "for", "return", "sizeof", "alignof",
                    "noexcept", "decltype", "static_cast", "const_cast",
                    "reinterpret_cast", "dynamic_cast"):
            return
        subject = subject_for(scope, name)
        in_class = scope[-1][0] == "class"
        kind_word = "method" if in_class else "function"
        patch.emit(title, subject, kind_word, decl, owner_desc(scope),
                   deprecated, "members" if in_class else "functions")
        return
    # variable / constant. Parentheses in the initializer do
    # not disqualify it (cycle 64: `inline constexpr size_t
    # dynamic_extent = numeric_limits<size_t>::max();`); the
    # declared name is the identifier before the first `=`
    # outside the template parameter list, else the last
    # identifier after dropping trailing synopsis placeholder
    # residue (`inline constexpr unspecified as_rvalue )
    # unspecified`).
    body = strip_template_params(decl)
    if "(" not in body.split("=", 1)[0]:
        if "=" in body:
            m = re.search(rf"\b({IDENT})\s*(?:\[[^\]]*\])?\s*$",
                          body.split("=", 1)[0])
        else:
            m = re.search(rf"\b({IDENT})\s*(?:\[[^\]]*\])?\s*$",
                          re.sub(r"(?:\s*(?:unspecified|\)))+\s*$",
                                 "", body))
        if m and not decl.startswith(("return", "extern \"C\"")):
            name = m.group(1)
            # Hyphen-adjacent variable names are exposition-only
            # placeholders (format-arg-store, cycle 68).
            src = body.split("=", 1)[0] if "=" in body else body
            if m.start() > 0 and src[m.start() - 1] == "-":
                return
            if name in ("int", "void", "bool", "char", "long", "unsigned",
                        "size_t", "auto", "unspecified", "operator"):
                return
            subject = subject_for(scope, name)
            patch.emit(title, subject, "variable", decl, owner_desc(scope),
                       deprecated, "variables")


def main():
    src, out_dir, version = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    include = src / "libcxx" / "include"
    patch = Patch()
    manifest_files = {}
    headers = sorted(p for p in include.iterdir()
                     if p.is_file() and not p.name.startswith("__")
                     and p.name not in ("CMakeLists.txt", "module.modulemap",
                                        "__config_site.in")
                     and not p.name.endswith(".in"))
    for header in headers:
        text = header.read_text(errors="replace")
        manifest_files[header.name] = hashlib.sha256(
            text.encode()).hexdigest()
        blocks = re.findall(r"/\*(.*?)\*/", text, flags=re.S)
        for block in blocks:
            # Cycle 68: some synopses (execution, format, print,
            # stop_token) never say "synopsis"; they open with a
            # namespace std declaration instead.
            if ("synopsis" in block[:200]
                    or (re.match(r"\s*namespace\s+std\b", block)
                        and block.count(";") >= 3)):
                parse_synopsis(patch, header.name, block)
    # Alias-owner surface: members of basic_string are written
    # std::string::size by users (cycle-35 written-form rule).
    # Register those forms on the canonical member facts.
    extra = 0
    new_facts = []
    for kind, title, statement, alias in patch.facts:
        subject = statement.split(" ")[0]
        adds = []
        for ns, alias_name, target in patch.type_aliases:
            prefix = f"{ns}.{target}::" if ns else f"{target}::"
            if subject.startswith(prefix):
                member = subject[len(prefix):]
                owner_q = (ns.replace(".", "::") + "::" if ns else "")
                adds += [f"{subject}={owner_q}{alias_name}::{member}",
                         f"{subject}={alias_name}::{member}",
                         f"{subject}={alias_name}.{member}"]
        if adds:
            extra += len(adds)
            alias = alias + ";" + ";".join(adds)
        new_facts.append((kind, title, statement, alias))
    patch.facts = new_facts
    patch.stats["alias_owner_regs"] = extra
    out_dir.mkdir(parents=True, exist_ok=True)
    with open(out_dir / "facts.tsv", "w") as f:
        for kind, title, statement, alias in patch.facts:
            f.write(f"{kind}\t{title}\t{statement}\t{alias}\n")
    manifest = {
        "patch": f"coding-cpp-stdlib-{version}",
        "source": "llvm/llvm-project libcxx/include synopsis blocks",
        "license": "Apache-2.0 WITH LLVM-exception",
        "version": version,
        "headers": len(headers),
        "facts": len(patch.facts),
        "subjects": len(patch.subjects),
        "stats": patch.stats,
        "files_sha256": manifest_files,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps({k: manifest[k] for k in
                      ("patch", "headers", "facts", "subjects", "stats")}))


if __name__ == "__main__":
    main()
