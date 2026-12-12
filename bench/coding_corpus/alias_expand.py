#!/usr/bin/env python3
"""Symptom-vocabulary alias expansion (cycle 31, SPEC §12.31).

Deterministic rule, applied per patch at atomize time (here as a
facts.tsv transform for pricing): for each fact, trigger words
are the spaced words of the subject's last `::` part (the member
name; the whole name for globals/interfaces) plus owner words
whose fact-frequency in the patch is at most max(30, 0.5% of
facts) — frequent owners (Array, Element) would flood the index
surface, rare owners (Storage, Geolocation) are themselves the
symptom vocabulary. Each trigger word found in GLOSS adds one
alias registration `subject=gloss-word` per gloss word not
already a subject word. Aliases join the fact's index surface
only (ingest.rs §11.6); statements and pack text are unchanged.

GLOSS is a curated general API-English vocabulary table
(word -> symptom-side gloss words), written once for all
patches, not per query or per API. Its entries were chosen with
knowledge of the cycle-30/31 symptom misses, so the TS 24 and
DOM 24 sets are in-set for this variant; queries_ts_fresh.tsv
and queries_dom_fresh.tsv were authored and sealed before the
table was written and are the held-out read.

Usage: alias_expand.py <in facts.tsv> <out facts.tsv>
"""
import re
import sys
from collections import Counter
from pathlib import Path

GLOSS = {
    "abort": "cancel stop cancelling",
    "add": "append insert adding",
    "assign": "merge combine merging overwriting",
    "audio": "sound play playing",
    "beacon": "send unloading",
    "begin": "start beginning",
    "browser": "window web tab",
    "cancel": "abort stop",
    "canvas": "draw drawing graphics",
    "change": "modify update mutation changes",
    "check": "test whether verify checking",
    "child": "children descendant",
    "children": "child descendants",
    "class": "style css",
    "clear": "empty remove clearing",
    "click": "tap press clicking",
    "clipboard": "copy paste copying",
    "clone": "copy duplicate",
    "close": "shut closing",
    "complete": "finish done settle completed",
    "concat": "merge combine join concatenating",
    "contains": "includes check containing",
    "content": "text contents",
    "contents": "content text",
    "convert": "parse transform change converting",
    "copy": "duplicate clone clipboard copying",
    "create": "make new creating",
    "current": "now present currently",
    "date": "time day timestamp",
    "delay": "wait timeout timer delayed",
    "delete": "remove deleting",
    "detect": "check observe watch detecting",
    "document": "page dom",
    "done": "complete finished",
    "download": "save fetch file downloading",
    "drag": "move drop dragging",
    "draw": "paint drawing rectangle",
    "duplicate": "unique repeat dedupe duplicates",
    "element": "node tag dom",
    "empty": "clear blank",
    "encode": "escape convert uri encoding",
    "decode": "unescape convert uri decoding",
    "end": "finish complete stop ending",
    "error": "exception throw fail",
    "every": "all each passes",
    "exists": "present check",
    "fetch": "request download http fetching",
    "file": "upload selected contents",
    "fill": "draw paint filled filling",
    "filter": "select subset filtering",
    "find": "search locate finding",
    "finish": "complete done finished",
    "first": "earliest initial",
    "flat": "flatten nested flattening",
    "floor": "round down integer rounding",
    "ceil": "round up integer",
    "round": "nearest integer rounding",
    "focus": "active selected focusing",
    "geolocation": "geographic location position gps",
    "hidden": "hide invisible",
    "hide": "hidden invisible hiding",
    "history": "back forward navigation",
    "includes": "contains check whether including",
    "index": "position indices",
    "inner": "inside internal",
    "input": "field text form",
    "intersection": "visible visibility viewport",
    "interval": "repeat periodic timer repeating",
    "join": "merge combine concatenate joining",
    "keys": "names properties",
    "last": "latest final",
    "length": "size count",
    "listener": "handler callback",
    "handler": "callback listener",
    "callback": "handler function",
    "load": "read fetch download loading",
    "location": "position place url",
    "map": "transform convert mapping",
    "match": "check test matches matching",
    "merge": "combine assign join merging",
    "monitor": "watch observe monitoring",
    "mouse": "pointer cursor",
    "move": "shift drag relocate moving",
    "mutation": "change modification mutations",
    "navigation": "navigate history page",
    "node": "element dom",
    "now": "current timestamp present",
    "observe": "watch detect monitor observing",
    "observer": "watch detect monitor observing",
    "online": "internet connected network",
    "open": "new tab window opening",
    "outer": "outside external",
    "page": "document web",
    "parse": "convert read parsing",
    "paste": "clipboard insert pasting",
    "pause": "stop halt suspend",
    "permission": "allow access grant",
    "persist": "save store permanent survives",
    "play": "sound media playing",
    "pointer": "mouse touch cursor",
    "position": "location coordinates geographic",
    "prevent": "stop block default preventing",
    "promise": "asynchronous async",
    "race": "first settle settles",
    "read": "load contents reading",
    "rect": "rectangle",
    "refresh": "reload update refreshing",
    "reject": "fail settle rejects rejected",
    "reload": "refresh restart reloading",
    "remove": "delete clear removing",
    "repeat": "duplicate multiple times repeating",
    "replace": "substitute change replacing",
    "request": "fetch http",
    "resolve": "fulfill settle complete resolves resolved fulfills",
    "reverse": "flip backwards reversed reversing",
    "save": "store persist write saving survives",
    "scroll": "visible view scrolling scrolls",
    "search": "find locate searching",
    "select": "choose pick selection selecting",
    "send": "post transmit sending",
    "settle": "resolve fulfill settled",
    "show": "display visible showing",
    "size": "length count",
    "sleep": "wait delay pause",
    "sort": "order arrange sorting",
    "sound": "audio play",
    "split": "divide separate splitting",
    "start": "begin launch starts starting",
    "starts": "begins beginning start",
    "stop": "cancel halt end stopping",
    "storage": "save store persist survives reload",
    "store": "save persist storing",
    "string": "text characters",
    "stringify": "convert serialize json",
    "submit": "send form submitting",
    "substring": "slice part",
    "slice": "substring part copy slicing",
    "tab": "window page",
    "test": "check whether testing passes",
    "text": "string content contents",
    "time": "date timestamp clock",
    "timeout": "delay wait timer",
    "timer": "timeout delay clock",
    "timestamp": "time date current",
    "title": "name page",
    "touch": "pointer tap touching",
    "transform": "convert change transforming",
    "trim": "whitespace strip trimming",
    "unique": "distinct duplicate dedupe",
    "update": "change refresh modify updating",
    "upload": "send file uploading",
    "url": "address link",
    "vibrate": "vibration phone vibrating",
    "video": "media movie",
    "view": "visible viewport",
    "visible": "visibility shown display becomes",
    "wait": "delay pause sleep waiting",
    "watch": "observe monitor detect watching",
    "window": "browser tab",
    "worker": "thread background",
    "write": "store save writing",
}


def spaced(name: str) -> str:
    s = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name)
    s = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", s)
    return s.replace("_", " ").lower()


def main() -> None:
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    rows = []
    for line in src.read_text().splitlines():
        f = line.split("\t")
        while len(f) < 4:
            f.append("")
        rows.append(f)
    subjects = [r[2].split(" ", 1)[0] for r in rows]
    freq = Counter()
    for subj in subjects:
        words = set()
        for part in subj.split("::"):
            words.update(spaced(part).split())
        freq.update(words)
    cap = max(30, len(rows) // 200)
    added = touched = 0
    out_lines = []
    for (kind, title, stmt, aliases), subj in zip(rows, subjects):
        parts = subj.split("::")
        subject_words = set()
        for part in parts:
            subject_words.update(spaced(part).split())
        triggers = set(spaced(parts[-1]).split())
        for part in parts[:-1]:
            for w in spaced(part).split():
                if freq[w] <= cap:
                    triggers.add(w)
        new = []
        for w in sorted(triggers):
            for gloss in GLOSS.get(w, "").split():
                if gloss not in subject_words and gloss not in new:
                    new.append(gloss)
        if new:
            touched += 1
            added += len(new)
            regs = ";".join(f"{subj}={g}" for g in new)
            aliases = f"{aliases};{regs}" if aliases else regs
        out_lines.append(f"{kind}\t{title}\t{stmt}\t{aliases}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text("\n".join(out_lines) + "\n")
    print(f"{src} -> {dst}: facts={len(rows)} cap={cap} "
          f"facts_touched={touched} alias_registrations_added={added}")


if __name__ == "__main__":
    main()