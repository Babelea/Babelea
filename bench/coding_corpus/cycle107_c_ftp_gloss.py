#!/usr/bin/env python3
"""Cycle 107 C arpa/ftp gloss (SPEC 12.107).
Self-authored from general C/FTP knowledge, no external
text copied or consulted. Bounded scope: the 26 arpa/ftp.h
subjects without purpose (FTP reply classes, transfer
types and formats, structures, modes, and record and block
descriptor values). Sealed fresh74 prices it; in-set prices
dilution.
Forms: all, codes (12 reply class, transfer type and format
values), rest (14 structure, mode, record and block values).
Usage: cycle107_c_ftp_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss107a{FORM}" / "facts.tsv"

_CODES = {
 "COMPLETE": "FTP reply class value for a positive completion reply",
 "CONTINUE": "FTP reply class value for a positive intermediate reply that continues the command",
 "ERROR": "FTP reply class value for a permanent negative completion reply",
 "FORM_C": "FTP transfer format value for carriage control formatting of text",
 "FORM_N": "FTP transfer format value for non print text formatting",
 "FORM_T": "FTP transfer format value for telnet formatting of text",
 "PRELIM": "FTP reply class value for a preliminary reply before the final answer",
 "TRANSIENT": "FTP reply class value for a transient negative completion reply that may succeed later",
 "TYPE_A": "FTP transfer type value for ASCII text data",
 "TYPE_E": "FTP transfer type value for EBCDIC text data",
 "TYPE_I": "FTP transfer type value for image binary data sent as raw bytes",
 "TYPE_L": "FTP transfer type value for local byte size data",
}
_REST = {
 "BLK_BYTECOUNT": "FTP block mode descriptor value marking the byte count part of a block header",
 "BLK_EOF": "FTP block mode descriptor bit marking the end of the transferred file",
 "BLK_EOR": "FTP block mode descriptor bit marking the end of a record in block mode",
 "BLK_ERRORS": "FTP block mode descriptor bit marking that errors were detected in the block",
 "BLK_RESTART": "FTP block mode descriptor bit marking a restart marker in the transferred data",
 "MODE_B": "FTP transfer mode value for block mode with block headers",
 "MODE_C": "FTP transfer mode value for compressed mode that squeezes repeated bytes",
 "MODE_S": "FTP transfer mode value for stream mode sending bytes without block headers",
 "REC_EOF": "FTP record structure value marking the end of the transferred file after a record",
 "REC_EOR": "FTP record structure value marking the end of one record",
 "REC_ESC": "FTP record structure escape value introducing an end marker in record data",
 "STRU_F": "FTP file structure value for a plain sequence of bytes with no records",
 "STRU_P": "FTP file structure value for page structured data with page headers",
 "STRU_R": "FTP file structure value for record structured data split into records",
}

def main():
    groups = {"codes": _CODES, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"arpa::ftp::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 26, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss107-c-ftp-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
