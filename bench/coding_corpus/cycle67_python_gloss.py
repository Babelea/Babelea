#!/usr/bin/env python3
"""Cycle 67 Python tkinter.EventType purpose gloss (SPEC 12.67).

Self-authored gloss, same rule as cycles 47-49/57-66: written
from general library knowledge, no external text copied or
consulted. Bounded scope, stated: exactly the 39
tkinter.EventType enum members, which carry no purpose fact
at all in the adopted patch (kind + signature only; the whole
tkinter surface is purpose-less). This appends one
member-specific symptom-vocabulary purpose fact each. Sealed
fresh18 (8 symptom queries inside the scope) prices it; base
2/8 alone and in prod mix.

Transform: read the preserved pre-67 adopted patch
(out-python-stdlib-pre67),
append one purpose fact per glossed subject, write
out-python-stdlib-gloss67/facts.tsv. Existing facts
byte-unchanged and keep their order; alias column copied
from the subject's kind fact.

Bounded form (`nokey` argument): the full 39 flip the
in-set collections.defaultdict named query (18/24 -> 17/24
alone, 17/24 -> 16/24 prod mix; the class fact is crowded
out by its own members, no tkinter fact enters the pack).
The nokey form drops the Key/KeyPress/KeyRelease/Keymap
gloss (35 facts) and writes out-python-stdlib-gloss67nokey/.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
SRC = HERE / "out-python-stdlib-pre67" / "facts.tsv"
NOKEY = len(sys.argv) > 1 and sys.argv[1] == "nokey"
OUT = HERE / ("out-python-stdlib-gloss67nokey" if NOKEY
              else "out-python-stdlib-gloss67") / "facts.tsv"
KEY_FAMILY = {"tkinter.EventType::Key",
              "tkinter.EventType::KeyPress",
              "tkinter.EventType::KeyRelease",
              "tkinter.EventType::Keymap"}

GLOSS = {
    "Activate": "Tk event type reported when a toplevel window becomes the active window",
    "Button": "Tk event type alias for a mouse button being pressed down on a widget, same as ButtonPress",
    "ButtonPress": "Tk event type reported when a mouse button is pressed down on a widget",
    "ButtonRelease": "Tk event type reported when a mouse button is released over a widget",
    "Circulate": "Tk event type reported when a window changes position in the stacking order",
    "CirculateRequest": "Tk event type reported when another client requests a window stacking order change",
    "ClientMessage": "Tk event type reported when another client sends a message to a window",
    "Colormap": "Tk event type reported when a window colormap is installed, uninstalled, or changed",
    "Configure": "Tk event type reported when a widget is resized or moved, its size or position changed",
    "ConfigureRequest": "Tk event type reported when another client requests a window resize or move",
    "Create": "Tk event type reported when a new window is created",
    "Deactivate": "Tk event type reported when a toplevel window stops being the active window",
    "Destroy": "Tk event type reported when a widget or window is destroyed",
    "Enter": "Tk event type reported when the mouse pointer enters a widget",
    "Expose": "Tk event type reported when part of a window becomes visible and needs redrawing",
    "FocusIn": "Tk event type reported when keyboard focus moves into a widget",
    "FocusOut": "Tk event type reported when keyboard focus leaves a widget",
    "GraphicsExpose": "Tk event type reported when a graphics copy operation exposes a region needing redraw",
    "Gravity": "Tk event type reported when a window moves because its parent was resized, following its gravity",
    "Key": "Tk event type alias for a keyboard key being pressed, same as KeyPress",
    "KeyPress": "Tk event type reported when a keyboard key is pressed while a widget has focus",
    "KeyRelease": "Tk event type reported when a keyboard key is released",
    "Keymap": "Tk event type reported when the keyboard state map is delivered on pointer entry",
    "Leave": "Tk event type reported when the mouse pointer leaves a widget",
    "Map": "Tk event type reported when a window is mapped and becomes visible on screen",
    "MapRequest": "Tk event type reported when another client requests that a window be mapped and shown",
    "Mapping": "Tk event type reported when the keyboard or pointer button mapping changes",
    "Motion": "Tk event type reported when the mouse pointer moves within a widget",
    "MouseWheel": "Tk event type reported when the user scrolls the mouse wheel over a widget",
    "NoExpose": "Tk event type reported when a graphics copy completes with no exposed region to redraw",
    "Property": "Tk event type reported when a window property is changed or deleted",
    "Reparent": "Tk event type reported when a window is reparented to a new parent window",
    "ResizeRequest": "Tk event type reported when another client requests a window size change",
    "Selection": "Tk event type reported when a selection conversion result is delivered to the requester",
    "SelectionClear": "Tk event type reported when a widget loses ownership of the selection, for example copied text",
    "SelectionRequest": "Tk event type reported when another client requests the current selection contents",
    "Unmap": "Tk event type reported when a window is unmapped and hidden from the screen",
    "VirtualEvent": "Tk event type reported for a user-defined virtual event generated by the application",
    "Visibility": "Tk event type reported when a window visibility changes, becoming obscured or unobscured",
}
GLOSS = {f"tkinter.EventType::{k}": v for k, v in GLOSS.items()}


def main() -> None:
    gloss = {k: v for k, v in GLOSS.items()
             if not (NOKEY and k in KEY_FAMILY)}
    rows = [ln.rstrip("\n").split("\t")
            for ln in SRC.read_text().splitlines()]
    assert all(len(r) == 4 for r in rows)
    title_alias = {}
    for kind, title, stmt, alias in rows:
        m = re.match(r"^(\S+) is a ", stmt)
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
    print(f"gloss67: base={len(rows)} gloss={len(gloss)} "
          f"total={len(out)}")


if __name__ == "__main__":
    main()
