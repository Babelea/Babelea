#!/usr/bin/env python3
"""Cycle 99 C scsi/scsi gloss (SPEC 12.99).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 45 scsi/scsi.h subjects
without purpose (status codes, sense keys, messages and queue
tags). Sealed fresh59 prices it; in-set prices dilution.
Chained on the adopted sys/resource form when priced second.
Forms: all, stat (23 status codes and sense keys), rest (22
messages, queue tags and miscellaneous constants).
Usage: cycle99_c_scsi_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss99s{FORM}" / "facts.tsv"

_STAT = {
 "ABORTED_COMMAND": "Sense key saying a command was aborted by the device",
 "BLANK_CHECK": "Sense key saying blank or unwritten medium was encountered",
 "BUSY": "Status saying the device is busy and the command should be retried later",
 "CHECK_CONDITION": "Status saying an error occurred and sense data is available",
 "COMMAND_TERMINATED": "Status saying a command was terminated by another initiator",
 "CONDITION_GOOD": "Status saying a condition was satisfied and the command completed",
 "COPY_ABORTED": "Sense key saying a copy operation was aborted",
 "DATA_PROTECT": "Sense key saying the medium is write protected",
 "GOOD": "Status saying a command completed successfully",
 "HARDWARE_ERROR": "Sense key saying an unrecoverable hardware failure occurred",
 "ILLEGAL_REQUEST": "Sense key saying a command parameter was invalid",
 "INTERMEDIATE_C_GOOD": "Status saying an intermediate linked command met its condition",
 "INTERMEDIATE_GOOD": "Status saying an intermediate linked command completed successfully",
 "MEDIUM_ERROR": "Sense key saying the storage medium itself is faulty",
 "MISCOMPARE": "Sense key saying compared data did not match the medium",
 "NOT_READY": "Sense key saying the device is not ready to accept commands",
 "NO_SENSE": "Sense key saying there is no specific sense information",
 "QUEUE_FULL": "Status saying the device task queue is full and the command should be retried",
 "RECOVERED_ERROR": "Sense key saying an error occurred but was recovered by the device",
 "RESERVATION_CONFLICT": "Status saying the device is reserved by another initiator",
 "STATUS_MASK": "Mask isolating the status bits of a returned status byte",
 "UNIT_ATTENTION": "Sense key saying the device state changed, for example medium changed or reset",
 "VOLUME_OVERFLOW": "Sense key saying the end of the medium volume was reached while writing",
}
_REST = {
 "ABORT": "Message asking the device to abort the current task",
 "BUS_DEVICE_RESET": "Message resetting the target device and clearing its tasks",
 "COMMAND_COMPLETE": "Message saying the device finished a command and is disconnecting",
 "DISCONNECT": "Message saying the device is disconnecting from the bus temporarily",
 "EXTENDED_EXTENDED_IDENTIFY": "Extended message identifying a logical unit beyond the basic range",
 "EXTENDED_MESSAGE": "Message code introducing an extended message",
 "EXTENDED_MODIFY_DATA_POINTER": "Extended message adjusting the data pointer by an offset",
 "EXTENDED_SDTR": "Extended message negotiating synchronous data transfer timing",
 "EXTENDED_WDTR": "Extended message negotiating wide data transfer width",
 "HEAD_OF_QUEUE_TAG": "Queue tag placing a task at the head of the device queue",
 "INITIATE_RECOVERY": "Message asking the device to start error recovery",
 "INITIATOR_ERROR": "Message reporting an error detected by the initiator",
 "LINKED_CMD_COMPLETE": "Message saying a linked command finished and the next follows",
 "LINKED_FLG_CMD_COMPLETE": "Message saying a linked command with flag finished and the next follows",
 "MESSAGE_REJECT": "Message rejecting an unsupported or invalid message",
 "MSG_PARITY_ERROR": "Message reporting a parity error on the bus",
 "NOP": "Message that does nothing and keeps the connection open",
 "ORDERED_QUEUE_TAG": "Queue tag requiring tasks to run in the order received",
 "RELEASE_RECOVERY": "Message releasing a device from error recovery state",
 "RESTORE_POINTERS": "Message restoring saved data and command pointers",
 "SAVE_POINTERS": "Message saving the current data and command pointers",
 "SIMPLE_QUEUE_TAG": "Queue tag for a queued task with no ordering guarantee",
}

def main():
    groups = {"stat": _STAT, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"scsi::scsi::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 45, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss99-c-scsi-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
