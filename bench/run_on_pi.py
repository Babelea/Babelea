#!/usr/bin/env python3
"""Reader-bench runner — executed ON the Pi only.

Loads the BOT DeepAI Code module from its file path and calls its
public async `chat()`. Credentials are read from the Pi's own BOT
environment file into this process's environment; they are never
printed and never leave the Pi.

Usage:
  python3 run_on_pi.py --probe MODEL [MODEL ...]
  python3 run_on_pi.py --model MODEL prompts.jsonl results.jsonl

Probe mode sends one tiny prompt per model and prints
"<model>\tOK\t<answer>" or "<model>\tERROR\t<message>".
Run mode processes every prompts row (resuming: rows already present
in the results file are skipped), with at most 2 calls in flight and
up to 2 retries with backoff. Every row ends up in the results file
exactly once; failures are recorded with an "error" field, never
dropped.
"""
import argparse
import asyncio
import importlib.util
import json
import os
import sys
import time
from pathlib import Path

BOT_MODULE = Path.home() / "BOT" / "core" / "general" / "ai" / "ai_deepai_code.py"
BOT_ENV = Path.home() / "BOT" / ".env"
SYSTEM = "You are a careful assistant. Follow the user instruction exactly and answer briefly."


def load_env() -> None:
    """Pull DEEPAI_* keys from the BOT env file into os.environ (Pi-local)."""
    if not BOT_ENV.exists():
        return
    for line in BOT_ENV.read_text(errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("DEEPAI") and key not in os.environ:
            os.environ[key] = value.strip().strip('"').strip("'")


def load_module():
    spec = importlib.util.spec_from_file_location("ai_deepai_code", BOT_MODULE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


async def call(mod, model: str, prompt: str, sem: asyncio.Semaphore) -> str:
    async with sem:
        last_exc = None
        for attempt in range(3):
            try:
                return await mod.chat(
                    model,
                    [
                        {"role": "system", "content": SYSTEM},
                        {"role": "user", "content": prompt},
                    ],
                    # 256 was measured to return empty answers on
                    # evidence-length prompts (all 8 errors in pilot
                    # attempt 1); 1200 (the module default) works.
                    max_tokens=1200,
                    timeout_seconds=120.0,
                )
            except Exception as exc:  # recorded, not swallowed
                last_exc = exc
                if attempt < 2:
                    await asyncio.sleep(5 * (attempt + 1) * 3)
        raise last_exc


async def probe(mod, models: list[str]) -> int:
    sem = asyncio.Semaphore(1)
    for model in models:
        try:
            ans = await call(mod, model, "Reply with only the word: OK", sem)
            print(f"{model}\tOK\t{ans[:80]!r}", flush=True)
        except Exception as exc:
            print(f"{model}\tERROR\t{type(exc).__name__}: {str(exc)[:200]}", flush=True)
    return 0


async def run(mod, model: str, prompts_path: Path, results_path: Path) -> int:
    rows = [json.loads(l) for l in prompts_path.read_text().splitlines() if l.strip()]
    done = set()
    if results_path.exists():
        for l in results_path.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                done.add((r["id"], r["condition"]))
    todo = [r for r in rows if (r["id"], r["condition"]) not in done]
    print(f"total={len(rows)} done={len(done)} todo={len(todo)} model={model}", flush=True)
    sem = asyncio.Semaphore(2)
    lock = asyncio.Lock()
    out = results_path.open("a")

    async def one(row):
        t0 = time.time()
        rec = {
            "id": row["id"],
            "category": row["category"],
            "condition": row["condition"],
            "gold": row["gold"],
            "model": model,
            "answer": "",
            "error": "",
            "seconds": 0.0,
        }
        try:
            rec["answer"] = await call(mod, model, row["prompt"], sem)
        except Exception as exc:
            rec["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        rec["seconds"] = round(time.time() - t0, 2)
        async with lock:
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
        print(f"{row['id']}/{row['condition']} {'err' if rec['error'] else 'ok'} {rec['seconds']}s", flush=True)

    await asyncio.gather(*(one(r) for r in todo))
    out.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", nargs="+", metavar="MODEL")
    ap.add_argument("--model")
    ap.add_argument("paths", nargs="*")
    args = ap.parse_args()
    load_env()
    mod = load_module()
    if args.probe:
        return asyncio.run(probe(mod, args.probe))
    if args.model and len(args.paths) == 2:
        return asyncio.run(run(mod, args.model, Path(args.paths[0]), Path(args.paths[1])))
    ap.error("--probe or --model + prompts/results paths required")


if __name__ == "__main__":
    raise SystemExit(main())
