"""`hermes babelea <status|query|remember|compact>` CLI subcommands."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from . import BabeleaMemoryProvider, load_provider_config, resolve_babelea_binary


def _active_hermes_home() -> Path:
    try:
        from hermes_constants import get_hermes_home  # type: ignore[import-not-found]

        return Path(get_hermes_home()).expanduser()
    except ImportError:
        raw = os.environ.get("HERMES_HOME", "").strip()
        return Path(raw).expanduser() if raw else (Path.home() / ".hermes")


def _run_cli(args: Any) -> None:
    home = _active_hermes_home()
    cfg = load_provider_config(home)
    binary = resolve_babelea_binary(cfg.get("binary_path"), home)
    sub = getattr(args, "babelea_cmd", None)

    if sub == "status":
        store_dir = Path(cfg["store_dir"]).expanduser() if cfg.get("store_dir") else (home / "babelea")
        if not binary:
            print(json.dumps({"ok": False, "provider": "babelea", "error": "babelea binary not found"}, indent=2))
            return
        prov = BabeleaMemoryProvider()
        prov.initialize("cli-status", hermes_home=str(home))
        try:
            assert prov._client is not None
            stats = prov._client.call_tool("babelea_stats", {})
        finally:
            prov.shutdown()
        print(
            json.dumps(
                {
                    "ok": True,
                    "provider": "babelea",
                    "binary": binary,
                    "store_dir": str(store_dir),
                    "stats": stats,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    elif sub == "remember":
        prov = BabeleaMemoryProvider()
        prov.initialize("cli-remember", hermes_home=str(home))
        try:
            out = prov.handle_tool_call("babelea_remember", {"text": args.text, "pin_core": args.core})
            print(out)
        finally:
            prov.shutdown()
    elif sub == "query":
        prov = BabeleaMemoryProvider()
        prov.initialize("cli-query", hermes_home=str(home))
        try:
            out = prov.handle_tool_call("babelea_recall", {"query": args.query})
            print(out)
        finally:
            prov.shutdown()
    elif sub == "compact":
        prov = BabeleaMemoryProvider()
        prov.initialize("cli-compact", hermes_home=str(home))
        try:
            assert prov._client is not None and prov._store_dir is not None
            out = prov._client.call_tool(
                "babelea_compact",
                {"out_path": str(prov._store_dir / "memory.bpack")},
            )
            print(json.dumps(out, indent=2, ensure_ascii=False))
        finally:
            prov.shutdown()
    else:
        print("Usage: hermes babelea <status|remember|query|compact>")


def register_cli(subparser: Any) -> None:
    subs = subparser.add_subparsers(dest="babelea_cmd")
    subs.add_parser("status", help="Show Babelea store paths and live fact/memory counts")

    p_rem = subs.add_parser("remember", help="Store a durable fact in Babelea")
    p_rem.add_argument("text", help="Atomic statement to store")
    p_rem.add_argument("--core", action="store_true", help="Pin into permanent core layer")

    p_q = subs.add_parser("query", help="Test Babelea recall and passthrough for a query")
    p_q.add_argument("query", help="Query text")

    subs.add_parser("compact", help="Compact live .bwal delta facts into mmap memory.bpack")
    subparser.set_defaults(func=_run_cli)
