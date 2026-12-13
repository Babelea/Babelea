#!/usr/bin/env python3
"""Cycle 77 C fcntl gloss (SPEC 12.77).

Self-authored gloss, same rule as cycles 47-76: written from
general C library knowledge, no external text copied or
consulted. Bounded scope, stated: the 130 fcntl.h subjects
without a purpose fact (mechanical enumeration in
cycle77_audit.py). Nothing outside the named scope is
glossed. Sealed fresh19 (8 symptom inside fcntl) prices it;
in-set prices dilution. Forms: all (130), nomode (permission
mode S_* band excluded), mode (S_* band only).

Usage: cycle77_c_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-c-musl-gloss77{FORM}" / "facts.tsv"

_GLOSS = """
AT_EACCESS|Flag checking access using effective user and group ids
AT_EMPTY_PATH|Flag allowing an empty path to refer to the descriptor itself
AT_FDCWD|Special directory descriptor meaning the current working directory for relative paths
AT_NO_AUTOMOUNT|Flag suppressing automounting of the final path component
AT_RECURSIVE|Flag applying an operation recursively to a directory tree
AT_REMOVEDIR|Flag removing a directory instead of a file in unlinkat
AT_STATX_DONT_SYNC|Flag returning cached attributes without synchronizing with the server
AT_STATX_FORCE_SYNC|Flag forcing synchronization of attributes with the server
AT_STATX_SYNC_AS_STAT|Flag using the default attribute synchronization behavior
AT_STATX_SYNC_TYPE|Mask selecting the attribute synchronization type flags
AT_SYMLINK_FOLLOW|Flag following a symbolic link to its target file
AT_SYMLINK_NOFOLLOW|Flag operating on a symbolic link itself without following it
DN_ACCESS|Directory notification event for a file being accessed
DN_ATTRIB|Directory notification event for file attributes changing
DN_CREATE|Directory notification event for a file being created
DN_DELETE|Directory notification event for a file being deleted
DN_MODIFY|Directory notification event for a file being modified
DN_MULTISHOT|Flag keeping directory notification active after each event
DN_RENAME|Directory notification event for a file being renamed
FALLOC_FL_KEEP_SIZE|Flag allocating file space without changing the file size
FALLOC_FL_PUNCH_HOLE|Flag punching a hole deallocating a range within a file
FAPPEND|File status flag appending writes at the end of file
FASYNC|File status flag delivering a signal when input or output is possible
FD_CLOEXEC|Descriptor flag closing the descriptor on exec of a new program
FFSYNC|File status flag synchronizing writes to storage
FNDELAY|Legacy name for nonblocking file status
FNONBLOCK|Legacy name for nonblocking input output mode
F_ADD_SEALS|Command adding seals preventing changes to a memory file
F_CANCELLK|Command cancelling a blocking lock request
F_DUPFD_CLOEXEC|Command duplicating a descriptor with close on exec set
F_GETLEASE|Command querying the lease type held on a file
F_GETLK64|Command querying a conflicting record lock with 64 bit offsets
F_GETPIPE_SZ|Command querying the capacity of a pipe buffer
F_GET_FILE_RW_HINT|Command querying the read write lifetime hint of a file
F_GET_RW_HINT|Command querying the read write lifetime hint of a descriptor
F_GET_SEALS|Command querying seals set on a memory file
F_LOCK|Lockf operation locking a file section exclusively
F_NOTIFY|Command requesting directory change notification signals
F_OFD_GETLK|Command querying an open file description record lock
F_OFD_SETLK|Command setting an open file description record lock without waiting
F_OFD_SETLKW|Command setting an open file description record lock waiting if blocked
F_OK|Access test checking whether a file exists
F_OWNER_GID|Signal owner type meaning a process group receives the signal
F_OWNER_PGRP|Signal owner type meaning a process group receives the signal
F_OWNER_PID|Signal owner type meaning one process receives the signal
F_OWNER_TID|Signal owner type meaning one thread receives the signal
F_RDLCK|Record lock type for a shared read lock on a file range
F_SEAL_FUTURE_WRITE|Seal preventing future writes through new mappings of a file
F_SEAL_GROW|Seal preventing a file from growing in size
F_SEAL_SEAL|Seal preventing further seals from being added to a file
F_SEAL_SHRINK|Seal preventing a file from shrinking in size
F_SEAL_WRITE|Seal preventing writes to a memory file
F_SETLEASE|Command setting a lease on a file breaking on conflicting open
F_SETLK64|Command setting a record lock with 64 bit offsets without waiting
F_SETLKW64|Command setting a record lock with 64 bit offsets waiting if blocked
F_SETPIPE_SZ|Command setting the capacity of a pipe buffer
F_SET_FILE_RW_HINT|Command setting the read write lifetime hint of a file
F_SET_RW_HINT|Command setting the read write lifetime hint of a descriptor
F_TEST|Lockf operation testing whether a file section is locked
F_TLOCK|Lockf operation locking a file section without waiting
F_ULOCK|Lockf operation removing a lock from a file section
F_UNLCK|Record lock type removing a lock from a file range
F_WRLCK|Record lock type for an exclusive write lock on a file range
MAX_HANDLE_SZ|Maximum size of a file handle structure
O_ACCMODE|Mask extracting the access mode bits from open flags
O_EXEC|Access mode opening a file for execution only
O_RDONLY|Access mode opening a file for reading only
O_RDWR|Access mode opening a file for both reading and writing
O_SEARCH|Access mode opening a directory for searching only
O_TTY_INIT|Flag initializing terminal settings on open
O_WRONLY|Access mode opening a file for writing only
POSIX_FADV_DONTNEED|Advice that file data will not be needed soon
POSIX_FADV_NOREUSE|Advice that file data will be accessed only once
POSIX_FADV_NORMAL|Advice restoring default file access pattern
POSIX_FADV_RANDOM|Advice that file data will be accessed in random order
POSIX_FADV_SEQUENTIAL|Advice that file data will be accessed sequentially
POSIX_FADV_WILLNEED|Advice that file data will be needed soon
RWF_WRITE_LIFE_NOT_SET|Write lifetime hint value meaning no hint is set
RWH_WRITE_LIFE_EXTREME|Write lifetime hint for data with extremely long lifetime
RWH_WRITE_LIFE_LONG|Write lifetime hint for data with long lifetime
RWH_WRITE_LIFE_MEDIUM|Write lifetime hint for data with medium lifetime
RWH_WRITE_LIFE_NONE|Write lifetime hint for data with no expected lifetime
RWH_WRITE_LIFE_SHORT|Write lifetime hint for data with short lifetime
R_OK|Access test checking read permission on a file
SEEK_CUR|Seek origin relative to the current file position
SEEK_END|Seek origin relative to the end of the file
SEEK_SET|Seek origin relative to the beginning of the file
SPLICE_F_GIFT|Flag gifting pages to the kernel when splicing to a pipe
SPLICE_F_MORE|Flag hinting more data is coming when splicing
SPLICE_F_MOVE|Flag moving pages instead of copying when splicing
SPLICE_F_NONBLOCK|Flag making splice operations nonblocking
SYNC_FILE_RANGE_WAIT_AFTER|Flag waiting for writeback of a file range to finish
SYNC_FILE_RANGE_WAIT_BEFORE|Flag waiting for earlier writeback before starting new writeback
SYNC_FILE_RANGE_WRITE|Flag starting writeback of a dirty file range
S_IRGRP|Permission bit granting group read access to a file
S_IROTH|Permission bit granting others read access to a file
S_IRUSR|Permission bit granting owner read access to a file
S_IRWXG|Permission bits granting group read write and execute access
S_IRWXO|Permission bits granting others read write and execute access
S_IRWXU|Permission bits granting owner read write and execute access
S_ISGID|Mode bit setting group id on execution of a program
S_ISUID|Mode bit setting user id on execution of a program
S_ISVTX|Mode bit sticky bit restricting deletion in a directory
S_IWGRP|Permission bit granting group write access to a file
S_IWOTH|Permission bit granting others write access to a file
S_IWUSR|Permission bit granting owner write access to a file
S_IXGRP|Permission bit granting group execute access to a file
S_IXOTH|Permission bit granting others execute access to a file
S_IXUSR|Permission bit granting owner execute access to a file
W_OK|Access test checking write permission on a file
X_OK|Access test checking execute permission on a file
creat64|Function creating or truncating a file with 64 bit offsets
f_owner_ex|Struct describing the owner receiving signals for a descriptor
fallocate64|Function allocating space in a file with 64 bit offsets
fcntl|Function changing file descriptor flags locks leases and notifications
file_handle|Struct holding a file handle for name to handle operations
flock|Struct describing an advisory record lock region of a file
flock64|Struct describing an advisory record lock with 64 bit offsets
lockf|Function locking or unlocking a section of an open file
lockf64|Function locking a file section with 64 bit offsets
loff_t|Type for a 64 bit file offset
name_to_handle_at|Function obtaining a file handle for a path relative to a directory
off64_t|Type for a 64 bit file offset
open64|Function opening a file with 64 bit offsets enabled
open_by_handle_at|Function opening a file by its handle relative to a mount descriptor
openat64|Function opening a file relative to a directory with 64 bit offsets
posix_fadvise64|Function advising expected access pattern of file data with 64 bit offsets
posix_fallocate64|Function ensuring space is allocated in a file with 64 bit offsets
readahead|Function prefetching file data into the page cache
sync_file_range|Function synchronizing a range of a file with storage
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        name, text = line.split("|", 1)
        if FORM == "mode" and not name.startswith("S_"):
            continue
        if FORM == "nomode" and name.startswith("S_"):
            continue
        gloss[f"fcntl::{name}"] = text
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) (?:is |signature:|purpose:|"
                     r"deprecated)", stmt)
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
    print(f"gloss77-fcntl-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
