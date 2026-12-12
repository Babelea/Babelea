"""Cycle 23 patch reader run on the Pi via Groq (SPEC §12.23).

Frozen reader (main result, user direction 2026-12-11):
openai/gpt-oss-20b — a weak reader, so the structure's
contribution separates from reader strength; stronger readers
(qwen3.8-27b, gpt-oss-120b) are auxiliary only and never the
headline. READER_MODEL overrides for auxiliary runs.
reasoning_effort=low where supported, temperature 0,
max_tokens=1536. Sequential with TPM pacing
(limit 8000 tokens/min: sleep so estimated usage stays under
~7000/min), resumable by (id, condition), failures recorded
never dropped. Usage and rate-limit headers recorded per row
for quota accounting. Cycle 25: 429 handling is patient — the
TPD window is rolling and refills as it frees (§12.24), so a
429 sleeps the server's retry-after (+30s, capped 30 min) and
retries without an attempt limit instead of recording an empty
row after 4 tries; other errors keep 4 attempts.

Usage: run_patch_reader_on_pi.py <prompts.jsonl> <results.jsonl>
"""
import json, os, re, sys, time
from pathlib import Path

KEY = ""
for line in (Path.home() / "BOT" / ".env").read_text(errors="ignore").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        if k.strip() == "GROQ_API_KEY":
            KEY = v.strip().strip('"').strip("'")
assert KEY

from groq import Groq
MODEL = os.environ.get("READER_MODEL", "openai/gpt-oss-20b")
IN_PATH, OUT_PATH = Path(sys.argv[1]), Path(sys.argv[2])
client = Groq(api_key=KEY)

done = set()
if OUT_PATH.exists():
    for l in open(OUT_PATH):
        r = json.loads(l)
        if r.get("answer"):
            done.add((r["id"], r["condition"]))
rows = [json.loads(l) for l in open(IN_PATH)]
todo = [r for r in rows if (r["id"], r["condition"]) not in done]
print(f"total={len(rows)} done={len(done)} todo={len(todo)}", flush=True)

window = []  # (timestamp, tokens) for TPM pacing
def pace(est):
    now = time.time()
    window[:] = [(t, n) for t, n in window if now - t < 60]
    used = sum(n for _, n in window)
    if used + est > 7000 and window:
        wait = 60 - (now - window[0][0]) + 1
        print(f"pace sleep {wait:.0f}s used={used}", flush=True)
        time.sleep(max(wait, 1))

out = open(OUT_PATH, "a")
for row in todo:
    est = len(row["prompt"]) // 3 + 1600
    rec = {"id": row["id"], "condition": row["condition"], "model": MODEL,
           "answer": "", "error": "", "seconds": 0.0, "attempts": 0,
           "usage": None, "ratelimit": None}
    attempt = 0
    errors = 0  # non-429 failures; 429s retry patiently, uncounted
    while True:
        attempt += 1
        rec["attempts"] = attempt
        pace(est)
        t0 = time.time()
        try:
            raw = client.chat.completions.with_raw_response.create(
                model=MODEL,
                messages=[
                    {"role": "system",
                     "content": "You are a careful software engineer. Follow the user instruction exactly."},
                    {"role": "user", "content": row["prompt"]},
                ],
                max_tokens=1536, temperature=0,
                **({"reasoning_effort": "low"}
                   if ("gpt-oss" in MODEL or "qwen" in MODEL) else {}))
            resp = raw.parse()
            rec["answer"] = resp.choices[0].message.content or ""
            rec["usage"] = resp.usage.model_dump() if resp.usage else None
            rec["ratelimit"] = {k: v for k, v in raw.headers.items()
                                if "ratelimit" in k.lower()}
            rec["seconds"] = round(time.time() - t0, 1)
            total = (rec["usage"] or {}).get("total_tokens", est)
            window.append((time.time(), total))
            rec["error"] = ""
            break
        except Exception as e:
            rec["error"] = f"{type(e).__name__}: {str(e)[:600]}"
            rec["seconds"] = round(time.time() - t0, 1)
            print(row["id"], row["condition"], "ERR", rec["error"][:400],
                  flush=True)
            if "429" in rec["error"] or "rate" in rec["error"].lower():
                m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s",
                              rec["error"])
                wait = 300
                if m:
                    wait = int(m.group(1) or 0) * 60 + float(m.group(2)) + 30
                wait = min(wait, 1800)
                print(f"429 patient sleep {wait:.0f}s", flush=True)
                time.sleep(wait)
            else:
                errors += 1
                if errors >= 4:
                    break
                time.sleep(10)
    out.write(json.dumps(rec) + "\n")
    out.flush()
    print(row["id"], row["condition"],
          "ok" if rec["answer"] else "EMPTY",
          (rec["usage"] or {}).get("total_tokens"), f"{rec['seconds']}s",
          flush=True)
print("ALL DONE", flush=True)
