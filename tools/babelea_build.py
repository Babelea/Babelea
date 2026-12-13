#!/usr/bin/env python3
"""babelea_build.py — Automated, zero-manual-gloss offline knowledge compiler.

Pipeline stages:
  1. Source adapters (Code: Python/Rust/Go/C/C++/TS, SQLite DB, Markdown/Text)
  2. Atomic fact compiler + deterministic GroundingVerifier
  3. Reverse-lookup alias generator (AST symptom/error + optional LLM + DF CollisionGate)
  4. Referential closure loop (D = O \\ S up to max_depth)
  5. Emit .bfacts (TSV) and optionally invoke `babelea export` to compile `.bpack`
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sqlite3
import subprocess
import sys
import urllib.request
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Set, Tuple


STOPWORDS: Set[str] = {
    "the", "a", "an", "this", "that", "these", "those", "it", "its", "is", "are",
    "was", "were", "be", "been", "being", "to", "of", "in", "on", "at", "by", "for",
    "with", "from", "as", "or", "and", "but", "if", "not", "no", "do", "does", "did",
    "can", "could", "will", "would", "may", "might", "should", "must", "return",
    "returns", "value", "values", "error", "errors", "type", "function", "method",
    "object", "data", "item", "self", "none", "null", "true", "false", "string",
    "int", "bool", "void", "char", "var", "let", "const", "pub", "fn", "def", "func",
}

IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*|\.[A-Za-z_][A-Za-z0-9_]*)+\b|\b[A-Za-z_][A-Za-z0-9_]{2,}\b")
NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
CAMEL_SPLIT_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


@dataclass
class CompiledFact:
    pack: str
    statement: str
    title: str = ""
    span: Tuple[int, int] = (0, 0)
    subject: str = ""
    references: List[str] = field(default_factory=list)
    aliases: List[Tuple[str, str]] = field(default_factory=list)
    source_text: str = ""
    symptom_hints: List[str] = field(default_factory=list)


@dataclass
class BuildStats:
    raw_chunks: int = 0
    compiled_facts: int = 0
    grounding_rejected: int = 0
    aliases_generated: int = 0
    aliases_rejected_collision: int = 0
    closure_rounds: int = 0
    closure_added: int = 0


def split_identifier_words(ident: str) -> List[str]:
    """Split snake_case / CamelCase / qualified::path into lowercase words."""
    parts: List[str] = []
    for seg in re.split(r"[:./\-\s]+", ident):
        if not seg:
            continue
        for sub in seg.split("_"):
            if not sub:
                continue
            for piece in CAMEL_SPLIT_RE.split(sub):
                w = piece.lower()
                if len(w) >= 2:
                    parts.append(w)
    return parts


def content_words(text: str) -> Set[str]:
    words = {w.lower() for w in re.findall(r"[A-Za-z0-9_]{2,}", text)}
    return {w for w in words if w not in STOPWORDS}


# ---------------------------------------------------------------------------
# Stage 2: Deterministic Grounding Verifier
# ---------------------------------------------------------------------------

class GroundingVerifier:
    """Rejects ungrounded LLM-generated claims using deterministic checks:
    1. Every numeric literal in the claim must appear in the source or title.
    2. Rare content-word coverage against source+title must meet `min_coverage`.
    """

    def __init__(self, min_coverage: float = 0.50) -> None:
        self.min_coverage = min_coverage

    def verify(self, claim: str, source_text: str, title: str = "") -> bool:
        if not claim.strip():
            return False
        haystack = f"{title} {source_text}"
        src_nums = set(NUMBER_RE.findall(haystack))
        claim_nums = set(NUMBER_RE.findall(claim))
        if not claim_nums.issubset(src_nums):
            return False

        claim_words = content_words(claim)
        if not claim_words:
            return True
        src_words = content_words(haystack)
        # Also include split identifier parts from source so snake_case matches prose.
        for ident in IDENT_RE.findall(haystack):
            src_words.update(split_identifier_words(ident))

        overlap = len(claim_words & src_words)
        return (overlap / len(claim_words)) >= self.min_coverage


# ---------------------------------------------------------------------------
# Optional OpenAI-compatible / Local LLM Backend
# ---------------------------------------------------------------------------

class LLMBackend:
    """Optional OpenAI-compatible JSON-mode client for atomization and reverse aliases."""

    def __init__(self, endpoint_url: Optional[str], model: str, api_key: str = "") -> None:
        self.endpoint_url = endpoint_url
        self.model = model
        self.api_key = api_key

    @property
    def enabled(self) -> bool:
        return bool(self.endpoint_url)

    def _chat_json(self, system_prompt: str, user_prompt: str) -> Optional[dict]:
        if not self.endpoint_url:
            return None
        payload = json.dumps({
            "model": self.model,
            "temperature": 0.0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(self.endpoint_url, data=payload, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                content = data["choices"][0]["message"]["content"]
                return json.loads(content)
        except Exception:
            return None

    def atomize_paragraph(self, text: str, title: str) -> Optional[List[str]]:
        res = self._chat_json(
            "Split the input into self-contained atomic facts (one claim per sentence, "
            "resolve all pronouns to explicit names, preserve exact numbers and identifiers). "
            'Return JSON: {"facts": ["..."]}.',
            f"Title: {title}\nText:\n{text}",
        )
        if isinstance(res, dict) and isinstance(res.get("facts"), list):
            return [str(x).strip() for x in res["facts"] if str(x).strip()]
        return None

    def generate_reverse_aliases(self, statement: str, hints: Sequence[str]) -> Optional[List[str]]:
        res = self._chat_json(
            "Generate 3 to 5 short search phrases (2-5 words each) that a user or developer "
            "would type when looking for this fact WITHOUT knowing the exact API or entity name. "
            'Return JSON: {"aliases": ["..."]}.',
            f"Fact: {statement}\nSignals: {', '.join(hints)}",
        )
        if isinstance(res, dict) and isinstance(res.get("aliases"), list):
            return [str(x).strip() for x in res["aliases"] if str(x).strip()]
        return None


# ---------------------------------------------------------------------------
# Stage 1: Source Adapters (Code, SQLite DB, Markdown/Docs)
# ---------------------------------------------------------------------------

class CodeAdapter:
    """Extracts atomic facts, error/symptom signals, and call/type references
    from Python, Rust, Go, C/C++, and TypeScript/JavaScript without manual glosses.
    """

    RUST_FN_RE = re.compile(
        r"(?P<doc>(?:^\s*///[^\n]*\n)*)"
        r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+)?(?:unsafe\s+)?fn\s+"
        r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*(?:<[^>]*>)?\s*\((?P<args>[^)]*)\)"
        r"(?:\s*->\s*(?P<ret>[^{\n]+))?",
        re.MULTILINE,
    )
    GO_FN_RE = re.compile(
        r"(?P<doc>(?:^\s*//[^\n]*\n)*)"
        r"^\s*func\s+(?:\((?P<recv>[^)]*)\)\s+)?(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*"
        r"\((?P<args>[^)]*)\)(?:\s*(?P<ret>[^{\n]+))?",
        re.MULTILINE,
    )
    C_FN_RE = re.compile(
        r"(?P<doc>(?:/\*[\s\S]*?\*/\s*)?)"
        r"^\s*(?:static\s+|inline\s+|extern\s+)*(?P<ret>[A-Za-z_][A-Za-z0-9_\s\*]+?)\s+"
        r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*\((?P<args>[^;{}]*)\)\s*\{",
        re.MULTILINE,
    )
    TS_FN_RE = re.compile(
        r"(?P<doc>(?:/\*\*[\s\S]*?\*/\s*)?)"
        r"^\s*(?:export\s+)?(?:async\s+)?function\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
        r"\s*(?:<[^>]*>)?\s*\((?P<args>[^)]*)\)(?:\s*:\s*(?P<ret>[^{\n]+))?",
        re.MULTILINE,
    )

    def extract_file(self, path: Path, pack: str) -> List[CompiledFact]:
        text = path.read_text(encoding="utf-8", errors="replace")
        ext = path.suffix.lower()
        if ext == ".py":
            return self._extract_python(text, path, pack)
        if ext == ".rs":
            return self._extract_regex_lang(text, path, pack, "Rust", self.RUST_FN_RE)
        if ext == ".go":
            return self._extract_regex_lang(text, path, pack, "Go", self.GO_FN_RE)
        if ext in (".c", ".h", ".cc", ".cpp", ".hpp"):
            lang = "C++" if ext in (".cc", ".cpp", ".hpp") else "C"
            return self._extract_regex_lang(text, path, pack, lang, self.C_FN_RE)
        if ext in (".ts", ".tsx", ".js", ".jsx"):
            return self._extract_regex_lang(text, path, pack, "TypeScript", self.TS_FN_RE)
        return []

    def _extract_python(self, text: str, path: Path, pack: str) -> List[CompiledFact]:
        facts: List[CompiledFact] = []
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return facts
        module_name = path.stem

        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            qual = f"{module_name}.{node.name}"
            args = [a.arg for a in node.args.args]
            ret = ast.unparse(node.returns) if node.returns is not None else ""
            doc = (ast.get_docstring(node) or "").strip()
            first_doc = doc.splitlines()[0].strip() if doc else ""

            # Extract raised exception types and called symbols directly from AST.
            raises: List[str] = []
            calls: List[str] = []
            for sub in ast.walk(node):
                if isinstance(sub, ast.Raise) and sub.exc is not None:
                    raises.append(ast.unparse(sub.exc).split("(")[0])
                elif isinstance(sub, ast.Call):
                    if isinstance(sub.func, ast.Name):
                        calls.append(sub.func.id)
                    elif isinstance(sub.func, ast.Attribute):
                        calls.append(sub.func.attr)

            sig = f"{qual}({', '.join(args)})" + (f" -> {ret}" if ret else "")
            parts = [f"Python function {sig} is defined in {path.name}."]
            if first_doc:
                parts.append(first_doc if first_doc.endswith(".") else first_doc + ".")
            if raises:
                uniq_r = sorted(set(raises))
                parts.append(f"It raises {', '.join(uniq_r)}.")
            stmt = " ".join(parts)

            hints = list(set(raises))
            if first_doc:
                hints.append(first_doc)
            hints.extend(split_identifier_words(node.name))

            facts.append(
                CompiledFact(
                    pack=pack,
                    statement=stmt,
                    title=str(path.name),
                    span=(getattr(node, "lineno", 1), getattr(node, "end_lineno", 1)),
                    subject=qual,
                    references=sorted(set(c for c in calls if c != node.name))[:8],
                    source_text=f"{sig} {doc} {' '.join(raises)}",
                    symptom_hints=hints,
                )
            )
        return facts

    def _extract_regex_lang(
        self, text: str, path: Path, pack: str, lang: str, pattern: re.Pattern
    ) -> List[CompiledFact]:
        facts: List[CompiledFact] = []
        for m in pattern.finditer(text):
            name = m.group("name")
            if name in ("if", "for", "while", "switch", "return"):
                continue
            args = " ".join((m.group("args") or "").split())
            ret = " ".join((m.group("ret") or "").split()).strip()
            raw_doc = m.group("doc") or ""
            doc_lines = [
                re.sub(r"^\s*(?:///|//|/\*\*|/\*|\*/|\*)\s?", "", ln).strip()
                for ln in raw_doc.splitlines()
            ]
            doc_clean = " ".join(ln for ln in doc_lines if ln).strip()
            first_sent = doc_clean.split(".")[0].strip() if doc_clean else ""

            # Inspect small lookahead window for error/panic/errno signals.
            body_win = text[m.end() : m.end() + 400]
            signals: List[str] = []
            for sig_re, label in [
                (r"\bpanic!\s*\(|panic\(", "panic abort"),
                (r"\bErr\s*\(|return\s+.*err\b|errno", "error return"),
                (r"\bNULL\b|\bnullptr\b|\bNone\b", "null pointer check"),
                (r"\boverflow\b|\btruncat", "buffer truncation overflow"),
                (r"\btimeout\b|\bdeadline\b|\bcancel", "timeout cancellation"),
                (r"\bmutex\b|\block\b|\bdeadlock", "mutex lock concurrency"),
            ]:
                if re.search(sig_re, body_win + " " + doc_clean, re.IGNORECASE):
                    signals.append(label)

            # Extract referenced identifiers in signature/body.
            refs = [
                ident
                for ident in set(IDENT_RE.findall(args + " " + ret))
                if ident != name and ident.lower() not in STOPWORDS
            ]

            sig = f"{name}({args})" + (f" -> {ret}" if ret else "")
            parts = [f"{lang} function {sig} is defined in {path.name}."]
            if first_sent:
                parts.append(first_sent + ".")
            stmt = " ".join(parts)

            hints = signals + ([first_sent] if first_sent else []) + split_identifier_words(name)
            facts.append(
                CompiledFact(
                    pack=pack,
                    statement=stmt,
                    title=path.name,
                    span=(m.start(), m.end()),
                    subject=name,
                    references=sorted(refs)[:8],
                    source_text=f"{sig} {doc_clean} {body_win[:160]}",
                    symptom_hints=hints,
                )
            )
        return facts


class SqliteDbAdapter:
    """Deterministically compiles SQLite tables + foreign-key relations into
    atomic facts and referential edges (zero manual glosses).
    """

    def extract_db(self, db_path: Path, pack: str, max_rows_per_table: int = 5000) -> List[CompiledFact]:
        facts: List[CompiledFact] = []
        conn = sqlite3.connect(str(db_path))
        try:
            cur = conn.cursor()
            tables = [
                r[0]
                for r in cur.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                ).fetchall()
            ]
            for table in tables:
                cols_info = cur.execute(f'PRAGMA table_info("{table}")').fetchall()
                col_names = [c[1] for c in cols_info]
                pk_cols = [c[1] for c in cols_info if c[5] > 0]
                pk_col = pk_cols[0] if pk_cols else col_names[0]
                pk_idx = col_names.index(pk_col)

                # Foreign keys: col -> (ref_table, ref_col)
                fks: Dict[str, Tuple[str, str]] = {}
                for fk in cur.execute(f'PRAGMA foreign_key_list("{table}")').fetchall():
                    fks[fk[3]] = (fk[2], fk[4])

                rows = cur.execute(f'SELECT * FROM "{table}" LIMIT ?', (max_rows_per_table,)).fetchall()
                for row in rows:
                    subj_val = str(row[pk_idx])
                    subj_key = f"{table}:{subj_val}"
                    for idx, col in enumerate(col_names):
                        if idx == pk_idx or row[idx] is None:
                            continue
                        val = str(row[idx]).strip()
                        if not val:
                            continue
                        col_human = col.replace("_", " ")
                        refs: List[str] = []
                        if col in fks:
                            ref_table, _ = fks[col]
                            refs.append(f"{ref_table}:{val}")
                            stmt = f"{subj_key} references {ref_table}:{val} via {col_human}."
                        else:
                            stmt = f"The {col_human} of {subj_key} is {val}."
                        facts.append(
                            CompiledFact(
                                pack=pack,
                                statement=stmt,
                                title=table,
                                subject=subj_key,
                                references=refs,
                                source_text=f"{table} {pk_col}={subj_val} {col}={val}",
                                symptom_hints=[f"{table} {col_human}", col_human],
                            )
                        )
        finally:
            conn.close()
        return facts


class MarkdownDocAdapter:
    """Splits Markdown/text documents by heading hierarchy, preserving section
    titles and internal links as referential closure targets.
    """

    HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
    LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
    SENT_SPLIT_RE = re.compile(r"(?<=[.!?。！？])\s+")

    def extract_file(
        self, path: Path, pack: str, llm: Optional[LLMBackend], verifier: GroundingVerifier, stats: BuildStats
    ) -> List[CompiledFact]:
        text = path.read_text(encoding="utf-8", errors="replace")
        facts: List[CompiledFact] = []
        heading_stack: List[Tuple[int, str]] = []
        buf_lines: List[str] = []
        buf_start = 0

        def flush(end_off: int) -> None:
            nonlocal buf_lines
            para = " ".join(ln.strip() for ln in buf_lines if ln.strip()).strip()
            buf_lines = []
            if not para:
                return
            stats.raw_chunks += 1
            title = " > ".join(h for _, h in heading_stack) or path.stem
            refs = [m.group(1).strip() for m in self.LINK_RE.finditer(para)]
            clean_para = self.LINK_RE.sub(r"\1", para)

            claims: Optional[List[str]] = None
            if llm and llm.enabled:
                claims = llm.atomize_paragraph(clean_para, title)
            if not claims:
                claims = [s.strip() for s in self.SENT_SPLIT_RE.split(clean_para) if s.strip()]

            for claim in claims:
                if not verifier.verify(claim, clean_para, title):
                    stats.grounding_rejected += 1
                    continue
                # Extract capitalized multi-word or backtick entities as closure targets.
                cap_refs = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", claim)
                subj = heading_stack[-1][1] if heading_stack else (cap_refs[0] if cap_refs else path.stem)
                all_refs = [r for r in (refs + cap_refs) if r != subj]
                facts.append(
                    CompiledFact(
                        pack=pack,
                        statement=claim,
                        title=title,
                        span=(buf_start, end_off),
                        subject=subj,
                        references=sorted(set(all_refs))[:6],
                        source_text=clean_para,
                        symptom_hints=[title] if title else [],
                    )
                )

        offset = 0
        for line in text.splitlines(keepends=True):
            m = self.HEADING_RE.match(line.strip())
            if m:
                flush(offset)
                level = len(m.group(1))
                htext = m.group(2).strip()
                while heading_stack and heading_stack[-1][0] >= level:
                    heading_stack.pop()
                heading_stack.append((level, htext))
                buf_start = offset + len(line)
            elif not line.strip():
                flush(offset)
                buf_start = offset + len(line)
            else:
                if not buf_lines:
                    buf_start = offset
                buf_lines.append(line)
            offset += len(line)
        flush(offset)
        return facts


# ---------------------------------------------------------------------------
# Stage 3: Zero-Manual-Gloss Reverse-Lookup Alias Generator + DF Collision Gate
# ---------------------------------------------------------------------------


# Built-in bilingual (EN <-> JA) technical & symptom paraphrase dictionary
# compiled offline at zero runtime inference cost (filtered by CollisionGate).
BILINGUAL_TECH_ALIASES: Dict[str, List[str]] = {
    "auth": ["認証", "ログイン認証", "認証エラー"],
    "jwt": ["JWT認証", "トークン検証", "署名検証"],
    "token": ["トークン", "認証トークン", "有効期限切れ"],
    "verify": ["検証", "署名チェック", "バリデーション"],
    "expiry": ["有効期限", "期限切れ", "失効"],
    "expired": ["期限切れ", "有効期限切れ"],
    "timeout": ["タイムアウト", "応答なし", "時間切れ"],
    "retry": ["リトライ", "再試行", "再送"],
    "backoff": ["バックオフ", "再試行待機", "指数バックオフ"],
    "cache": ["キャッシュ", "一時保存", "キャッシュ失効"],
    "ttl": ["有効期限", "キャッシュ期限", "保持時間"],
    "redis": ["Redisキャッシュ", "インメモリキャッシュ"],
    "config": ["設定", "構成ファイル", "設定値"],
    "env": ["環境変数", "実行環境設定"],
    "port": ["ポート番号", "待ち受けポート", "接続ポート"],
    "tls": ["TLS暗号化", "HTTPS接続", "SSL証明書"],
    "ssl": ["SSL証明書", "HTTPS接続", "暗号化通信"],
    "rate": ["レート制限", "流量制限", "リクエスト上限"],
    "limit": ["上限設定", "制限値", "レート制限"],
    "quota": ["利用上限", "クォータ制限"],
    "error": ["エラー処理", "障害対応", "異常終了"],
    "panic": ["パニック停止", "クラッシュ", "異常終了"],
    "lock": ["排他制御", "ロック競合", "デッドロック"],
    "mutex": ["排他ロック", "スレッド同期"],
    "deadlock": ["デッドロック", "ロック待機"],
    "query": ["クエリ検索", "データ照会", "検索処理"],
    "index": ["転置索引", "インデックス検索", "索引構築"],
    "schema": ["スキーマ定義", "テーブル構造"],
    "migration": ["マイグレーション", "スキーマ移行"],
    "backup": ["バックアップ", "スナップショット保存"],
    "billing": ["課金処理", "請求管理"],
    "payment": ["決済処理", "支払い処理"],
    "webhook": ["Webhook通知", "イベント通知"],
    "queue": ["キュー処理", "非同期ジョブ"],
    "worker": ["ワーカー処理", "バックグラウンド処理"],
    "memory": ["メモリ使用量", "メモリリーク", "省メモリ"],
    "mmap": ["メモリマップ", "ゼロコピー読込"],
    "latency": ["レイテンシ", "応答遅延", "低遅延"],
    "認証": ["authentication", "auth verify", "login auth"],
    "トークン": ["auth token", "jwt token"],
    "タイムアウト": ["request timeout", "connection timeout"],
    "キャッシュ": ["cache ttl", "memory cache"],
    "設定": ["config setting", "configuration"],
    "レート制限": ["rate limit", "throttling"],
    "デッドロック": ["deadlock lock", "mutex contention"],
    "索引": ["inverted index", "search index"],
}

CJK_COMPOUND_RE = re.compile(r"[\u4E00-\u9FFF]{2,}|[\u30A0-\u30FFー]{2,}")


def extract_cjk_terms(text: str) -> List[str]:
    """Extract contiguous Kanji/Katakana compound terms for Japanese reverse lookup."""
    seen: Set[str] = set()
    out: List[str] = []
    for m in CJK_COMPOUND_RE.finditer(text):
        term = m.group(0).strip("ー")
        if len(term) >= 2 and term not in seen:
            seen.add(term)
            out.append(term)
    return out


def load_alias_dict(path: Path) -> Dict[str, List[str]]:
    """Load an optional JSON mapping of {source_term: [alias1, alias2, ...]}."""
    data = json.loads(path.read_text(encoding="utf-8"))
    out: Dict[str, List[str]] = {}
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(k, str) and isinstance(v, list):
                out[k.lower()] = [str(x).strip() for x in v if str(x).strip()]
    return out

class ReverseAliasGenerator:
    """Generates reverse-lookup / symptom aliases per fact without manual glosses,
    then filters them through a corpus-wide DF CollisionGate to prevent
    cross-patch contamination (e.g. Cycle 102 C/C++ foreign bleed).
    """

    def __init__(
        self,
        llm: Optional[LLMBackend] = None,
        max_df_ratio: float = 0.08,
        min_phrase_words: int = 2,
        extra_alias_dict: Optional[Dict[str, List[str]]] = None,
        max_aliases_per_fact: int = 12,
    ) -> None:
        self.llm = llm
        self.max_df_ratio = max_df_ratio
        self.min_phrase_words = min_phrase_words
        self.max_aliases_per_fact = max_aliases_per_fact
        self.alias_dict: Dict[str, List[str]] = {
            k.lower(): list(v) for k, v in BILINGUAL_TECH_ALIASES.items()
        }
        if extra_alias_dict:
            for k, v in extra_alias_dict.items():
                self.alias_dict.setdefault(k.lower(), []).extend(v)

    def _deterministic_aliases(self, fact: CompiledFact) -> List[str]:
        candidates: List[str] = []
        # 1. Identifier word decomposition (e.g., try_unwrap -> "try unwrap")
        if fact.subject:
            words = [w for w in split_identifier_words(fact.subject) if w not in STOPWORDS]
            if len(words) >= 2:
                candidates.append(" ".join(words))
        # 2. Symptom hints from AST/errors/docstrings
        for hint in fact.symptom_hints:
            cleaned = re.sub(r"[^A-Za-z0-9_\s\u3040-\u9FFF]", " ", hint).strip()
            toks = [w for w in cleaned.split() if w.lower() not in STOPWORDS]
            if len(toks) >= 2:
                candidates.append(" ".join(toks[:5]))
        # 3. Combine subject core word + error signal when both exist
        if fact.subject and fact.symptom_hints:
            subj_words = split_identifier_words(fact.subject)
            if subj_words:
                for h in fact.symptom_hints[:3]:
                    hw = [w for w in h.lower().split() if w not in STOPWORDS]
                    if hw and subj_words[0] not in hw:
                        candidates.append(f"{subj_words[0]} {' '.join(hw[:3])}")
        # 4. Japanese/CJK compound extraction from statement & hints
        for cjk in extract_cjk_terms(fact.statement + " " + " ".join(fact.symptom_hints)):
            candidates.append(cjk)
        # 5. Bilingual (EN <-> JA) & custom dictionary paraphrase expansion
        lookup_tokens: List[str] = []
        if fact.subject:
            lookup_tokens.extend(split_identifier_words(fact.subject))
        combined_text = fact.statement + " " + " ".join(fact.symptom_hints)
        lookup_tokens.extend(w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9_]{1,}", combined_text))
        lookup_tokens.extend(extract_cjk_terms(combined_text))
        seen_keys: Set[str] = set()
        matched_lists: List[List[str]] = []
        for tok in lookup_tokens:
            for sub in ([tok] + split_identifier_words(tok)):
                if sub in seen_keys:
                    continue
                seen_keys.add(sub)
                if sub in self.alias_dict:
                    matched_lists.append(self.alias_dict[sub][:2])
        # Round-robin across matched terms so every concept gets at least 1 alias.
        for idx in range(2):
            for lst in matched_lists:
                if idx < len(lst):
                    candidates.append(lst[idx])
        # Deduplicate preserving order
        seen: Set[str] = set()
        out: List[str] = []
        for c in candidates:
            key = c.lower()
            if key not in seen:
                seen.add(key)
                out.append(c)
        return out[: self.max_aliases_per_fact]

    def attach_aliases(self, facts: List[CompiledFact], stats: BuildStats) -> None:
        if not facts:
            return

        # Collect primary subjects per pack so we can block cross-pack collisions.
        pack_subjects: Dict[str, Set[str]] = defaultdict(set)
        for f in facts:
            if f.subject:
                pack_subjects[f.pack].add(f.subject.lower())

        # Step 1: Generate raw candidate aliases per fact.
        raw_per_fact: List[List[str]] = []
        phrase_df: Counter[str] = Counter()
        for f in facts:
            cands: Optional[List[str]] = None
            if self.llm and self.llm.enabled:
                cands = self.llm.generate_reverse_aliases(f.statement, f.symptom_hints)
            if not cands:
                cands = self._deterministic_aliases(f)
            raw_per_fact.append(cands)
            stats.aliases_generated += len(cands)
            for c in set(x.lower() for x in cands):
                phrase_df[c] += 1

        # Step 2: Global DF & Cross-Pack Collision Gate.
        n_facts = max(len(facts), 1)
        for f, cands in zip(facts, raw_per_fact):
            surface = f.subject or (f.statement.split()[0] if f.statement.split() else "")
            if not surface:
                continue
            other_pack_subjects = set().union(
                *(s for p, s in pack_subjects.items() if p != f.pack)
            ) if len(pack_subjects) > 1 else set()

            for alias in cands:
                norm = alias.strip().lower()
                words = norm.split()
                # Gate 1: Reject single generic/short Latin tokens.
                has_cjk = any("\u3040" <= ch <= "\u9FFF" for ch in norm)
                if not has_cjk and len(words) < self.min_phrase_words:
                    stats.aliases_rejected_collision += 1
                    continue
                if len(norm) < 2 or norm in STOPWORDS:
                    stats.aliases_rejected_collision += 1
                    continue
                # Gate 2: Reject high-DF generic phrases (only when corpus has >= 20 facts).
                if n_facts >= 20 and (phrase_df[norm] / n_facts) > self.max_df_ratio:
                    stats.aliases_rejected_collision += 1
                    continue
                # Gate 3: Reject aliases colliding with another pack's primary entity.
                if norm in other_pack_subjects:
                    stats.aliases_rejected_collision += 1
                    continue
                f.aliases.append((surface, alias.strip()))


# ---------------------------------------------------------------------------
# Stage 4: Referential Closure Engine (D = O \ S)
# ---------------------------------------------------------------------------

class ReferentialClosureEngine:
    """Computes unresolved references D = O \\ S ordered by in-degree and
    iteratively fetches missing background facts up to `max_depth` rounds.
    """

    def __init__(
        self,
        resolver: Callable[[str], List[CompiledFact]],
        max_depth: int = 2,
        max_added_facts: int = 10_000,
    ) -> None:
        self.resolver = resolver
        self.max_depth = max_depth
        self.max_added_facts = max_added_facts

    def run(self, facts: List[CompiledFact], stats: BuildStats) -> List[CompiledFact]:
        defined: Set[str] = {f.subject.lower() for f in facts if f.subject}
        queried: Set[str] = set()
        added_total = 0

        for _depth in range(self.max_depth):
            indegree: Counter[str] = Counter()
            canonical_name: Dict[str, str] = {}
            for f in facts:
                for ref in f.references:
                    key = ref.lower()
                    if key not in defined and key not in queried:
                        indegree[key] += 1
                        canonical_name.setdefault(key, ref)

            if not indegree:
                break

            stats.closure_rounds += 1
            round_new: List[CompiledFact] = []
            for key, _cnt in indegree.most_common():
                if added_total >= self.max_added_facts:
                    break
                queried.add(key)
                fetched = self.resolver(canonical_name[key])
                for nf in fetched:
                    round_new.append(nf)
                    if nf.subject:
                        defined.add(nf.subject.lower())
                    added_total += 1
                    stats.closure_added += 1
                    if added_total >= self.max_added_facts:
                        break

            if not round_new:
                break
            facts.extend(round_new)

        return facts


def load_closure_cache(jsonl_path: Path) -> Dict[str, List[CompiledFact]]:
    """Load an external entity closure catalog (JSONL with subject/statement/references/pack)."""
    catalog: Dict[str, List[CompiledFact]] = defaultdict(list)
    if not jsonl_path.exists():
        return catalog
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        subj = str(obj.get("subject", "")).strip()
        stmt = str(obj.get("statement", "")).strip()
        if not subj or not stmt:
            continue
        catalog[subj.lower()].append(
            CompiledFact(
                pack=str(obj.get("pack", "closure")),
                statement=stmt,
                title=str(obj.get("title", subj)),
                subject=subj,
                references=[str(r) for r in obj.get("references", [])],
                source_text=stmt,
            )
        )
    return catalog


# ---------------------------------------------------------------------------
# Stage 5: Emit .bfacts (TSV) and optionally compile .bpack via Rust CLI
# ---------------------------------------------------------------------------

def escape_tsv(s: str) -> str:
    return (
        s.replace("\\", "\\\\")
        .replace("\t", "\\t")
        .replace("\n", "\\n")
        .replace("\r", "\\r")
    )


def write_bfacts(facts: Sequence[CompiledFact], out_path: Path) -> None:
    lines: List[str] = ["# pack\ttitle\tspan_start\tspan_end\tstatement\taliases"]
    for f in facts:
        alias_str = "||".join(
            f"{escape_tsv(surf)}::{escape_tsv(al)}" for surf, al in f.aliases
        )
        lines.append(
            "\t".join([
                escape_tsv(f.pack),
                escape_tsv(f.title),
                str(f.span[0]),
                str(f.span[1]),
                escape_tsv(f.statement),
                alias_str,
            ])
        )
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def collect_sources(
    sources: Sequence[Path],
    pack_name: Optional[str],
    llm: Optional[LLMBackend],
    verifier: GroundingVerifier,
    stats: BuildStats,
) -> List[CompiledFact]:
    code_adapter = CodeAdapter()
    db_adapter = SqliteDbAdapter()
    doc_adapter = MarkdownDocAdapter()
    facts: List[CompiledFact] = []

    def process_file(p: Path) -> None:
        ext = p.suffix.lower()
        p_pack = pack_name or p.stem
        if ext in (".py", ".rs", ".go", ".c", ".h", ".cc", ".cpp", ".hpp", ".ts", ".tsx", ".js", ".jsx"):
            facts.extend(code_adapter.extract_file(p, p_pack))
        elif ext in (".db", ".sqlite", ".sqlite3"):
            facts.extend(db_adapter.extract_db(p, p_pack))
        elif ext in (".md", ".txt", ".rst"):
            facts.extend(doc_adapter.extract_file(p, p_pack, llm, verifier, stats))

    for src in sources:
        if src.is_dir():
            for child in sorted(src.rglob("*")):
                if child.is_file() and not any(part.startswith(".") for part in child.parts):
                    process_file(child)
        elif src.is_file():
            process_file(src)
    return facts


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compile docs, code, and SQLite DBs into atomic facts + reverse aliases + closure + .bpack."
    )
    parser.add_argument("--source", action="append", required=True, help="Input file or directory (repeatable)")
    parser.add_argument("--pack", default=None, help="Override pack/facet name")
    parser.add_argument("--out-bfacts", required=True, help="Output .bfacts TSV path")
    parser.add_argument("--out-bpack", default=None, help="Optional output .bpack binary path (invokes babelea CLI)")
    parser.add_argument("--babelea-bin", default=None, help="Path to compiled babelea binary")
    parser.add_argument("--closure-catalog", default=None, help="Optional JSONL catalog for referential closure")
    parser.add_argument("--closure-depth", type=int, default=2, help="Max referential closure depth (default 2)")
    parser.add_argument("--llm-url", default=None, help="Optional OpenAI-compatible chat completions URL")
    parser.add_argument("--llm-model", default="qwen2.5-7b-instruct", help="LLM model name")
    parser.add_argument("--alias-dict", default=None, help="Optional JSON dictionary of extra bilingual/paraphrase aliases")
    args = parser.parse_args(argv)

    llm = LLMBackend(args.llm_url, args.llm_model, os.environ.get("BABELEA_LLM_API_KEY", ""))
    verifier = GroundingVerifier()
    stats = BuildStats()

    facts = collect_sources([Path(s) for s in args.source], args.pack, llm, verifier, stats)

    if args.closure_catalog:
        catalog = load_closure_cache(Path(args.closure_catalog))
        closure = ReferentialClosureEngine(
            resolver=lambda key: catalog.get(key.lower(), []),
            max_depth=args.closure_depth,
        )
        facts = closure.run(facts, stats)

    extra_dict = load_alias_dict(Path(args.alias_dict)) if args.alias_dict else None
    alias_gen = ReverseAliasGenerator(llm=llm, extra_alias_dict=extra_dict)
    alias_gen.attach_aliases(facts, stats)
    stats.compiled_facts = len(facts)

    bfacts_path = Path(args.out_bfacts)
    write_bfacts(facts, bfacts_path)

    print(
        f"compiled_facts={stats.compiled_facts} grounding_rejected={stats.grounding_rejected} "
        f"aliases_generated={stats.aliases_generated} aliases_rejected_collision={stats.aliases_rejected_collision} "
        f"closure_rounds={stats.closure_rounds} closure_added={stats.closure_added}"
    )

    if args.out_bpack:
        babelea_bin = args.babelea_bin or str(Path(__file__).resolve().parent.parent / "target" / "debug" / "babelea")
        cmd = [babelea_bin, "export", str(bfacts_path), str(args.out_bpack)]
        subprocess.run(cmd, check=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
