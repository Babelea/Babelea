//! Canonical serialization of a pack into a token sequence.
//!
//! A given pack always serializes to the same token sequence: fact
//! blocks in pack order, joined by the delimiter token. The delimiter
//! is supplied by the tokenizer binding (`Tokenizer::delimiter`), not
//! defined here — only the binding can guarantee it never occurs
//! inside a block. Because each block was tokenized independently,
//! serialization is pure concatenation — no re-tokenization, no
//! boundary merges.

use crate::fact::TokenId;
use crate::pack::Pack;
use crate::store::Store;

/// Serialize a pack to the exact token sequence handed to the reader,
/// joining fact blocks with `delimiter` (the tokenizer binding's
/// declared delimiter token).
pub fn serialize(store: &Store, pack: &Pack, delimiter: TokenId) -> Vec<TokenId> {
    let mut out = Vec::with_capacity(pack.total_tokens);
    for id in &pack.facts {
        if let Some(fact) = store.get(*id) {
            if !out.is_empty() {
                out.push(delimiter);
            }
            out.extend_from_slice(&fact.block.tokens);
        }
    }
    out
}
