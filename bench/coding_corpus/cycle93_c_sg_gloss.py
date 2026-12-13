#!/usr/bin/env python3
"""Cycle 93 C scsi/sg gloss (SPEC 12.93).
Self-authored from general Linux SCSI generic knowledge, no
external text copied or consulted. Bounded scope: the 63
scsi/sg.h subjects without purpose (ioctl commands, transfer
directions, flags, info masks, defaults, header types),
chained on the adopted stdio form. Sealed fresh47 prices it;
in-set prices dilution. Forms: all, cmd (ioctl commands),
rest (constants and types).
Usage: cycle93_c_sg_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl-gloss93all" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss93s{FORM}" / "facts.tsv"

_CMD = {
 "SG_GET_COMMAND_Q": "Ioctl reporting whether command queuing is enabled",
 "SG_GET_KEEP_ORPHAN": "Ioctl reporting whether orphaned commands are kept",
 "SG_GET_LOW_DMA": "Ioctl reporting whether low DMA memory is forced",
 "SG_GET_NUM_WAITING": "Ioctl reporting how many commands are waiting to be read",
 "SG_GET_PACK_ID": "Ioctl reporting the next packet identifier",
 "SG_GET_REQUEST_TABLE": "Ioctl listing the outstanding command requests",
 "SG_GET_RESERVED_SIZE": "Ioctl reporting the reserved buffer size",
 "SG_GET_SCSI_ID": "Ioctl reporting the host channel target and lun of the device",
 "SG_GET_SG_TABLESIZE": "Ioctl reporting the scatter gather table size",
 "SG_GET_TIMEOUT": "Ioctl reporting the current command timeout",
 "SG_GET_TRANSFORM": "Ioctl reporting the command transform setting",
 "SG_GET_VERSION_NUM": "Ioctl returning the SCSI generic driver version number",
 "SG_IO": "Ioctl submitting a SCSI command to a device and waiting for completion",
 "SG_NEXT_CMD_LEN": "Ioctl setting the length of the next command written",
 "SG_SCSI_RESET": "Ioctl resetting the SCSI device bus or host",
 "SG_SET_COMMAND_Q": "Ioctl enabling or disabling command queuing",
 "SG_SET_DEBUG": "Ioctl enabling driver debug output",
 "SG_SET_FORCE_LOW_DMA": "Ioctl forcing use of low DMA memory",
 "SG_SET_FORCE_PACK_ID": "Ioctl forcing packet identifiers to be assigned",
 "SG_SET_KEEP_ORPHAN": "Ioctl keeping orphaned commands instead of discarding them",
 "SG_SET_RESERVED_SIZE": "Ioctl setting the reserved buffer size",
 "SG_SET_TIMEOUT": "Ioctl setting the command timeout",
 "SG_SET_TRANSFORM": "Ioctl setting the command transform behavior",
}
_REST = {
 "SG_BIG_BUFF": "Constant for the large reserved buffer size",
 "SG_DEFAULT_RETRIES": "Constant for the default number of command retries",
 "SG_DEFAULT_TIMEOUT": "Constant for the default command timeout",
 "SG_DEF_COMMAND_Q": "Default setting for command queuing",
 "SG_DEF_FORCE_LOW_DMA": "Default setting for forcing low DMA memory",
 "SG_DEF_FORCE_PACK_ID": "Default setting for forcing packet identifiers",
 "SG_DEF_KEEP_ORPHAN": "Default setting for keeping orphaned commands",
 "SG_DEF_RESERVED_SIZE": "Default reserved buffer size",
 "SG_DEF_UNDERRUN_FLAG": "Default setting for the underrun flag",
 "SG_DXFER_FROM_DEV": "Transfer direction from the device to the host",
 "SG_DXFER_NONE": "Transfer direction with no data movement",
 "SG_DXFER_TO_DEV": "Transfer direction from the host to the device",
 "SG_DXFER_TO_FROM_DEV": "Transfer direction both to and from the device",
 "SG_EMULATED_HOST": "Flag marking an emulated SCSI host adapter",
 "SG_FLAG_DIRECT_IO": "Flag requesting direct IO bypassing the kernel buffer",
 "SG_FLAG_LUN_INHIBIT": "Flag inhibiting substitution of the logical unit number",
 "SG_FLAG_NO_DXFER": "Flag marking a command with no data transfer",
 "SG_INFO_CHECK": "Info bit reporting a check condition status",
 "SG_INFO_DIRECT_IO": "Info value reporting direct IO was used",
 "SG_INFO_DIRECT_IO_MASK": "Mask extracting the direct IO info bits",
 "SG_INFO_INDIRECT_IO": "Info value reporting indirect IO was used",
 "SG_INFO_MIXED_IO": "Info value reporting mixed direct and indirect IO",
 "SG_INFO_OK": "Info value reporting the command completed cleanly",
 "SG_INFO_OK_MASK": "Mask extracting the success info bits",
 "SG_MAX_QUEUE": "Constant for the maximum queued commands",
 "SG_MAX_SENSE": "Constant for the maximum sense data length",
 "SG_SCATTER_SZ": "Constant for the scatter gather segment size",
 "SG_SCSI_RESET_BUS": "Reset scope covering the whole SCSI bus",
 "SG_SCSI_RESET_DEVICE": "Reset scope covering one SCSI device",
 "SG_SCSI_RESET_HOST": "Reset scope covering the host adapter",
 "SG_SCSI_RESET_NOTHING": "Reset scope performing no reset",
 "Sg_io_hdr": "Type alias for the SCSI generic command header",
 "Sg_io_vec": "Type alias for a scatter gather vector element",
 "Sg_req_info": "Type alias for outstanding request information",
 "Sg_scsi_id": "Type alias for the device host channel target and lun",
 "sg_header": "Legacy structure heading a SCSI generic command",
 "sg_io_hdr_t": "Structure carrying a command header with sense and data buffers",
 "sg_iovec_t": "Structure describing one scatter gather buffer segment",
 "sg_req_info_t": "Structure describing one outstanding command request",
 "sg_scsi_id": "Structure holding the host channel target and lun of a device",
}

def main():
    groups = {"cmd": _CMD, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"scsi::sg::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 63, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss93-c-sg-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
