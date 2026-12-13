#!/usr/bin/env python3
"""Unit and integration tests for tools/babelea_build.py."""

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))

import babelea_build as bb


class TestBabeleaBuild(unittest.TestCase):
    def test_grounding_verifier_rejects_fabricated_numbers_and_words(self):
        v = bb.GroundingVerifier(min_coverage=0.5)
        src = "Rust Arc::try_unwrap returns the inner value if strong count is 1."
        self.assertTrue(v.verify("Arc::try_unwrap returns inner value when count is 1.", src))
        # Fabricated number 42 must be rejected.
        self.assertFalse(v.verify("Arc::try_unwrap returns inner value when count is 42.", src))
        # Completely unrelated hallucination must be rejected.
        self.assertFalse(v.verify("Quantum bananas orbit Jupiter every Tuesday.", src))

    def test_code_adapter_python_rust_go_zero_manual_gloss(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            py_file = td / "retry.py"
            py_file.write_text(
                'def retry_with_backoff(fn, attempts: int) -> None:\n'
                '    """Retry transient network failures with exponential backoff."""\n'
                '    raise TimeoutError("deadline exceeded")\n',
                encoding="utf-8",
            )
            rs_file = td / "sync.rs"
            rs_file.write_text(
                '/// Unwrap an Arc without cloning when there is a single owner.\n'
                'pub fn try_unwrap_arc<T>(arc: Arc<T>) -> Result<T, Arc<T>> {\n'
                '    if strong_count == 1 { Ok(val) } else { Err(arc) }\n'
                '}\n',
                encoding="utf-8",
            )
            go_file = td / "ctx.go"
            go_file.write_text(
                '// WithTimeout cancels the operation after the given timeout deadline.\n'
                'func WithTimeout(parent Context, d Duration) (Context, CancelFunc) {\n'
                '    return cancelErr\n'
                '}\n',
                encoding="utf-8",
            )

            adapter = bb.CodeAdapter()
            facts = (
                adapter.extract_file(py_file, "python-std")
                + adapter.extract_file(rs_file, "rust-std")
                + adapter.extract_file(go_file, "go-std")
            )
            self.assertEqual(len(facts), 3)

            stats = bb.BuildStats()
            bb.ReverseAliasGenerator().attach_aliases(facts, stats)
            for f in facts:
                self.assertTrue(len(f.aliases) > 0, f"expected reverse aliases for {f.subject}")

            # Check that symptom signals (timeout / unwrap / backoff) became aliases.
            all_aliases = " ".join(a.lower() for f in facts for _, a in f.aliases)
            self.assertIn("backoff", all_aliases)
            self.assertIn("unwrap", all_aliases)
            self.assertIn("timeout", all_aliases)

    def test_sqlite_adapter_extracts_rows_and_fk_references(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.sqlite"
            conn = sqlite3.connect(str(db_path))
            conn.execute("CREATE TABLE countries (id TEXT PRIMARY KEY, capital TEXT)")
            conn.execute(
                "CREATE TABLE cities (id TEXT PRIMARY KEY, country_id TEXT, "
                "FOREIGN KEY(country_id) REFERENCES countries(id))"
            )
            conn.execute("INSERT INTO countries VALUES ('Germany', 'Berlin')")
            conn.execute("INSERT INTO cities VALUES ('Ulm', 'Germany')")
            conn.commit()
            conn.close()

            facts = bb.SqliteDbAdapter().extract_db(db_path, "geo-db")
            stmts = [f.statement for f in facts]
            self.assertTrue(any("Berlin" in s for s in stmts))
            fk_facts = [f for f in facts if "countries:Germany" in f.references]
            self.assertEqual(len(fk_facts), 1)

    def test_referential_closure_resolves_dangling_ulm_bridge(self):
        # Simulates the Cycle 102 Wikidata miss: Einstein -> Ulm (missing) -> Germany.
        seed_facts = [
            bb.CompiledFact(
                pack="wikidata",
                statement="Albert Einstein was born in Ulm.",
                subject="Albert Einstein",
                references=["Ulm"],
            )
        ]
        catalog = {
            "ulm": [
                bb.CompiledFact(
                    pack="wikidata-closure",
                    statement="Ulm is located in Germany.",
                    subject="Ulm",
                    references=["Germany"],
                )
            ],
            "germany": [
                bb.CompiledFact(
                    pack="wikidata-closure",
                    statement="The capital of Germany is Berlin.",
                    subject="Germany",
                    references=["Berlin"],
                )
            ],
        }
        stats = bb.BuildStats()
        engine = bb.ReferentialClosureEngine(
            resolver=lambda key: catalog.get(key.lower(), []),
            max_depth=2,
        )
        closed = engine.run(list(seed_facts), stats)
        self.assertEqual(stats.closure_rounds, 2)
        self.assertEqual(stats.closure_added, 2)
        stmts = [f.statement for f in closed]
        self.assertIn("Ulm is located in Germany.", stmts)
        self.assertIn("The capital of Germany is Berlin.", stmts)

    def test_collision_gate_blocks_high_df_and_cross_pack_bleed(self):
        # 25 facts where every fact emits a generic phrase "generic noise phrase"
        # plus one cross-pack collision targeting another pack's primary subject.
        facts = []
        for i in range(25):
            facts.append(
                bb.CompiledFact(
                    pack="c-musl",
                    statement=f"C function c_fn_{i} handles buffer_{i}.",
                    subject=f"c_fn_{i}",
                    symptom_hints=["generic noise phrase", f"unique symptom {i}"],
                )
            )
        facts.append(
            bb.CompiledFact(
                pack="rust-std",
                statement="Rust function rust_target handles safe slices.",
                subject="rust_target",
                symptom_hints=["safe slice copy"],
            )
        )
        # Inject a cross-pack collision attempt on c_fn_0.
        facts[0].symptom_hints.append("rust_target")

        stats = bb.BuildStats()
        bb.ReverseAliasGenerator(max_df_ratio=0.10).attach_aliases(facts, stats)

        all_c_aliases = [a.lower() for f in facts[:25] for _, a in f.aliases]
        self.assertNotIn("generic noise phrase", all_c_aliases)
        self.assertNotIn("rust_target", all_c_aliases)
        self.assertGreater(stats.aliases_rejected_collision, 0)


    def test_japanese_and_bilingual_paraphrase_aliases(self):
        en_fact = bb.CompiledFact(
            pack="auth",
            statement="Python function verify_jwt checks RS256 signature and token expiry.",
            subject="verify_jwt",
            symptom_hints=["auth failure"],
        )
        ja_fact = bb.CompiledFact(
            pack="cache",
            statement="Redisのキャッシュ有効期限は300秒に設定されている。",
            subject="キャッシュ有効期限",
            symptom_hints=[],
        )
        stats = bb.BuildStats()
        extra = {"rs256": ["公開鍵署名"]}
        bb.ReverseAliasGenerator(extra_alias_dict=extra).attach_aliases(
            [en_fact, ja_fact], stats
        )

        en_aliases = {a for _, a in en_fact.aliases}
        ja_aliases = {a for _, a in ja_fact.aliases}
        self.assertIn("トークン検証", en_aliases)
        self.assertIn("認証", en_aliases)
        self.assertIn("公開鍵署名", en_aliases)
        self.assertIn("cache ttl", ja_aliases)

    def test_e2e_japanese_paraphrase_query_via_mcp_serve(self):
        import json
        import subprocess

        babelea_bin = Path(__file__).resolve().parent.parent / "target" / "release" / "babelea"
        if not babelea_bin.exists():
            babelea_bin = Path(__file__).resolve().parent.parent / "target" / "debug" / "babelea"
        if not babelea_bin.exists():
            self.skipTest("babelea binary not built yet")

        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            py_file = tdir / "auth.py"
            py_file.write_text(
                'def verify_jwt(token: str) -> bool:\n'
                '    """Validates RS256 token signature and checks expiry."""\n'
                '    return True\n',
                encoding="utf-8",
            )
            bfacts = tdir / "out.bfacts"
            bpack = tdir / "out.bpack"
            rc = bb.main(
                [
                    "--source",
                    str(py_file),
                    "--out-bfacts",
                    str(bfacts),
                    "--out-bpack",
                    str(bpack),
                    "--babelea-bin",
                    str(babelea_bin),
                ]
            )
            self.assertEqual(rc, 0)
            self.assertTrue(bpack.exists())

            # Query the English Python function using a PURE Japanese paraphrase via MCP serve!
            rpc_in = (
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
                + "\n"
                + json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {
                            "name": "babelea_query",
                            "arguments": {"query": "トークン検証 認証", "top_k": 5},
                        },
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            proc = subprocess.run(
                [str(babelea_bin), "serve", str(bpack)],
                input=rpc_in,
                text=True,
                capture_output=True,
                check=True,
            )
            lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
            self.assertEqual(len(lines), 2, proc.stdout)
            resp2 = json.loads(lines[1])
            pack_text = resp2["result"]["structuredContent"]["pack_text"]
            self.assertIn("verify_jwt", pack_text)

if __name__ == "__main__":
    unittest.main()
