"""Cycle-11 audit: false-flag rate of the extended literal/shape
check (pair return shape, unknown function name, discarded
result, enum literal type) on recorded attempts before
connecting it to note/retry.

Populations: (1) unique recorded attempts cycles 0/1/2/8/9 +
fix extension against the full spec corpus (as audit_cycle10);
(2) cycle-11 attempts against their real packs, extracted from
the recorded prompts (shared stage 1 + per-condition stages).

Usage: python3 audit_cycle11.py
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_cycle10 import ALL, fast_pass, report  # noqa: E402
from cycle11_tasks import CYCLE11_TASKS  # noqa: E402
from harness_checks import literal_shape_flags  # noqa: E402
from run_cycle9 import spec_texts  # noqa: E402

C11 = {t.id: t for t in CYCLE11_TASKS}


def main():
    spec = (HERE / "spec_facts.txt").read_text()
    attempts = {}
    for name in ["results_coding.jsonl", "results_cycle1.jsonl",
                 "results_cycle2.jsonl", "results_cycle8.jsonl",
                 "results_cycle9.jsonl", "results_fixext.jsonl",
                 "results_cycle10.jsonl"]:
        for line in (HERE / name).read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            for s in (1, 2, 3, 4):
                code = r.get(f"stage{s}_code")
                if code:
                    attempts.setdefault((r["task"], s, code), name)
    rows = []
    for (tid, s, code) in attempts:
        t = ALL[tid]
        rows.append((tid, s, fast_pass(code, t, s),
                     literal_shape_flags(
                         code, spec_texts(t), spec,
                         return_text=(t.stage1_request if s == 1
                                      else t.stage2_request))))
    report("prior unique attempts, full-spec pack superset", rows)

    # Cycle-11 real packs from recorded prompts.
    packs = {}
    for stage in (1, 2, 3, 4):
        path = HERE / f"prompts_cycle11_stage{stage}.jsonl"
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            m = re.match(r"(.+)-(shared|a-nocheck|b-ladder|"
                         r"c-escalated-first|d-nocheck-retry)"
                         r"-s(\d)-", r["id"])
            prompt = r["prompt"]
            start = prompt.index("Library notes:\n") + 15
            end = prompt.index("\n\nTask: ", start)
            packs[(m.group(1), m.group(2), int(m.group(3)))] = \
                prompt[start:end]
    rows, seen = [], set()
    for line in (HERE / "results_cycle11.jsonl").read_text() \
            .splitlines():
        r = json.loads(line)
        t = C11[r["task"]]
        for s in (1, 2, 3, 4):
            code = r.get(f"stage{s}_code")
            if not code:
                continue
            cond = "shared" if s == 1 else r["condition"]
            key = (r["task"], cond, s, code)
            if key in seen:
                continue
            seen.add(key)
            pack = packs.get((r["task"], cond, s))
            if pack is None:
                # Reused prompt from another condition/stage.
                continue
            rows.append((r["task"], s, fast_pass(code, t, s),
                         literal_shape_flags(
                             code, spec_texts(t), pack,
                             return_text=(t.stage1_request
                                          if s == 1
                                          else t.stage2_request))))
    report("cycle-11 attempts, real packs", rows)


if __name__ == "__main__":
    main()
