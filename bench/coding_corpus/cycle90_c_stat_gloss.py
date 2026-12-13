#!/usr/bin/env python3
"""Cycle 90 C sys/stat gloss (SPEC 12.90).
Self-authored from general POSIX knowledge, no external text
copied or consulted. Bounded scope: the 79 sys/stat.h
subjects without purpose (S_* mode bits and type tests,
STATX_* masks, UTIME_* sentinels, 64-bit types, stat/chmod/
mkdir/mkfifo/mknod/utimens functions). Sealed fresh40 prices
it; in-set prices dilution. Forms: all, mode (S_*), rest.
Usage: cycle90_c_stat_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss90{FORM}" / "facts.tsv"

_MODE = {
 "S_IEXEC": "Legacy owner execute permission bit for a file",
 "S_IFBLK": "File type value for a block device in a file mode",
 "S_IFCHR": "File type value for a character device in a file mode",
 "S_IFDIR": "File type value for a directory in a file mode",
 "S_IFIFO": "File type value for a fifo pipe in a file mode",
 "S_IFLNK": "File type value for a symbolic link in a file mode",
 "S_IFMT": "Mask extracting the file type bits from a file mode",
 "S_IFREG": "File type value for a regular file in a file mode",
 "S_IFSOCK": "File type value for a socket in a file mode",
 "S_IREAD": "Legacy owner read permission bit for a file",
 "S_IRGRP": "Group read permission bit for a file",
 "S_IROTH": "Other users read permission bit for a file",
 "S_IRUSR": "Owner read permission bit for a file",
 "S_IRWXG": "Group read write execute permission bits mask",
 "S_IRWXO": "Other users read write execute permission bits mask",
 "S_IRWXU": "Owner read write execute permission bits mask",
 "S_ISBLK": "Macro testing whether a file mode describes a block device",
 "S_ISCHR": "Macro testing whether a file mode describes a character device",
 "S_ISDIR": "Macro testing whether a file mode describes a directory",
 "S_ISFIFO": "Macro testing whether a file mode describes a fifo pipe",
 "S_ISGID": "Set group id bit in a file mode",
 "S_ISLNK": "Macro testing whether a file mode describes a symbolic link",
 "S_ISREG": "Macro testing whether a file mode describes a regular file",
 "S_ISSOCK": "Macro testing whether a file mode describes a socket",
 "S_ISUID": "Set user id bit in a file mode",
 "S_ISVTX": "Sticky bit in a file mode restricting deletion in a directory",
 "S_IWGRP": "Group write permission bit for a file",
 "S_IWOTH": "Other users write permission bit for a file",
 "S_IWRITE": "Legacy owner write permission bit for a file",
 "S_IWUSR": "Owner write permission bit for a file",
 "S_IXGRP": "Group execute permission bit for a file",
 "S_IXOTH": "Other users execute permission bit for a file",
 "S_IXUSR": "Owner execute permission bit for a file",
 "S_TYPEISMQ": "Macro testing whether a stat buffer describes a message queue",
 "S_TYPEISSEM": "Macro testing whether a stat buffer describes a semaphore",
 "S_TYPEISSHM": "Macro testing whether a stat buffer describes shared memory",
 "S_TYPEISTMO": "Macro testing whether a stat buffer describes a typed memory object",
}
_REST = {
 "STATX_ALL": "Statx mask requesting all available file attributes",
 "STATX_ATIME": "Statx mask requesting the last access time atime",
 "STATX_BASIC_STATS": "Statx mask requesting the basic stat fields",
 "STATX_BLOCKS": "Statx mask requesting the allocated block count",
 "STATX_BTIME": "Statx mask requesting the file birth creation time",
 "STATX_CTIME": "Statx mask requesting the status change time ctime",
 "STATX_GID": "Statx mask requesting the owner group id",
 "STATX_INO": "Statx mask requesting the inode number",
 "STATX_MODE": "Statx mask requesting the file type and mode",
 "STATX_MTIME": "Statx mask requesting the last modification time mtime",
 "STATX_NLINK": "Statx mask requesting the hard link count",
 "STATX_SIZE": "Statx mask requesting the file size",
 "STATX_TYPE": "Statx mask requesting the file type",
 "STATX_UID": "Statx mask requesting the owner user id",
 "UTIME_NOW": "Sentinel telling utimensat to set a timestamp to the current time",
 "UTIME_OMIT": "Sentinel telling utimensat to leave a timestamp unchanged",
 "blkcnt64_t": "64 bit type counting file system blocks",
 "fchmod": "Function changing permissions of an open file descriptor",
 "fchmodat": "Function changing file permissions relative to a directory file descriptor",
 "fsblkcnt64_t": "64 bit type counting file system blocks in statvfs",
 "fsfilcnt64_t": "64 bit type counting file system files in statvfs",
 "fstat64": "64 bit variant getting file status from an open descriptor",
 "fstatat": "Function getting file status relative to a directory descriptor",
 "fstatat64": "64 bit variant getting file status relative to a directory descriptor",
 "futimens": "Function setting access and modification times of an open file",
 "ino64_t": "64 bit inode number type",
 "lchmod": "Function changing permissions of a symbolic link itself",
 "lstat64": "64 bit variant getting status without following symbolic links",
 "mkdirat": "Function creating a directory relative to a directory descriptor",
 "mkfifo": "Function creating a named pipe fifo special file",
 "mkfifoat": "Function creating a named pipe fifo relative to a directory descriptor",
 "mknod": "Function creating a device special file or fifo node",
 "mknodat": "Function creating a special file node relative to a directory descriptor",
 "off64_t": "64 bit file offset type for large files",
 "st_atime": "Stat field holding the last access time of a file",
 "st_ctime": "Stat field holding the status change time of a file",
 "st_mtime": "Stat field holding the last modification time of a file",
 "stat64": "64 bit variant getting file status by pathname",
 "statx": "Function getting extended file status attributes into a statx buffer",
 "statx_timestamp": "Structure holding a timestamp returned by statx",
 "umask": "Function setting the file mode creation mask for new files",
 "utimensat": "Function setting file timestamps with nanosecond precision relative to a directory",
}

def main():
    groups = {"mode": _MODE, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::stat::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 79, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss90-c-stat-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
