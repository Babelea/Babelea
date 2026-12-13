#!/usr/bin/env python3
"""Cycle 96 C sys/mount gloss (SPEC 12.96).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 55 sys/mount.h subjects
without purpose (mount flags, block device ioctl requests,
unmount flags and the mount functions). Sealed fresh53 prices
it; in-set prices dilution.
Forms: all, ms (33 MS_ mount flags), rest (22 block ioctls,
unmount flags and functions). Chained on the adopted route
form when priced second.
Usage: cycle96_c_mount_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss96m{FORM}" / "facts.tsv"

_MS = {
 "MS_ACTIVE": "Mount flag marking a filesystem mount that is active",
 "MS_BIND": "Mount flag requesting a bind mount of an existing directory tree",
 "MS_BORN": "Mount flag marking a newly created mount",
 "MS_DIRSYNC": "Mount flag making directory changes synchronous",
 "MS_I_VERSION": "Mount flag enabling inode version numbers",
 "MS_KERNMOUNT": "Mount flag marking a mount created by the kernel itself",
 "MS_LAZYTIME": "Mount flag deferring access time updates to reduce writes",
 "MS_MANDLOCK": "Mount flag allowing mandatory file locking",
 "MS_MGC_MSK": "Mount flag mask isolating the magic mount flag bits",
 "MS_MGC_VAL": "Mount flag magic value marking mount flags as valid",
 "MS_MOVE": "Mount flag moving an existing mount to a new location",
 "MS_NOATIME": "Mount flag disabling access time updates for files",
 "MS_NODEV": "Mount flag forbidding device files on the filesystem",
 "MS_NODIRATIME": "Mount flag disabling access time updates for directories",
 "MS_NOEXEC": "Mount flag forbidding execution of programs from the filesystem",
 "MS_NOREMOTELOCK": "Mount flag disabling remote file locking",
 "MS_NOSEC": "Mount flag disabling security labels on the filesystem",
 "MS_NOSUID": "Mount flag ignoring set user ID bits on programs",
 "MS_NOSYMFOLLOW": "Mount flag forbidding following symbolic links",
 "MS_NOUSER": "Mount flag marking a mount not owned by a user namespace",
 "MS_POSIXACL": "Mount flag enabling POSIX access control lists",
 "MS_PRIVATE": "Mount flag making mount propagation private",
 "MS_RDONLY": "Mount flag mounting the filesystem read only",
 "MS_REC": "Mount flag applying the operation recursively to submounts",
 "MS_RELATIME": "Mount flag updating access times only relative to modification times",
 "MS_REMOUNT": "Mount flag remounting an already mounted filesystem with new options",
 "MS_RMT_MASK": "Mount flag mask of flags changeable by remounting",
 "MS_SHARED": "Mount flag making mount propagation shared with peers",
 "MS_SILENT": "Mount flag suppressing kernel messages during mounting",
 "MS_SLAVE": "Mount flag making mount propagation slave to a master",
 "MS_STRICTATIME": "Mount flag always updating access times strictly",
 "MS_SYNCHRONOUS": "Mount flag making all writes to the filesystem synchronous",
 "MS_UNBINDABLE": "Mount flag making a mount impossible to bind mount",
}
_REST = {
 "BLKBSZGET": "Block device ioctl request getting the block size",
 "BLKBSZSET": "Block device ioctl request setting the block size",
 "BLKFLSBUF": "Block device ioctl request flushing the buffer cache",
 "BLKFRAGET": "Block device ioctl request getting the filesystem readahead",
 "BLKFRASET": "Block device ioctl request setting the filesystem readahead",
 "BLKGETSIZE": "Block device ioctl request getting the device size in sectors",
 "BLKGETSIZE64": "Block device ioctl request getting the device size in bytes as 64 bit",
 "BLKRAGET": "Block device ioctl request getting the readahead setting",
 "BLKRASET": "Block device ioctl request setting the readahead setting",
 "BLKROGET": "Block device ioctl request getting the read only flag",
 "BLKROSET": "Block device ioctl request setting the read only flag",
 "BLKRRPART": "Block device ioctl request rereading the partition table",
 "BLKSECTGET": "Block device ioctl request getting the maximum sectors per request",
 "BLKSECTSET": "Block device ioctl request setting the maximum sectors per request",
 "BLKSSZGET": "Block device ioctl request getting the sector size",
 "MNT_DETACH": "Unmount flag detaching the mount lazily when it becomes unused",
 "MNT_EXPIRE": "Unmount flag marking the mount to expire if unused",
 "MNT_FORCE": "Unmount flag forcing unmount even if busy",
 "UMOUNT_NOFOLLOW": "Unmount flag refusing to follow symbolic links for the target",
 "mount": "Function attaching a filesystem at a directory mount point",
 "umount": "Function detaching a mounted filesystem from its mount point",
 "umount2": "Function detaching a mounted filesystem with unmount flags",
}

def main():
    groups = {"ms": _MS, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::mount::{name}": text for name, text in chosen.items()}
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
    print(f"gloss96-c-mount-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
