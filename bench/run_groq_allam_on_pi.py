"""Reader-bench run on the Pi via Groq, reader = allam-2-7b.

Same prompts (all 96), same conditions as the gpt-oss-20b run, but
allam-2-7b is not a reasoning model, so no reasoning_effort is sent.
max_tokens=1200 (top of the allowed 512-1200 band, chosen so long
evidence prompts do not truncate). Temperature 0. Retries up to 2
times (3 attempts) with spaced backoff on exceptions AND on empty
answers; final failures are recorded in "error", never dropped.
Resumable: rows already in the output file are skipped.
"""
import asyncio, json, time
from pathlib import Path

GROQ_KEY = ""
for line in (Path.home() / "BOT" / ".env").read_text(errors="ignore").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        if k.strip() == "GROQ_API_KEY":
            GROQ_KEY = v.strip().strip('"').strip("'")

from groq import AsyncGroq

MODEL = "allam-2-7b"
IN_PATH = Path("/tmp/prompts.jsonl")
OUT_PATH = Path("/tmp/results_groq_allam2_7b.jsonl")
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
            r = await client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system",
                     "content": "You are a careful assistant. Follow the user instruction exactly and answer briefly."},
                    {"role": "user", "content": row["prompt"]},
                ],
                max_tokens=1200, temperature=0)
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
