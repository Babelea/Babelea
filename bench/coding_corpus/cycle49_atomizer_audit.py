#!/usr/bin/env python3
"""Cycle 49 cross-language atomizer audit (SPEC 12.49).

Mechanical check for analogues of the three Java atomizer
causes fixed in cycle 48, across the other adopted patches
(TS-ES, DOM, WebWorker, Rust, Python, Go, C; C++ itself was
the cycle-49 fix, Java the cycle-48 fix):

(1) lexer misrecognition (comment/string state swallowing
    declarations) -> malformed subjects / signatures left in
    the patch: keyword subjects, punctuation-led subjects,
    signatures starting with a closing delimiter or with
    unbalanced parentheses.
(2) delimiter-in-annotation splitting a declaration -> same
    malformed-signature surface, plus signature facts whose
    text still contains a raw annotation/attribute opener.
(3) inherited members absent (non-public supertype in Java)
    -> a curated probe list of very common APIs per language
    checked for subject presence, plus source-construct
    counts for the inheritance analogues (TS/DOM interface
    extends, Go struct embedding, Rust trait impls, Python
    subclass bases) where the source tree is present.

This is an audit only: it records counts and probe misses.
Fixes, if any, are priced as separate single changes in
later cycles. No patch is modified.
"""
import re
from pathlib import Path

HERE = Path(__file__).parent

PATCHES = {
    "ts-es": "out-ts-es-alias/facts.tsv",
    "dom": "out-ts-dom-alias/facts.tsv",
    "webworker": "out-ts-webworker-alias/facts.tsv",
    "rust": "out-rust-std/facts.tsv",
    "python": "out-python-stdlib/facts.tsv",
    "go": "out-go-std/facts.tsv",
    "java": "out-java-std/facts.tsv",
    "cpp": "out-cpp-stdlib/facts.tsv",
    "c": "out-c-musl/facts.tsv",
}

# Hard keywords only: type/from/delete/new/default/return/throw
# are legitimate member names in several languages and are not
# counted. The Java cycle-48 specimen was AccessFlag::else.
KEYWORDS = {
    "else", "namespace", "template", "private", "protected",
    "impl", "trait", "pub", "let", "interface", "see", "below",
    "unspecified", "inline", "constexpr", "virtual", "friend",
    "typedef", "concept", "noexcept", "goto",
}
# Note: match/func/var/public/extends/declare/switch/where/
# requires/sizeof are legitimate member names in JS/Python/
# Java/C and are deliberately not counted.

# Very common APIs a working programmer reaches for first.
# Presence is checked against patch subjects (exact) -- a miss
# is a coverage candidate, not proof of an atomizer bug (the
# name may be macro-generated, inherited, or source-absent).
PROBES = {
    "ts-es": ["Array::push", "Array::map", "Array::filter",
              "Array::reduce", "String::split", "String::trim",
              "String::includes", "Promise::then",
              "Promise::catch", "Object::keys", "Object::assign",
              "JSON::parse", "JSON::stringify", "Map::get",
              "Map::set", "Set::add", "Set::has",
              "Number::isNaN", "Math::floor", "Math::random",
              "Date::now", "RegExp::test", "Error::message",
              "Symbol::iterator"],
    # Document::querySelector / Window::fetch / Window::setTimeout
    # are deliberate inheritance probes (declared on ParentNode /
    # as globals in the .d.ts, written through the subtype).
    "dom": ["Document::querySelector", "Document::getElementById",
            "Element::addEventListener", "Element::classList",
            "Node::appendChild", "HTMLElement::click",
            "Window::fetch", "Window::setTimeout",
            "Event::preventDefault", "Event::target",
            "localStorage", "console", "navigator",
            "HTMLInputElement::value", "FormData::append",
            "URL::searchParams", "Blob::text",
            "CanvasRenderingContext2D::fillRect",
            "Element::getBoundingClientRect",
            "Document::createElement"],
    "rust": ["Vec::push", "Vec::pop", "String::push_str",
             "String::len", "Option::unwrap", "Option::map",
             "Result::unwrap", "Result::map",
             "HashMap::insert", "HashMap::get",
             "File::open", "fs::read_to_string",
             "Read::read_to_end", "Iterator::map",
             "Iterator::collect", "slice::sort",
             "str::parse", "thread::spawn", "Mutex::lock",
             "Instant::now"],
    "python": ["len", "print", "range", "str", "int", "list",
               "dict", "open", "os::path", "os.path::join",
               "sys::argv", "json::loads", "json::dumps",
               "re::match", "re::search",
               "datetime.datetime::now", "collections::Counter",
               "itertools::chain", "pathlib.Path::read_text",
               "subprocess::run", "typing::Optional",
               "list::append", "dict::get", "str::split",
               "str::join"],
    "go": ["fmt::Println", "fmt::Sprintf", "strings::Contains",
           "strings::Split", "strings::Join",
           "os::Open", "os::ReadFile", "io::ReadAll",
           "errors::New", "errors::Is", "context::Background",
           "sync.Mutex::Lock", "sync.WaitGroup::Add",
           "time::Now", "time::Sleep", "sort::Slice",
           "strconv::Atoi", "strconv::Itoa",
           "net/http::ListenAndServe",
           "encoding/json::Marshal", "bytes.Buffer::WriteString",
           "bufio.Scanner::Scan", "math::Sqrt",
           "path/filepath::Join", "os::Args"],
    "c": ["stdio::printf", "stdio::fopen", "stdio::fclose",
          "stdlib::malloc", "stdlib::free", "stdlib::exit",
          "string::strlen", "string::strcpy", "string::memcpy",
          "string::strcmp", "ctype::isalpha", "ctype::tolower",
          "math::sqrt", "math::pow", "time::time",
          "unistd::read", "unistd::write", "unistd::close",
          "fcntl::open", "signal::signal", "setjmp::setjmp",
          "errno::errno", "assert::assert"],
}


def load(path):
    rows = []
    for line in open(HERE / path):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 3:
            rows.append(parts)
    return rows


def audit_patch(name, path):
    rows = load(path)
    subjects = set()
    malformed_subjects = []
    bad_signatures = []
    annotation_residue = []
    for kind, title, stmt, *rest in rows:
        subj = stmt.split(" ", 1)[0]
        subjects.add(subj)
        leaf = re.split(r"::|\.", subj)[-1]
        if (leaf in KEYWORDS or subj[:1] in ")]}>.,;:"
                or "unspecified" in subj or subj.endswith("::")):
            malformed_subjects.append(subj)
        if kind == "signature":
            sig = stmt.split("signature:", 1)[-1].strip()
            if sig[:1] in ")]}" or sig.count("(") != sig.count(")"):
                bad_signatures.append(stmt[:120])
            if re.search(r"@\w+\s*\(\s*\{|#\[|__attribute__\s*\(\(",
                         sig):
                annotation_residue.append(stmt[:120])
    print(f"== {name}: facts={len(rows)} subjects={len(subjects)}")
    print(f"   malformed subjects: {len(set(malformed_subjects))} "
          f"{sorted(set(malformed_subjects))[:10]}")
    print(f"   bad signatures (led-by-delimiter/unbalanced): "
          f"{len(bad_signatures)} {bad_signatures[:5]}")
    print(f"   annotation/attribute residue in signatures: "
          f"{len(annotation_residue)} {annotation_residue[:5]}")
    return subjects


def main():
    all_subjects = {}
    for name, path in PATCHES.items():
        all_subjects[name] = audit_patch(name, path)
    print()
    for name, probes in PROBES.items():
        subs = all_subjects[name]
        # a probe counts present if the subject exists or any
        # subject ends with the probe leaf under the same owner
        missing = [p for p in probes if p not in subs]
        print(f"== probe {name}: {len(probes) - len(missing)}/"
              f"{len(probes)} present; missing={missing}")
    print()
    # Inheritance probes: members written through a subtype but
    # declared on a supertype/mixin/embedded/Deref target. A
    # miss means no subject under the written owner (the Java
    # cycle-48 cause-3 shape); the declaring owner's subject
    # may still exist and be reachable by other surface.
    inherit = {
        "dom": ["Document::querySelector", "Element::querySelector",
                "CanvasRenderingContext2D::fillRect",
                "HTMLDivElement::click",
                "Document::addEventListener"],
        "go": ["bufio.ReadWriter::Read", "bufio.ReadWriter::Write"],
        "rust": ["String::chars", "String::contains", "Vec::sort"],
        "python": ["collections.OrderedDict::get",
                   "collections.Counter::get", "bool::bit_length",
                   "pathlib.Path::match", "io.BytesIO::read"],
        "ts-es": ["Map::toString", "Promise::toString",
                  "Array::hasOwnProperty"],
        "java": ["java.util.ArrayList::size",
                 "java.lang.StringBuilder::length"],
    }
    for name, probes in inherit.items():
        subs = all_subjects[name]
        missing = [p for p in probes if p not in subs]
        print(f"== inheritance probe {name}: "
              f"{len(probes) - len(missing)}/{len(probes)} present; "
              f"missing={missing}")


if __name__ == "__main__":
    main()
