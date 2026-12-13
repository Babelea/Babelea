#!/usr/bin/env python3
"""Cycle 79 C sys/prctl gloss (SPEC 12.79).

Self-authored gloss, same rule as cycles 47-78: written from
general Linux C library knowledge, no external text copied
or consulted. Bounded scope, stated: the 136 sys/prctl.h
subjects without a purpose fact (mechanical enumeration in
cycle79_audit.py). Nothing outside the named scope is
glossed. Sealed fresh23 (8 symptom inside prctl) prices it;
in-set prices dilution. Forms: all (136), getset (the
PR_GET_*/PR_SET_* operation band only), nogetset (the rest).

Usage: cycle79_c_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-c-musl-gloss79{FORM}" / "facts.tsv"

_GLOSS = """
PR_CAPBSET_DROP|Prctl operation dropping a capability from the bounding set
PR_CAPBSET_READ|Prctl operation reading whether a capability is in the bounding set
PR_CAP_AMBIENT|Prctl operation changing the ambient capability set
PR_CAP_AMBIENT_CLEAR_ALL|Ambient capability action clearing every ambient capability
PR_CAP_AMBIENT_IS_SET|Ambient capability action testing one ambient capability
PR_CAP_AMBIENT_LOWER|Ambient capability action removing one ambient capability
PR_CAP_AMBIENT_RAISE|Ambient capability action adding one ambient capability
PR_ENDIAN_BIG|Endian setting selecting big endian data order
PR_ENDIAN_LITTLE|Endian setting selecting little endian data order
PR_ENDIAN_PPC_LITTLE|Endian setting selecting PowerPC little endian order
PR_FPEMU_NOPRINT|Floating point emulation setting suppressing diagnostic prints
PR_FPEMU_SIGFPE|Floating point emulation setting sending SIGFPE instead
PR_FP_EXC_ASYNC|Floating point exception mode delivering exceptions asynchronously
PR_FP_EXC_DISABLED|Floating point exception mode disabling exception delivery
PR_FP_EXC_DIV|Floating point exception enable for division by zero
PR_FP_EXC_INV|Floating point exception enable for invalid operation
PR_FP_EXC_NONRECOV|Floating point exception mode for nonrecoverable exceptions
PR_FP_EXC_OVF|Floating point exception enable for overflow
PR_FP_EXC_PRECISE|Floating point exception mode delivering exceptions precisely
PR_FP_EXC_RES|Floating point exception enable for inexact result
PR_FP_EXC_SW_ENABLE|Floating point exception mode enabling software delivery
PR_FP_EXC_UND|Floating point exception enable for underflow
PR_FP_MODE_FR|Floating point mode with thirty two general registers
PR_FP_MODE_FRE|Floating point mode enabling the extra register file
PR_GET_CHILD_SUBREAPER|Prctl operation reading the child subreaper attribute
PR_GET_DUMPABLE|Prctl operation reading whether the process can be dumped
PR_GET_ENDIAN|Prctl operation reading the endian setting
PR_GET_FPEMU|Prctl operation reading the floating point emulation setting
PR_GET_FPEXC|Prctl operation reading the floating point exception mode
PR_GET_FP_MODE|Prctl operation reading the floating point register mode
PR_GET_IO_FLUSHER|Prctl operation reading the io flusher attribute
PR_GET_KEEPCAPS|Prctl operation reading whether capabilities survive uid change
PR_GET_NAME|Prctl operation getting the name of the calling thread
PR_GET_NO_NEW_PRIVS|Prctl operation reading the no new privileges attribute
PR_GET_PDEATHSIG|Prctl operation reading the parent death signal
PR_GET_SECCOMP|Prctl operation reading the seccomp mode
PR_GET_SECUREBITS|Prctl operation reading the securebits flags
PR_GET_SPECULATION_CTRL|Prctl operation reading speculation control state
PR_GET_TAGGED_ADDR_CTRL|Prctl operation reading tagged address control
PR_GET_THP_DISABLE|Prctl operation reading transparent hugepage disable state
PR_GET_TID_ADDRESS|Prctl operation reading the clear child tid location
PR_GET_TIMERSLACK|Prctl operation reading the timer slack value
PR_GET_TIMING|Prctl operation reading the timing mode
PR_GET_TSC|Prctl operation reading timestamp counter access state
PR_GET_UNALIGN|Prctl operation reading unaligned access handling
PR_MCE_KILL|Prctl operation setting the machine check kill policy
PR_MCE_KILL_CLEAR|Machine check policy clearing the per thread setting
PR_MCE_KILL_DEFAULT|Machine check policy using the system default
PR_MCE_KILL_EARLY|Machine check policy killing early on corruption
PR_MCE_KILL_GET|Prctl operation reading the machine check kill policy
PR_MCE_KILL_LATE|Machine check policy killing late on corruption
PR_MCE_KILL_SET|Prctl operation setting the machine check kill policy value
PR_MPX_DISABLE_MANAGEMENT|Prctl operation disabling MPX bounds management
PR_MPX_ENABLE_MANAGEMENT|Prctl operation enabling MPX bounds management
PR_MTE_TAG_MASK|Mask of memory tagging allocation tag bits
PR_MTE_TAG_SHIFT|Shift of memory tagging allocation tag bits
PR_MTE_TCF_ASYNC|Memory tagging fault mode reporting faults asynchronously
PR_MTE_TCF_MASK|Mask of memory tagging fault mode bits
PR_MTE_TCF_NONE|Memory tagging fault mode ignoring tag faults
PR_MTE_TCF_SHIFT|Shift of memory tagging fault mode bits
PR_MTE_TCF_SYNC|Memory tagging fault mode reporting faults synchronously
PR_PAC_APDAKEY|Pointer authentication data key A selector
PR_PAC_APDBKEY|Pointer authentication data key B selector
PR_PAC_APGAKEY|Pointer authentication generic key selector
PR_PAC_APIAKEY|Pointer authentication instruction key A selector
PR_PAC_APIBKEY|Pointer authentication instruction key B selector
PR_PAC_GET_ENABLED_KEYS|Prctl operation reading enabled pointer authentication keys
PR_PAC_RESET_KEYS|Prctl operation resetting pointer authentication keys
PR_PAC_SET_ENABLED_KEYS|Prctl operation setting enabled pointer authentication keys
PR_SET_CHILD_SUBREAPER|Prctl operation marking the process as a child subreaper for orphaned descendants
PR_SET_DUMPABLE|Prctl operation setting whether the process memory can be dumped
PR_SET_ENDIAN|Prctl operation setting the endian data order
PR_SET_FPEMU|Prctl operation setting floating point emulation behaviour
PR_SET_FPEXC|Prctl operation setting the floating point exception mode
PR_SET_FP_MODE|Prctl operation setting the floating point register mode
PR_SET_IO_FLUSHER|Prctl operation marking the thread as an io flusher
PR_SET_KEEPCAPS|Prctl operation keeping capabilities across uid change
PR_SET_MM|Prctl operation changing process descriptor fields for checkpoint restore
PR_SET_MM_ARG_END|Descriptor field selector for the argument area end
PR_SET_MM_ARG_START|Descriptor field selector for the argument area start
PR_SET_MM_AUXV|Descriptor field selector for the auxiliary vector
PR_SET_MM_BRK|Descriptor field selector for the heap break
PR_SET_MM_END_CODE|Descriptor field selector for the code segment end
PR_SET_MM_END_DATA|Descriptor field selector for the data segment end
PR_SET_MM_ENV_END|Descriptor field selector for the environment area end
PR_SET_MM_ENV_START|Descriptor field selector for the environment area start
PR_SET_MM_EXE_FILE|Descriptor field selector for the executable identity
PR_SET_MM_MAP|Descriptor field selector for the whole descriptor map
PR_SET_MM_MAP_SIZE|Descriptor field selector for the descriptor map size
PR_SET_MM_START_BRK|Descriptor field selector for the heap start
PR_SET_MM_START_CODE|Descriptor field selector for the code segment start
PR_SET_MM_START_DATA|Descriptor field selector for the data segment start
PR_SET_MM_START_STACK|Descriptor field selector for the stack start
PR_SET_NAME|Prctl operation setting the name of the calling thread
PR_SET_NO_NEW_PRIVS|Prctl operation setting whether the process can gain new privileges
PR_SET_PDEATHSIG|Prctl operation setting the signal sent when the parent thread dies
PR_SET_PTRACER|Prctl operation naming a process allowed to trace this one
PR_SET_PTRACER_ANY|Ptracer value allowing any process to trace this one
PR_SET_SECCOMP|Prctl operation setting the seccomp mode of the calling thread
PR_SET_SECUREBITS|Prctl operation setting the securebits flags
PR_SET_SPECULATION_CTRL|Prctl operation setting speculation control state
PR_SET_SYSCALL_USER_DISPATCH|Prctl operation configuring syscall user dispatch
PR_SET_TAGGED_ADDR_CTRL|Prctl operation setting tagged address control
PR_SET_THP_DISABLE|Prctl operation disabling transparent hugepages
PR_SET_TIMERSLACK|Prctl operation setting the timer slack value
PR_SET_TIMING|Prctl operation setting the timing mode
PR_SET_TSC|Prctl operation setting timestamp counter access
PR_SET_UNALIGN|Prctl operation setting unaligned access handling
PR_SPEC_DISABLE|Speculation control value disabling the mitigation feature
PR_SPEC_DISABLE_NOEXEC|Speculation control value disabling mitigation without exec reset
PR_SPEC_ENABLE|Speculation control value enabling the mitigation feature
PR_SPEC_FORCE_DISABLE|Speculation control value forcing mitigation off permanently
PR_SPEC_INDIRECT_BRANCH|Speculation feature selector for indirect branch speculation
PR_SPEC_NOT_AFFECTED|Speculation state value meaning the cpu is not affected
PR_SPEC_PRCTL|Speculation state value meaning control is via prctl
PR_SPEC_STORE_BYPASS|Speculation feature selector for store bypass speculation
PR_SVE_GET_VL|Prctl operation reading the SVE vector length
PR_SVE_SET_VL|Prctl operation setting the SVE vector length
PR_SVE_SET_VL_ONEXEC|SVE flag applying the vector length at exec
PR_SVE_VL_INHERIT|SVE flag inheriting vector length across exec
PR_SVE_VL_LEN_MASK|Mask of the SVE vector length value bits
PR_SYS_DISPATCH_OFF|Syscall dispatch value turning interception off
PR_SYS_DISPATCH_ON|Syscall dispatch value turning interception on
PR_TAGGED_ADDR_ENABLE|Tagged address flag enabling tag ignoring
PR_TASK_PERF_EVENTS_DISABLE|Prctl operation disabling perf events for the task
PR_TASK_PERF_EVENTS_ENABLE|Prctl operation enabling perf events for the task
PR_TIMING_STATISTICAL|Timing mode using statistical process timing
PR_TIMING_TIMESTAMP|Timing mode using timestamp based process timing
PR_TSC_ENABLE|Timestamp counter value allowing rdtsc instruction use
PR_TSC_SIGSEGV|Timestamp counter value faulting on rdtsc instruction use
PR_UNALIGN_NOPRINT|Unaligned access value fixing silently without print
PR_UNALIGN_SIGBUS|Unaligned access value sending SIGBUS on misalignment
SYSCALL_DISPATCH_FILTER_ALLOW|Syscall dispatch filter value allowing the syscall
SYSCALL_DISPATCH_FILTER_BLOCK|Syscall dispatch filter value blocking the syscall
prctl|Function performing operations on a process or thread
prctl_mm_map|Struct describing process descriptor fields for checkpoint restore
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        name, text = line.split("|", 1)
        if FORM == "getset" and not name.startswith(
                ("PR_GET_", "PR_SET_")):
            continue
        if FORM == "nogetset" and name.startswith(
                ("PR_GET_", "PR_SET_")):
            continue
        gloss[f"sys::prctl::{name}"] = text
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
    print(f"gloss79-prctl-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
