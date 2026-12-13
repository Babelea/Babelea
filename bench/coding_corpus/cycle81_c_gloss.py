#!/usr/bin/env python3
"""Cycle 81 C unistd gloss (SPEC 12.81).

Self-authored gloss, same rule as cycles 47-80: written from
general POSIX / Linux C library knowledge, no external text
copied or consulted. Bounded scope, stated: the 117 unistd.h
subjects without a purpose fact (mechanical enumeration in
cycle81_audit.py). Nothing outside the named scope is
glossed. Sealed fresh27 (8 symptom inside unistd) prices it;
in-set prices dilution. Forms: all (117), func (85 function
subjects), macrovar (28 macro + 4 variable subjects).

Usage: cycle81_c_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-c-musl-gloss81{FORM}" / "facts.tsv"

_GLOSS = """
F_LOCK|Lockf command locking a file section exclusively
F_OK|Access mode testing whether a file exists
F_TEST|Lockf command testing whether a file section is locked
F_TLOCK|Lockf command locking a file section without waiting
F_ULOCK|Lockf command unlocking a file section
L_INCR|Legacy seek origin relative to the current position
L_SET|Legacy seek origin at the start of the file
L_XTND|Legacy seek origin relative to the end of the file
NULL|Macro for an empty address constant
POSIX_CLOSE_RESTART|Close flag restarting close after interruption
R_OK|Access mode testing read permission on a file
SEEK_CUR|Seek origin relative to the current file position
SEEK_DATA|Seek origin finding the next data extent in a file
SEEK_END|Seek origin relative to the end of the file
SEEK_HOLE|Seek origin finding the next hole in a file
SEEK_SET|Seek origin at the start of the file
STDERR_FILENO|File descriptor number of standard error
STDIN_FILENO|File descriptor number of standard input
STDOUT_FILENO|File descriptor number of standard output
W_OK|Access mode testing write permission on a file
X_OK|Access mode testing execute permission on a file
acct|Function enabling process accounting to a file
brk|Function setting the end of the process data segment
chroot|Function changing the root directory of the process
confstr|Function reading a configuration string value
copy_file_range|Function copying data between files inside the kernel
crypt|Function hashing a password with a salt
ctermid|Function returning the name of the controlling terminal
daemon|Function detaching the process to run in the background
dup3|Function duplicating a file descriptor with flags
eaccess|Function testing file access with effective user identity
encrypt|Function encrypting a block with the legacy DES algorithm
endusershell|Function closing the list of valid user shells
environ|Variable holding the process environment strings
euidaccess|Function testing file access with effective user identity
execle|Function executing a program with an explicit environment
execlp|Function executing a program searched in the path
execvp|Function executing a program from an argument array searched in the path
execvpe|Function executing a program from an argument array with environment searched in the path
faccessat|Function checking file access permission relative to a directory descriptor
fchdir|Function changing the working directory through a descriptor
fchown|Function changing ownership of an open file
fchownat|Function changing ownership relative to a directory descriptor
fdatasync|Function flushing file data to storage without metadata
fexecve|Function executing a program from an open file descriptor
fpathconf|Function reading a configuration limit for an open file
fsync|Function flushing file data and metadata to storage
ftruncate64|Function truncating an open file to a 64 bit length
get_current_dir_name|Function returning the current working directory name
getdomainname|Function returning the NIS domain name of the host
getdtablesize|Function returning the size of the descriptor table
getegid|Function returning the effective group identity
getentropy|Function filling a buffer with random bytes from the kernel
getgid|Function returning the real group identity
getgroups|Function returning the supplementary group identities
gethostid|Function returning the numeric host identifier
gethostname|Function returning the name of the host machine
getlogin|Function returning the login name of the user
getlogin_r|Function returning the login name into a caller buffer
getpagesize|Function returning the memory page size
getpass|Function reading a password from the terminal without echo
getpgid|Function returning the process group of a process
getpgrp|Function returning the process group of the caller
getresgid|Function returning real effective and saved group identities
getresuid|Function returning real effective and saved user identities
getsid|Function returning the session identity of a process
gettid|Function returning the thread identity of the caller
getusershell|Function returning the next valid user shell name
issetugid|Function testing whether the process ran setuid or setgid
lchown|Function changing ownership of a symbolic link itself
linkat|Function creating a hard link relative to directory descriptors
lockf|Function locking or unlocking a section of a file
lockf64|Function locking a file section with a 64 bit length
lseek64|Function moving the file position with a 64 bit offset
nice|Function adjusting the scheduling priority of the process
off64_t|Type of a 64 bit file offset
optarg|Variable holding the argument of the current option
optopt|Variable holding the unrecognized option character
optreset|Variable resetting option parsing state
pathconf|Function reading a configuration limit for a path
pipe2|Function creating a pipe with flags such as close on exec
posix_close|Function closing a descriptor with restart semantics
pread|Function reading from a file at a given offset
pread64|Function reading from a file at a 64 bit offset
pwrite|Function writing to a file at a given offset
pwrite64|Function writing to a file at a 64 bit offset
readlinkat|Function reading a symbolic link relative to a directory descriptor
sbrk|Function growing or shrinking the process data segment
setdomainname|Function setting the NIS domain name of the host
setegid|Function setting the effective group identity
seteuid|Function setting the effective user identity
setgid|Function setting the group identity of the process
setgroups|Function setting the supplementary group identities
sethostname|Function setting the name of the host machine
setpgid|Function setting the process group of a process
setpgrp|Function making the caller a process group leader
setregid|Function setting real and effective group identities
setresgid|Function setting real effective and saved group identities
setresuid|Function setting real effective and saved user identities
setreuid|Function setting real and effective user identities
setsid|Function creating a new session and process group
setuid|Function setting the user identity of the process
setusershell|Function opening the list of valid user shells
swab|Function swapping adjacent bytes while copying
symlinkat|Function creating a symbolic link relative to a directory descriptor
sync|Function scheduling all filesystem buffers to be written
syncfs|Function flushing all data of one filesystem to storage
syscall|Function invoking a kernel system call by number
sysconf|Function reading a system configuration limit value
tcgetpgrp|Function returning the foreground process group of a terminal
tcsetpgrp|Function setting the foreground process group of a terminal
truncate64|Function truncating a named file to a 64 bit length
ttyname_r|Function returning the terminal name into a caller buffer
ualarm|Function scheduling an alarm signal in microseconds
unlinkat|Function removing a name relative to a directory descriptor
vfork|Function creating a child process sharing the address space until exec
vhangup|Function simulating a hangup on the controlling terminal
"""


def main() -> None:
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    kind_of = {}
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? (\S+)", stmt)
        if kind == "kind" and m:
            kind_of[m.group(1)] = m.group(2)
            title_alias[m.group(1)] = (title, alias)
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        name, text = line.split("|", 1)
        subj = f"unistd::{name}"
        k = kind_of.get(subj)
        if FORM == "func" and k != "function":
            continue
        if FORM == "macrovar" and k == "function":
            continue
        gloss[subj] = text
    assert set(gloss) <= set(title_alias), (
        set(gloss) - set(title_alias))
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title,
                    f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss81-unistd-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
