#!/usr/bin/env python3
"""Cycle 97 C sys/timex gloss (SPEC 12.97).
Self-authored from general C/Linux knowledge, no external text
copied or consulted. Bounded scope: the 53 sys/timex.h subjects
without purpose (clock adjustment modes, status flags, leap
second states and the adjtimex functions). Sealed fresh55
prices it; in-set prices dilution.
Forms: all, adj (24 ADJ_/MOD_ adjustment mode flags), rest
(29 status flags, leap states, functions and structures).
Chained on the adopted quota form when priced second.
Usage: cycle97_c_timex_gloss.py [form] [src_facts] [out_dir]"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-c-musl" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-c-musl-gloss97t{FORM}" / "facts.tsv"

_ADJ = {
 "ADJ_ESTERROR": "Clock adjustment mode flag setting the estimated time error",
 "ADJ_FREQUENCY": "Clock adjustment mode flag setting the clock frequency offset",
 "ADJ_MAXERROR": "Clock adjustment mode flag setting the maximum time error",
 "ADJ_MICRO": "Clock adjustment mode flag expressing the offset in microseconds",
 "ADJ_NANO": "Clock adjustment mode flag expressing the offset in nanoseconds",
 "ADJ_OFFSET": "Clock adjustment mode flag setting the clock time offset",
 "ADJ_OFFSET_SINGLESHOT": "Clock adjustment mode flag applying a one shot time offset correction",
 "ADJ_OFFSET_SS_READ": "Clock adjustment mode flag reading back a one shot offset correction",
 "ADJ_SETOFFSET": "Clock adjustment mode flag adding an offset directly to the clock time",
 "ADJ_STATUS": "Clock adjustment mode flag setting the clock status flags",
 "ADJ_TAI": "Clock adjustment mode flag setting the TAI to UTC offset",
 "ADJ_TICK": "Clock adjustment mode flag setting the microseconds per clock tick",
 "ADJ_TIMECONST": "Clock adjustment mode flag setting the phase locked loop time constant",
 "MOD_CLKA": "Legacy clock adjustment mode flag for the first clock constant",
 "MOD_CLKB": "Legacy clock adjustment mode flag for the second clock constant",
 "MOD_ESTERROR": "Legacy clock adjustment mode flag setting the estimated time error",
 "MOD_FREQUENCY": "Legacy clock adjustment mode flag setting the clock frequency offset",
 "MOD_MAXERROR": "Legacy clock adjustment mode flag setting the maximum time error",
 "MOD_MICRO": "Legacy clock adjustment mode flag expressing the offset in microseconds",
 "MOD_NANO": "Legacy clock adjustment mode flag expressing the offset in nanoseconds",
 "MOD_OFFSET": "Legacy clock adjustment mode flag setting the clock time offset",
 "MOD_STATUS": "Legacy clock adjustment mode flag setting the clock status flags",
 "MOD_TAI": "Legacy clock adjustment mode flag setting the TAI to UTC offset",
 "MOD_TIMECONST": "Legacy clock adjustment mode flag setting the phase locked loop time constant",
}
_REST = {
 "MAXTC": "Maximum value allowed for the phase locked loop time constant",
 "STA_CLK": "Clock status flag selecting the clock source signal",
 "STA_CLOCKERR": "Clock status flag reporting a clock hardware error",
 "STA_DEL": "Clock status flag announcing a leap second will be deleted",
 "STA_FLL": "Clock status flag selecting frequency locked loop mode",
 "STA_FREQHOLD": "Clock status flag holding the clock frequency unchanged",
 "STA_INS": "Clock status flag announcing a leap second will be inserted",
 "STA_MODE": "Clock status flag mask selecting the clock discipline mode",
 "STA_NANO": "Clock status flag saying offsets are expressed in nanoseconds",
 "STA_PLL": "Clock status flag enabling the phase locked loop discipline",
 "STA_PPSERROR": "Clock status flag reporting a pulse per second signal error",
 "STA_PPSFREQ": "Clock status flag enabling pulse per second frequency discipline",
 "STA_PPSJITTER": "Clock status flag reporting pulse per second jitter exceeded its limit",
 "STA_PPSSIGNAL": "Clock status flag saying a pulse per second signal is present",
 "STA_PPSTIME": "Clock status flag enabling pulse per second time discipline",
 "STA_PPSWANDER": "Clock status flag reporting pulse per second wander exceeded its limit",
 "STA_RONLY": "Clock status flag marking the clock status as read only",
 "STA_UNSYNC": "Clock status flag saying the clock is not synchronized",
 "TIME_BAD": "Clock state value meaning the clock time is unreliable",
 "TIME_DEL": "Clock state value meaning a leap second deletion is pending",
 "TIME_ERROR": "Clock state value meaning the clock is in an error state",
 "TIME_INS": "Clock state value meaning a leap second insertion is pending",
 "TIME_OK": "Clock state value meaning the clock is synchronized and healthy",
 "TIME_OOP": "Clock state value meaning a leap second is in progress",
 "TIME_WAIT": "Clock state value meaning a leap second insertion or deletion just occurred",
 "adjtimex": "Function reading and adjusting kernel clock discipline parameters",
 "clock_adjtime": "Function reading and adjusting discipline parameters of a chosen clock",
 "ntptimeval": "Structure holding NTP time and its maximum error estimate",
 "timex": "Structure holding clock adjustment modes, offsets and status",
}

def main():
    groups = {"adj": _ADJ, "rest": _REST}
    chosen = {}
    for name, table in groups.items():
        if FORM == "all" or FORM == name:
            chosen.update(table)
    gloss = {f"sys::timex::{name}": text for name, text in chosen.items()}
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    if FORM == "all":
        assert len(gloss) == 53, len(gloss)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss97-c-timex-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
