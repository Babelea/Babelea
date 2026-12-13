//! Conversational Memory Index & Query-Focused Excerpt Packer (`MemoryIndex`).
//!
//! Designed for multi-session conversational logs (e.g., agent chat histories,
//! LoCoMo, LongMemEval) under a strict token budget (e.g., 500 `o200k_base`
//! tokens):
//! 1. **Write-time**: normalizes dates (`normalize_text`), stores exact
//!    `o200k_base` token blocks per turn, and builds a stemmed content-word
//!    inverted index with per-session turn adjacency.
//! 2. **Query-time**: combines stemmed BM25 (`k1=1.2, b=0.5`) with
//!    same-session adjacent-turn resonance (`±1`) and session-level topical
//!    gravity.
//! 3. **Budgeted packing**: greedily selects turns by submodular query-stem
//!    coverage (`gamma` diminishing returns on already-covered query stems)
//!    and packs the highest-scoring contiguous `o200k_base` token excerpt
//!    (`<= max_excerpt_tokens`) per turn within the exact `budget_tokens` cap.

use crate::fact::{Day, TokenId};
use crate::normalize::normalize_text;
use crate::tokenizer::Tokenizer;
use std::collections::{HashMap, HashSet};

#[derive(Clone, Debug)]
pub struct MemoryTurn {
    pub session_id: String,
    pub turn_id: String,
    pub day: Day,
    pub tokens: Vec<TokenId>,
    stem_tf: HashMap<String, usize>,
    stem_len: f64,
}

#[derive(Clone, Debug)]
pub struct MemoryPackHit {
    pub session_id: String,
    pub turn_id: String,
    pub score: f64,
    pub excerpt_tokens: Vec<TokenId>,
}

#[derive(Clone, Debug)]
pub struct MemoryPack {
    pub hits: Vec<MemoryPackHit>,
    pub tokens: Vec<TokenId>,
    pub total_tokens: usize,
}

#[derive(Clone, Copy, Debug)]
pub struct MemoryConfig {
    pub budget_tokens: usize,
    pub max_excerpt_tokens: usize,
    pub neighbor_weight: f64,
    pub session_weight: f64,
    pub coverage_weight: f64,
    pub coverage_gamma: f64,
    pub candidate_pool: usize,
}

impl Default for MemoryConfig {
    fn default() -> Self {
        Self {
            budget_tokens: 500,
            max_excerpt_tokens: 12,
            neighbor_weight: 0.35,
            session_weight: 0.20,
            coverage_weight: 1.5,
            coverage_gamma: 0.20,
            candidate_pool: 96,
        }
    }
}

pub struct MemoryIndex {
    turns: Vec<MemoryTurn>,
    postings: HashMap<String, Vec<usize>>,
    df: HashMap<String, usize>,
    session_turns: HashMap<String, Vec<usize>>,
    total_stem_len: f64,
}

impl Default for MemoryIndex {
    fn default() -> Self {
        Self::new()
    }
}

impl MemoryIndex {
    pub fn new() -> Self {
        Self {
            turns: Vec::new(),
            postings: HashMap::new(),
            df: HashMap::new(),
            session_turns: HashMap::new(),
            total_stem_len: 0.0,
        }
    }

    pub fn len(&self) -> usize {
        self.turns.len()
    }

    pub fn is_empty(&self) -> bool {
        self.turns.is_empty()
    }

    /// Ingest one conversational turn: normalize dates, encode exact tokens,
    /// and update the stemmed content-word index and session adjacency map.
    pub fn add_turn<T: Tokenizer>(
        &mut self,
        tokenizer: &T,
        session_id: impl Into<String>,
        turn_id: impl Into<String>,
        day: Day,
        text: &str,
    ) -> usize {
        let session_id = session_id.into();
        let turn_id = turn_id.into();
        let norm = normalize_text(text, day);
        let tokens = tokenizer.encode_text(&norm);
        let stems = content_stems(&norm);
        let stem_len = stems.len().max(1) as f64;

        let mut stem_tf: HashMap<String, usize> = HashMap::new();
        for st in stems {
            *stem_tf.entry(st).or_insert(0) += 1;
        }

        let idx = self.turns.len();
        for st in stem_tf.keys() {
            *self.df.entry(st.clone()).or_insert(0) += 1;
            self.postings.entry(st.clone()).or_default().push(idx);
        }
        self.session_turns
            .entry(session_id.clone())
            .or_default()
            .push(idx);
        self.total_stem_len += stem_len;

        self.turns.push(MemoryTurn {
            session_id,
            turn_id,
            day,
            tokens,
            stem_tf,
            stem_len,
        });
        idx
    }

    /// Retrieve turns with stemmed BM25 + same-session adjacent-turn and
    /// session-level resonance, then pack query-focused excerpts via
    /// submodular query-stem coverage within `cfg.budget_tokens`.
    pub fn retrieve_and_pack<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query: &str,
        cfg: &MemoryConfig,
    ) -> MemoryPack {
        let n_turns = self.turns.len();
        if n_turns == 0 || cfg.budget_tokens == 0 {
            return MemoryPack {
                hits: Vec::new(),
                tokens: Vec::new(),
                total_tokens: 0,
            };
        }

        let mut q_stems: Vec<String> = Vec::new();
        let mut q_seen = HashSet::new();
        for st in content_stems(query) {
            if q_seen.insert(st.clone()) {
                q_stems.push(st);
            }
        }
        if q_stems.is_empty() {
            return MemoryPack {
                hits: Vec::new(),
                tokens: Vec::new(),
                total_tokens: 0,
            };
        }

        let n_docs = n_turns as f64;
        let avgdl = (self.total_stem_len / n_docs).max(1.0);
        let k1 = 1.2;
        let b = 0.5;

        let mut base_sc = vec![0.0f64; n_turns];
        let mut q_idfs = Vec::with_capacity(q_stems.len());
        let mut matched_per_turn: HashMap<usize, Vec<usize>> = HashMap::new();

        for (qi, st) in q_stems.iter().enumerate() {
            let df_v = *self.df.get(st).unwrap_or(&0) as f64;
            if df_v == 0.0 {
                q_idfs.push(0.0);
                continue;
            }
            let idf = ((n_docs - df_v + 0.5) / (df_v + 0.5) + 1.0).ln();
            q_idfs.push(idf);
            if let Some(dlist) = self.postings.get(st) {
                for &ti in dlist {
                    let tf = *self.turns[ti].stem_tf.get(st).unwrap_or(&0) as f64;
                    let dl = self.turns[ti].stem_len;
                    base_sc[ti] +=
                        idf * (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / avgdl));
                    matched_per_turn.entry(ti).or_default().push(qi);
                }
            }
        }

        // Session-level topical gravity: mean of top-3 matching turns per session.
        let mut sess_sc: HashMap<&str, f64> = HashMap::new();
        if cfg.session_weight > 0.0 {
            for (sid, tis) in &self.session_turns {
                let mut vals: Vec<f64> = tis
                    .iter()
                    .map(|&ti| base_sc[ti])
                    .filter(|&v| v > 0.0)
                    .collect();
                if vals.is_empty() {
                    continue;
                }
                vals.sort_by(|a, b| b.partial_cmp(a).unwrap_or(std::cmp::Ordering::Equal));
                let top_k = vals.len().min(3);
                let top_mean = vals.iter().take(top_k).sum::<f64>() / (top_k as f64);
                sess_sc.insert(sid.as_str(), top_mean);
            }
        }

        // Combine base BM25 + same-session ±1 neighbor resonance + session gravity.
        let mut candidates: Vec<(usize, f64)> = Vec::new();
        for ti in 0..n_turns {
            let mut sc = base_sc[ti];
            let sid = self.turns[ti].session_id.as_str();
            if cfg.neighbor_weight > 0.0 {
                if ti > 0 && self.turns[ti - 1].session_id == sid {
                    sc += cfg.neighbor_weight * base_sc[ti - 1];
                }
                if ti + 1 < n_turns && self.turns[ti + 1].session_id == sid {
                    sc += cfg.neighbor_weight * base_sc[ti + 1];
                }
            }
            if cfg.session_weight > 0.0 {
                sc += cfg.session_weight * sess_sc.get(sid).copied().unwrap_or(0.0);
            }
            if sc > 0.0 {
                candidates.push((ti, sc));
            }
        }
        candidates.sort_by(|a, b| {
            b.1.partial_cmp(&a.1)
                .unwrap_or(std::cmp::Ordering::Equal)
                .then_with(|| a.0.cmp(&b.0))
        });
        candidates.truncate(cfg.candidate_pool);

        // Query token set for fast contiguous excerpt window extraction.
        let q_tok_set: HashSet<TokenId> = tokenizer.encode_text(query).into_iter().collect();

        // Submodular query-stem coverage greedy selection within exact token budget.
        let mut covered = vec![0u32; q_stems.len()];
        let mut taken = vec![false; candidates.len()];
        let mut used_tokens = 0usize;
        let mut hits: Vec<MemoryPackHit> = Vec::new();
        let mut out_tokens: Vec<TokenId> = Vec::new();
        let delim = tokenizer.delimiter();

        loop {
            let mut best_i: Option<usize> = None;
            let mut best_val = -1.0f64;

            for (idx, &(ti, sc)) in candidates.iter().enumerate() {
                if taken[idx] {
                    continue;
                }
                let ex_len = self.turns[ti].tokens.len().min(cfg.max_excerpt_tokens).max(1);
                let extra = if hits.is_empty() { ex_len } else { ex_len + 1 };
                if used_tokens + extra > cfg.budget_tokens {
                    continue;
                }
                let mut cov = 0.0f64;
                if let Some(mq) = matched_per_turn.get(&ti) {
                    for &qi in mq {
                        cov += q_idfs[qi] * cfg.coverage_gamma.powi(covered[qi] as i32);
                    }
                }
                let val = sc + cfg.coverage_weight * cov;
                if val > best_val {
                    best_val = val;
                    best_i = Some(idx);
                }
            }

            let Some(bi) = best_i else {
                break;
            };
            taken[bi] = true;
            let (ti, sc) = candidates[bi];
            let excerpt = best_token_window(
                &self.turns[ti].tokens,
                &q_tok_set,
                cfg.max_excerpt_tokens,
            );
            let delim_cost = if hits.is_empty() { 0 } else { 1 };
            if used_tokens + delim_cost + excerpt.len() > cfg.budget_tokens {
                continue;
            }
            if delim_cost == 1 {
                out_tokens.push(delim);
            }
            out_tokens.extend_from_slice(&excerpt);
            used_tokens = out_tokens.len();

            if let Some(mq) = matched_per_turn.get(&ti) {
                for &qi in mq {
                    covered[qi] += 1;
                }
            }
            hits.push(MemoryPackHit {
                session_id: self.turns[ti].session_id.clone(),
                turn_id: self.turns[ti].turn_id.clone(),
                score: sc,
                excerpt_tokens: excerpt,
            });
        }

        MemoryPack {
            hits,
            total_tokens: out_tokens.len(),
            tokens: out_tokens,
        }
    }
}

fn best_token_window(
    tokens: &[TokenId],
    q_tok_set: &HashSet<TokenId>,
    max_len: usize,
) -> Vec<TokenId> {
    if tokens.len() <= max_len {
        return tokens.to_vec();
    }
    let w = max_len.max(1);
    let mut best_start = 0usize;
    let mut best_hits = 0usize;
    let mut cur_hits = 0usize;
    for i in 0..tokens.len() {
        if q_tok_set.contains(&tokens[i]) {
            cur_hits += 1;
        }
        if i >= w && q_tok_set.contains(&tokens[i - w]) {
            cur_hits -= 1;
        }
        if i + 1 >= w && cur_hits > best_hits {
            best_hits = cur_hits;
            best_start = i + 1 - w;
        }
    }
    tokens[best_start..best_start + w].to_vec()
}

fn is_stopword(w: &str) -> bool {
    matches!(
        w,
        "a" | "an" | "the" | "is" | "are" | "was" | "were" | "be" | "been" | "being"
            | "have" | "has" | "had" | "do" | "does" | "did" | "will" | "would" | "could"
            | "should" | "can" | "may" | "might" | "to" | "of" | "in" | "for" | "on" | "at"
            | "by" | "with" | "from" | "as" | "into" | "about" | "that" | "this" | "these"
            | "those" | "it" | "its" | "and" | "or" | "but" | "if" | "so" | "not" | "no"
            | "yes" | "what" | "when" | "where" | "who" | "whom" | "which" | "why" | "how"
            | "i" | "you" | "he" | "she" | "we" | "they" | "me" | "him" | "her" | "us"
            | "them" | "my" | "your" | "his" | "our" | "their" | "there" | "here" | "just"
            | "very" | "really" | "also" | "too" | "some" | "any" | "all" | "both" | "each"
            | "get" | "got" | "like" | "know" | "think" | "going" | "went" | "go" | "one"
            | "two" | "much" | "many" | "more" | "most" | "other" | "out" | "up" | "down"
            | "over" | "after" | "before" | "then" | "than" | "now" | "well" | "oh" | "hey"
            | "hi" | "yeah" | "wow" | "thanks" | "thank" | "sure" | "okay" | "ok"
    )
}

fn light_stem(w: &str) -> String {
    let mut s = w.to_ascii_lowercase();
    for (suf, rep, min_len) in [
        ("ational", "ate", 9),
        ("tional", "tion", 8),
        ("ization", "ize", 9),
        ("fulness", "ful", 9),
        ("iveness", "ive", 9),
        ("ousness", "ous", 9),
        ("ement", "", 7),
        ("ment", "", 6),
        ("ness", "", 6),
        ("ies", "y", 5),
        ("ied", "y", 5),
        ("ing", "", 5),
        ("ed", "", 4),
        ("ly", "", 5),
        ("er", "", 5),
        ("es", "", 4),
        ("s", "", 4),
    ] {
        if s.len() >= min_len && s.ends_with(suf) && !(suf == "s" && s.ends_with("ss")) {
            s.truncate(s.len() - suf.len());
            s.push_str(rep);
            break;
        }
    }
    s
}

pub fn content_stems(text: &str) -> Vec<String> {
    text.split(|c: char| !c.is_alphanumeric())
        .filter(|t| t.len() >= 2)
        .map(|t| t.to_ascii_lowercase())
        .filter(|w| !is_stopword(w))
        .map(|w| light_stem(&w))
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tokenizer::O200kTokenizer;

    #[test]
    fn memory_index_packs_within_exact_budget_and_recalls_multihop() {
        let tok = O200kTokenizer::try_new().expect("o200k");
        let mut idx = MemoryIndex::new();
        idx.add_turn(&tok, "D1", "D1:1", 19500, "Caroline: I painted a sunrise over the lake yesterday.");
        idx.add_turn(&tok, "D1", "D1:2", 19500, "Mel: That sounds relaxing! Did you use watercolors?");
        idx.add_turn(&tok, "D2", "D2:1", 19510, "Mel: I adopted a rescue puppy named Biscuit last week.");
        idx.add_turn(&tok, "D3", "D3:1", 19520, "Caroline: The weather is nice today.");

        let cfg = MemoryConfig {
            budget_tokens: 60,
            max_excerpt_tokens: 12,
            ..MemoryConfig::default()
        };
        let pack = idx.retrieve_and_pack(&tok, "What did Caroline paint and what pet did Mel adopt?", &cfg);
        assert!(pack.total_tokens <= 60);
        let tids: HashSet<&str> = pack.hits.iter().map(|h| h.turn_id.as_str()).collect();
        assert!(tids.contains("D1:1"), "expected painting turn, got {tids:?}");
        assert!(tids.contains("D2:1"), "expected puppy turn, got {tids:?}");
    }
}
