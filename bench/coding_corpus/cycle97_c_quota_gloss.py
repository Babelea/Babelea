#!/usr/bin/env python3
"""Cycle 97 C sys/quota gloss (SPEC 12.97).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 55 sys/quota.h subjects
without purpose (quota commands, validity flags, quota formats,
limit structures and conversion macros). Sealed fresh54 prices
it; in-set prices dilution.
Forms: all, flag (14 QIF_/IIF_ validity flags), rest (41
commands, formats, structures and macros).
Usage: cycle97_c_quota_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss97q{FORM}" / "facts.tsv"

_FLAG = {
 "IIF_ALL": "Quota info validity flag saying every dqinfo field is valid",
 "IIF_BGRACE": "Quota info validity flag saying the block grace period field is valid",
 "IIF_FLAGS": "Quota info validity flag saying the quota flags field is valid",
 "IIF_IGRACE": "Quota info validity flag saying the inode grace period field is valid",
 "QIF_ALL": "Quota validity flag saying every dqblk field is valid",
 "QIF_BLIMITS": "Quota validity flag saying the block limit fields are valid",
 "QIF_BTIME": "Quota validity flag saying the block grace deadline field is valid",
 "QIF_ILIMITS": "Quota validity flag saying the inode limit fields are valid",
 "QIF_INODES": "Quota validity flag saying the current inode count field is valid",
 "QIF_ITIME": "Quota validity flag saying the inode grace deadline field is valid",
 "QIF_LIMITS": "Quota validity flag saying both block and inode limit fields are valid",
 "QIF_SPACE": "Quota validity flag saying the current disk space usage field is valid",
 "QIF_TIMES": "Quota validity flag saying both grace deadline fields are valid",
 "QIF_USAGE": "Quota validity flag saying both space and inode usage fields are valid",
}
_REST = {
 "GRPQUOTA": "Quota type identifier selecting group disk quotas",
 "INITQFNAMES": "Macro initializing the array of quota file name bases",
 "MAXQUOTAS": "Maximum number of quota types supported",
 "MAX_DQ_TIME": "Maximum grace time allowed for exceeding a disk block quota",
 "MAX_IQ_TIME": "Maximum grace time allowed for exceeding an inode quota",
 "NR_DQHASH": "Size of the kernel hash table for cached quota entries",
 "NR_DQUOTS": "Maximum number of cached quota entries kept by the kernel",
 "QCMD": "Macro combining a quota command with a quota type into one value",
 "QFMT_OCFS2": "Quota format identifier for the OCFS2 filesystem quota format",
 "QFMT_VFS_OLD": "Quota format identifier for the original VFS quota format",
 "QFMT_VFS_V0": "Quota format identifier for version zero of the VFS quota format",
 "QFMT_VFS_V1": "Quota format identifier for version one of the VFS quota format",
 "QUOTAFILENAME": "Base file name used for quota files on a filesystem",
 "QUOTAGROUP": "Name of the group allowed to read quota files",
 "Q_GETFMT": "Quota command asking which quota format a filesystem uses",
 "Q_GETINFO": "Quota command reading quota information and grace periods",
 "Q_GETQUOTA": "Quota command reading the limits and usage for one user or group",
 "Q_QUOTAOFF": "Quota command turning quota enforcement off for a filesystem",
 "Q_QUOTAON": "Quota command turning quota enforcement on for a filesystem",
 "Q_SETINFO": "Quota command setting quota information and grace periods",
 "Q_SETQUOTA": "Quota command setting the limits for one user or group",
 "Q_SYNC": "Quota command flushing cached quota data to disk",
 "SUBCMDMASK": "Mask isolating the subcommand bits of a quota command value",
 "SUBCMDSHIFT": "Bit shift position of the subcommand inside a quota command value",
 "USRQUOTA": "Quota type identifier selecting user disk quotas",
 "btodb": "Macro converting a byte count into disk blocks",
 "dbtob": "Macro converting a disk block count into bytes",
 "dq_bhardlimit": "Macro naming the hard block limit field of a quota block structure",
 "dq_bsoftlimit": "Macro naming the soft block limit field of a quota block structure",
 "dq_btime": "Macro naming the block grace deadline field of a quota block structure",
 "dq_curinodes": "Macro naming the current inode count field of a quota block structure",
 "dq_curspace": "Macro naming the current space usage field of a quota block structure",
 "dq_ihardlimit": "Macro naming the hard inode limit field of a quota block structure",
 "dq_isoftlimit": "Macro naming the soft inode limit field of a quota block structure",
 "dq_itime": "Macro naming the inode grace deadline field of a quota block structure",
 "dq_valid": "Macro naming the validity flags field of a quota block structure",
 "dqblk": "Structure holding quota limits, usage and grace deadlines for one identity",
 "dqinfo": "Structure holding filesystem quota information and grace periods",
 "dqoff": "Macro computing the file offset of a quota entry for an identity",
 "fs_to_dq_blocks": "Macro converting filesystem blocks into quota disk blocks",
 "quotactl": "Function controlling disk quotas through quota commands",
}

def main():
    groups = {"flag": _FLAG, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::quota::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 55, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss97-c-quota-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
