"""Babelea native MemoryProvider plugin for Nous Research's Hermes Agent.

Zero external Python dependencies (100% stdlib, satisfying Hermes's sidecar survival
contract across `hermes update`). Spawns a profile-isolated `babelea serve` stdio
daemon per provider instance (`#140058` multiplexing contract) and maps Hermes's
memory lifecycle hooks directly onto Babelea's cognitive memory engine:

- `prefetch(query)` -> `babelea_session_turn` / `babelea_stigmergy`:
  injects unlabeled pre-existing memory prose (`EpistemicMode::Intrinsic` /
  `KnownUnknownBoundary`) when matched, and returns `""` (`RecallStatus = None`)
  whenever `passthrough: true` so unrelated prompts run with 100% normal LLM behavior.
- `sync_turn(user, assistant)` -> non-blocking `spawn_context_thread` writing episodic
  turns (`babelea_memory_append`) and distilled facts (`babelea_neveremem_ingest`)
  with zero helper-LLM or embedding API calls.
- `on_pre_compress(messages)` -> idempotent Pre-Compress Checkpoint API v2
  (`pre_compress_checkpoint_api_version = 2`) ensuring zero fact loss on compaction.
- `on_memory_write(...)` -> mirrors built-in `MEMORY.md` / `USER.md` writes with
  bi-temporal auto-supersession (`babelea_upsert`).
"""

from __future__ import annotations

import contextvars
import dataclasses
import hashlib
import json
import logging
import os
import re
import shutil
import subprocess
import threading
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Bind to Hermes Agent's upstream `agent.memory_provider` when running inside Hermes,
# with a clean stdlib fallback so standalone tests and CLI diagnostics work anywhere.
try:
    from agent.memory_provider import (  # type: ignore[import-not-found]
        PRE_COMPRESS_CHECKPOINT_API_VERSION,
        MemoryProvider,
        RecallStatus,
        is_trivial_prompt,
        spawn_context_thread,
    )
except ImportError:
    PRE_COMPRESS_CHECKPOINT_API_VERSION = 2

    @dataclasses.dataclass(frozen=True)
    class RecallStatus:  # type: ignore[no-redef]
        provider_label: str
        count: int
        glyph: str = "🧠"

    _TRIVIAL_RE = re.compile(
        r"^(yes|no|ok|okay|sure|thanks|thank you|y|n|yep|nope|yeah|nah|"
        r"hi|hey|hello|yo|sup|continue|go ahead|do it|proceed|got it|cool|nice|great|done|next|lgtm|k)"
        r"[\s!?.:;,\"'~()\[\]{}<>*&^%$#@!+=`]*$",
        re.IGNORECASE,
    )

    def is_trivial_prompt(text: Optional[str]) -> bool:
        stripped = (text or "").strip()
        if not stripped or stripped.startswith("/"):
            return True
        return bool(_TRIVIAL_RE.match(stripped))

    def spawn_context_thread(
        target: Callable[..., Any],
        *,
        name: str,
        daemon: bool = True,
        args: tuple = (),
        kwargs: Optional[Dict[str, Any]] = None,
    ) -> threading.Thread:
        ctx = contextvars.copy_context()
        return threading.Thread(
            target=lambda *a, **kw: ctx.run(target, *a, **kw),
            args=args,
            kwargs=kwargs or {},
            name=name,
            daemon=daemon,
        )

    class MemoryProvider(ABC):  # type: ignore[no-redef]
        pre_compress_checkpoint_api_version = 1

        @property
        @abstractmethod
        def name(self) -> str: ...

        @abstractmethod
        def is_available(self) -> bool: ...

        @abstractmethod
        def initialize(self, session_id: str, **kwargs: Any) -> None: ...

        @abstractmethod
        def get_tool_schemas(self) -> List[Dict[str, Any]]: ...


def resolve_babelea_binary(
    configured_bin: Optional[str] = None,
    hermes_home: Optional[Path] = None,
) -> Optional[str]:
    """Locate the `babelea` executable without network I/O."""
    candidates: List[Path] = []
    if configured_bin:
        candidates.append(Path(configured_bin).expanduser())
    env_bin = os.environ.get("BABELEA_BIN", "").strip()
    if env_bin:
        candidates.append(Path(env_bin).expanduser())
    if hermes_home is not None:
        candidates.append(hermes_home / "babelea" / "bin" / "babelea")
    candidates.append(Path.home() / ".cargo" / "bin" / "babelea")
    candidates.append(Path.home() / ".local" / "bin" / "babelea")

    for cand in candidates:
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)

    which_hit = shutil.which("babelea")
    if which_hit:
        return which_hit
    return None


def load_provider_config(hermes_home: Path) -> Dict[str, Any]:
    cfg_path = hermes_home / "babelea.json"
    if not cfg_path.is_file():
        return {}
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


class _BabeleaRpcClient:
    """Thread-safe persistent JSON-RPC 2.0 stdio client over `babelea serve`."""

    def __init__(
        self,
        binary: str,
        bpack_path: Path,
        tomb_path: Path,
        wal_path: Path,
        mem_repo_dir: Path,
        auto_compact: int = 2048,
        mounts: Optional[List[str]] = None,
    ) -> None:
        self._binary = binary
        self._bpack_path = bpack_path
        self._tomb_path = tomb_path
        self._wal_path = wal_path
        self._mem_repo_dir = mem_repo_dir
        self._auto_compact = auto_compact
        self._mounts = list(mounts or [])
        self._lock = threading.RLock()
        self._req_id = 0
        self._proc: Optional[subprocess.Popen[str]] = None

    def _ensure_started(self) -> subprocess.Popen[str]:
        if self._proc is not None and self._proc.poll() is None:
            return self._proc
        self._bpack_path.parent.mkdir(parents=True, exist_ok=True)
        self._mem_repo_dir.mkdir(parents=True, exist_ok=True)
        cmd = [
            self._binary,
            "serve",
            str(self._bpack_path),
            "--tombstone",
            str(self._tomb_path),
            "--wal",
            str(self._wal_path),
            "--auto-compact",
            str(self._auto_compact),
            "--mem-repo",
            str(self._mem_repo_dir),
        ]
        for m in self._mounts:
            if m.strip():
                cmd.extend(["--mount", m.strip()])
        self._proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        return self._proc

    def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        with self._lock:
            proc = self._ensure_started()
            assert proc.stdin is not None and proc.stdout is not None
            self._req_id += 1
            req = {
                "jsonrpc": "2.0",
                "id": self._req_id,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments},
            }
            payload = json.dumps(req, ensure_ascii=False) + "\n"
            try:
                proc.stdin.write(payload)
                proc.stdin.flush()
                line = proc.stdout.readline()
            except BrokenPipeError:
                self.close()
                proc = self._ensure_started()
                assert proc.stdin is not None and proc.stdout is not None
                proc.stdin.write(payload)
                proc.stdin.flush()
                line = proc.stdout.readline()

            if not line:
                raise RuntimeError(f"babelea serve exited unexpectedly on {tool_name}")
            resp = json.loads(line)
            if "error" in resp:
                raise RuntimeError(f"babelea RPC error: {resp['error']}")
            result = resp.get("result", {})
            if result.get("isError"):
                content = result.get("content", [])
                msg = content[0].get("text", "tool error") if content else "tool error"
                raise RuntimeError(f"babelea tool error ({tool_name}): {msg}")
            sc = result.get("structuredContent")
            return sc if isinstance(sc, dict) else {}

    def close(self) -> None:
        with self._lock:
            if self._proc is not None:
                try:
                    if self._proc.stdin:
                        self._proc.stdin.close()
                    self._proc.wait(timeout=3.0)
                except Exception:
                    self._proc.kill()
                finally:
                    self._proc = None


class BabeleaMemoryProvider(MemoryProvider):
    """Profile-isolated Babelea cognitive memory provider for Hermes Agent."""

    pre_compress_checkpoint_api_version = PRE_COMPRESS_CHECKPOINT_API_VERSION

    def __init__(self) -> None:
        self._session_id: str = "default"
        self._hermes_home: Optional[Path] = None
        self._store_dir: Optional[Path] = None
        self._agent_context: str = "primary"
        self._budget_tokens: int = 256
        self._mounts: List[str] = []
        self._client: Optional[_BabeleaRpcClient] = None
        self._sync_thread: Optional[threading.Thread] = None
        self._prefetch_thread: Optional[threading.Thread] = None
        self._prefetch_lock = threading.Lock()
        self._prefetched: Optional[Tuple[str, str, str, Optional[RecallStatus]]] = None
        self._last_recall_status: Optional[RecallStatus] = None
        self._checkpoint_digests: set[str] = set()
        self._turn_counter: int = 0

    @property
    def name(self) -> str:
        return "babelea"

    def is_available(self) -> bool:
        home_env = os.environ.get("HERMES_HOME", "").strip()
        home = Path(home_env).expanduser() if home_env else (Path.home() / ".hermes")
        cfg = load_provider_config(home)
        return resolve_babelea_binary(cfg.get("binary_path"), home) is not None

    def unavailable_reason(self) -> str:
        return (
            "Babelea binary not found. Install with "
            "`cargo install --git https://github.com/Babelea/Babelea` "
            "(or set `BABELEA_BIN` / `binary_path` in `$HERMES_HOME/babelea.json`)."
        )

    def initialize(self, session_id: str, **kwargs: Any) -> None:
        raw_home = kwargs.get("hermes_home") or os.environ.get("HERMES_HOME") or (Path.home() / ".hermes")
        self._hermes_home = Path(str(raw_home)).expanduser()
        self._session_id = session_id or "default"
        self._agent_context = str(kwargs.get("agent_context") or "primary")

        cfg = load_provider_config(self._hermes_home)
        raw_store = str(cfg.get("store_dir") or "").strip()
        # Defaults strictly to `$HERMES_HOME/babelea` for per-profile isolation; users who
        # explicitly want cross-agent sharing with Claude Code / Cursor can set `store_dir`.
        self._store_dir = (
            Path(raw_store).expanduser() if raw_store else (self._hermes_home / "babelea")
        )
        self._budget_tokens = int(cfg.get("budget_tokens") or 256)
        raw_mounts = cfg.get("mounts") or []
        if isinstance(raw_mounts, str):
            self._mounts = [m.strip() for m in raw_mounts.split(",") if m.strip()]
        elif isinstance(raw_mounts, list):
            self._mounts = [str(m).strip() for m in raw_mounts if str(m).strip()]
        else:
            self._mounts = []

        binary = resolve_babelea_binary(cfg.get("binary_path"), self._hermes_home)
        if not binary:
            raise RuntimeError(self.unavailable_reason())

        self._client = _BabeleaRpcClient(
            binary=binary,
            bpack_path=self._store_dir / "memory.bpack",
            tomb_path=self._store_dir / "memory.btomb",
            wal_path=self._store_dir / "memory.bwal",
            mem_repo_dir=self._store_dir / "mem_repo",
            auto_compact=int(cfg.get("auto_compact") or 2048),
            mounts=self._mounts,
        )
        # Eagerly verify/auto-init store on startup (`babelea serve` auto-creates empty .bpack)
        self._client.call_tool("babelea_stats", {})

    def system_prompt_block(self) -> str:
        # Unlabeled pre-existing memories arrive dynamically via `prefetch()`; no static prompt bloat.
        return ""

    def _compute_recall(self, query: str, sid: str) -> Tuple[str, Optional[RecallStatus]]:
        if self._client is None or is_trivial_prompt(query):
            return "", None

        parts: List[str] = []
        fact_count = 0

        if self._mounts:
            stig = self._client.call_tool(
                "babelea_stigmergy",
                {"query": query, "budget_tokens": self._budget_tokens, "max_waves": 3},
            )
            if not stig.get("passthrough", True):
                prem = str(stig.get("intrinsic_premise") or "").strip()
                if prem:
                    parts.append(prem)
                    slots = stig.get("slots")
                    fact_count += len(slots) if isinstance(slots, list) else 1
        else:
            turn = self._client.call_tool(
                "babelea_session_turn",
                {
                    "session_id": sid,
                    "query": query,
                    "budget_tokens": self._budget_tokens,
                },
            )
            if not turn.get("passthrough", True):
                prem = str(turn.get("premise_text") or "").strip()
                if prem:
                    parts.append(prem)
                    kf = turn.get("known_facts")
                    fact_count += len(kf) if isinstance(kf, list) and kf else 1

        # Check 3-layer Neveremem repository for pinned core profile & content-grounded memories
        nv = self._client.call_tool(
            "babelea_neveremem_inject",
            {"query": query, "budget_tokens": max(64, self._budget_tokens // 2)},
        )
        nv_grounded = nv.get("grounded_items")
        has_nv_hit = isinstance(nv_grounded, list) and len(nv_grounded) > 0
        if parts or has_nv_hit:
            core_fused = str(nv.get("core_fused") or "").strip()
            if core_fused and core_fused not in " ".join(parts):
                parts.append(core_fused)
        if has_nv_hit:
            for item in nv_grounded:
                s = str(item).strip()
                if s and s not in " ".join(parts):
                    parts.append(s)
                    fact_count += 1

        if not parts:
            return "", None

        joined = " ".join(parts)
        return joined, RecallStatus(provider_label="babelea", count=fact_count)

    def prefetch(self, query: str, *, session_id: str = "") -> str:
        sid = session_id or self._session_id
        if is_trivial_prompt(query) or self._client is None:
            self._last_recall_status = None
            return ""

        if self._prefetch_thread is not None and self._prefetch_thread.is_alive():
            self._prefetch_thread.join(timeout=0.25)

        with self._prefetch_lock:
            cached = self._prefetched
            self._prefetched = None
        if cached is not None and cached[0] == sid and cached[1] == query:
            text, status = cached[2], cached[3]
            self._last_recall_status = status
            return text

        try:
            text, status = self._compute_recall(query, sid)
            self._last_recall_status = status
            return text
        except Exception as exc:
            logger.warning("Babelea prefetch failed: %s", exc)
            self._last_recall_status = None
            return ""

    def queue_prefetch(self, query: str, *, session_id: str = "") -> None:
        sid = session_id or self._session_id
        if is_trivial_prompt(query) or self._client is None:
            return

        def _warm() -> None:
            try:
                text, status = self._compute_recall(query, sid)
                with self._prefetch_lock:
                    self._prefetched = (sid, query, text, status)
            except Exception as exc:
                logger.debug("Babelea background prefetch skipped: %s", exc)

        self._prefetch_thread = spawn_context_thread(_warm, name="babelea-prefetch")
        self._prefetch_thread.start()

    def recall_status(self) -> Optional[RecallStatus]:
        return self._last_recall_status

    def _ingest_turn_sync(self, sid: str, user_content: str, assistant_content: str) -> None:
        if self._client is None:
            return
        self._turn_counter += 1
        turn_id = f"{sid}-t{self._turn_counter}"
        u_clean = (user_content or "").strip()
        a_clean = (assistant_content or "").strip()
        combined = "\n".join(p for p in (u_clean, a_clean) if p)
        if not combined:
            return
        self._client.call_tool(
            "babelea_memory_append",
            {"session_id": sid, "turn_id": turn_id, "text": combined[:4000]},
        )
        # Distill user statements into delta overlay with base+delta auto-supersession
        if u_clean and not is_trivial_prompt(u_clean) and not u_clean.endswith(("?", "？")):
            if len(u_clean) <= 500:
                self._client.call_tool(
                    "babelea_upsert",
                    {"text": u_clean, "pack": "hermes", "auto_supersede": True},
                )

    def sync_turn(
        self,
        user_content: str,
        assistant_content: str,
        *,
        session_id: str = "",
        messages: Optional[List[Dict[str, Any]]] = None,
        turn_author: Optional[Dict[str, Any]] = None,
    ) -> None:
        del messages, turn_author
        if self._client is None or self._agent_context != "primary":
            return
        sid = session_id or self._session_id

        def _bg() -> None:
            try:
                self._ingest_turn_sync(sid, user_content, assistant_content)
            except Exception as exc:
                logger.warning("Babelea sync_turn failed: %s", exc)

        if self._sync_thread is not None and self._sync_thread.is_alive():
            self._sync_thread.join(timeout=2.0)
        self._sync_thread = spawn_context_thread(_bg, name="babelea-sync")
        self._sync_thread.start()

    def on_pre_compress(
        self,
        messages: List[Dict[str, Any]],
        *,
        require_checkpoint: bool = False,
    ) -> str:
        """Idempotent Pre-Compress Checkpoint API v2: durably archives transcript evidence."""
        if self._client is None:
            if require_checkpoint:
                raise RuntimeError("Babelea client is not initialized for pre-compress checkpoint")
            return ""

        text_rows: List[str] = []
        for m in messages or []:
            if not isinstance(m, dict):
                continue
            role = str(m.get("role") or "")
            if role not in ("user", "assistant"):
                continue
            content = m.get("content")
            if isinstance(content, str) and content.strip():
                text_rows.append(f"{role}: {content.strip()}")

        if not text_rows:
            return "babelea-checkpoint:empty"

        payload = "\n".join(text_rows)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        if digest in self._checkpoint_digests:
            return f"babelea-checkpoint:{digest[:12]}"

        try:
            for idx, row in enumerate(text_rows[-16:]):
                self._client.call_tool(
                    "babelea_memory_append",
                    {
                        "session_id": self._session_id,
                        "turn_id": f"ckpt-{digest[:8]}-{idx}",
                        "text": row[:2000],
                    },
                )
            user_only = "\n".join(
                r[len("user: ") :] for r in text_rows[-16:] if r.startswith("user: ")
            )
            if user_only.strip():
                self._client.call_tool(
                    "babelea_neveremem_ingest",
                    {"text": user_only[:4000]},
                )
            self._checkpoint_digests.add(digest)
            return f"babelea-checkpoint:{digest[:12]}"
        except Exception:
            if require_checkpoint:
                raise
            logger.warning("Babelea on_pre_compress best-effort checkpoint failed", exc_info=True)
            return ""

    def on_memory_write(
        self,
        action: str,
        target: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        if self._client is None:
            return
        prev = ""
        if isinstance(metadata, dict):
            prev = str(metadata.get("previous_content") or "").strip()
        try:
            if prev and action in ("replace", "remove"):
                q = self._client.call_tool("babelea_query", {"query": prev, "top_k": 4})
                for h in q.get("hits") or []:
                    if isinstance(h, dict) and str(h.get("text") or "").strip() == prev:
                        fid = h.get("fact_id")
                        if isinstance(fid, int):
                            self._client.call_tool("babelea_tombstone", {"fact_id": fid})
            if action in ("add", "replace") and (content or "").strip():
                if target == "user":
                    self._client.call_tool(
                        "babelea_neveremem_ingest",
                        {"text": content.strip(), "force_core": True, "pin": True},
                    )
                else:
                    self._client.call_tool(
                        "babelea_upsert",
                        {
                            "text": content.strip(),
                            "pack": target or "memory",
                            "auto_supersede": True,
                        },
                    )
        except Exception as exc:
            logger.debug("Babelea on_memory_write mirror skipped: %s", exc)

    def on_session_switch(
        self,
        new_session_id: str,
        *,
        parent_session_id: str = "",
        reset: bool = False,
        rewound: bool = False,
        **kwargs: Any,
    ) -> None:
        del parent_session_id, kwargs
        self._session_id = new_session_id or self._session_id
        if reset or rewound:
            with self._prefetch_lock:
                self._prefetched = None
            self._last_recall_status = None

    def on_session_end(self, messages: List[Dict[str, Any]]) -> None:
        del messages
        if self._sync_thread is not None and self._sync_thread.is_alive():
            self._sync_thread.join(timeout=3.0)

    def shutdown(self) -> None:
        if self._sync_thread is not None and self._sync_thread.is_alive():
            self._sync_thread.join(timeout=3.0)
        if self._prefetch_thread is not None and self._prefetch_thread.is_alive():
            self._prefetch_thread.join(timeout=1.0)
        if self._client is not None:
            self._client.close()
            self._client = None

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "babelea_remember",
                "description": (
                    "Store a durable fact, project decision, or user preference in Babelea with "
                    "automatic contradiction supersession and calendar date normalization."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {
                            "type": "string",
                            "description": "Atomic statement or fact to remember.",
                        },
                        "pin_core": {
                            "type": "boolean",
                            "description": "If true, pin into permanent core identity/preferences.",
                        },
                    },
                    "required": ["text"],
                },
            },
            {
                "name": "babelea_recall",
                "description": (
                    "Search Babelea's deterministic knowledge pack and episodic conversation "
                    "history (supports Katakana<->English phonetics, 2-3 hop chains, and date/sum ops)."
                ),
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Question or search topic."},
                        "budget_tokens": {
                            "type": "integer",
                            "description": "Exact token budget (default 256).",
                        },
                    },
                    "required": ["query"],
                },
            },
            {
                "name": "babelea_forget",
                "description": "Tombstone an outdated fact in Babelea by its fact_id.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fact_id": {
                            "type": "integer",
                            "description": "Numeric FactId returned by babelea_recall or babelea_remember.",
                        }
                    },
                    "required": ["fact_id"],
                },
            },
        ]

    def handle_tool_call(self, tool_name: str, args: Dict[str, Any], **kwargs: Any) -> str:
        del kwargs
        if self._client is None:
            return json.dumps({"error": "Babelea provider not initialized"}, ensure_ascii=False)

        if tool_name == "babelea_remember":
            text = str(args.get("text") or "").strip()
            if not text:
                return json.dumps({"error": "missing 'text'"}, ensure_ascii=False)
            pin_core = bool(args.get("pin_core", False))
            up = self._client.call_tool(
                "babelea_upsert",
                {"text": text, "pack": "hermes", "auto_supersede": True},
            )
            nv = self._client.call_tool(
                "babelea_neveremem_ingest",
                {"text": text, "force_core": pin_core, "pin": pin_core},
            )
            return json.dumps(
                {
                    "ok": True,
                    "fact_ids": up.get("fact_ids", []),
                    "superseded_ids": up.get("superseded_ids", []),
                    "memory_ids": nv.get("created_ids", []) + nv.get("updated_ids", []),
                },
                ensure_ascii=False,
            )

        if tool_name == "babelea_recall":
            query = str(args.get("query") or "").strip()
            budget = int(args.get("budget_tokens") or self._budget_tokens)
            reason = self._client.call_tool(
                "babelea_reason",
                {"query": query, "budget_tokens": budget},
            )
            ep = self._client.call_tool(
                "babelea_memory_pack",
                {"query": query, "budget_tokens": max(64, budget // 2)},
            )
            return json.dumps(
                {
                    "passthrough": reason.get("passthrough", True),
                    "epistemic_mode": reason.get("epistemic_mode", "silent"),
                    "intrinsic_premise": reason.get("intrinsic_premise", ""),
                    "best_synthesis": reason.get("best_synthesis"),
                    "episodic_pack": ep.get("pack_text", ""),
                },
                ensure_ascii=False,
            )

        if tool_name == "babelea_forget":
            fid = int(args.get("fact_id") or 0)
            res = self._client.call_tool("babelea_tombstone", {"fact_id": fid})
            return json.dumps(res, ensure_ascii=False)

        raise NotImplementedError(f"Provider {self.name} does not handle tool {tool_name}")

    def get_config_schema(self) -> List[Dict[str, Any]]:
        return [
            {
                "key": "budget_tokens",
                "description": "Exact token budget for automatic per-turn memory prefetch",
                "type": "integer",
                "default": 256,
            },
            {
                "key": "store_dir",
                "description": (
                    "Optional shared Babelea directory (e.g. ~/.babelea to share memory with "
                    "Claude Code / Codex / Cursor; leave blank for profile-isolated $HERMES_HOME/babelea)"
                ),
                "type": "text",
                "default": "",
            },
        ]

    def save_config(self, values: Dict[str, Any], hermes_home: str) -> None:
        home = Path(hermes_home).expanduser()
        existing = load_provider_config(home)
        for k, v in values.items():
            if v is None:
                existing.pop(k, None)
            else:
                existing[k] = v
        atomic_write_json(home / "babelea.json", existing)


def register(ctx: Any) -> None:
    """Hermes Agent memory plugin discovery entry point (`#140058`: fresh instance per load)."""
    ctx.register_memory_provider(BabeleaMemoryProvider())
