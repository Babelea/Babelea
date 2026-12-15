"""Integration and unit tests for the Babelea Hermes MemoryProvider plugin."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "integrations"))

import hermes  # noqa: E402
from hermes import (  # noqa: E402
    BabeleaMemoryProvider,
    _expand_mount_spec,
    _extract_message_text,
    resolve_babelea_binary,
)
from hermes import cli as hermes_cli  # noqa: E402


def _find_test_binary() -> str | None:
    env_bin = os.environ.get("BABELEA_BIN", "").strip()
    if env_bin and Path(env_bin).is_file():
        return env_bin
    for profile in ("debug", "release"):
        cand = REPO_ROOT / "target" / profile / "babelea"
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)
    return resolve_babelea_binary()


class HermesHelperTests(unittest.TestCase):
    def test_expand_mount_spec_expands_tilde_rhs(self) -> None:
        expanded = _expand_mount_spec("code:repo=~/packs/repo.bpack")
        expected = f"code:repo={Path('~/packs/repo.bpack').expanduser()}"
        self.assertEqual(expanded, expected)

    def test_extract_message_text_handles_str_and_content_blocks(self) -> None:
        self.assertEqual(_extract_message_text("  hello world  "), "hello world")
        blocks = [
            {"type": "text", "text": "First block."},
            {"type": "image_url", "url": "https://example.com/a.png"},
            {"type": "text", "text": "Second block."},
        ]
        self.assertEqual(_extract_message_text(blocks), "First block.\nSecond block.")

    def test_cli_exits_nonzero_on_invalid_subcommand_and_missing_binary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            old_home = os.environ.get("HERMES_HOME")
            old_bin = os.environ.get("BABELEA_BIN")
            os.environ["HERMES_HOME"] = tmp
            os.environ["BABELEA_BIN"] = ""
            try:
                with self.assertRaises(SystemExit) as cm:
                    hermes_cli._run_cli(types.SimpleNamespace(babelea_cmd=None))
                self.assertEqual(cm.exception.code, 2)
            finally:
                if old_home is None:
                    os.environ.pop("HERMES_HOME", None)
                else:
                    os.environ["HERMES_HOME"] = old_home
                if old_bin is None:
                    os.environ.pop("BABELEA_BIN", None)
                else:
                    os.environ["BABELEA_BIN"] = old_bin


class HermesProviderEndToEndTests(unittest.TestCase):
    def setUp(self) -> None:
        self.binary = _find_test_binary()
        if not self.binary:
            self.skipTest("babelea binary not built (set BABELEA_BIN or run cargo build)")
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        (self.home / "babelea.json").write_text(
            json.dumps(
                {
                    "binary_path": self.binary,
                    "budget_tokens": 120,
                    "auto_compact": 0,
                }
            ),
            encoding="utf-8",
        )
        self.prov = BabeleaMemoryProvider()
        self.prov.initialize("sess-test", hermes_home=str(self.home))

    def tearDown(self) -> None:
        if hasattr(self, "prov"):
            self.prov.shutdown()
        if hasattr(self, "tmp"):
            self.tmp.cleanup()

    def test_auto_compact_zero_and_serve_log_and_reinit(self) -> None:
        assert self.prov._client is not None
        self.assertEqual(self.prov._client._auto_compact, 0)
        self.assertTrue((self.home / "babelea" / "serve.log").exists())
        # Re-initializing closes the prior daemon cleanly without error.
        self.prov.initialize("sess-test-2", hermes_home=str(self.home))
        assert self.prov._client is not None
        stats = self.prov._client.call_tool("babelea_stats", {})
        self.assertIn("total_live", stats)

    def test_remember_recall_fact_ids_and_forget_validation(self) -> None:
        rem = json.loads(
            self.prov.handle_tool_call(
                "babelea_remember",
                {"text": "Staging database runs on PostgreSQL 16 in Osaka."},
            )
        )
        self.assertTrue(rem["ok"])
        self.assertTrue(rem["fact_ids"])
        self.assertIsInstance(rem["fact_ids"][0], str)

        rec = json.loads(
            self.prov.handle_tool_call(
                "babelea_recall",
                {"query": "Which database does Staging use?"},
            )
        )
        self.assertFalse(rec["passthrough"])
        self.assertTrue(rec["fact_ids"])

        # Missing / invalid fact_id must return an error instead of tombstoning 0.
        bad = json.loads(self.prov.handle_tool_call("babelea_forget", {}))
        self.assertIn("error", bad)
        bad2 = json.loads(self.prov.handle_tool_call("babelea_forget", {"fact_id": "abc"}))
        self.assertIn("error", bad2)

        # Valid string fact_id tombstones cleanly.
        tomb = json.loads(
            self.prov.handle_tool_call("babelea_forget", {"fact_id": rem["fact_ids"][0]})
        )
        self.assertTrue(tomb.get("tombstoned"))

    def test_on_pre_compress_archives_full_transcript_and_content_blocks(self) -> None:
        messages = []
        for i in range(22):
            if i == 0:
                messages.append(
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Early critical fact: Redis port is 6380."}
                        ],
                    }
                )
            else:
                messages.append({"role": "user", "content": f"Turn {i}: routine check."})
        ckpt1 = self.prov.on_pre_compress(messages, require_checkpoint=True)
        self.assertTrue(ckpt1.startswith("babelea-checkpoint:"))
        assert self.prov._client is not None
        stats1 = self.prov._client.call_tool("babelea_stats", {})
        self.assertGreaterEqual(int(stats1["memory_turns"]), 22)

        # Appending one more message should only archive the 1 new message (per-message dedup).
        messages.append({"role": "assistant", "content": "Acknowledged final turn."})
        ckpt2 = self.prov.on_pre_compress(messages, require_checkpoint=True)
        self.assertNotEqual(ckpt1, ckpt2)
        stats2 = self.prov._client.call_tool("babelea_stats", {})
        self.assertEqual(int(stats2["memory_turns"]), int(stats1["memory_turns"]) + 1)

    def test_prefetch_passthrough_on_unrelated_query(self) -> None:
        self.prov.handle_tool_call(
            "babelea_remember",
            {"text": "Production cache uses Valkey 8."},
        )
        out = self.prov.prefetch("How do I bake sourdough bread?")
        self.assertEqual(out, "")
        self.assertIsNone(self.prov.recall_status())

    def test_issue_34_babelea_recall_searches_mounted_bpacks(self) -> None:
        import subprocess

        td = Path(self.tmp.name)
        bf = td / "knowledge.bfacts"
        bp = td / "knowledge.bpack"
        rows = [
            "knowledge\tguide1\t0\t1\tAcmeProxy listens on port 9001 and exposes its readiness probe at /readyz.\n"
        ]
        for i in range(60):
            rows.append(
                f"knowledge\tfiller{i}\t0\t1\tGeneral note {i} about network latency and buffer sizing.\n"
            )
        bf.write_text("".join(rows), encoding="utf-8")
        subprocess.run(
            [str(self.binary), "export", str(bf), str(bp)],
            check=True,
            capture_output=True,
        )

        home = td / "hermes_mounts_home"
        home.mkdir(exist_ok=True)
        (home / "babelea.json").write_text(
            json.dumps(
                {
                    "binary_path": str(self.binary),
                    "budget_tokens": 256,
                    "mounts": [f"knowledge:docs={bp}"],
                }
            ),
            encoding="utf-8",
        )

        mounted_prov = BabeleaMemoryProvider()
        try:
            mounted_prov.initialize("sess-mounts", hermes_home=str(home))
            rec = json.loads(
                mounted_prov.handle_tool_call("babelea_recall", {"query": "AcmeProxy 9001"})
            )
            self.assertFalse(rec["passthrough"], f"expected mount hit, got: {rec}")
            self.assertIn("9001", rec["intrinsic_premise"])
            self.assertTrue(
                any("9001" in str(h.get("text") or "") for h in rec["hits"]),
                f"expected mounted hit in hits, got: {rec}",
            )
        finally:
            mounted_prov.shutdown()

    def test_issue_44_config_toggles_control_prefetch_and_recall_mounts(self) -> None:
        import subprocess

        td = Path(self.tmp.name)
        bf = td / "toggle_knowledge.bfacts"
        bp = td / "toggle_knowledge.bpack"
        bf.write_text(
            "knowledge\tg1\t0\t1\tZephyrProxy listens on port 7744 for internal health checks.\n",
            encoding="utf-8",
        )
        subprocess.run(
            [str(self.binary), "export", str(bf), str(bp)],
            check=True,
            capture_output=True,
        )

        home = td / "hermes_toggle_home"
        home.mkdir(exist_ok=True)
        (home / "babelea.json").write_text(
            json.dumps(
                {
                    "binary_path": str(self.binary),
                    "budget_tokens": 256,
                    "mounts": [f"knowledge:docs={bp}"],
                    "prefetch_mode": "session_turn",
                    "stigmergy_max_waves": 1,
                    "recall_mounts": False,
                }
            ),
            encoding="utf-8",
        )

        prov = BabeleaMemoryProvider()
        try:
            prov.initialize("sess-toggle", hermes_home=str(home))
            # prefetch_mode="session_turn" bypasses mounted stigmergy (primary store is empty).
            pref = prov.prefetch("ZephyrProxy 7744", session_id="sess-toggle")
            self.assertEqual(pref, "")
            # recall_mounts=False restricts babelea_recall to primary store only.
            rec = json.loads(
                prov.handle_tool_call("babelea_recall", {"query": "ZephyrProxy 7744"})
            )
            self.assertTrue(rec["passthrough"])
            self.assertEqual(rec["hits"], [])
        finally:
            prov.shutdown()


if __name__ == "__main__":
    unittest.main()
