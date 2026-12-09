//! Canonical serialization of a pack into a token sequence.
//!
//! A given pack always serializes to the same token sequence: fact
//! blocks in pack order, joined by the reserved delimiter token. Because
//! each block was tokenized independently, serialization is pure
//! concatenation — no re-tokenization, no boundary merges.

use crate::fact::TokenId;
use crate::pack::Pack;
use crate::store::Store;

/// Reserved delimiter token between fact blocks.
pub const FACT_DELIM: TokenId = 0;

/// Serialize a pack to the exact token sequence handed to the reader.
pub fn serialize(store: &Store, pack: &Pack) -> Vec<TokenId> {
    let mut out = Vec::with_capacity(pack.total_tokens);
    for id in &pack.facts {
        if let Some(fact) = store.get(*id) {
            if !out.is_empty() {
                out.push(FACT_DELIM);
            }
            out.extend_from_slice(&fact.block.tokens);
        }
    }
    out
}
