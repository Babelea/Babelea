#!/usr/bin/env python3
"""Cycle 82 Java gloss (SPEC 12.82).

Self-authored gloss, same rule as cycles 47-81: written from
general Java library knowledge, no external text copied or
consulted (OpenJDK prose remains held; this is not it).

Bounded scope, stated: the class-level subjects without a
purpose fact in java.util.spi (10) +
javax.security.auth.callback (10) + java.lang.module (9)
= 29 (mechanical enumeration in cycle82_audit.py). Nothing
outside the named scope is glossed. Sealed fresh42 (8
symptom inside the scope) prices it; in-set prices dilution.
Forms: all (29) and per-package combinations
(spi/callback/module substrings).

Usage: cycle82_java_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-java-std-gloss82{FORM}" / "facts.tsv"

_GLOSS = """
java.util.spi::AbstractResourceBundleProvider|Base provider loading resource bundles for a locale
java.util.spi::CalendarDataProvider|Provider of locale calendar data such as first day of week
java.util.spi::CalendarNameProvider|Provider of localized calendar field names for a locale
java.util.spi::CurrencyNameProvider|Provider of localized currency names and symbols for a locale
java.util.spi::LocaleNameProvider|Provider of localized locale names for display
java.util.spi::LocaleServiceProvider|Base provider of locale sensitive services
java.util.spi::ResourceBundleControlProvider|Provider of resource bundle loading controls
java.util.spi::ResourceBundleProvider|Provider loading resource bundles by name and locale
java.util.spi::TimeZoneNameProvider|Provider of localized time zone names for a locale
java.util.spi::ToolProvider|Command line tool that can be found and run by name
javax.security.auth.callback::Callback|Marker interface for authentication information requests
javax.security.auth.callback::CallbackHandler|Handles callbacks to obtain authentication information from the user
javax.security.auth.callback::ChoiceCallback|Callback asking the user to choose from a list of options
javax.security.auth.callback::ConfirmationCallback|Callback asking the user to confirm with yes or no
javax.security.auth.callback::LanguageCallback|Callback asking the user for a preferred language
javax.security.auth.callback::NameCallback|Callback asking the user for a user name
javax.security.auth.callback::PasswordCallback|Callback asking the user for a password
javax.security.auth.callback::TextInputCallback|Callback asking the user for a line of text input
javax.security.auth.callback::TextOutputCallback|Callback displaying a message to the user
javax.security.auth.callback::UnsupportedCallbackException|Exception when a callback type is not supported
java.lang.module::Configuration|Resolved graph of modules and their dependencies
java.lang.module::FindException|Exception when a module cannot be found
java.lang.module::InvalidModuleDescriptorException|Exception when a module descriptor is malformed
java.lang.module::ModuleDescriptor|Description of a module with name packages and dependencies
java.lang.module::ModuleFinder|Finds modules by name in a repository of modules
java.lang.module::ModuleReader|Reads the contents and resources of a module
java.lang.module::ModuleReference|Reference to a module located by a finder
java.lang.module::ResolutionException|Exception when module resolution fails
java.lang.module::ResolvedModule|Module in a resolved configuration with its dependencies
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        pkg = {"spi": "util.spi::",
               "callback": "auth.callback::",
               "module": "lang.module::"}
        if FORM != "all":
            keys = [k for k in pkg if k in FORM]
            if not any(pkg[k] in subj for k in keys):
                continue
        gloss[subj] = text
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), (
        set(gloss) - set(title_alias))
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss82-java-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
