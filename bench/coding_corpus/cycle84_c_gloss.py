#!/usr/bin/env python3
"""Cycle 84 C sys/mtio gloss (SPEC 12.84). Self-authored from
general magnetic-tape ioctl knowledge, no external text copied
or consulted. Bounded scope: the 105 sys/mtio.h subjects
without purpose (12 GMT_* status tests, tape operation and
ioctl macros, MT_IS* drive types, MT_ST_* driver options,
5 structs). Sealed fresh32 prices it; in-set prices dilution.
Forms: all, ops (MT* operations + MTIOC* ioctls), status
(GMT_*), drive (MT_IS*/MT_ST_*), struct.
Usage: cycle84_c_gloss.py [form] [src_facts] [out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss84{FORM}" / "facts.tsv"

_GMT = {
 "BOT": "tape is at beginning of tape", "DR_OPEN": "tape drive door is open",
 "D_1600": "tape density is 1600 bpi", "D_6250": "tape density is 6250 bpi",
 "D_800": "tape density is 800 bpi", "EOD": "tape is at end of recorded data",
 "EOF": "tape is at a file mark end of file", "EOT": "tape is at end of tape",
 "IM_REP_EN": "immediate reporting mode is enabled",
 "ONLINE": "tape drive is online with tape loaded",
 "SM": "tape is at a setmark", "WR_PROT": "tape is write protected",
}
_OPS = {
 "MTBSF": "Tape operation backward space over file marks",
 "MTBSFM": "Tape operation backward space over file marks to previous file",
 "MTBSR": "Tape operation backward space over records blocks",
 "MTBSS": "Tape operation backward space over setmarks",
 "MTCOMPRESSION": "Tape operation enable or disable drive data compression",
 "MTEOM": "Tape operation go to end of recorded media data",
 "MTERASE": "Tape operation erase the tape",
 "MTFSF": "Tape operation forward space over file marks",
 "MTFSFM": "Tape operation forward space over file marks to next file",
 "MTFSR": "Tape operation forward space over records blocks",
 "MTFSS": "Tape operation forward space over setmarks",
 "MTIOCGET": "Ioctl get magnetic tape drive status into mtget struct",
 "MTIOCGETCONFIG": "Ioctl get magnetic tape driver configuration",
 "MTIOCPOS": "Ioctl get current tape position into mtpos struct",
 "MTIOCSETCONFIG": "Ioctl set magnetic tape driver configuration",
 "MTIOCTOP": "Ioctl perform magnetic tape operation from mtop struct",
 "MTLOAD": "Tape operation load the tape into the drive",
 "MTLOCK": "Tape operation lock the tape drive door",
 "MTMKPART": "Tape operation format tape with one or two partitions",
 "MTNOP": "Tape operation no operation flush write buffer",
 "MTOFFL": "Tape operation rewind and take tape offline eject",
 "MTRAS1": "Tape operation reserved for drive vendor use one",
 "MTRAS2": "Tape operation reserved for drive vendor use two",
 "MTRAS3": "Tape operation reserved for drive vendor use three",
 "MTRESET": "Tape operation reset the tape drive",
 "MTRETEN": "Tape operation retension the tape wind to end and back",
 "MTREW": "Tape operation rewind tape to beginning",
 "MTSEEK": "Tape operation seek to a tape block address",
 "MTSETBLK": "Tape operation set tape block size fixed or variable",
 "MTSETDENSITY": "Tape operation set tape recording density",
 "MTSETDRVBUFFER": "Tape operation set drive buffer mode and options",
 "MTSETPART": "Tape operation switch active tape partition",
 "MTTELL": "Tape operation report current tape block position",
 "MTUNLOAD": "Tape operation unload eject the tape",
 "MTUNLOCK": "Tape operation unlock the tape drive door",
 "MTWEOF": "Tape operation write end of file mark",
 "MTWSM": "Tape operation write a setmark",
}
_DRIVE = {
 "MT_ISARCHIVESC499": "Drive type identifier Archive SC499 tape drive",
 "MT_ISARCHIVE_2060L": "Drive type identifier Archive 2060L tape drive",
 "MT_ISARCHIVE_2150L": "Drive type identifier Archive 2150L tape drive",
 "MT_ISARCHIVE_5945L2": "Drive type identifier Archive 5945L2 tape drive",
 "MT_ISARCHIVE_VP60I": "Drive type identifier Archive VP60I tape drive",
 "MT_ISCMSJ500": "Drive type identifier CMS J500 tape drive",
 "MT_ISDDS1": "Drive type identifier DDS1 DAT tape drive",
 "MT_ISDDS2": "Drive type identifier DDS2 DAT tape drive",
 "MT_ISEVEREX_FT40A": "Drive type identifier Everex FT40A tape drive",
 "MT_ISFTAPE_FLAG": "Flag marking an ftape floppy tape drive type",
 "MT_ISFTAPE_UNKNOWN": "Drive type identifier unknown ftape drive",
 "MT_ISQIC02": "Drive type identifier QIC02 tape drive",
 "MT_ISQIC02_ALL_FEATURES": "Drive type identifier QIC02 drive with all features",
 "MT_ISSCSI1": "Drive type identifier generic SCSI1 tape drive",
 "MT_ISSCSI2": "Drive type identifier generic SCSI2 tape drive",
 "MT_ISTDC3610": "Drive type identifier Tandberg TDC3610 tape drive",
 "MT_ISTEAC_MT2ST": "Drive type identifier TEAC MT2ST tape drive",
 "MT_ISUNKNOWN": "Drive type identifier unknown tape drive",
 "MT_ISWT5099EEN24": "Drive type identifier Wangtek 5099EEN24 tape drive",
 "MT_ISWT5150": "Drive type identifier Wangtek 5150 tape drive",
 "MT_ST_ASYNC_WRITES": "Driver option asynchronous writes to tape",
 "MT_ST_AUTO_LOCK": "Driver option automatically lock drive door on open",
 "MT_ST_BLKSIZE_MASK": "Driver option mask for block size field in options",
 "MT_ST_BLKSIZE_SHIFT": "Driver option shift for block size field in options",
 "MT_ST_BOOLEANS": "Driver option mask of boolean option flags",
 "MT_ST_BUFFER_WRITES": "Driver option buffer writes in driver before tape",
 "MT_ST_CAN_BSR": "Driver option drive can backward space records",
 "MT_ST_CAN_PARTITIONS": "Driver option drive supports tape partitions",
 "MT_ST_CLEARBOOLEANS": "Driver option clear boolean options command",
 "MT_ST_CLEAR_DEFAULT": "Driver option clear default options command",
 "MT_ST_DEBUGGING": "Driver option enable driver debugging output",
 "MT_ST_DEF_BLKSIZE": "Driver option set default block size command",
 "MT_ST_DEF_COMPRESSION": "Driver option set default compression command",
 "MT_ST_DEF_DENSITY": "Driver option set default density command",
 "MT_ST_DEF_DRVBUFFER": "Driver option set default drive buffer command",
 "MT_ST_DEF_OPTIONS": "Driver option set default options command",
 "MT_ST_DEF_WRITES": "Driver option set default write mode command",
 "MT_ST_DENSITY_MASK": "Driver option mask for density field in options",
 "MT_ST_DENSITY_SHIFT": "Driver option shift for density field in options",
 "MT_ST_FAST_MTEOM": "Driver option fast space to end of media",
 "MT_ST_HPLOADER_OFFSET": "Driver option offset for HP autoloader options",
 "MT_ST_NO_BLKLIMS": "Driver option drive has no block size limits",
 "MT_ST_OPTIONS": "Driver option mask of all driver option bits",
 "MT_ST_READ_AHEAD": "Driver option enable read ahead buffering",
 "MT_ST_SCSI2LOGICAL": "Driver option SCSI2 logical block addressing mode",
 "MT_ST_SETBOOLEANS": "Driver option set boolean options command",
 "MT_ST_SOFTERR_MASK": "Driver option mask for soft error reporting field",
 "MT_ST_SOFTERR_SHIFT": "Driver option shift for soft error reporting field",
 "MT_ST_TWO_FM": "Driver option write two file marks at close",
 "MT_ST_WRITE_THRESHOLD": "Driver option write buffer threshold size option",
 "MT_TAPE_INFO": "Macro defining tape drive type information table entry",
}
_STRUCT = {
 "mt_tape_info": "Struct tape drive type information name and flags",
 "mtconfiginfo": "Struct magnetic tape driver configuration settings",
 "mtget": "Struct magnetic tape drive status type registers and error counts",
 "mtop": "Struct magnetic tape operation code and count for ioctl",
 "mtpos": "Struct current magnetic tape block position",
}

def main():
    gloss = {}
    for suffix, what in _GMT.items():
        gloss[f"sys::mtio::GMT_{suffix}"] = \
            f"Function-like macro testing whether {what} in tape status"
    for name, text in {**_OPS, **_DRIVE, **_STRUCT}.items():
        gloss[f"sys::mtio::{name}"] = text
    if FORM == "ops":
        gloss = {k: v for k, v in gloss.items()
                 if k.split("::")[-1] in _OPS}
    elif FORM == "status":
        gloss = {k: v for k, v in gloss.items() if "::GMT_" in k}
    elif FORM == "drive":
        gloss = {k: v for k, v in gloss.items()
                 if k.split("::")[-1] in _DRIVE}
    elif FORM == "struct":
        gloss = {k: v for k, v in gloss.items()
                 if k.split("::")[-1] in _STRUCT}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m:
            title_alias[m.group(1)] = (title, alias)
    assert set(gloss) <= set(title_alias), set(gloss) - set(title_alias)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss84-mtio-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
