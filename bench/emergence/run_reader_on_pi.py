"""Cycle 15 reader run on the Pi via Groq (same settings as cycles
8/13: openai/gpt-oss-20b, reasoning_effort=low, temperature 0,
max_tokens=512). Resumable by (id, condition); retries with backoff
on exceptions and empty answers; failures recorded, never dropped.
Rate-limit headers of the last response are printed for budgeting.

Usage: run_reader_on_pi.py <prompts.jsonl> <results.jsonl>
"""
import os, asyncio, json, sys, time
from pathlib import Path

GROQ_KEY = ""
for line in (Path.home() / "BOT" / ".env").read_text(errors="ignore").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        if k.strip() == "GROQ_API_KEY":
            GROQ_KEY = v.strip().strip('"').strip("'")

from groq import AsyncGroq

MODEL = os.environ.get("READER_MODEL", "openai/gpt-oss-20b")
IN_PATH = Path(sys.argv[1])
OUT_PATH = Path(sys.argv[2])
MAX_ATTEMPTS = 3
BACKOFF = [70.0, 70.0]  # 429-aware: wait out TPM/TPD windows
last_headers = {}


async def one(client, row):
    rec = {"id": row["id"], "category": row.get("family", row.get("category","")),
           "condition": row["condition"], "gold": row["gold"],
           "model": MODEL, "answer": "", "error": "", "seconds": 0.0,
           "attempts": 0}
    t0 = time.time()
    last_err = ""
    for attempt in range(MAX_ATTEMPTS):
        rec["attempts"] = attempt + 1
        try:
            raw = await client.chat.completions.with_raw_response.create(
                model=MODEL,
                messages=[
                    {"role": "system",
                     "content": "You are a careful assistant. Follow the user instruction exactly and answer briefly."},
                    {"role": "user", "content": row["prompt"]},
                ],
                max_tokens=int(os.environ.get("MAX_TOKENS","256")), temperature=0,
                **({"reasoning_effort": "low"} if ("gpt-oss" in MODEL or "qwen" in MODEL) else {}))
            for h in ("x-ratelimit-limit-requests", "x-ratelimit-remaining-requests",
                      "x-ratelimit-limit-tokens", "x-ratelimit-remaining-tokens",
                      "x-ratelimit-reset-tokens", "x-ratelimit-reset-requests"):
                if h in raw.headers:
                    last_headers[h] = raw.headers[h]
            r = await raw.parse()
            ans = r.choices[0].message.content or ""
            rec["usage"] = str(r.usage)
            if ans.strip():
                rec["answer"] = ans
                rec["error"] = ""
                rec["seconds"] = round(time.time() - t0, 2)
                return rec
            # Empty answer is a measurement result (reasoning
            # exhausted max_tokens), not a transient failure:
            # record it without retrying (cycle 18: the none
            # condition on fictional names empties repeatedly
            # and retries burned 143s per row).
            rec["error"] = "empty_answer"
            rec["seconds"] = round(time.time() - t0, 2)
            return rec
        except Exception as e:
            last_err = f"{type(e).__name__}: {str(e)[:600]}"
        if attempt < MAX_ATTEMPTS - 1:
            await asyncio.sleep(BACKOFF[attempt])
    rec["error"] = last_err
    rec["seconds"] = round(time.time() - t0, 2)
    return rec


async def main():
    client = AsyncGroq(api_key=GROQ_KEY, max_retries=0, timeout=120.0)
    rows = [json.loads(l) for l in IN_PATH.read_text().splitlines() if l.strip()]
    done = set()
    if OUT_PATH.exists():
        for l in OUT_PATH.read_text().splitlines():
            if l.strip():
                d = json.loads(l)
                done.add((d["id"], d["condition"]))
    out = open(OUT_PATH, "a")
    n = 0
    for row in rows:
        if (row["id"], row["condition"]) in done:
            continue
        rec = await one(client, row)
        out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        out.flush()
        n += 1
        print(row["id"][:8], row["condition"],
              "err" if rec["error"] else "ok", rec["seconds"],
              repr(rec["answer"][:60]), rec["error"][:120], flush=True)
        await asyncio.sleep(float(os.environ.get("PACE_SECONDS", "4.2")))  # TPM pacing
    out.close()
    print(f"ran {n} new rows; total in file: {sum(1 for _ in open(OUT_PATH))}")
    print("ratelimit headers:", json.dumps(last_headers))


asyncio.run(main())
