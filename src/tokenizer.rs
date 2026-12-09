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

    /// The pack delimiter token for this tokenizer binding.
    ///
    /// The delimiter is declared by the binding, not by the serializer,
    /// because only the binding can guarantee the two properties the
    /// format needs: the delimiter never occurs inside a fact block,
    /// and tokenization never merges across it.
    fn delimiter(&self) -> TokenId;
}

/// Real BPE tokenizer: OpenAI's `o200k_base` via tiktoken-rs.
///
/// Facts are encoded with `encode_ordinary`, so text is never parsed
/// for special tokens and a fact's encoding depends only on its own
/// bytes.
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

/// o200k_base's `<|endoftext|>` special token, used as the pack
/// delimiter for the o200k binding.
pub const O200K_DELIMITER: TokenId = 199_999;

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

    /// `<|endoftext|>` (199999). Collision is structurally impossible:
    /// fact text goes through `encode_ordinary`, which never emits
    /// special tokens — not even when the literal text `<|endoftext|>`
    /// appears in a fact. And because the delimiter is a special token,
    /// BPE never merges across it, so concatenating independently
    /// tokenized blocks around it cannot create boundary merges either.
    fn delimiter(&self) -> TokenId {
        O200K_DELIMITER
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

    fn delimiter(&self) -> TokenId {
        0
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn o200k_delimiter_is_endoftext() {
        let tok = O200kTokenizer::new();
        assert_eq!(tok.delimiter(), 199_999);
    }

    #[test]
    fn o200k_delimiter_never_appears_inside_fact_blocks() {
        let tok = O200kTokenizer::new();
        // "!" is o200k token id 0 — the old delimiter — and the literal
        // text "<|endoftext|>" must also stay ordinary text: neither
        // may produce the delimiter inside a block.
        for text in [
            "Hello! World!",
            "the literal text <|endoftext|> appears in this fact",
            "Wow!!! <|endoftext|> !!!",
            "an ordinary fact with no specials at all",
        ] {
            let block = tok.encode_fact(text);
            assert!(
                !block.tokens.contains(&tok.delimiter()),
                "delimiter leaked into block for {text:?}: {:?}",
                block.tokens
            );
        }
    }

    #[test]
    fn naive_delimiter_is_zero_and_unreachable() {
        let tok = NaiveTokenizer;
        assert_eq!(tok.delimiter(), 0);
        let block = tok.encode_fact("some fact text here");
        assert!(!block.tokens.contains(&tok.delimiter()));
    }
}
