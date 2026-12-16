<p align="center">
  <img src="assets/babelea-icon.svg" alt="Babelea" width="128" height="128" />
</p>

<h1 align="center">Babelea</h1>

<p align="center">
  <strong>LLMエージェントのためのローカルメモリ。正確なトークン予算に詰めて返す。</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <a href="https://crates.io/crates/babelea"><img src="https://img.shields.io/crates/v/babelea.svg" alt="crates.io" /></a>
  <a href="https://docs.rs/babelea"><img src="https://docs.rs/babelea/badge.svg" alt="docs.rs" /></a>
  <a href="https://github.com/Babelea/Babelea/actions/workflows/ci.yml"><img src="https://github.com/Babelea/Babelea/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
</p>

<p align="center"><a href="README.md">English</a> | <strong>日本語</strong></p>

---

Babeleaは、ノート・会話・コードの事実をローカルファイルに保存し、質問に関係する部分だけを、256や500といった指定した正確なトークン予算に収めて返す。埋め込みもLLM呼び出しもGPUも使わない。すべて1つのRustバイナリ／ライブラリで動き、データは自分のマシンから出ない。

## 何ができるか

- **覚える。** テキスト、チャットのターン、ソースコードを取り込み、書き込み時に整理する。単一の事実へ分割し、日付を解決し、新しい事実と矛盾する古い事実を置き換える。
- **予算内で思い出す。** クエリ時に関連する事実を選び、設定した正確なトークン予算に詰めて、そのままプロンプトへ貼れる形で返す。
- **知らない時は黙る。** マッチするものが無ければ、無関係な文脈を入れる代わりに0トークンを注入する。
- **エージェントの居場所で動く。** CLI、MCPサーバー（16ツール）、Rustライブラリ、Hermes AgentとClaude Code向けの既製連携。

## どこで使えるか

- セッションをまたぐエージェントの長期メモリ。履歴をクラウドへ送らずに済む
- コーディングエージェントのプロジェクト知識。Rust/Python/TypeScript/Goのツリーを同期し、意味・日付・関係で検索できる
- コンテキスト窓が狭い小型・ローカルモデル。注入する1トークンが効く場面
- 埋め込みAPIが使えない、プライベート／オフライン環境

汎用のWeb検索エンジンでも、ホスト型のマルチユーザーデータベースでも、巨大な曖昧コーパスに対するベクトルDBの代替でもない。1つのエージェント、または1つのプロジェクトのための、ローカルで決定論的なメモリファイルである。

## インストール

```bash
cargo install babelea   # CLI / MCPサーバー
cargo add babelea       # Rustライブラリ
```

Rust 1.85以降が必要。プリビルトバイナリはまだ公開されていないため、インストールはソースビルドになる。未リリースの最新 `main` が必要な場合は `cargo install --git https://github.com/Babelea/Babelea` を使う。

## 使い方

### CLIで試す

```bash
echo "Prod moved to Tokyo region in December." > notes.txt
echo "The staging environment runs in Osaka." >> notes.txt

# ノートをメモリファイルへコンパイルする
babelea export notes.txt knowledge.bpack --pack notes

# 質問する。関係する事実だけが256トークン以内で返る
babelea query-pack knowledge.bpack "What region is prod in?" --budget 256 --show-pack
# -> Prod moved to Tokyo region in December.
```

### MCPサーバーとして

任意のMCPクライアントを同じファイルへ向ける。

```json
{
  "mcpServers": {
    "babelea": {
      "command": "babelea",
      "args": ["serve", "~/.babelea/memory.bpack",
               "--wal", "~/.babelea/memory.bwal",
               "--auto-compact", "2048"]
    }
  }
}
```

Hermes AgentとClaude Code向けの既製セットアップ（フック込み）は [`integrations/`](integrations/README.md) にある。

### プロジェクト知識として

```bash
babelea sync ./src project_code.bpack
babelea query-pack project_code.bpack "Which worker handles batch jobs?" --budget 256 --show-pack
```

### Rustライブラリとして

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

## 仕組み

多くのRAGは、整理をクエリ時に埋め込みで行う。Babeleaは書き込み時に決定論的なルールで行う。テキストを単一命題の事実へ分割し、日付を正規化し、エンティティに型を付け、矛盾は古い事実を置き換える。事実は先行書き込みログ付きのメモリマップ `.bpack` ファイルに保存されるため、読み取りは速く、クラッシュしても確定済みの書き込みは失われない。

クエリ時にモデルは介在しない。検索はキーワード、ステム、バイグラム、文字体系横断の音韻マッチング（例：`キャッシュ` ↔ `cache`）を組み合わせ、エンティティの関係をたどってマルチホップの質問に答え、結果を指定した正確なトークン予算に詰める。同じ入力からは常に同じパックが出る。

## ベンチマーク

正確な500トークン予算での会話メモリ検索（`o200k_base`、ニューラル重みなし）。プロジェクトの報告値であり、再現ハーネスはまだこのリポジトリに公開されていないため、その前提で読んでほしい。

| ベンチマーク | TURN | MEAN | SESSION |
|---|---:|---:|---:|
| LoCoMo（1,978問） | 88.1% | 91.6% | 96.4% |
| LongMemEval-S（479問） | 96.9% | 97.9% | 98.2% |

## 状態

Babeleaは0.2.0で、開発速度は速い。公開APIと `.bpack` フォーマットはマイナーバージョン間で変わる可能性がある。古い `.bpack` ファイルは読み取り可能なまま保たれる。依存する場合はバージョンを固定してほしい。

## ドキュメント

- [仕様](docs/SPEC.md) — フォーマット、パイプライン、契約の詳細
- [連携](integrations/README.md) — Hermes Agent、Claude Code、MCPのセットアップ
- [APIリファレンス](https://docs.rs/babelea)
- [変更履歴](CHANGELOG.md) · [貢献](CONTRIBUTING.md) · [セキュリティ](SECURITY.md)

## ライセンス

[MIT](LICENSE)
