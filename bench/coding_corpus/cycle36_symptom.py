#!/usr/bin/env python3
"""Cycle 36 symptom-surface variants (SPEC §12.36).

Two deterministic facts.tsv transforms, priced on the sealed
fresh2/fresh3 symptom sets (queries_go_fresh2.tsv,
queries_python_fresh2.tsv, queries_rust_fresh3.tsv; sha256 in
cycle36_fresh_seal.log) before any adoption:

- gloss: purpose-fact task vocabulary. Trigger words are content
  words of a purpose fact's text whose patch fact-frequency is at
  most max(30, 0.5% of facts) and which appear in TASK_GLOSS
  (general API-English mechanism word -> task-side words, written
  once for all patches). Each gloss word not already in the
  statement becomes one alias registration on that purpose fact.
  This is the cycle-31 gloss mechanism with the trigger side
  moved from the subject name to the purpose text: symptom
  queries paraphrase the purpose, not the name. Statements and
  pack text unchanged; aliases join the index surface only.

- owner: owner-purpose inheritance. A member subject
  (`Owner::member`) inherits, as alias words on all its facts,
  the content words of the owner subject's purpose fact that are
  not already in the member's own facts (frequency-capped the
  same way). Where the patch carries no owner purpose facts
  (Go/Python packages/modules), the rule is inert by data, not
  by exception.

Usage: cycle36_symptom.py <gloss|owner> <in facts.tsv> <out facts.tsv>
"""
import re
import sys
from collections import Counter

# General API-English: mechanism/documentation word -> task words
# a user writes when they do not know the API name. One table for
# every patch; no per-API or per-query entries.
TASK_GLOSS = {
    "append": "add attach",
    "archive": "zip bundle compress",
    "arguments": "command line flags options",
    "asynchronous": "async background",
    "buffer": "memory bytes",
    "cancel": "stop abort",
    "capture": "record collect output",
    "channel": "send receive goroutine",
    "characters": "text string letters",
    "command": "run execute external program",
    "compare": "check equal difference",
    "compile": "build pattern",
    "compress": "zip archive smaller",
    "concurrent": "parallel threads safely",
    "contains": "check whether includes inside",
    "convert": "change transform parse",
    "copy": "duplicate clone",
    "create": "make new",
    "current": "now present",
    "deadline": "timeout give up limit",
    "decode": "read parse interpret",
    "delete": "remove erase",
    "directory": "folder path files",
    "duration": "time seconds wait",
    "element": "item value entry",
    "encode": "write format bytes string",
    "encoding": "encode bytes string format",
    "environment": "variable setting env",
    "error": "fail exception problem",
    "escape": "safe special characters html",
    "execute": "run command program",
    "exists": "present check disk",
    "external": "run command program",
    "fetch": "download get request",
    "file": "disk read write",
    "filter": "select matching condition",
    "format": "string print layout",
    "generate": "make create random",
    "hash": "digest checksum sha",
    "index": "position number",
    "input": "read stdin stream",
    "insert": "add put",
    "iterate": "loop each over",
    "iterator": "loop each sequence",
    "join": "combine merge concatenate",
    "length": "size count how many",
    "list": "array slice sequence",
    "matching": "pattern files glob",
    "measure": "time how long elapsed",
    "merge": "combine join",
    "output": "print write capture",
    "parse": "read interpret convert",
    "path": "file directory location",
    "pattern": "matching regex glob",
    "pause": "sleep wait delay",
    "process": "run external command program",
    "queue": "double ended front back",
    "random": "generate shuffle chance",
    "read": "load open get",
    "remove": "delete erase clear",
    "replace": "substitute change swap",
    "reports": "check whether tell",
    "request": "http get fetch",
    "returns": "get gives",
    "reverse": "flip backwards order",
    "run": "execute start command",
    "search": "find locate look",
    "sequence": "list order items",
    "shuffle": "random reorder mix",
    "sleep": "pause wait delay",
    "sort": "order arrange ranking",
    "split": "divide separate break",
    "stream": "read write input output",
    "string": "text characters",
    "temporary": "scratch temp cleanup",
    "thread": "parallel background concurrent",
    "timeout": "deadline limit give up",
    "transform": "convert change map",
    "validate": "check valid verify",
    "value": "item element",
    "wait": "pause block finish",
    "write": "save output file",
}

STOP = set(
    "the a an and or of to in is are be by for with on as at from that this it its "
    "if not no do does done can could will would should may might must shall "
    "you your we our they their he she his her them then than so such into over "
    "under between within without per via etc e g i e".split()
)


def words(text):
    return [w for w in re.findall(r"[a-z][a-z0-9]+", text.lower()) if w not in STOP]


def load(path):
    rows = []
    for line in open(path):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 3:
            continue
        while len(parts) < 4:
            parts.append("")
        rows.append(parts)
    return rows


def subject_of(row):
    return row[2].split(" ")[0]


def add_aliases(row, subject, new_words):
    existing = row[3]
    have = set()
    if existing:
        for pair in existing.split(";"):
            if "=" in pair:
                have.add(pair.split("=", 1)[1].lower())
    add = [w for w in new_words if w not in have]
    if not add:
        return 0
    regs = ";".join(f"{subject}={w}" for w in add)
    row[3] = f"{existing};{regs}" if existing else regs
    return len(add)


def main():
    mode, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    rows = load(src)
    cap = max(30, int(0.005 * len(rows)))
    # Patch fact-frequency of each content word in purpose texts.
    freq = Counter()
    for row in rows:
        if row[0] == "purpose":
            freq.update(set(words(row[2])))
    added = 0
    touched = 0
    if mode == "gloss":
        for row in rows:
            if row[0] != "purpose":
                continue
            stmt_words = set(words(row[2]))
            gloss_words = []
            for w in stmt_words:
                if w in TASK_GLOSS and freq[w] <= cap:
                    for g in TASK_GLOSS[w].split():
                        if g not in stmt_words and g not in gloss_words:
                            gloss_words.append(g)
            n = add_aliases(row, subject_of(row), gloss_words)
            added += n
            touched += n > 0
    elif mode == "owner":
        purpose = {}
        own_words = {}
        for row in rows:
            subj = subject_of(row)
            own_words.setdefault(subj, set()).update(words(row[2]))
            if row[0] == "purpose":
                purpose[subj] = row[2]
        inherit = {}
        for subj in own_words:
            if "::" not in subj:
                continue
            owner = subj.rsplit("::", 1)[0]
            if owner not in purpose:
                continue
            cand = [
                w
                for w in set(words(purpose[owner]))
                if w not in own_words[subj] and freq[w] <= cap
            ]
            if cand:
                inherit[subj] = sorted(cand)
        for row in rows:
            subj = subject_of(row)
            if subj in inherit:
                n = add_aliases(row, subj, inherit[subj])
                added += n
                touched += n > 0
    else:
        sys.exit(f"unknown mode {mode}")
    with open(dst, "w") as f:
        for row in rows:
            f.write("\t".join(row) + "\n")
    print(f"{mode}: facts={len(rows)} cap={cap} alias_regs_added={added} facts_touched={touched}")


if __name__ == "__main__":
    main()
