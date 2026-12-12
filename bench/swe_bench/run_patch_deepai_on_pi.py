"""Cycle 23 patch reader via DeepAI Code free models, on the Pi
(SPEC §12.23). Adapted from bench/external/run_reader_deepai_on_pi.py
(cycle 19): Groq gpt-oss-20b/qwen3.8-27b TPD (200k each) was
exhausted the same day, so the frozen reader is DeepAI
qwen-3.8-flash, temperature 0, MAX_TOKENS=1536. Resumable by
(id, condition); strip error rows before resuming.

Usage: READER_MODEL=<model> MAX_TOKENS=1536 \
  run_patch_deepai_on_pi.py <prompts> <results>
Env: PACE_SECONDS (per-worker delay, default 0.5), WORKERS (default 2)
"""
import concurrent.futures
import hashlib
import json
import os
import secrets
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

KEY = ""
for line in (Path.home() / "BOT" / ".env").read_text(errors="ignore").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        if k.strip() == "DEEPAI_API_KEY":
            KEY = v.strip().strip('"').strip("'")

MODEL = os.environ.get("READER_MODEL", "qwen-3.8-flash")
IN_PATH, OUT_PATH = Path(sys.argv[1]), Path(sys.argv[2])
PACE = float(os.environ.get("PACE_SECONDS", "0.5"))
WORKERS = int(os.environ.get("WORKERS", "2"))
INSTANCE = secrets.token_hex(16)
_lock = threading.Lock()
_out = None


def fingerprint():
    for path in ("/sys/class/dmi/id/product_uuid", "/etc/machine-id"):
        try:
            value = Path(path).read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if value:
            return hashlib.sha256(
                "".join(value.split()).lower().encode()).hexdigest()
    return ""


def call(payload):
    headers = {
        "User-Agent": "AGO-BOT/deepai-code-route",
        "Api-Key": KEY,
        "X-DeepAI-Code-Instance": INSTANCE,
        "X-DeepAI-Code-Theos": "4",
        "Content-Type": "application/json",
    }
    fp = fingerprint()
    if fp:
        headers["X-DeepAI-Code-Machine"] = fp
    req = urllib.request.Request(
        "https://api.deepai.org/deepai_code/chat/completions",
        data=json.dumps(payload).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, {"error_body": exc.read().decode(
            "utf-8", errors="replace")[:500]}


def one(row):
    rec = {"id": row["id"], "category": row.get("category","patch"),
           "condition": row["condition"], "gold": row.get("gold",""),
           "model": MODEL, "answer": "", "error": "", "seconds": 0.0,
           "attempts": 0}
    t0 = time.time()
    last_err = ""
    for attempt in range(3):
        rec["attempts"] = attempt + 1
        try:
            status, body = call({
                "model": MODEL,
                "messages": [
                    {"role": "system",
                     "content": "You are a careful software engineer. Follow the "
                                "user instruction exactly."},
                    {"role": "user", "content": row["prompt"]},
                ],
                "max_tokens": int(os.environ.get("MAX_TOKENS", "512")),
                "temperature": 0, "stream": False,
            })
            if status == 200:
                ans = body["choices"][0]["message"]["content"] or ""
                rec["usage"] = str(body.get("usage"))
                if ans.strip():
                    rec["answer"] = ans
                    rec["error"] = ""
                    break
                last_err = "empty_answer"
            else:
                last_err = f"HTTP {status}: {str(body)[:400]}"
        except Exception as e:  # noqa: BLE001
            last_err = f"{type(e).__name__}: {str(e)[:400]}"
        if attempt < 2:
            time.sleep(10.0)
    else:
        rec["error"] = last_err
    rec["seconds"] = round(time.time() - t0, 2)
    with _lock:
        _out.write(json.dumps(rec, ensure_ascii=False) + "\n")
        _out.flush()
    print(row["id"][:8], row["condition"],
          "err" if rec["error"] else "ok", rec["seconds"],
          repr(rec["answer"][:60]), rec["error"][:100], flush=True)
    time.sleep(PACE)
    return rec


def main():
    global _out
    rows = [json.loads(l) for l in IN_PATH.read_text().splitlines() if l.strip()]
    done = set()
    if OUT_PATH.exists():
        for l in OUT_PATH.read_text().splitlines():
            if l.strip():
                d = json.loads(l)
                done.add((d["id"], d["condition"]))
    todo = [r for r in rows if (r["id"], r["condition"]) not in done]
    _out = open(OUT_PATH, "a")
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        list(ex.map(one, todo))
    _out.close()
    print(f"ran {len(todo)} new rows; total in file: "
          f"{sum(1 for _ in open(OUT_PATH))}")


if __name__ == "__main__":
    main()
