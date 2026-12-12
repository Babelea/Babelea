"""Variant reader-bench run on the Pi via Groq (parameterized).

Usage on the Pi:
  python3 run_groq_variant_on_pi.py <model> <in.jsonl> <out.jsonl> [low]

- <model>: Groq model id (e.g. openai/gpt-oss-20b, allam-2-7b).
- [low]: when present, send reasoning_effort="low" (mandatory for
  gpt-oss-20b: without it reasoning eats the max_tokens budget and
  answers come back empty).

Same protocol as run_groq_full_on_pi.py: max_tokens=1200,
temperature 0, up to 2 retries (3 attempts) with 5s/15s backoff on
exceptions AND empty answers; final failures recorded in "error",
never dropped. Resumable: rows already in the output are skipped.
The system message is identical to the earlier runs, held constant
across variants so the user prompt / container is the only variable.
"""
import sys, asyncio, json, time
from pathlib import Path

GROQ_KEY = ""
for line in (Path.home() / "BOT" / ".env").read_text(errors="ignore").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        if k.strip() == "GROQ_API_KEY":
            GROQ_KEY = v.strip().strip('"').strip("'")

from groq import AsyncGroq

MODEL = sys.argv[1]
IN_PATH = Path(sys.argv[2])
OUT_PATH = Path(sys.argv[3])
LOW = len(sys.argv) > 4 and sys.argv[4] == "low"
MAX_ATTEMPTS = 3
BACKOFF = [5.0, 15.0]


async def one(client, row):
    rec = {"id": row["id"], "category": row["category"],
           "condition": row["condition"], "gold": row["gold"],
           "model": MODEL, "answer": "", "error": "", "seconds": 0.0,
           "attempts": 0}
    t0 = time.time()
    last_err = ""
    for attempt in range(MAX_ATTEMPTS):
        rec["attempts"] = attempt + 1
        try:
            kw = {}
            if LOW:
                kw["reasoning_effort"] = "low"
            r = await client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system",
                     "content": "You are a careful assistant. Follow the user instruction exactly and answer briefly."},
                    {"role": "user", "content": row["prompt"]},
                ],
                max_tokens=1200, temperature=0, **kw)
            ans = r.choices[0].message.content or ""
            rec["usage"] = str(r.usage)
            if ans.strip():
                rec["answer"] = ans
                rec["error"] = ""
                rec["seconds"] = round(time.time() - t0, 2)
                return rec
            last_err = "empty_answer"
        except Exception as e:
            last_err = f"{type(e).__name__}: {str(e)[:300]}"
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
        print(row["id"], row["condition"],
              "err" if rec["error"] else "ok", rec["seconds"],
              repr(rec["answer"][:60]), rec["error"][:100], flush=True)
        await asyncio.sleep(0.3)
    out.close()
    print(f"ran {n} new rows; total in file: {sum(1 for _ in open(OUT_PATH))}")


asyncio.run(main())
