//! Canonical serialization of a pack into a token sequence.
//!
//! A given pack always serializes to the same token sequence: fact
//! blocks in pack order, joined by the delimiter token. The delimiter
//! is supplied by the tokenizer binding (`Tokenizer::delimiter`), not
//! defined here — only the binding can guarantee it never occurs
//! inside a block. Because each block was tokenized independently,
//! serialization is pure concatenation — no re-tokenization, no
//! boundary merges.

use crate::fact::{Fact, TokenId};
use crate::pack::Pack;
use crate::store::Store;
use crate::tokenizer::Tokenizer;

/// Serialize a pack to the exact token sequence handed to the reader,
/// joining fact blocks with `delimiter` (the tokenizer binding's
/// declared delimiter token). No title prefixes: see
/// [`serialize_with_titles`] for the titled form.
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

/// Serialize with each titled fact prefixed by its source title
/// (`"Title: statement"`; cycle 16 opt-in, cycle 17 fact-field
/// default, SPEC §12.16/§12.17). A prose sentence often does not
/// name the entity it is about, and the title was previously an
/// index-only alias surface the reader never saw. Measured
/// reader-side at equal pack (title tokens uncharged): EM
/// 0.170 -> 0.210, F1 0.366 -> 0.400 on HotpotQA/allam-2-7b;
/// charged to the 250-token budget the titled pack still won
/// (EM 0.210, F1 0.402). Facts without a title field (typed
/// surfaces) serialize bare, so this is the default form
/// whenever `PackConfig::serialize_fact_titles` is on — which
/// is the default; `pack` charges the prefix tokens to the
/// budget for exactly the facts this function prefixes.
/// Whether redundant title prefixes are skipped (cycle 17):
/// on by default; `BABELEA_TITLE_SKIP_REDUNDANT=0` disables it
/// for same-binary before/after measurement.
fn title_skip_redundant() -> bool {
    use std::sync::OnceLock;
    static ENABLED: OnceLock<bool> = OnceLock::new();
    *ENABLED.get_or_init(|| {
        !std::env::var("BABELEA_TITLE_SKIP_REDUNDANT").is_ok_and(|v| v == "0")
    })
}

/// The title prefix a fact serializes with, if any: `"<title>: "`
/// when the fact carries a title that its statement does not
/// already name. Redundancy rule (cycle 17, SPEC §12.17): for an
/// ASCII title, every title word (split on non-alphanumeric,
/// lowercased) already occurs as a word of the statement — the
/// reader already sees the name, and charging the prefix again
/// displaces evidence (title charging cost both-covered
/// 42 -> 29/100 at 250 on HotpotQA; skipping redundant prefixes
/// recovers part of it). A non-ASCII title is redundant only
/// when the statement contains it verbatim. `pack` charges
/// exactly the prefixes this function returns, so cost and
/// serialization cannot drift.
pub fn title_prefix<T: Tokenizer>(fact: &Fact, tokenizer: &T) -> Option<String> {
    let title = fact.source.title.as_ref()?;
    if title_skip_redundant() {
        let statement = tokenizer.decode(&fact.block.tokens);
        let redundant = if title.is_ascii() {
            let words: std::collections::HashSet<String> = statement
                .to_lowercase()
                .split(|c: char| !c.is_alphanumeric())
                .filter(|w| !w.is_empty())
                .map(|w| w.to_string())
                .collect();
            let title_words: Vec<String> = title
                .to_lowercase()
                .split(|c: char| !c.is_alphanumeric())
                .filter(|w| !w.is_empty())
                .map(|w| w.to_string())
                .collect();
            !title_words.is_empty() && title_words.iter().all(|w| words.contains(w))
        } else {
            statement.contains(title.as_str())
        };
        if redundant {
            return None;
        }
    }
    Some(format!("{title}: "))
}

/// Whether repeated title prefixes within one pack are
/// serialized once (cycle 20, SPEC §12.20): the first fact
/// carrying a title keeps its `"<title>: "` prefix, later
/// facts with the same title serialize bare. Scale-gated on
/// `retrieve::store_scale_ramp` (on at ramp >= 0.5, i.e.
/// roughly 46k stored facts): dedupe alone moved HotpotQA
/// small both-covered 20/46/64 -> 18/48/64 (mixed, -2 at
/// the tight budget, where per-fact titles are also the
/// form the cycle-16/17 reader measured), while on the
/// large corpus, on top of the cycle-20 gamma/saturation
/// rules, it moved titled both-covered 13/32/50 ->
/// 14/32/52 — the title prefix's coverage cost grows with
/// scale (§12.19), and dedupe is the partial form of
/// dropping it that keeps the name in the pack once.
/// `BABELEA_TITLE_DEDUPE=1/0` forces it on/off for
/// same-binary remeasurement; `pack` charges exactly the
/// prefixes this function emits, so cost and serialization
/// cannot drift either way.
pub fn title_dedupe_enabled(store_len: usize) -> bool {
    use std::sync::OnceLock;
    static FORCED: OnceLock<Option<bool>> = OnceLock::new();
    let forced = *FORCED.get_or_init(|| match std::env::var("BABELEA_TITLE_DEDUPE") {
        Ok(v) if v == "1" => Some(true),
        Ok(v) if v == "0" => Some(false),
        _ => None,
    });
    forced.unwrap_or(crate::retrieve::store_scale_ramp(store_len) >= 0.5)
}

pub fn serialize_with_titles<T: Tokenizer>(
    store: &Store,
    pack: &Pack,
    delimiter: TokenId,
    tokenizer: &T,
) -> Vec<TokenId> {
    let mut out = Vec::with_capacity(pack.total_tokens);
    let mut seen_titles: std::collections::HashSet<&str> = std::collections::HashSet::new();
    for id in &pack.facts {
        if let Some(fact) = store.get(*id) {
            if !out.is_empty() {
                out.push(delimiter);
            }
            if let Some(prefix) = title_prefix(fact, tokenizer) {
                let title = fact.source.title.as_deref().unwrap_or("");
                if !title_dedupe_enabled(store.len()) || seen_titles.insert(title) {
                    out.extend(tokenizer.encode_text(&prefix));
                }
            }
            out.extend_from_slice(&fact.block.tokens);
        }
    }
    out
}

/// Two-tier KV-cache-friendly canonical serialization (E4):
/// places `stable_anchors` first in deterministic `FactId` ascending order
/// (maximizing LLM Prefix / KV-cache reuse across turns), followed by the
/// remaining dynamic query-specific facts in pack order.
pub fn serialize_two_tier(
    store: &Store,
    pack: &Pack,
    stable_anchors: &std::collections::HashSet<crate::fact::FactId>,
    delimiter: TokenId,
) -> Vec<TokenId> {
    let mut stable: Vec<crate::fact::FactId> = pack
        .facts
        .iter()
        .copied()
        .filter(|id| stable_anchors.contains(id))
        .collect();
    stable.sort_unstable();
    let dynamic: Vec<crate::fact::FactId> = pack
        .facts
        .iter()
        .copied()
        .filter(|id| !stable_anchors.contains(id))
        .collect();

    let mut out = Vec::with_capacity(pack.total_tokens);
    for id in stable.into_iter().chain(dynamic) {
        if let Some(fact) = store.get(id) {
            if !out.is_empty() {
                out.push(delimiter);
            }
            out.extend_from_slice(&fact.block.tokens);
        }
    }
    out
}
