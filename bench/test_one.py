#!/usr/bin/env python3
"""One-prompt diagnostic, run on the Pi: for each model arg, send the
direct-0/babelea bench prompt once with a given max_tokens and print
the outcome. Usage: test_one.py MAX_TOKENS MODEL [MODEL ...]"""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from run_on_pi import load_env, load_module, SYSTEM  # noqa: E402


async def main() -> int:
    max_tokens = int(sys.argv[1])
    models = sys.argv[2:]
    load_env()
    mod = load_module()
    rows = [json.loads(l) for l in Path("prompts.jsonl").read_text().splitlines() if l.strip()]
    prompt = next(r["prompt"] for r in rows if r["id"] == "direct-0" and r["condition"] == "babelea")
    for model in models:
        t0 = time.time()
        try:
            ans = await mod.chat(
                model,
                [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                timeout_seconds=180.0,
            )
            print(f"{model}\tOK\t{time.time()-t0:.1f}s\t{ans[:80]!r}", flush=True)
        except Exception as exc:
            print(f"{model}\tERROR\t{time.time()-t0:.1f}s\t{type(exc).__name__}: {str(exc)[:160]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
