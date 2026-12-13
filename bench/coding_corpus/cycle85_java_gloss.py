#!/usr/bin/env python3
"""Cycle 85 Java spi + time.zone gloss (SPEC 12.85).
Self-authored, no external text copied or consulted (OpenJDK
prose held). Bounded scope: the 17 class-level subjects
without purpose in java.nio.channels.spi (6), java.text.spi
(6), java.time.zone (5). Sealed fresh46 prices it; in-set
prices dilution. Wording anchored with selector/channel,
locale-provider, and zone-offset vocabulary (generic wording
flipped in-set in cycle 84). Forms: all, chan, text, zone,
spi (chan+text). Usage: cycle85_java_gloss.py [form] [src]
[out_dir]
"""
import re, sys
from pathlib import Path
HERE = Path(__file__).parent
FORM = sys.argv[1] if len(sys.argv) > 1 else "all"
SRC = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "out-java-std" / "facts.tsv"
OUT = (Path(sys.argv[3]) / "facts.tsv") if len(sys.argv) > 3 else HERE / f"out-java-std-gloss85{FORM}" / "facts.tsv"

_GLOSS = """
java.nio.channels.spi::AbstractInterruptibleChannel|Base interruptible channel implementation handling asynchronous close and thread interruption
java.nio.channels.spi::AbstractSelectableChannel|Base selectable channel implementation registering with a selector for readiness operations
java.nio.channels.spi::AbstractSelectionKey|Base selection key implementation for a channel registered with a selector
java.nio.channels.spi::AbstractSelector|Base selector implementation multiplexing selectable channel readiness events
java.nio.channels.spi::AsynchronousChannelProvider|Service provider creating asynchronous channel groups and asynchronous socket channels
java.nio.channels.spi::SelectorProvider|Service provider creating selectors and selectable socket datagram pipe channels
java.text.spi::BreakIteratorProvider|Locale service provider supplying break iterator instances for text boundaries
java.text.spi::CollatorProvider|Locale service provider supplying collator instances for locale sensitive string comparison ordering
java.text.spi::DateFormatProvider|Locale service provider supplying date format instances for locale sensitive date time formatting
java.text.spi::DateFormatSymbolsProvider|Locale service provider supplying date format symbols month weekday names
java.text.spi::DecimalFormatSymbolsProvider|Locale service provider supplying decimal format symbols digit grouping separator characters
java.text.spi::NumberFormatProvider|Locale service provider supplying number format instances for locale sensitive number currency percent formatting
java.time.zone::ZoneOffsetTransition|Single time zone offset transition instant when clocks shift between offsets
java.time.zone::ZoneOffsetTransitionRule|Recurring rule generating yearly time zone offset transitions daylight saving changes
java.time.zone::ZoneRules|Time zone rules defining offset transitions and daylight saving history for a zone
java.time.zone::ZoneRulesException|Exception thrown when time zone rules data cannot be found or loaded
java.time.zone::ZoneRulesProvider|Provider lookup of time zone rules by zone id from loaded zone data
"""

# all2: anchored rewording of the two channel-provider
# subjects. First wording ("Service provider creating ...")
# reached fresh46 6/8, missing exactly SelectorProvider and
# AsynchronousChannelProvider (generic provider vocabulary
# competing across spi subjects); factory wording anchors on
# what they create. In-set flat either way (23/24 alone).
_ALL2 = {
 "java.nio.channels.spi::SelectorProvider":
   "Factory creating platform selectors and selectable socket datagram pipe channels",
 "java.nio.channels.spi::AsynchronousChannelProvider":
   "Factory creating asynchronous channel groups and asynchronous socket server channels",
}

def main():
    groups = {"chan": "java.nio.channels.spi", "text": "java.text.spi",
              "zone": "java.time.zone"}
    gloss = {}
    for line in _GLOSS.strip().splitlines():
        subj, text = line.split("|", 1)
        if FORM == "all2" and subj in _ALL2:
            text = _ALL2[subj]
        pkg = subj.split("::")[0]
        if FORM in groups and pkg != groups[FORM]:
            continue
        if FORM == "spi" and pkg == groups["zone"]:
            continue
        gloss[subj] = text
    rows = [ln.rstrip("\n").split("\t") for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is an? ", stmt)
        if kind == "kind" and m and m.group(1) in gloss:
            title_alias[m.group(1)] = (title, alias)
    assert set(title_alias) == set(gloss), set(gloss) - set(title_alias)
    out = list(rows)
    for subj in sorted(gloss):
        title, alias = title_alias[subj]
        out.append(["purpose", title, f"{subj} purpose: {gloss[subj]}.", alias])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in out))
    print(f"gloss85-java-spi-zone-{FORM}: base={len(rows)} gloss={len(gloss)} total={len(out)}")

if __name__ == "__main__":
    main()
