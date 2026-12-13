#!/usr/bin/env python3
"""Cycle 80 C scsi/scsi gloss (SPEC 12.80).

Self-authored gloss, same rule as cycles 47-79: written from
general SCSI / Linux C library knowledge, no external text
copied or consulted. Bounded scope, stated: the 130
scsi/scsi.h subjects without a purpose fact (mechanical
enumeration in cycle80_audit.py). Nothing outside the named
scope is glossed. Sealed fresh25 (8 symptom inside scsi)
prices it; in-set prices dilution. Forms: all (130),
cmd (command/status/sense/message band, no TYPE_*/ioctl),
typeioctl (TYPE_* + SCSI_IOCTL_* + struct remainder),
anchored (all 130, generic "pointer"/"does" wording
replaced by position/fails wording so the gloss band does
not dilute those query tokens; all/cmd flipped the C
in-set free/null-pointer query, as in cycle 78 signal;
pointer-only anchoring measured identical, still flipped),
cmdtype (command opcode + peripheral type + ioctl + struct
band only, by gloss-text class; sense/status/message/queue
band excluded).

Usage: cycle80_c_gloss.py [form] [src_facts] [out_dir]
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else \
    HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else \
    HERE / f"out-c-musl-gloss80{FORM}" / "facts.tsv"

_GLOSS = """
ABORT|SCSI message aborting the current command
ABORTED_COMMAND|SCSI sense key for a command aborted by the target
ALLOW_MEDIUM_REMOVAL|SCSI command allowing or preventing medium removal
BLANK_CHECK|SCSI sense key for encountering blank or unwritten medium
BUSY|SCSI status meaning the target is busy
BUS_DEVICE_RESET|SCSI message resetting the target device
CHANGE_DEFINITION|SCSI command changing the operating definition of a device
CHECK_CONDITION|SCSI status meaning sense data is available after an error
COMMAND_COMPLETE|SCSI message marking a command as complete
COMMAND_TERMINATED|SCSI status meaning the command was terminated
COMPARE|SCSI command comparing data with the medium
CONDITION_GOOD|SCSI status meaning a condition was met successfully
COPY|SCSI command copying data between devices
COPY_ABORTED|SCSI sense key for a copy operation that was aborted
COPY_VERIFY|SCSI command copying data and verifying the result
DATA_PROTECT|SCSI sense key for a write protected medium
DISCONNECT|SCSI message disconnecting from the bus temporarily
ERASE|SCSI command erasing data on the medium
EXTENDED_EXTENDED_IDENTIFY|SCSI extended message identifying a logical unit
EXTENDED_MESSAGE|SCSI message code introducing an extended message
EXTENDED_MODIFY_DATA_POINTER|SCSI extended message modifying the data pointer
EXTENDED_SDTR|SCSI extended message negotiating synchronous data transfer
EXTENDED_WDTR|SCSI extended message negotiating wide data transfer
FORMAT_UNIT|SCSI command formatting the medium of a unit
GOOD|SCSI status meaning the command completed successfully
HARDWARE_ERROR|SCSI sense key for a hardware failure
HEAD_OF_QUEUE_TAG|SCSI queue tag placing a command at the head of the queue
ILLEGAL_REQUEST|SCSI sense key for an invalid command or parameter
INITIATE_RECOVERY|SCSI message starting error recovery
INITIATOR_ERROR|SCSI message reporting an initiator detected error
INQUIRY|SCSI command asking a device for identity and capabilities
INTERMEDIATE_C_GOOD|SCSI status for an intermediate linked command condition met
INTERMEDIATE_GOOD|SCSI status for an intermediate linked command success
LINKED_CMD_COMPLETE|SCSI message completing a linked command
LINKED_FLG_CMD_COMPLETE|SCSI message completing a linked command with flag
LOCK_UNLOCK_CACHE|SCSI command locking or unlocking the device cache
LOG_SELECT|SCSI command selecting log parameters to set
LOG_SENSE|SCSI command reading log pages from a device
MEDIUM_ERROR|SCSI sense key for an error in the medium itself
MEDIUM_SCAN|SCSI command scanning the medium for defects
MESSAGE_REJECT|SCSI message rejecting an unsupported message
MISCOMPARE|SCSI sense key for data that does not match the medium
MODE_SELECT|SCSI command setting mode parameters with a short header
MODE_SELECT_10|SCSI command setting mode parameters with a long header
MODE_SENSE|SCSI command reading mode parameters with a short header
MODE_SENSE_10|SCSI command reading mode parameters with a long header
MOVE_MEDIUM|SCSI command moving medium between elements of a changer
MSG_PARITY_ERROR|SCSI message reporting a parity error
NOP|SCSI message doing nothing, used for padding
NOT_READY|SCSI sense key for a unit that is not ready
NO_SENSE|SCSI sense key meaning no specific sense information
ORDERED_QUEUE_TAG|SCSI queue tag ordering a command in the queue
PERSISTENT_RESERVE_IN|SCSI command reading persistent reservation state
PERSISTENT_RESERVE_OUT|SCSI command registering or reserving persistently
PRE_FETCH|SCSI command prefetching data into the device cache
QUEUE_FULL|SCSI status meaning the command queue is full
READ_10|SCSI ten byte command reading blocks from a device
READ_12|SCSI twelve byte command reading blocks from a device
READ_6|SCSI six byte command reading blocks from a device
READ_BLOCK_LIMITS|SCSI command reading block size limits of a tape device
READ_BUFFER|SCSI command reading data from the device buffer
READ_CAPACITY|SCSI command reading the capacity of a disk
READ_DEFECT_DATA|SCSI command reading the defect list of a disk
READ_ELEMENT_STATUS|SCSI command reading element status of a medium changer
READ_LONG|SCSI command reading a block with its error correction bytes
READ_POSITION|SCSI command reading the current position of a tape
READ_REVERSE|SCSI command reading tape blocks in reverse direction
READ_TOC|SCSI command reading the table of contents of a disc
REASSIGN_BLOCKS|SCSI command reassigning defective blocks to spares
RECEIVE_DIAGNOSTIC|SCSI command receiving diagnostic results from a device
RECOVERED_ERROR|SCSI sense key for an error recovered by the device
RECOVER_BUFFERED_DATA|SCSI command recovering buffered data from a tape
RELEASE|SCSI command releasing a reservation with a short form
RELEASE_10|SCSI command releasing a reservation with a long form
RELEASE_RECOVERY|SCSI message releasing error recovery
REQUEST_SENSE|SCSI command requesting sense data after an error
RESERVATION_CONFLICT|SCSI status meaning the unit is reserved by another initiator
RESERVE|SCSI command reserving a unit with a short form
RESERVE_10|SCSI command reserving a unit with a long form
RESTORE_POINTERS|SCSI message restoring saved data pointers
REZERO_UNIT|SCSI command returning a unit to its zero position
SAVE_POINTERS|SCSI message saving the current data pointers
SCSI_IOCTL_GET_BUS_NUMBER|Ioctl getting the SCSI bus number of a device
SCSI_IOCTL_GET_IDLUN|Ioctl getting the target id and lun of a device
SCSI_IOCTL_PROBE_HOST|Ioctl probing a SCSI host adapter
SCSI_IOCTL_TAGGED_DISABLE|Ioctl disabling tagged command queueing
SCSI_IOCTL_TAGGED_ENABLE|Ioctl enabling tagged command queueing
SEARCH_EQUAL|SCSI command searching for data equal to a pattern
SEARCH_EQUAL_12|SCSI twelve byte command searching for equal data
SEARCH_HIGH|SCSI command searching for data greater than a pattern
SEARCH_HIGH_12|SCSI twelve byte command searching for greater data
SEARCH_LOW|SCSI command searching for data less than a pattern
SEARCH_LOW_12|SCSI twelve byte command searching for lesser data
SEEK_10|SCSI ten byte command seeking to a block address
SEEK_6|SCSI six byte command seeking to a block address
SEND_DIAGNOSTIC|SCSI command sending a diagnostic test to a device
SEND_VOLUME_TAG|SCSI command sending a volume tag to a changer element
SET_LIMITS|SCSI command setting block limits for a device
SET_WINDOW|SCSI command setting a window for a scanner
SIMPLE_QUEUE_TAG|SCSI queue tag for a simple queued command
SPACE|SCSI command spacing forward or backward on tape
START_STOP|SCSI command starting or stopping a unit
STATUS_MASK|Mask extracting the status bits from a SCSI status byte
SYNCHRONIZE_CACHE|SCSI command flushing cached data to the medium
TEST_UNIT_READY|SCSI command checking whether a unit is ready
TYPE_DISK|SCSI peripheral type for a direct access disk device
TYPE_ENCLOSURE|SCSI peripheral type for an enclosure services device
TYPE_MEDIUM_CHANGER|SCSI peripheral type for a medium changer device
TYPE_MOD|SCSI peripheral type for a magneto optical device
TYPE_NO_LUN|SCSI peripheral type meaning no logical unit is present
TYPE_PROCESSOR|SCSI peripheral type for a processor device
TYPE_ROM|SCSI peripheral type for a read only memory device
TYPE_SCANNER|SCSI peripheral type for a scanner device
TYPE_TAPE|SCSI peripheral type for a sequential access tape device
TYPE_WORM|SCSI peripheral type for a write once read many device
UNIT_ATTENTION|SCSI sense key for a unit attention condition such as reset
UPDATE_BLOCK|SCSI command updating a block on the medium
VERIFY|SCSI command verifying data on the medium
VOLUME_OVERFLOW|SCSI sense key for volume overflow on tape
WRITE_10|SCSI ten byte command writing blocks to a device
WRITE_12|SCSI twelve byte command writing blocks to a device
WRITE_6|SCSI six byte command writing blocks to a device
WRITE_BUFFER|SCSI command writing data into the device buffer
WRITE_FILEMARKS|SCSI command writing filemarks on tape
WRITE_LONG|SCSI command writing a block with error correction bytes
WRITE_LONG_2|SCSI command writing a long block with a longer header
WRITE_SAME|SCSI command writing the same block pattern repeatedly
WRITE_VERIFY|SCSI command writing data and verifying it on the medium
WRITE_VERIFY_12|SCSI twelve byte command writing and verifying data
ccs_modesel_head|Struct header of a CCS mode select parameter list
"""


def main() -> None:
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        name, text = line.split("|", 1)
        bounded = name.startswith(("TYPE_", "SCSI_IOCTL_")) \
            or name == "ccs_modesel_head"
        if FORM == "cmd" and bounded:
            continue
        if FORM == "typeioctl" and not bounded:
            continue
        if FORM == "cmdtype" and not (
                re.match(r"SCSI (ten|twelve|six) byte command", text)
                or text.startswith("SCSI command")
                or "peripheral type" in text
                or text.startswith(("Ioctl", "Struct"))):
            continue
        if FORM == "anchored":
            text = text.replace("data pointer", "data position")
            text = text.replace("data pointers", "data positions")
            text = text.replace("does not match", "fails to match")
        gloss[f"scsi::scsi::{name}"] = text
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
    print(f"gloss80-scsi-{FORM}: base={len(rows)} "
          f"gloss={len(gloss)} total={len(out)}")


if __name__ == "__main__":
    main()
