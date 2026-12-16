<p align="center">
  <img src="assets/babelea-icon.svg" alt="Babelea" width="128" height="128" />
</p>

<h1 align="center">Babelea</h1>

<p align="center">
  <strong>RAGの一つ上の段階にある、決定論的なトークン空間知識層。</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <img src="https://img.shields.io/badge/Rust-2021-orange.svg?logo=rust&logoColor=white" alt="Rust 2021" />
  <img src="https://img.shields.io/badge/Dependencies-tiktoken--rs%20only-22c55e.svg" alt="Single Dependency: tiktoken-rs" />
  <img src="https://img.shields.io/badge/Neural%20Weights-0-0ea5e9.svg" alt="Zero Neural Weights" />
  <img src="https://img.shields.io/badge/MCP-JSON--RPC%202.0-8b5cf6.svg" alt="MCP JSON-RPC 2.0" />
  <img src="https://img.shields.io/badge/Tokenizer-o200k__base%20%2B%20Pluggable%20BPE-f59e0b.svg" alt="Tokenizer: o200k_base + Pluggable BPE" />
  <a href="https://crates.io/crates/babelea"><img src="https://img.shields.io/crates/v/babelea.svg" alt="crates.io" /></a>
  <a href="https://docs.rs/babelea"><img src="https://docs.rs/babelea/badge.svg" alt="docs.rs" /></a>
  <a href="https://github.com/Babelea/Babelea/actions/workflows/ci.yml"><img src="https://github.com/Babelea/Babelea/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
</p>

<p align="center"><a href="README.md">English</a> | <strong>日本語</strong></p>

---

**Babelea**は、従来のRAGがクエリ時に残している仕事——事実の原子化、エンティティ型付け、カレンダー日付の解決、矛盾の置換（supersession）、正確な予算内へのパッキング——を**書き込み時**へ移す。処理はすべて決定論的なRustコードで、ニューラル重みはゼロ、LLM呼び出しもゼロ。

クエリ時には、単一命題の事実（と会話メモリのターン）を**固定された正確なトークン予算**内に選択・パックし、**ラベルなしでKVキャッシュに優しい、既存の認知メモリ**としてreaderモデルへ渡す。マッチするものが無い場合は、注入トークンゼロでそのまま素通りさせる。

> 名前はボルヘス『バベルの図書館』のもじり。すべてを含む図書館も、カタログと収蔵規則が無ければ役に立たない。

## 主な機能

- **書き込み時解決（`ingest`, `normalize`, `resolve`, `entities`, `derive`）**
  - 文の原子化、全角の折り畳み、日付の正規化（英語/日本語の絶対・相対日付）、ルールベースのエンティティ型付け、関係の導出、二時間軸の自動置換。
- **ゼロコピー `.bpack` ストレージフォーマット＋2層LSMオーバーレイ（`bpack`, `overlay`）**
  - `mmap`基盤（`madvise(MADV_RANDOM)`）の読み取り専用 `.bpack` ベースに、Block-Max WAND剪定、facetマスク分離、原文スパンの参照、`.btomb` 墓標、クラッシュセーフな `.bwal` 先行書き込みログ、層をまたぐ自動置換、停止なしのバックグラウンド圧縮。
- **内在的な既存認知状態と、無マッチ時0トークン素通り（`L1 + L2 + L3`）**
  - ラベルなしの世界状態前提レンダリング（`render_intrinsic_premise` と `attach_memory_or_passthrough`：`[CURRENT]`/`<|endoftext|>` メタタグゼロ、マッチが無い場合は内容に基づく `passthrough: true` / `0` トークンの沈黙で、粒子ノイズも拒否トークンも出さずLLMが100%通常通り振る舞う。エンティティは一致するが属性が欠けた `U4` トラップでは自然な `KnownUnknownBoundary` 分離）、話題が切り替わってもLLMのKVキャッシュ接頭辞を100%保持する追記専用の単調 `SessionPacker` / `OverlayEngine::session_turn`、ツール不要の思考途中・キーストローク単位の差分想起（`preconscious_delta_repack`）。
- **辞書なしの文字体系横断音韻・マルチホップ記号推論（`reasoning`）**
  - 純粋な音韻によるカタカナ ↔ ASCII Metaphone子音骨格ブリッジ（`キャッシュ ↔ cache`、`データベース ↔ database`、`レートリミット ↔ rate limit`、ドメイン辞書ゼロ）、2〜3ホップの方向性 `RHS(S_1) -> LHS(S_2) [-> LHS(S_3)]` エンティティ連鎖の展開と合成、連鎖する所有格の対象属性 `U4` 棄権ゲート、決定論的な時系列/日付範囲/合計/件数のマイクロ演算子、`AとB` / `A and B` の協調複数節ペアリング、次元汎用の教師なしAll-but-the-Top（`k = 2`）白色化 `SpanMaxSim`。
- **意味メモリ＋エピソードメモリの統一（`memory`, `overlay::hybrid_pack`）**
  - Pure-IR `MemoryIndex`（4パス形態素ステマー＋CJKバイグラム＋文字体系横断の音韻ポスティング、BM25、facet別RRF、役割を意識したRM3 PRF、1ホップ/2ホップの希少ステム展開、相対日付ウィンドウ、軽量な一般略語正規化、呼び出し側注入のドメイン別名）を `OverlayEngine` とMCPへ直接統合。
- **連合型マルチ `.bpack` マウントと多波Stigmergic Blackboard（`federated`）**
  - 独立した複数の `.bpack` シャード（`Code`, `Knowledge`, `Memory`, `General`）を再構築なしにマウント。常駐Barrierワーカープール、決定論的なクエリ面ルーティング、想起された呼び出し先・識別子・RHSエンティティ経由で休眠中の下流シャードを起こす**多波Stigmergic Blackboard Relay**（`pack_stigmergic` / `babelea_stigmergy`、`Memory -> Code -> Knowledge`）。
- **内蔵マルチ言語AST原子化（`code`）**
  - **Rust、Python、TypeScript/JavaScript、Go**の依存ゼロなソース原子化と、ファイル単位の増分リフレッシュ（`OverlayEngine::refresh_file_facts`）。
- **常駐・依存ゼロのMCP / JSON-RPC 2.0サーバー（`serve`）**
  - サブミリ秒のstdioデーモン（`babelea serve`）が**16ツール**を公開：`babelea_query`, `babelea_reason`, `babelea_session_turn`, `babelea_preconscious`, `babelea_stigmergy`, `babelea_repack`, `babelea_upsert`, `babelea_tombstone`, `babelea_compact`, `babelea_memory_append`, `babelea_memory_pack`, `babelea_hybrid_pack`, `babelea_neveremem_ingest`, `babelea_neveremem_inject`, `babelea_neveremem_decay`, `babelea_stats`。

## エージェント連携（Hermes Agent、Claude Code、Codex CLI、Cursor、MCP）

Babeleaは [`integrations/`](integrations/README.md) にそのまま使える連携を同梱しており、複数のエージェントがGPUゼロ・サブミリ秒のローカルメモリストア（`~/.babelea/`）を共有できる。

- **Hermes Agent（`MemoryProvider` プラグイン — [`integrations/hermes/`](integrations/hermes/README.md)）**：ターン前の自動 `prefetch`（マッチしないプロンプトでは `0` トークンの `passthrough: true` 付き `babelea_session_turn` / `babelea_stigmergy`）、ノンブロッキングな `sync_turn` 取り込み、fail-closedなPre-Compress Checkpoint API v2（`on_pre_compress`）。Python依存はゼロ。
  ```bash
  cargo install babelea
  hermes plugins install Babelea/Babelea#integrations/hermes --enable
  hermes config set memory.provider babelea
  ```
- **Claude Code（`UserPromptSubmit` / `Stop` / `PreCompact` フック＋MCP — [`integrations/claude-code/`](integrations/claude-code/settings.example.json)）**：`babelea hook prefetch` と `babelea hook ingest` を使用（初回実行時に `~/.babelea/memory.bpack` を自動初期化）。
- **Codex CLI / Cursor / Cline / Windsurf / Goose**：`babelea serve` 経由のネイティブstdio MCP。

## 会話メモリ検索（Pure-IR、正確な500トークン予算）

`o200k_base`、`budget_tokens = 500`、`max_excerpt_tokens = 8`、**ニューラル重みゼロ**、**ハードコードされた概念シソーラスゼロ**（`MemoryIndex` Pure-IR）で評価。

| ベンチマーク | TURN | MEAN | SESSION | 備考 |
|---|---:|---:|---:|---|
| **LoCoMo**（`1,978` ターン証拠Q） | **88.1%** | **91.6%** | **96.4%** | `C1 MH 56.7%`, `C2 Temp 90.6%`, `C3 OD 56.2%`, `C4 SH 97.4%`, `C5 ADV 95.1%` |
| **LongMemEval-S**（`479` ターン証拠Q） | **96.9%** | **97.9%** | **98.2%** | `SSU 100%`, `SSA 100%`, `SSP 93.3%`, `Multi 94.4%`, `Temp 96.2%`, `KU 98.6%` |

アーキテクチャ仕様は [docs/SPEC.md](docs/SPEC.md) を参照。

## クイックスタート

### インストール

```bash
# CLI / MCPサーバーバイナリ
cargo install babelea

# Rustライブラリ
cargo add babelea
```

プリビルトバイナリはまだ公開されていない。`cargo install` はソースからビルドする（Rust 1.85以降）。未リリースの最新 `main` が必要な場合は `cargo install --git https://github.com/Babelea/Babelea` を使う。

### ビルド・テスト・サンプル実行

```bash
cargo build --release
cargo test --release

# スタンドアロンサンプルを実行
cargo run --example cognitive_memory_demo
cargo run --example repack_demo
cargo run --example probe
```

### CLIの使い方

```bash
# バージョン / ヘルプを表示
babelea --version
babelea --help

# 空の .bpack ストアを初期化し、ヘッダー/facetを確認
babelea init ~/.babelea/memory.bpack
babelea inspect ~/.babelea/memory.bpack

# テキストファイルを取り込み、上位の事実を正確に500トークン以内へパック
babelea run notes.txt "When is the Tokyo meeting?" --budget 500 --show-pack

# 事実をゼロコピーmmap .bpack バイナリへコンパイル
babelea export corpus.bfacts knowledge.bpack --pack wiki

# Block-Max WAND＋文字体系横断音韻＋2〜3ホップ推論で .bpack を検索
babelea query-pack knowledge.bpack "バッチ処理ワーカーのGPU構成は何ですか？" --budget 256 --reason --show-pack

# Rust / Python / TypeScript / Go ディレクトリを .bpack へ増分同期
babelea sync ./src project_code.bpack

# QA JSONLベンチマークに対して、決定論的パッキングと属性対応U4ゲートのパラメータを自動調整
babelea tune knowledge.bpack --queries bench_qa.jsonl --budget 256 -o tuning.json

# マルチホップ記号推論・競合安全な重複排除・クリーンな素通り付きで、バッチJSONLクエリをストリーム処理
babelea pipe knowledge.bpack --budget 256 --dedup --reason --emit-slots < queries.jsonl

# 単一シャードまたはマルチシャードFederatedMountのスループットとレイテンシ百分位をベンチマーク
babelea bench knowledge.bpack --iters 500 --budget 256 --top-k 32

# 生ノートを、自動置換・減衰・索引再構築付きの3層Neveremem Markdownメモリリポジトリへ蒸留
babelea mem-ingest ./mem_repo "昨日、本番環境は東京リージョンへ移行した。" --today 2026-12-14
babelea mem-decay ./mem_repo --today 2027-01-20
babelea mem-index ./mem_repo

# エージェントフック補助（CLI引数またはJSON stdin経由のprefetch / ingest）
babelea hook prefetch ~/.babelea/memory.bpack "What region is prod?" --budget 256
babelea hook ingest ~/.babelea/memory.bpack "Prod moved to Tokyo." --wal ~/.babelea/memory.bwal

# WAL・ピアシャード・Stigmergy付きの常駐MCP / JSON-RPC 2.0 stdioサーバーを起動
babelea serve knowledge.bpack \
  --tombstone knowledge.btomb \
  --wal knowledge.bwal \
  --auto-compact 4096 \
  --mem-repo ./mem_repo \
  --mount code:repo=code.bpack \
  --mount memory:incidents=incidents.bpack
```

### Rustライブラリの例

```rust
use babelea::memory::{MemoryConfig, MemoryIndex};
use babelea::tokenizer::O200kTokenizer;

let tok = O200kTokenizer::new();
let mut mem = MemoryIndex::new();
mem.add_turn(&tok, "s1", "t1", 19800, "Alice: I started learning pottery last week.");
mem.add_turn(&tok, "s2", "t2", 19807, "Bob: How is the ceramic mug coming along?");

let pack = mem.retrieve_and_pack(&tok, "What hobby did Alice pick up?", &MemoryConfig::default());
assert!(pack.total_tokens <= 500);
```

## アーキテクチャとモジュール対応

| モジュール | 役割 |
|---|---|
| `src/ingest.rs`, `atomize.rs`, `normalize.rs`, `resolve.rs`, `entities.rs`, `derive.rs` | 書き込み時の事実蒸留、英語/日本語の日付解決、エンティティ型付け、置換、関係の導出 |
| `src/bpack.rs`, `overlay.rs`, `federated.rs` | ゼロコピー `mmap` `.bpack`、Block-Max WAND、`.btomb`/`.bwal`、セッションKV状態、事前意識差分リパック、マルチパックStigmergicリレー |
| `src/memory.rs`, `text_norm.rs` | Pure-IR会話 `MemoryIndex`、共有4パスステマー＋CJKバイグラム、BM25/RRF/PRF、劣モジュラ利得 |
| `src/reasoning.rs` | 辞書なしカタカナ ↔ ASCII Metaphoneマッチング、2〜3ホップ連鎖、所有格 `U4` ゲート、`IntrinsicPremise`、0トークン素通り、記号演算、白色化 `SpanMaxSim` |
| `src/retrieve.rs`, `pack.rs`, `repack.rs`, `serialize.rs` | サプライザル検索、橋渡し展開、チェックポイントリパック、単調な追記専用 `SessionPacker` とKVキャッシュ直列化 |
| `src/code.rs` | 内蔵のRust、Python、TypeScript/JS、Go AST原子化とコールグラフ抽出 |
| `src/tokenizer.rs` | `Tokenizer` トレイト、`O200kTokenizer`、`PluggableBpeTokenizer`（`.tiktoken` / `cl100k_base`） |
| `src/neveremem.rs` | 3層構造Markdownメモリ（`core/surface/settled`）、LLMゼロの書き込み時 `ingest`、置換と `decay` |
| `src/tune.rs` | 勾配なし座標降下による `BpackTuningProfile` / `MemoryConfig` 自動調整と `bench` プロファイラ |
| `src/serve.rs`, `main.rs` | 依存ゼロのMCP / JSON-RPC 2.0 stdioデーモン（16ツール）とCLI（`pipe`, `sync`, `tune`, `bench`, `mem-*`） |

## 設計の源流

Babeleaは、先行する3つのプロジェクトの仕組みを統合している。

- **fatrag** — 原文パック、決定論的検索、Git管理可能な階層索引（ストレージ層）。
- **neveremem** — 会話と文書を、日付付き単一命題の事実へ書き込み時に原子化（書き込み層）。
- **ChronoResonance** — 固定トークン予算下でのサプライザル重み付け選択と劣モジュラ飽和パッキング（パッキング層）。

## ライセンス

[MIT](LICENSE)
