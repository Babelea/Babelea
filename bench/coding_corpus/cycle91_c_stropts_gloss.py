#!/usr/bin/env python3
"""Cycle 91 C stropts gloss (SPEC 12.91).
Self-authored from general POSIX knowledge, no external text
copied or consulted. Bounded scope: the 73 stropts.h subjects
without purpose (I_* STREAMS ioctl commands, flush/signal/read
mode macros, strbuf-family structs, ioctl/isastream). Sealed
fresh42 prices it; in-set prices dilution.
Forms: all, cmd (I_*), rest.
Usage: cycle91_c_stropts_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss91{FORM}" / "facts.tsv"

_CMD = {
 "I_ATMARK": "Ioctl command testing whether the stream read pointer is at a marked message",
 "I_CANPUT": "Ioctl command testing whether a band of a stream can accept more data",
 "I_CKBAND": "Ioctl command testing whether a message of a given band is queued on a stream",
 "I_FDINSERT": "Ioctl command inserting a file descriptor into a stream message",
 "I_FIND": "Ioctl command testing whether a named module is present in a stream",
 "I_FLUSH": "Ioctl command flushing the read and write queues of a stream",
 "I_FLUSHBAND": "Ioctl command flushing messages of one priority band of a stream",
 "I_GETBAND": "Ioctl command returning the priority band of the first message on a stream",
 "I_GETCLTIME": "Ioctl command getting the stream close wait timeout",
 "I_GETSIG": "Ioctl command getting the signal events registered for a stream",
 "I_GRDOPT": "Ioctl command getting the read mode option of a stream",
 "I_GWROPT": "Ioctl command getting the write option of a stream",
 "I_LINK": "Ioctl command linking a stream under a multiplexor stream",
 "I_LIST": "Ioctl command listing the modules pushed on a stream",
 "I_LOOK": "Ioctl command returning the name of the top module of a stream",
 "I_NREAD": "Ioctl command counting bytes in the first message queued on a stream",
 "I_PEEK": "Ioctl command peeking at the first message on a stream without removing it",
 "I_PLINK": "Ioctl command persistently linking a stream under a multiplexor",
 "I_POP": "Ioctl command popping the top module off a STREAMS stream",
 "I_PUNLINK": "Ioctl command unlinking a persistently linked stream from a multiplexor",
 "I_PUSH": "Ioctl command pushing a module onto a STREAMS stream",
 "I_RECVFD": "Ioctl command receiving a file descriptor sent through a STREAMS pipe",
 "I_SENDFD": "Ioctl command sending a file descriptor through a STREAMS pipe",
 "I_SETCLTIME": "Ioctl command setting the stream close wait timeout",
 "I_SETSIG": "Ioctl command registering signal events for a stream",
 "I_SRDOPT": "Ioctl command setting the read mode option of a stream",
 "I_STR": "Ioctl command sending an internal ioctl request down a stream",
 "I_SWROPT": "Ioctl command setting the write option of a stream",
 "I_UNLINK": "Ioctl command unlinking a stream from a multiplexor",
}
_REST = {
 "ANYMARK": "Flag asking whether any marked message is at the stream read pointer",
 "FLUSHBAND": "Flush flag discarding messages of one priority band",
 "FLUSHR": "Flush flag discarding the read queue of a stream",
 "FLUSHRW": "Flush flag discarding both the read queue and the write queue of a stream",
 "FLUSHW": "Flush flag discarding the write queue of a stream",
 "FMNAMESZ": "Maximum length of a STREAMS module name",
 "LASTMARK": "Flag asking whether the last marked message is at the stream read pointer",
 "MORECTL": "Flag meaning more control data remains in the stream message",
 "MOREDATA": "Flag meaning more data remains in the stream message",
 "MSG_ANY": "Getmsg flag accepting a message from any priority band",
 "MSG_BAND": "Getmsg flag accepting only messages of a specified priority band",
 "MSG_HIPRI": "Getmsg flag accepting only high priority messages",
 "MUXID_ALL": "Multiplexor id selecting all linked streams for unlink",
 "RMSGD": "Read mode discarding a message after reading part of it",
 "RMSGN": "Read mode keeping message boundaries on stream reads",
 "RNORM": "Read mode treating the stream as a byte stream",
 "RPROTDAT": "Read mode delivering protocol control as data",
 "RPROTDIS": "Read mode discarding protocol control parts of messages",
 "RPROTMASK": "Mask of stream read protocol handling options",
 "RPROTNORM": "Read mode failing reads that hit protocol control",
 "RS_HIPRI": "Receive flag for high priority stream messages",
 "SNDPIPE": "Write option sending zero length messages on a pipe",
 "SNDZERO": "Write option sending a zero length message on stream writes",
 "S_BANDURG": "Signal event for urgent band data arriving on a stream",
 "S_ERROR": "Signal event for an error condition on a stream",
 "S_HANGUP": "Signal event for a hangup on a stream",
 "S_HIPRI": "Signal event for a high priority message arriving on a stream",
 "S_INPUT": "Signal event for input arriving on a stream",
 "S_MSG": "Signal event for a signal message arriving on a stream",
 "S_OUTPUT": "Signal event for output space becoming available on a stream",
 "S_RDBAND": "Signal event for band data arriving on a stream",
 "S_RDNORM": "Signal event for normal data arriving on a stream",
 "S_WRBAND": "Signal event for band output space on a stream",
 "S_WRNORM": "Signal event for normal output space on a stream",
 "bandinfo": "Structure naming a stream priority band for flushing",
 "ioctl": "Function issuing a device or stream control request",
 "isastream": "Function testing whether a file descriptor is a STREAMS stream",
 "str_list": "Structure holding the list of modules on a stream",
 "str_mlist": "Structure entry naming one module on a stream",
 "strbuf": "Structure describing a buffer for stream getmsg and putmsg data",
 "strfdinsert": "Structure describing a file descriptor inserted into a stream message",
 "strioctl": "Structure describing an internal stream ioctl request",
 "strpeek": "Structure describing a peek at the first stream message",
 "strrecvfd": "Structure receiving a file descriptor sent through a stream pipe",
}

def main():
    groups = {"cmd": _CMD, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"stropts::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 73, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss91-c-stropts-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
