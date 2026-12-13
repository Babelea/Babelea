#!/usr/bin/env python3
"""Cycle 87 Java remaining small-package gloss (SPEC 12.87).
Self-authored, no external text copied or consulted (OpenJDK
prose held). Bounded scope: the 10 class-level subjects
without purpose in java.nio.file.spi (2), java.util.random
(2), javax.net (2), javax.security.auth.x500 (2),
java.nio.charset.spi (1), javax.security.auth.spi (1) --
every remaining package with <=2 unglossed class subjects
except java.util (110) and java.util.concurrent (62).
Sealed fresh48 prices it; in-set prices dilution. Wording
anchored with filesystem provider, random generator, socket
factory, X.500, charset provider, login module vocabulary.
Forms: all, spi (provider/login spi packages), rest
(random+net+x500). Usage: cycle87_java_gloss.py [form]
[src] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-java-std-gloss87{FORM}" / "facts.tsv"

_GLOSS = """
java.nio.file.spi::FileSystemProvider|Service provider creating file system instances for a uri scheme
java.nio.file.spi::FileTypeDetector|Probe class guessing file content type from name or bytes
java.util.random::RandomGenerator|Pseudorandom number generator interface with value streams
java.util.random::RandomGeneratorFactory|Factory looking up random generator algorithms by name
javax.net::SocketFactory|Factory creating client sockets for network connections
javax.net::ServerSocketFactory|Factory creating listening server sockets accepting connections
javax.security.auth.x500::X500Principal|Principal representing an X500 distinguished name identity
javax.security.auth.x500::X500PrivateCredential|Credential holding X500 certificate and private key pair
java.nio.charset.spi::CharsetProvider|Service provider supplying character set charset implementations
javax.security.auth.spi::LoginModule|Authentication login module interface for jaas subject login
"""

def main():
    groups = {"spi": {"java.nio.file.spi", "java.nio.charset.spi",
                      "javax.security.auth.spi"},
              "rest": {"java.util.random", "javax.net",
                       "javax.security.auth.x500"}}
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        pkg = subj.split("::")[0]
        if FORM in groups and pkg not in groups[FORM]:
            continue
        gloss[subj] = text
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss87-java-smallpkg-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
