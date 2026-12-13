#!/usr/bin/env python3
"""Cycle 89 C sys/ptrace gloss (SPEC 12.89).
Self-authored from general ptrace knowledge, no external text
copied or consulted. Bounded scope: the 83 sys/ptrace.h
subjects without purpose (PTRACE_* requests/events/options,
legacy PT_* aliases, the ptrace function), chained on the
adopted nameser form. Sealed fresh39 prices it; in-set prices
dilution. Forms: all, pt (PTRACE_*), rest (PT_* + function).
Usage: cycle89_c_ptrace_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss89{FORM}" / "facts.tsv"

_PT = {
 "PTRACE_ATTACH": "Ptrace request to attach to and trace a running process",
 "PTRACE_CONT": "Ptrace request to restart a stopped traced process",
 "PTRACE_DETACH": "Ptrace request to detach from a traced process and let it run freely",
 "PTRACE_EVENT_CLONE": "Ptrace event code reported when the traced process clones a thread",
 "PTRACE_EVENT_EXEC": "Ptrace event code reported when the traced process calls execve",
 "PTRACE_EVENT_EXIT": "Ptrace event code reported when the traced process is about to exit",
 "PTRACE_EVENT_FORK": "Ptrace event code reported when the traced process forks",
 "PTRACE_EVENT_SECCOMP": "Ptrace event code reported for a seccomp trap",
 "PTRACE_EVENT_STOP": "Ptrace event code reported for a group stop or seize interrupt",
 "PTRACE_EVENT_VFORK": "Ptrace event code reported when the traced process vforks",
 "PTRACE_EVENT_VFORK_DONE": "Ptrace event code reported when a vfork child finishes sharing memory",
 "PTRACE_GETEVENTMSG": "Ptrace request reading the message for the last ptrace event",
 "PTRACE_GETFPREGS": "Ptrace request reading floating point registers of the traced process",
 "PTRACE_GETFPXREGS": "Ptrace request reading extended floating point registers fpxregs",
 "PTRACE_GETREGS": "Ptrace request reading general purpose registers of the traced process",
 "PTRACE_GETREGSET": "Ptrace request reading a register set regset of the traced process",
 "PTRACE_GETSIGINFO": "Ptrace request reading siginfo for the signal that stopped the tracee",
 "PTRACE_GETSIGMASK": "Ptrace request reading the signal mask of the traced process",
 "PTRACE_GET_RSEQ_CONFIGURATION": "Ptrace request reading restartable sequences rseq configuration",
 "PTRACE_GET_SYSCALL_INFO": "Ptrace request reading information about the stopping system call",
 "PTRACE_INTERRUPT": "Ptrace request to interrupt a seized traced process",
 "PTRACE_KILL": "Ptrace request to kill the traced process with sigkill",
 "PTRACE_LISTEN": "Ptrace request putting a seized tracee into listening state",
 "PTRACE_O_EXITKILL": "Ptrace option killing the tracee when the tracer exits",
 "PTRACE_O_MASK": "Mask of all valid ptrace options",
 "PTRACE_O_SUSPEND_SECCOMP": "Ptrace option suspending seccomp filters of the tracee",
 "PTRACE_O_TRACECLONE": "Ptrace option automatically tracing cloned threads",
 "PTRACE_O_TRACEEXEC": "Ptrace option stopping the tracee at execve",
 "PTRACE_O_TRACEEXIT": "Ptrace option stopping the tracee before exit",
 "PTRACE_O_TRACEFORK": "Ptrace option automatically tracing forked children",
 "PTRACE_O_TRACESECCOMP": "Ptrace option stopping the tracee on seccomp traps",
 "PTRACE_O_TRACESYSGOOD": "Ptrace option marking system call stops with sigtrap plus 0x80",
 "PTRACE_O_TRACEVFORK": "Ptrace option automatically tracing vforked children",
 "PTRACE_O_TRACEVFORKDONE": "Ptrace option stopping after vfork completes",
 "PTRACE_PEEKDATA": "Ptrace request to read a word from the traced process data memory",
 "PTRACE_PEEKSIGINFO": "Ptrace request copying queued siginfo records of the tracee",
 "PTRACE_PEEKSIGINFO_SHARED": "Flag for peeksiginfo reading signals shared with the thread group",
 "PTRACE_PEEKTEXT": "Ptrace request to read a word from the traced process text memory",
 "PTRACE_PEEKUSER": "Ptrace request to read a word from the traced process user area",
 "PTRACE_POKEDATA": "Ptrace request to write a word into the traced process data memory",
 "PTRACE_POKETEXT": "Ptrace request to write a word into the traced process text memory",
 "PTRACE_POKEUSER": "Ptrace request to write a word into the traced process user area",
 "PTRACE_SECCOMP_GET_FILTER": "Ptrace request reading a seccomp filter of the tracee",
 "PTRACE_SECCOMP_GET_METADATA": "Ptrace request reading seccomp filter metadata of the tracee",
 "PTRACE_SEIZE": "Ptrace request to seize and trace a process without stopping it",
 "PTRACE_SETFPREGS": "Ptrace request writing floating point registers of the traced process",
 "PTRACE_SETFPXREGS": "Ptrace request writing extended floating point registers fpxregs",
 "PTRACE_SETOPTIONS": "Ptrace request setting ptrace options for the traced process",
 "PTRACE_SETREGS": "Ptrace request writing general purpose registers of the traced process",
 "PTRACE_SETREGSET": "Ptrace request writing a register set regset of the traced process",
 "PTRACE_SETSIGINFO": "Ptrace request writing siginfo for the stopping signal",
 "PTRACE_SETSIGMASK": "Ptrace request setting the signal mask of the traced process",
 "PTRACE_SINGLESTEP": "Ptrace request to execute one instruction then stop again",
 "PTRACE_SYSCALL": "Ptrace request to restart and stop at the next system call entry or exit",
 "PTRACE_SYSCALL_INFO_ENTRY": "Syscall info kind marking system call entry",
 "PTRACE_SYSCALL_INFO_EXIT": "Syscall info kind marking system call exit",
 "PTRACE_SYSCALL_INFO_NONE": "Syscall info kind marking no system call stop",
 "PTRACE_SYSCALL_INFO_SECCOMP": "Syscall info kind marking a seccomp stop",
 "PTRACE_TRACEME": "Ptrace request a child uses to declare its parent may trace it",
}
_REST = {
 "PT_ATTACH": "Legacy alias of the ptrace attach request",
 "PT_CONTINUE": "Legacy alias of the ptrace continue request",
 "PT_DETACH": "Legacy alias of the ptrace detach request",
 "PT_GETEVENTMSG": "Legacy alias of the ptrace geteventmsg request",
 "PT_GETFPREGS": "Legacy alias reading floating point registers",
 "PT_GETFPXREGS": "Legacy alias reading extended floating point registers",
 "PT_GETREGS": "Legacy alias reading general purpose registers",
 "PT_GETSIGINFO": "Legacy alias reading stopping signal siginfo",
 "PT_KILL": "Legacy alias of the ptrace kill request",
 "PT_READ_D": "Legacy alias reading a word from tracee data memory",
 "PT_READ_I": "Legacy alias reading a word from tracee instruction memory",
 "PT_READ_U": "Legacy alias reading a word from tracee user area",
 "PT_SETFPREGS": "Legacy alias writing floating point registers",
 "PT_SETFPXREGS": "Legacy alias writing extended floating point registers",
 "PT_SETOPTIONS": "Legacy alias setting ptrace options",
 "PT_SETREGS": "Legacy alias writing general purpose registers",
 "PT_SETSIGINFO": "Legacy alias writing stopping signal siginfo",
 "PT_STEP": "Legacy alias of the ptrace single step request",
 "PT_SYSCALL": "Legacy alias of the ptrace syscall tracing request",
 "PT_TRACE_ME": "Legacy alias of the ptrace traceme request",
 "PT_WRITE_D": "Legacy alias writing a word to tracee data memory",
 "PT_WRITE_I": "Legacy alias writing a word to tracee instruction memory",
 "PT_WRITE_U": "Legacy alias writing a word to tracee user area",
 "ptrace": "Function to observe and control execution of another process for debugging",
}

def main():
    groups = {"pt": _PT, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::ptrace::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 83, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss89-c-ptrace-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
