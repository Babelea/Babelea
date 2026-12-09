//! Tokenizer interface.
//!
//! The store is token space: facts are stored as token blocks produced by
//! the paired tokenizer. The tokenizer's identity (`id`, name + version)
//! is part of the store's identity; a different tokenizer means a
//! different derived store.

use crate::fact::{fnv1a, TokenBlock, TokenId};

pub trait Tokenizer {
    /// Tokenizer identity, e.g. `"qwen3-bpe:2026-01"`.
    fn id(&self) -> &str;

    /// Tokenize one fact independently. The result must not depend on any
    /// surrounding text, so a fact's token sequence is position-invariant.
    fn encode_fact(&self, text: &str) -> TokenBlock;

    /// Tokenize free text (queries, index surfaces).
    fn encode_text(&self, text: &str) -> Vec<TokenId>;
}

/// Real BPE tokenizer: OpenAI's `o200k_base` via tiktoken-rs.
///
/// Facts are encoded with `encode_ordinary`, so text is never parsed
/// for special tokens and a fact's encoding depends only on its own
/// bytes. Draft note (undecided): o200k id 0 is a real token ("!"),
/// while `serialize` reserves id 0 as the pack delimiter; whether the
/// delimiter moves to a dedicated special token is an open format
/// question (SPEC.md §7), not settled here.
pub struct O200kTokenizer {
    bpe: tiktoken_rs::CoreBPE,
}

impl O200kTokenizer {
    /// Load the o200k_base BPE ranks. Returns `None` if loading fails.
    pub fn try_new() -> Option<Self> {
        tiktoken_rs::o200k_base().ok().map(|bpe| Self { bpe })
    }

    /// Load the o200k_base BPE ranks, panicking on failure.
    pub fn new() -> Self {
        Self::try_new().expect("o200k_base BPE ranks load")
    }
}

impl Default for O200kTokenizer {
    fn default() -> Self {
        Self::new()
    }
}

impl Tokenizer for O200kTokenizer {
    fn id(&self) -> &str {
        "o200k_base:1"
    }

    fn encode_fact(&self, text: &str) -> TokenBlock {
        TokenBlock {
            tokens: self.encode_text(text),
        }
    }

    fn encode_text(&self, text: &str) -> Vec<TokenId> {
        self.bpe.encode_ordinary(text)
    }
}

/// Deterministic whitespace/hash tokenizer for tests and bring-up.
///
/// NOT a real BPE tokenizer: each whitespace-separated word maps to one
/// token id via FNV-1a. It exists so the pipeline structure can be
/// exercised end to end before a real tokenizer is bound.
pub struct NaiveTokenizer;

impl Tokenizer for NaiveTokenizer {
    fn id(&self) -> &str {
        "naive-fnv:0"
    }

    fn encode_fact(&self, text: &str) -> TokenBlock {
        TokenBlock {
            tokens: self.encode_text(text),
        }
    }

    fn encode_text(&self, text: &str) -> Vec<TokenId> {
        text.split_whitespace()
            .map(|w| {
                // +1 keeps every real token off the reserved delimiter id 0.
                (fnv1a(w.as_bytes()) % (u32::MAX as u64 - 1)) as TokenId + 1
            })
            .collect()
    }
}
