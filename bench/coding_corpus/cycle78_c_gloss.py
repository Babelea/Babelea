#!/usr/bin/env python3
"""Cycle 78 C signal gloss (SPEC 12.78).

Self-authored gloss, same rule as cycles 47-77: written from
general C library knowledge, no external text copied or
consulted. Bounded scope, stated: the 119 signal.h subjects
without a purpose fact (mechanical enumeration in
cycle78_audit.py). Nothing outside the named scope is
glossed. Sealed fresh21 (8 symptom inside signal) prices
it; in-set prices dilution. Forms: all (119), nocode
(siginfo code bands BUS_/CLD_/FPE_/ILL_/POLL_/SEGV_/SI_/
SYS_/TRAP_ excluded), code (those bands only), anchored
(all 119, generic "pointer" wording replaced by handler
routine / address value so the gloss band does not dilute
that query token; all/nocode flipped the C in-set
free/null-pointer query, code alone was flat).

Usage: cycle78_c_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-c-musl-gloss78{FORM}" / "facts.tsv"

_CODE_PREFIXES = ("BUS_", "CLD_", "FPE_", "ILL_", "POLL_",
                  "SEGV_", "SI_", "SYS_", "TRAP_")

_GLOSS = """
BUS_ADRALN|Siginfo code for a misaligned address causing a bus error
BUS_ADRERR|Siginfo code for a nonexistent physical address causing a bus error
BUS_MCEERR_AO|Siginfo code for a hardware memory error detected early
BUS_MCEERR_AR|Siginfo code for a hardware memory error requiring action
BUS_OBJERR|Siginfo code for an object specific hardware error
CLD_CONTINUED|Siginfo code for a stopped child process continuing
CLD_DUMPED|Siginfo code for a child process terminating with a core dump
CLD_EXITED|Siginfo code for a child process exiting normally
CLD_KILLED|Siginfo code for a child process killed by a signal
CLD_STOPPED|Siginfo code for a child process stopping
CLD_TRAPPED|Siginfo code for a traced child process trapping
FPE_FLTDIV|Siginfo code for floating point division by zero
FPE_FLTINV|Siginfo code for an invalid floating point operation
FPE_FLTOVF|Siginfo code for floating point overflow
FPE_FLTRES|Siginfo code for an inexact floating point result
FPE_FLTSUB|Siginfo code for a floating point subscript out of range
FPE_FLTUND|Siginfo code for floating point underflow
FPE_INTDIV|Siginfo code for integer division by zero
FPE_INTOVF|Siginfo code for integer overflow
ILL_BADSTK|Siginfo code for an internal stack error on an illegal instruction
ILL_COPROC|Siginfo code for a coprocessor error on an illegal instruction
ILL_ILLADR|Siginfo code for an illegal addressing mode
ILL_ILLOPC|Siginfo code for an illegal opcode
ILL_ILLOPN|Siginfo code for an illegal operand
ILL_ILLTRP|Siginfo code for an illegal trap instruction
ILL_PRVOPC|Siginfo code for a privileged opcode
ILL_PRVREG|Siginfo code for a privileged register access
NSIG|Number of signals defined by the system
POLL_ERR|Siginfo code for an error condition on a polled descriptor
POLL_HUP|Siginfo code for a hangup on a polled descriptor
POLL_IN|Siginfo code for input available on a polled descriptor
POLL_MSG|Siginfo code for a message available on a polled descriptor
POLL_OUT|Siginfo code for output possible on a polled descriptor
POLL_PRI|Siginfo code for high priority input on a polled descriptor
SA_EXPOSE_TAGBITS|Flag exposing tag bits in the fault address of a signal
SA_NOMASK|Flag not masking the signal while its handler runs
SA_ONESHOT|Flag resetting the signal handler after one delivery
SA_UNSUPPORTED|Flag marking unsupported signal action bits
SEGV_ACCERR|Siginfo code for invalid permission for a mapped object
SEGV_BNDERR|Siginfo code for a failed address bounds check
SEGV_MAPERR|Siginfo code for an address not mapped to an object
SEGV_MTEAERR|Siginfo code for an asynchronous memory tagging error
SEGV_MTESERR|Siginfo code for a synchronous memory tagging error
SEGV_PKUERR|Siginfo code for a protection key access failure
SIGEV_NONE|Notification method delivering no signal for an event
SIGEV_SIGNAL|Notification method delivering a signal for an event
SIGEV_THREAD|Notification method calling a function in a new thread for an event
SIGEV_THREAD_ID|Notification method delivering a signal to a specific thread
SIGRTMAX|Highest numbered real time signal available
SIGRTMIN|Lowest numbered real time signal available
SIG_BLOCK|Operation adding signals to the blocked signal mask
SIG_DFL|Signal disposition taking the default action for a signal
SIG_ERR|Return value indicating a signal function error
SIG_HOLD|Signal disposition holding a signal in the blocked mask
SIG_IGN|Signal disposition ignoring a signal when delivered
SIG_SETMASK|Operation replacing the blocked signal mask with a new set
SIG_UNBLOCK|Operation removing signals from the blocked signal mask
SI_ASYNCIO|Siginfo code for completion of an asynchronous input output request
SI_ASYNCNL|Siginfo code for a name lookup completion signal
SI_KERNEL|Siginfo code for a signal sent by the kernel
SI_MESGQ|Siginfo code for a message queue state change signal
SI_QUEUE|Siginfo code for a signal queued with a value by sigqueue
SI_SIGIO|Siginfo code for input output becoming possible on a descriptor
SI_TIMER|Siginfo code for expiration of a POSIX timer
SI_TKILL|Siginfo code for a signal sent to a specific thread
SI_USER|Siginfo code for a signal sent by a user process with kill
SS_AUTODISARM|Flag disabling an alternate signal stack after delivery
SS_DISABLE|Flag disabling the alternate signal stack
SS_FLAG_BITS|Mask of valid alternate signal stack flags
SS_ONSTACK|Flag indicating execution is on the alternate signal stack
SYS_SECCOMP|Siginfo code for a seccomp filter triggered signal
SYS_USER_DISPATCH|Siginfo code for a syscall user dispatch signal
TRAP_BRANCH|Siginfo code for a branch trap taken by the processor
TRAP_BRKPT|Siginfo code for a breakpoint trap
TRAP_HWBKPT|Siginfo code for a hardware breakpoint or watchpoint trap
TRAP_TRACE|Siginfo code for a single step trace trap
TRAP_UNK|Siginfo code for an unknown trap
killpg|Function sending a signal to every process in a process group
psiginfo|Function printing a message describing a siginfo structure
sa_handler|Field holding the simple signal handler function pointer
sa_sigaction|Field holding the extended signal handler with siginfo
si_addr|Field holding the faulting address of a signal
si_addr_lsb|Field holding the least significant bit of the fault address
si_arch|Field holding the architecture of a seccomp signal
si_band|Field holding the poll band event of a signal
si_call_addr|Field holding the address of a seccomp system call
si_fd|Field holding the descriptor associated with a signal
si_int|Field holding the integer value sent with a queued signal
si_lower|Field holding the lower bound of a faulting address range
si_overrun|Field holding the timer overrun count of a signal
si_pid|Field holding the process id that sent a signal
si_pkey|Field holding the protection key that caused a fault
si_ptr|Field holding the pointer value sent with a queued signal
si_status|Field holding the exit status of a child process signal
si_stime|Field holding the system time used by a child process
si_syscall|Field holding the system call number of a seccomp signal
si_timerid|Field holding the timer id that expired for a signal
si_uid|Field holding the user id that sent a signal
si_upper|Field holding the upper bound of a faulting address range
si_utime|Field holding the user time used by a child process
si_value|Field holding the value sent with a queued signal
sig_atomic_t|Type for an integer accessed atomically in a signal handler
sig_t|Type for a signal handler function pointer
sigandset|Function computing the intersection of two signal sets
sigev_notify_attributes|Field holding thread attributes for event notification
sigev_notify_function|Field holding the callback function for event notification
sigev_notify_thread_id|Field holding the thread id receiving event notification
sigevent|Struct describing how a process is notified of an event
sighandler_t|Type for a signal handler function pointer
sighold|Function adding a signal to the blocked signal mask
sigignore|Function setting a signal disposition to ignore
siginfo_t|Struct describing the cause and origin of a signal
siginterrupt|Function controlling restart of interrupted system calls
sigisemptyset|Function testing whether a signal set is empty
sigorset|Function computing the union of two signal sets
sigpause|Function atomically setting the mask and waiting for a signal
sigrelse|Function removing a signal from the blocked signal mask
sigval|Union holding the value sent with a queued signal
stack_t|Type describing an alternate stack for signal handlers
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        name, text = line.split("|", 1)
        if FORM == "code" and not name.startswith(_CODE_PREFIXES):
            continue
        if FORM == "nocode" and name.startswith(_CODE_PREFIXES):
            continue
        if FORM == "anchored":
            text = text.replace("function pointer", "routine")
            text = text.replace("pointer value", "address value")
        gloss[f"signal::{name}"] = text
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
    print(f"gloss78-signal-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
