//! Conversational Memory Index & Query-Focused Excerpt Packer (`MemoryIndex`).
//!
//! Designed for multi-session conversational logs (e.g., agent chat histories,
//! LoCoMo, LongMemEval) under a strict token budget (e.g., 500 `o200k_base`
//! tokens):
//! 1. **Write-time**: normalizes dates (`normalize_text`), parses speaker roles
//!    (`Speaker: body`), indexes morphological content stems (2-pass stemming
//!    with silent-`e` normalization, doubled-consonant collapse, irregular verb
//!    lemmatization, and hyphen-joined compounds) + content bigrams + session
//!    calendar dates (year/month) + temporal cues + per-session turn adjacency,
//!    and defers exact BPE encoding lazily until candidate packing.
//! 2. **Query-time**: combines stemmed BM25 (`k1=1.2, b=0.5`), OOV fuzzy/prefix
//!    typo & abbreviation recovery, length-normalized capped concept/hypernym
//!    expansion, bigram proximity, temporal-query cue & relative date-window
//!    matching (`query_day`), same-session adjacent-turn resonance (`±1`/`±2`),
//!    session-level topical gravity, 1-hop rare-stem bridge expansion, and
//!    post-propagation speaker-role attribution.
//! 3. **Budgeted packing**: greedily selects turns by submodular query-stem
//!    coverage and packs the highest-scoring contiguous `o200k_base` token
//!    excerpt (`<= max_excerpt_tokens`) per turn within the exact
//!    `budget_tokens` cap.

use crate::fact::{Day, TokenId};
use crate::normalize::normalize_text;
use crate::resolve::civil_from_days;
use crate::text_norm::{bm25_term_score, char_trigrams, is_stopword, light_stem, submodular_marginal_gain};
pub use crate::text_norm::content_stems;
use crate::tokenizer::Tokenizer;
use std::collections::{HashMap, HashSet};
use std::sync::OnceLock;

#[derive(Debug)]
pub struct MemoryTurn {
    pub session_id: String,
    pub turn_id: String,
    pub day: Day,
    norm_text: String,
    tokens_cache: OnceLock<Vec<TokenId>>,
    speaker: Option<String>,
    speaker_stem: Option<String>,
    stem_tf: HashMap<String, usize>,
    bigrams: HashSet<(String, String)>,
    stem_len: f64,
    pos_in_session: usize,
    has_temporal_cue: bool,
}

impl MemoryTurn {
    fn tokens<T: Tokenizer>(&self, tokenizer: &T) -> &[TokenId] {
        self.tokens_cache
            .get_or_init(|| tokenizer.encode_text(&self.norm_text))
    }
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
    pub neighbor2_weight: f64,
    pub session_weight: f64,
    pub bridge_weight: f64,
    pub bigram_weight: f64,
    pub temporal_weight: f64,
    pub date_window_weight: f64,
    pub concept_weight: f64,
    pub concept_cap: f64,
    pub speaker_boost: f64,
    pub coverage_weight: f64,
    pub coverage_gamma: f64,
    pub candidate_pool: usize,
}

impl Default for MemoryConfig {
    fn default() -> Self {
        Self {
            budget_tokens: 500,
            max_excerpt_tokens: 8,
            neighbor_weight: 0.35,
            neighbor2_weight: 0.22,
            session_weight: 0.24,
            bridge_weight: 0.30,
            bigram_weight: 0.50,
            temporal_weight: 0.45,
            date_window_weight: 1.80,
            concept_weight: 0.30,
            concept_cap: 3.2,
            speaker_boost: 1.40,
            coverage_weight: 1.6,
            coverage_gamma: 0.20,
            candidate_pool: 200,
        }
    }
}

pub struct MemoryIndex {
    turns: Vec<MemoryTurn>,
    postings: HashMap<String, Vec<usize>>,
    df: HashMap<String, usize>,
    session_turns: HashMap<String, Vec<usize>>,
    speakers: HashSet<String>,
    speaker_stems: HashSet<String>,
    total_stem_len: f64,
    even_stem_len: f64,
    even_count: usize,
    odd_stem_len: f64,
    odd_count: usize,
    lexicon: HashMap<String, Vec<String>>,
    katakana_phon_postings: HashMap<String, Vec<usize>>,
    ascii_phon_postings: HashMap<String, Vec<usize>>,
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
            speakers: HashSet::new(),
            speaker_stems: HashSet::new(),
            total_stem_len: 0.0,
            even_stem_len: 0.0,
            even_count: 0,
            odd_stem_len: 0.0,
            odd_count: 0,
            lexicon: HashMap::new(),
            katakana_phon_postings: HashMap::new(),
            ascii_phon_postings: HashMap::new(),
        }
    }

    pub fn len(&self) -> usize {
        self.turns.len()
    }

    pub fn is_empty(&self) -> bool {
        self.turns.is_empty()
    }

    /// Registers an optional caller-provided alias / domain-lexicon entry
    /// (empty by default so `MemoryIndex` stays 100% corpus-driven unless opted in).
    /// Both `term` and `expansions` are normalized with the index stemmer.
    pub fn add_alias(&mut self, term: &str, expansions: &[&str]) {
        let keys = content_stems(term);
        let exp_stems: Vec<String> = expansions
            .iter()
            .flat_map(|e| content_stems(e))
            .collect();
        if exp_stems.is_empty() {
            return;
        }
        for key in keys {
            let entry = self.lexicon.entry(key).or_default();
            for es in &exp_stems {
                if !entry.contains(es) {
                    entry.push(es.clone());
                }
            }
        }
    }

    /// Batch-registers optional caller-provided alias / domain-lexicon entries.
    pub fn add_aliases<'a>(
        &mut self,
        entries: impl IntoIterator<Item = (&'a str, &'a [&'a str])>,
    ) {
        for (term, exps) in entries {
            self.add_alias(term, exps);
        }
    }

    /// Clears all caller-registered alias / domain-lexicon entries.
    pub fn clear_aliases(&mut self) {
        self.lexicon.clear();
    }

    /// Ingest one conversational turn: parse speaker role, normalize dates,
    /// index morphological stems + irregular lemmas + hyphen compounds +
    /// bigrams + session calendar date (year/month), and update adjacency.
    pub fn add_turn<T: Tokenizer>(
        &mut self,
        _tokenizer: &T,
        session_id: impl Into<String>,
        turn_id: impl Into<String>,
        day: Day,
        text: &str,
    ) -> usize {
        let session_id = session_id.into();
        let turn_id = turn_id.into();
        let norm = normalize_text(text, day);
        let has_temp = has_temporal_cue(&norm);

        let (speaker, body) = split_speaker(&norm);
        let speaker_stem = speaker.as_deref().map(light_stem);
        if let Some(ref sp) = speaker {
            self.speakers.insert(sp.clone());
        }
        if let Some(ref ss) = speaker_stem {
            self.speaker_stems.insert(ss.clone());
        }

        let mut stems = content_stems(body);
        let mut bigrams: HashSet<(String, String)> = HashSet::new();
        for w in stems.windows(2) {
            bigrams.insert((w[0].clone(), w[1].clone()));
        }

        // Index session calendar year and month so temporal queries can match
        // turns from that timeframe without bloating the packed token block.
        let (year, month, _dom) = civil_from_days(day as i64);
        stems.push(year.to_string());
        let mn = month_name(month as u8);
        if !mn.is_empty() {
            stems.push(light_stem(mn));
        }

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
        for pt in crate::reasoning::extract_phonetic_tokens(body) {
            let list = if pt.is_katakana {
                self.katakana_phon_postings.entry(pt.skeleton).or_default()
            } else {
                self.ascii_phon_postings.entry(pt.skeleton).or_default()
            };
            if list.last().copied() != Some(idx) {
                list.push(idx);
            }
        }
        let sess_vec = self.session_turns.entry(session_id.clone()).or_default();
        let pos_in_session = sess_vec.len();
        sess_vec.push(idx);
        self.total_stem_len += stem_len;
        if pos_in_session % 2 == 0 {
            self.even_stem_len += stem_len;
            self.even_count += 1;
        } else {
            self.odd_stem_len += stem_len;
            self.odd_count += 1;
        }

        self.turns.push(MemoryTurn {
            session_id,
            turn_id,
            day,
            norm_text: norm,
            tokens_cache: OnceLock::new(),
            speaker,
            speaker_stem,
            stem_tf,
            bigrams,
            stem_len,
            pos_in_session,
            has_temporal_cue: has_temp,
        });
        idx
    }

    /// Retrieve and pack turns without a query anchor date.
    pub fn retrieve_and_pack<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query: &str,
        cfg: &MemoryConfig,
    ) -> MemoryPack {
        self.retrieve_and_pack_at(tokenizer, query, None, cfg)
    }

    /// Retrieve and pack turns with an optional query anchor date (`query_day`)
    /// for resolving relative temporal expressions ("10 days ago", "last week",
    /// "two weeks ago", "past month", "this year").
    pub fn retrieve_and_pack_at<T: Tokenizer>(
        &self,
        tokenizer: &T,
        query: &str,
        query_day: Option<Day>,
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

        let raw_q_words: Vec<String> = query
            .split(|c: char| !c.is_alphanumeric())
            .filter(|t| t.len() >= 2)
            .map(|t| t.to_ascii_lowercase())
            .filter(|w| !is_stopword(w))
            .collect();
        let raw_q_stems = content_stems(query);
        let mut q_stems: Vec<String> = Vec::new();
        let mut q_seen = HashSet::new();
        for st in &raw_q_stems {
            if q_seen.insert(st.clone()) {
                q_stems.push(st.clone());
            }
        }
        if q_stems.is_empty() {
            return MemoryPack {
                hits: Vec::new(),
                tokens: Vec::new(),
                total_tokens: 0,
            };
        }

        // Detect named speakers mentioned in query (excluding generic user/assistant).
        let mut target_speakers: HashSet<String> = HashSet::new();
        for st in &q_stems {
            if st != "user" && st != "assist" && self.speaker_stems.contains(st) {
                target_speakers.insert(st.clone());
            }
        }
        let single_named_speaker =
            target_speakers.len() == 1 && self.speaker_stems.len() >= 2;

        // Detect user/assistant role preference in assistant-dialog logs:
        // either explicit "user:"/"assistant:" prefixes OR asymmetric even/odd turn length
        // (assistant responses are typically 3-10x longer than user turns even without prefixes).
        let explicit_ua = self.speakers.contains("user") && self.speakers.contains("assistant");
        let inferred_ua = !explicit_ua
            && self.even_count >= 10
            && self.odd_count >= 10
            && (self.odd_stem_len / (self.odd_count as f64))
                >= 2.2 * (self.even_stem_len / (self.even_count as f64)).max(1.0);
        let is_user_assistant_log = explicit_ua || inferred_ua;
        let asks_assistant = is_user_assistant_log && asks_about_assistant(query);
        let first_person = is_user_assistant_log && has_first_person(query);

        // Resolve optional relative date window from query + query_day.
        let date_window = query_day.and_then(|qd| parse_relative_date_window(query, qd));

        // Primary lexical terms (exact + OOV fuzzy + abbreviations) vs concept expansion terms.
        let mut primary_terms: Vec<(String, f64)> = Vec::new();
        let mut concept_terms: Vec<(String, f64)> = Vec::new();
        let mut term_seen: HashSet<String> = HashSet::new();

        for st in &q_stems {
            let w = if target_speakers.contains(st) {
                0.20
            } else {
                1.0
            };
            primary_terms.push((st.clone(), w));
            term_seen.insert(st.clone());

            let df_v = self.df.get(st).copied().unwrap_or(0);
            if df_v == 0 {
                for (cand, sim) in self.fuzzy_recover_oov(st) {
                    if term_seen.insert(cand.clone()) {
                        primary_terms.push((cand, 0.75 * sim));
                    }
                }
            }
            for &abbr in expand_abbreviation(st) {
                let ab = light_stem(abbr);
                if self.df.contains_key(&ab) && term_seen.insert(ab.clone()) {
                    primary_terms.push((ab, 0.85));
                }
            }
        }
        for w in &raw_q_words {
            for &abbr in expand_abbreviation(w) {
                let ab = light_stem(abbr);
                if self.df.contains_key(&ab) && term_seen.insert(ab.clone()) {
                    primary_terms.push((ab, 0.85));
                }
            }
        }

        // Corpus-driven Pseudo-Relevance Feedback (PRF) replaces any hardcoded thesaurus:
        // populated after initial BM25 pass below using top-ranked turns' high-IDF stems.

        let q_bigrams: Vec<(String, String)> = raw_q_stems
            .windows(2)
            .filter(|w| !target_speakers.contains(&w[0]) && !target_speakers.contains(&w[1]))
            .map(|w| (w[0].clone(), w[1].clone()))
            .collect();
        let is_temp_q = is_temporal_query(query);

        let n_docs = n_turns as f64;
        let avgdl = (self.total_stem_len / n_docs).max(1.0);
        let k1 = 1.2;
        let b = 0.5;

        let mut base_sc = vec![0.0f64; n_turns];
        let mut concept_sc = vec![0.0f64; n_turns];
        let mut term_idfs = Vec::with_capacity(primary_terms.len());
        let mut matched_per_turn: HashMap<usize, Vec<usize>> = HashMap::new();

        for (qi, (st, weight)) in primary_terms.iter().enumerate() {
            let df_v = *self.df.get(st).unwrap_or(&0) as f64;
            if df_v == 0.0 {
                term_idfs.push(0.0);
                continue;
            }
            let idf = ((n_docs - df_v + 0.5) / (df_v + 0.5) + 1.0).ln();
            term_idfs.push(idf * *weight);
            if let Some(dlist) = self.postings.get(st) {
                for &ti in dlist {
                    let tf = *self.turns[ti].stem_tf.get(st).unwrap_or(&0) as f64;
                    let dl = self.turns[ti].stem_len;
                    base_sc[ti] += (*weight) * bm25_term_score(tf, dl, avgdl, idf, k1, b);
                    matched_per_turn.entry(ti).or_default().push(qi);
                }
            }
        }

        // Cross-script Katakana <-> ASCII phonological Metaphone bridge:
        // Fires strictly when query has Katakana or corpus contains Katakana turns,
        // preserving 100% bit-exact behavior on pure-English LoCoMo / LongMemEval-S.
        let q_phon = crate::reasoning::extract_phonetic_tokens(query);
        let has_q_kata = q_phon.iter().any(|p| p.is_katakana);
        if !q_phon.is_empty() && (has_q_kata || !self.katakana_phon_postings.is_empty()) {
            for qt in &q_phon {
                let target_map = if qt.is_katakana {
                    &self.ascii_phon_postings
                } else {
                    if self.katakana_phon_postings.is_empty() {
                        continue;
                    }
                    &self.katakana_phon_postings
                };
                for (skel, dlist) in target_map {
                    if crate::reasoning::phonetic_skeletons_match(&qt.skeleton, skel) {
                        let df_v = dlist.len() as f64;
                        let idf = ((n_docs - df_v + 0.5) / (df_v + 0.5) + 1.0).ln().max(1.0);
                        let exact_w = if skel == &qt.skeleton { 1.15 } else { 0.90 };
                        for &ti in dlist {
                            let dl = self.turns[ti].stem_len;
                            base_sc[ti] += exact_w * bm25_term_score(1.0, dl, avgdl, idf, k1, b);
                        }
                    }
                }
            }
        }

        // Per-facet Reciprocal Rank Fusion (RRF) across non-speaker primary query terms:
        // ensures multi-hop / multi-clause queries give every high-IDF facet dedicated lift
        // rather than letting one high-TF facet monopolize all top slots.
        let mut rrf_sc = vec![0.0f64; n_turns];
        let mut active_facets = 0usize;
        for (qi, (st, weight)) in primary_terms.iter().enumerate() {
            if *weight < 0.5 || target_speakers.contains(st) {
                continue;
            }
            let df_v = *self.df.get(st).unwrap_or(&0) as f64;
            if df_v == 0.0 {
                continue;
            }
            let idf = term_idfs[qi];
            if idf < 1.5 {
                continue;
            }
            if let Some(dlist) = self.postings.get(st) {
                active_facets += 1;
                let mut facet_hits: Vec<(usize, f64)> = dlist
                    .iter()
                    .map(|&ti| {
                        let tf = *self.turns[ti].stem_tf.get(st).unwrap_or(&0) as f64;
                        let dl = self.turns[ti].stem_len;
                        let mut fsc = bm25_term_score(tf, dl, avgdl, idf, k1, b);
                        if single_named_speaker {
                            if self.turns[ti].speaker_stem.as_ref().map(|x| target_speakers.contains(x)).unwrap_or(false) {
                                fsc *= 1.35;
                            }
                        }
                        (ti, fsc)
                    })
                    .collect();
                facet_hits.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
                for (rank, &(ti, _)) in facet_hits.iter().take(24).enumerate() {
                    rrf_sc[ti] += (idf.min(5.0) * 1.6) / (12.0 + (rank as f64));
                }
            }
        }
        if active_facets >= 2 {
            for ti in 0..n_turns {
                if rrf_sc[ti] > 0.0 {
                    base_sc[ti] += rrf_sc[ti];
                }
            }
        }

        // Role-aware prior for seed selection (prevents verbose assistant essays from
        // dominating PRF / chain seeds on first-person user queries).
        let role_prior = |ti: usize| -> f64 {
            if single_named_speaker {
                let is_target = self.turns[ti]
                    .speaker_stem
                    .as_ref()
                    .map(|x| target_speakers.contains(x))
                    .unwrap_or(false);
                if is_target { 1.35 } else { 0.85 }
            } else if is_user_assistant_log {
                let is_user_turn = if explicit_ua {
                    self.turns[ti].speaker.as_deref() == Some("user")
                } else {
                    self.turns[ti].pos_in_session % 2 == 0
                };
                if is_user_turn {
                    if first_person && !asks_assistant { 1.60 } else { 1.0 }
                } else if asks_assistant {
                    1.20
                } else if first_person {
                    0.35
                } else {
                    1.0
                }
            } else {
                1.0
            }
        };

        // Scale-invariant DF bounds adapting to corpus size.
        let max_rare_df = ((n_docs * 0.04).clamp(6.0, 48.0)) as usize;
        let max_prf_df = ((n_docs * 0.08).clamp(8.0, 64.0)) as usize;

        // 1) Optional caller-injected domain lexicon (empty by default).
        if cfg.concept_weight > 0.0 && !self.lexicon.is_empty() {
            let max_lex_df = ((n_docs * 0.25).max(8.0)) as usize;
            for key in q_stems.iter() {
                if target_speakers.contains(key) {
                    continue;
                }
                if let Some(exps) = self.lexicon.get(key) {
                    for es in exps {
                        if let Some(&df_v) = self.df.get(es) {
                            if df_v > 0 && df_v <= max_lex_df && term_seen.insert(es.clone()) {
                                concept_terms.push((es.clone(), cfg.concept_weight));
                            }
                        }
                    }
                }
            }
        }

        // 2) Role-aware, length-normalized Pseudo-Relevance Feedback (RM3-style):
        // extract high-IDF co-occurring stems from top role-adjusted BM25 seeds.
        if cfg.concept_weight > 0.0 {
            let mut prf_seeds: Vec<(usize, f64)> = base_sc
                .iter()
                .enumerate()
                .filter(|(_, &v)| v > 0.25)
                .map(|(i, &v)| (i, v * role_prior(i)))
                .collect();
            prf_seeds.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
            let top_prf = prf_seeds.first().map(|x| x.1).unwrap_or(1.0).max(1.0);
            let mut stem_weights: HashMap<&str, f64> = HashMap::new();
            for &(si, ssc) in prf_seeds.iter().take(8) {
                let s_norm = (ssc / top_prf).clamp(0.2, 1.0);
                let dl = self.turns[si].stem_len.max(1.0);
                let seed_len_norm = (avgdl / dl.max(avgdl)).sqrt();
                for (st, &tf) in &self.turns[si].stem_tf {
                    if term_seen.contains(st) || target_speakers.contains(st) {
                        continue;
                    }
                    let df_v = *self.df.get(st).unwrap_or(&0);
                    if df_v < 2 || df_v > max_prf_df {
                        continue;
                    }
                    let idf = ((n_docs - df_v as f64 + 0.5) / (df_v as f64 + 0.5) + 1.0).ln();
                    *stem_weights.entry(st.as_str()).or_insert(0.0) +=
                        s_norm * seed_len_norm * (tf as f64 / dl) * idf;
                }
            }
            let mut ranked_prf: Vec<(&str, f64)> = stem_weights.into_iter().collect();
            ranked_prf.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
            let max_w = ranked_prf.first().map(|x| x.1).unwrap_or(1.0).max(1e-6);
            for (st, w) in ranked_prf.into_iter().take(10) {
                if term_seen.insert(st.to_string()) {
                    let norm_w = (w / max_w).clamp(0.15, 1.0);
                    concept_terms.push((st.to_string(), cfg.concept_weight * norm_w));
                }
            }
        }
        let primary_count = primary_terms.len();
        for (ci, (st, weight)) in concept_terms.iter().enumerate() {
            let df_v = *self.df.get(st).unwrap_or(&0) as f64;
            if df_v == 0.0 {
                term_idfs.push(0.0);
                continue;
            }
            let idf = ((n_docs - df_v + 0.5) / (df_v + 0.5) + 1.0).ln();
            term_idfs.push(idf * (*weight) * 0.45);
            if let Some(dlist) = self.postings.get(st) {
                for &ti in dlist {
                    let dl = self.turns[ti].stem_len;
                    let len_norm = (avgdl / dl.max(avgdl)).sqrt();
                    concept_sc[ti] += (*weight) * idf * len_norm;
                    matched_per_turn.entry(ti).or_default().push(primary_count + ci);
                }
            }
        }
        for ti in 0..n_turns {
            if concept_sc[ti] > 0.0 {
                base_sc[ti] += concept_sc[ti].min(cfg.concept_cap * 0.5);
            }
        }

        // Compute session gravity & 1-hop bridge from raw topical scores BEFORE
        // user/assistant role damping so verbose assistant turns still identify
        // the right session for their paired user turns.
        let mut sess_sc: HashMap<&str, f64> = HashMap::new();
        if cfg.session_weight > 0.0 {
            for (sid, tis) in &self.session_turns {
                let mut vals: Vec<f64> = tis
                    .iter()
                    .map(|&ti| base_sc[ti])
                    .filter(|&v| v > 0.08)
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

        // 1-hop rare-stem bridge expansion from top-10 seed turns.
        let mut bridge_sc = vec![0.0f64; n_turns];
        if cfg.bridge_weight > 0.0 {
            let mut seeds: Vec<(usize, f64)> = base_sc
                .iter()
                .enumerate()
                .filter(|(_, &v)| v > 0.1)
                .map(|(i, &v)| (i, v))
                .collect();
            seeds.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
            let top_seed_sc = seeds.first().map(|x| x.1).unwrap_or(1.0).max(1.0);
            for &(si, ssc) in seeds.iter().take(12) {
                let seed_norm = (ssc / top_seed_sc).clamp(0.15, 1.0);
                for st in self.turns[si].stem_tf.keys() {
                    if q_seen.contains(st) || target_speakers.contains(st) {
                        continue;
                    }
                    let df_v = *self.df.get(st).unwrap_or(&999);
                    if df_v < 2 || df_v > max_rare_df {
                        continue;
                    }
                    let idf = ((n_docs - df_v as f64 + 0.5) / (df_v as f64 + 0.5) + 1.0).ln();
                    if let Some(dlist) = self.postings.get(st) {
                        for &ti in dlist {
                            if ti != si {
                                bridge_sc[ti] += (seed_norm * idf) / (df_v as f64).sqrt();
                            }
                        }
                    }
                }
            }
            // 2nd-hop rare-stem propagation from top hop-1 turns (capped cleanly).
            let mut hop1_seeds: Vec<(usize, f64)> = bridge_sc
                .iter()
                .enumerate()
                .filter(|(_, &v)| v > 0.4)
                .map(|(i, &v)| (i, v))
                .collect();
            hop1_seeds.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
            let top_h1 = hop1_seeds.first().map(|x| x.1).unwrap_or(1.0).max(1.0);
            let mut hop2_sc = vec![0.0f64; n_turns];
            for &(si, ssc) in hop1_seeds.iter().take(8) {
                let s_norm = (ssc / top_h1).clamp(0.15, 1.0);
                for st in self.turns[si].stem_tf.keys() {
                    if q_seen.contains(st) || target_speakers.contains(st) {
                        continue;
                    }
                    let df_v = *self.df.get(st).unwrap_or(&999);
                    if df_v < 2 || df_v > (max_rare_df * 3 / 4).max(4) {
                        continue;
                    }
                    let idf = ((n_docs - df_v as f64 + 0.5) / (df_v as f64 + 0.5) + 1.0).ln();
                    if let Some(dlist) = self.postings.get(st) {
                        for &ti in dlist {
                            if ti != si {
                                hop2_sc[ti] += 0.35 * (s_norm * idf) / (df_v as f64).sqrt();
                            }
                        }
                    }
                }
            }
            for ti in 0..n_turns {
                bridge_sc[ti] = (bridge_sc[ti] + hop2_sc[ti].min(1.2)).min(3.0);
            }
        }

        // Cross-speaker shared rare-stem resonance when query names 2 speakers
        // and has sparse non-speaker lexical anchors (template- and language-neutral).
        let mut shared_sc = vec![0.0f64; n_turns];
        let non_speaker_q = q_stems.iter().filter(|st| !target_speakers.contains(*st)).count();
        if target_speakers.len() == 2 {
            let strong_hits = base_sc.iter().filter(|&&v| v >= 2.5).count();
            if non_speaker_q <= 3 || strong_hits < 4 {
                let sp_vec: Vec<&String> = target_speakers.iter().collect();
                let (sp_a, sp_b) = (sp_vec[0].as_str(), sp_vec[1].as_str());
                let mut stems_a: HashSet<&str> = HashSet::new();
                let mut stems_b: HashSet<&str> = HashSet::new();
                for t in &self.turns {
                    if let Some(ref ss) = t.speaker_stem {
                        if ss == sp_a {
                            for k in t.stem_tf.keys() { stems_a.insert(k.as_str()); }
                        } else if ss == sp_b {
                            for k in t.stem_tf.keys() { stems_b.insert(k.as_str()); }
                        }
                    }
                }
                for st in stems_a.intersection(&stems_b) {
                    if target_speakers.contains(*st) { continue; }
                    let df_v = *self.df.get(*st).unwrap_or(&999);
                    if df_v < 2 || df_v > max_prf_df { continue; }
                    let idf = ((n_docs - df_v as f64 + 0.5) / (df_v as f64 + 0.5) + 1.0).ln();
                    if let Some(dlist) = self.postings.get(*st) {
                        for &ti in dlist {
                            shared_sc[ti] += 0.25 * idf / (df_v as f64).sqrt();
                        }
                    }
                }
            }
        }

        // Session-level entity-chain bridge: link top seed sessions to other sessions
        // sharing rare cross-session entity/topic stems (helps multi-hop background chains).
        let mut sess_chain_sc = vec![0.0f64; n_turns];
        if self.session_turns.len() >= 2 && !sess_sc.is_empty() {
            let mut top_sess: Vec<(&str, f64)> = sess_sc.iter().map(|(&k, &v)| (k, v)).collect();
            top_sess.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
            let mut seed_sids: HashSet<&str> = HashSet::new();
            let mut chain_stems: HashMap<&str, f64> = HashMap::new();
            for &(sid, _ssc) in top_sess.iter().take(4) {
                seed_sids.insert(sid);
                if let Some(tis) = self.session_turns.get(sid) {
                    let mut st_turns: Vec<(usize, f64)> = tis
                        .iter()
                        .map(|&ti| (ti, base_sc[ti] * role_prior(ti)))
                        .collect();
                    st_turns.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
                    for &(ti, tsc) in st_turns.iter().take(3) {
                        if tsc <= 0.25 { continue; }
                        let seed_len_norm = (avgdl / self.turns[ti].stem_len.max(avgdl)).sqrt();
                        for st in self.turns[ti].stem_tf.keys() {
                            if q_seen.contains(st) || target_speakers.contains(st) { continue; }
                            let df_v = *self.df.get(st).unwrap_or(&999);
                            if df_v < 2 || df_v > max_rare_df { continue; }
                            let idf = ((n_docs - df_v as f64 + 0.5) / (df_v as f64 + 0.5) + 1.0).ln();
                            let entry = chain_stems.entry(st.as_str()).or_insert(0.0);
                            *entry = entry.max(seed_len_norm * idf / (df_v as f64).sqrt());
                        }
                    }
                }
            }
            for (st, w) in chain_stems {
                if let Some(dlist) = self.postings.get(st) {
                    for &ti in dlist {
                        if !seed_sids.contains(self.turns[ti].session_id.as_str()) {
                            sess_chain_sc[ti] += 0.35 * w;
                        }
                    }
                }
            }
            for v in &mut sess_chain_sc {
                if *v > 1.8 { *v = 1.8; }
            }
        }

        // Speaker Salient-Profile Fallback (purely statistical, template- & language-neutral):
        // when a query targets one named speaker but direct lexical evidence is sparse,
        // surface that speaker's highest information-density turns (top-3 rare-stem IDF mean).
        let mut profile_sc = vec![0.0f64; n_turns];
        if single_named_speaker {
            let strong_hits = base_sc.iter().filter(|&&v| v >= 2.5).count();
            if strong_hits < 5 {
                let scale = if strong_hits < 2 { 0.70 } else { 0.30 };
                for ti in 0..n_turns {
                    let is_target = self.turns[ti]
                        .speaker_stem
                        .as_ref()
                        .map(|x| target_speakers.contains(x))
                        .unwrap_or(false);
                    if !is_target || self.turns[ti].stem_len < 6.0 {
                        continue;
                    }
                    let mut idfs: Vec<f64> = self.turns[ti]
                        .stem_tf
                        .keys()
                        .filter_map(|st| {
                            let df_v = *self.df.get(st).unwrap_or(&0);
                            if df_v >= 2 && df_v <= max_prf_df {
                                Some(((n_docs - df_v as f64 + 0.5) / (df_v as f64 + 0.5) + 1.0).ln())
                            } else {
                                None
                            }
                        })
                        .collect();
                    if idfs.len() >= 2 {
                        idfs.sort_by(|a, b| b.partial_cmp(a).unwrap_or(std::cmp::Ordering::Equal));
                        let k = idfs.len().min(3);
                        let sal = idfs.iter().take(k).sum::<f64>() / (k as f64);
                        profile_sc[ti] = scale * (sal / 5.0).min(1.2);
                    }
                }
            }
        }

        // Combine signals, then apply date-window boost and speaker/role attribution.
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
            if cfg.neighbor2_weight > 0.0 {
                if ti >= 2 && self.turns[ti - 2].session_id == sid {
                    sc += cfg.neighbor2_weight * base_sc[ti - 2];
                }
                if ti + 2 < n_turns && self.turns[ti + 2].session_id == sid {
                    sc += cfg.neighbor2_weight * base_sc[ti + 2];
                }
            }
            if cfg.bridge_weight > 0.0 {
                sc += cfg.bridge_weight * bridge_sc[ti];
            }
            if cfg.session_weight > 0.0 {
                let ss = sess_sc.get(sid).copied().unwrap_or(0.0);
                if sc > 0.05 {
                    sc += cfg.session_weight * ss;
                } else if ss > 0.0 {
                    sc += (if is_user_assistant_log { 1.0 } else { 0.30 }) * cfg.session_weight * ss;
                }
            }
            if shared_sc[ti] > 0.0 {
                sc += shared_sc[ti].min(2.5);
            }
            if sess_chain_sc[ti] > 0.0 {
                sc += sess_chain_sc[ti];
            }
            if profile_sc[ti] > 0.0 {
                sc += profile_sc[ti];
            }
            if cfg.bigram_weight > 0.0 && sc > 0.1 && !q_bigrams.is_empty() {
                let bg_hits = q_bigrams
                    .iter()
                    .filter(|bg| self.turns[ti].bigrams.contains(bg))
                    .count();
                sc += cfg.bigram_weight * (bg_hits as f64);
            }
            if cfg.temporal_weight > 0.0 && is_temp_q && self.turns[ti].has_temporal_cue && sc > 0.1
            {
                sc += cfg.temporal_weight;
            }
            // Relative date-window match (e.g., "10 days ago", "two weeks ago", "last week").
            if let Some((min_d, max_d, is_narrow)) = date_window {
                let d = self.turns[ti].day as i64;
                if d >= min_d && d <= max_d {
                    let boost = if is_narrow {
                        cfg.date_window_weight * 1.4
                    } else {
                        cfg.date_window_weight * 0.55
                    };
                    if sc > 0.0 || is_narrow {
                        sc += boost;
                    }
                } else if is_narrow && d >= min_d - 5 && d <= max_d + 5 && sc > 0.0 {
                    sc += cfg.date_window_weight * 0.65;
                }
            }

            // Speaker-role attribution:
            // - Single named speaker: boost target author gently (1.40x) without
            //   crushing strong lexical hits by other speakers (preserves adversarial
            //   speaker-swap evidence!).
            // - User/assistant dialog: favor user turns on first-person queries.
            if single_named_speaker && cfg.speaker_boost > 1.0 {
                let is_target = self.turns[ti]
                    .speaker_stem
                    .as_ref()
                    .map(|s| target_speakers.contains(s))
                    .unwrap_or(false);
                if is_target {
                    if sc > 0.0 {
                        sc *= cfg.speaker_boost;
                    } else {
                        sc = 0.05;
                    }
                } else if sc > 0.0 {
                    // Keep strong direct lexical matches intact (e.g. adversarial speaker swaps),
                    // only mildly damp weak/indirect non-target turns.
                    if base_sc[ti] > 0.5 {
                        sc *= 0.90;
                    } else {
                        sc *= 0.65;
                    }
                }
            } else if is_user_assistant_log && sc > 0.0 {
                let is_user_turn = if explicit_ua {
                    self.turns[ti].speaker.as_deref() == Some("user")
                } else {
                    self.turns[ti].pos_in_session % 2 == 0
                };
                let is_asst_turn = if explicit_ua {
                    self.turns[ti].speaker.as_deref() == Some("assistant")
                } else {
                    self.turns[ti].pos_in_session % 2 == 1
                };
                if is_user_turn {
                    if first_person && !asks_assistant {
                        sc *= 1.65;
                    }
                } else if is_asst_turn {
                    if asks_assistant {
                        sc *= 1.20;
                    } else if first_person {
                        sc *= 0.40;
                    }
                }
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

        let q_tok_set: HashSet<TokenId> = tokenizer.encode_text(query).into_iter().collect();

        // Submodular primary-stem coverage greedy selection within exact token budget.
        let mut covered = vec![0u32; primary_terms.len() + concept_terms.len()];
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
                let approx_ex_len = if self.turns[ti].norm_text.len() >= cfg.max_excerpt_tokens * 6
                {
                    cfg.max_excerpt_tokens
                } else {
                    self.turns[ti]
                        .tokens(tokenizer)
                        .len()
                        .min(cfg.max_excerpt_tokens)
                        .max(1)
                };
                let extra = if hits.is_empty() {
                    approx_ex_len
                } else {
                    approx_ex_len + 1
                };
                if used_tokens + extra > cfg.budget_tokens {
                    continue;
                }

                let cov = matched_per_turn
                    .get(&ti)
                    .map(|mq| submodular_marginal_gain(&term_idfs, mq, &covered, cfg.coverage_gamma))
                    .unwrap_or(0.0);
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
            let turn_tokens = self.turns[ti].tokens(tokenizer);
            let excerpt = best_token_window(turn_tokens, &q_tok_set, cfg.max_excerpt_tokens);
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

    fn fuzzy_recover_oov(&self, q_stem: &str) -> Vec<(String, f64)> {
        if q_stem.len() < 3 || !q_stem.is_ascii() {
            return Vec::new();
        }
        let q_tris = char_trigrams(q_stem);
        let mut best: Vec<(String, f64)> = Vec::new();
        for cand in self.df.keys() {
            if cand.len() < 3 || !cand.is_ascii() {
                continue;
            }
            let sim = if (cand.starts_with(q_stem) || q_stem.starts_with(cand.as_str()))
                && cand.len().min(q_stem.len()) >= 3
                && cand.len().abs_diff(q_stem.len()) <= 5
            {
                0.85
            } else if q_stem.len() >= 4 && cand.len() >= 4 && cand.len().abs_diff(q_stem.len()) <= 3
            {
                let c_tris = char_trigrams(cand);
                let inter = q_tris.iter().filter(|t| c_tris.contains(*t)).count();
                let uni = q_tris.len() + c_tris.len() - inter;
                if uni == 0 {
                    0.0
                } else {
                    (inter as f64) / (uni as f64)
                }
            } else {
                0.0
            };
            if sim >= 0.45 {
                best.push((cand.clone(), sim));
            }
        }
        best.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
        best.truncate(2);
        best
    }
}

/// Parses relative date windows from a query given `qday` (days since Unix epoch).
/// Returns `(min_day, max_day, is_narrow)`.
fn parse_relative_date_window(query: &str, qday: Day) -> Option<(i64, i64, bool)> {
    let qd = qday as i64;
    let low = query.to_ascii_lowercase();
    let words: Vec<&str> = low
        .split(|c: char| !c.is_alphanumeric())
        .filter(|s| !s.is_empty())
        .collect();

    let parse_num = |w: &str| -> Option<i64> {
        if let Ok(n) = w.parse::<i64>() {
            return Some(n);
        }
        match w {
            "a" | "an" | "one" => Some(1),
            "two" | "couple" => Some(2),
            "three" | "few" => Some(3),
            "four" => Some(4),
            "five" => Some(5),
            "six" => Some(6),
            "seven" => Some(7),
            "eight" => Some(8),
            "nine" => Some(9),
            "ten" => Some(10),
            "two-week" => Some(2),
            _ => None,
        }
    };

    // Pattern: "<N> days ago" / "couple of days ago"
    for i in 0..words.len() {
        if words[i] == "ago" && i >= 2 {
            let unit = words[i - 1];
            let num_w = if i >= 3 && words[i - 2] == "of" {
                words[i - 3]
            } else {
                words[i - 2]
            };
            if let Some(n) = parse_num(num_w) {
                match unit {
                    "day" | "days" => {
                        let target = qd - n;
                        return Some((target - 2, target + 2, true));
                    }
                    "week" | "weeks" => {
                        let target = qd - n * 7;
                        return Some((target - 4, target + 4, true));
                    }
                    "month" | "months" => {
                        let target = qd - n * 30;
                        return Some((target - 10, target + 10, false));
                    }
                    _ => {}
                }
            }
        }
    }

    if low.contains("yesterday") {
        return Some((qd - 2, qd, true));
    }
    if low.contains("past two weeks") || low.contains("last two weeks") {
        return Some((qd - 16, qd, false));
    }
    if low.contains("last week") || low.contains("past week") {
        return Some((qd - 10, qd, false));
    }
    if low.contains("past month") || low.contains("last month") {
        return Some((qd - 35, qd, false));
    }
    if low.contains("past few months") {
        return Some((qd - 110, qd, false));
    }
    None
}

fn split_speaker(text: &str) -> (Option<String>, &str) {
    if let Some(rest) = text.strip_prefix('[') {
        if let Some(end) = rest.find(']') {
            if end > 0 && end <= 24 {
                let prefix = rest[..end].trim();
                if !prefix.is_empty()
                    && prefix
                        .chars()
                        .all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-' || c == ' ')
                    && prefix.split_whitespace().count() <= 2
                {
                    return (Some(prefix.to_ascii_lowercase()), rest[end + 1..].trim());
                }
            }
        }
    }
    if let Some(pos) = text.find(':') {
        if pos > 0 && pos <= 24 {
            let prefix = text[..pos].trim();
            if !prefix.is_empty()
                && prefix
                    .chars()
                    .all(|c| c.is_ascii_alphanumeric() || c == '_' || c == '-' || c == ' ')
                && prefix.split_whitespace().count() <= 2
            {
                return (Some(prefix.to_ascii_lowercase()), text[pos + 1..].trim());
            }
        }
    }
    (None, text)
}

fn asks_about_assistant(q: &str) -> bool {
    let low = q.to_ascii_lowercase();
    low.contains("did you ")
        || low.contains("have you ")
        || low.contains("you recommended")
        || low.contains("you suggested")
        || low.contains("you mentioned")
        || low.contains("you gave")
        || low.contains("you told")
        || low.contains("you listed")
        || low.contains("you shared")
        || low.contains("you provided")
        || low.contains("you wrote")
        || low.contains("you named")
        || low.contains("you made")
        || low.contains("our previous")
        || low.contains("your previous")
        || low.contains("assistant")
}

fn has_first_person(q: &str) -> bool {
    q.split(|c: char| !c.is_alphanumeric() && c != '\'')
        .any(|w| {
            matches!(
                w.to_ascii_lowercase().as_str(),
                "i" | "my" | "me" | "mine" | "myself" | "i'm" | "i've" | "i'd" | "i'll"
            )
        })
}

fn expand_abbreviation(st: &str) -> &'static [&'static str] {
    match st {
        "edu" => &["education"],
        "educ" | "educat" => &["edu"],
        "fam" => &["family"],
        "famili" => &["fam"],
        "pic" => &["picture", "photo"],
        "dr" => &["doctor"],
        "doc" | "doctor" => &["dr"],
        "gf" => &["girlfriend"],
        "girlfriend" => &["gf"],
        "bf" => &["boyfriend"],
        "boyfriend" => &["bf"],
        "mom" => &["mother"],
        "mother" => &["mom"],
        "dad" => &["father"],
        "father" => &["dad"],
        "bday" => &["birthday"],
        "birthday" => &["bday"],
        "uni" => &["university"],
        "vet" => &["veterinarian"],
        "tv" => &["television"],
        _ => &[],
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

fn month_name(m: u8) -> &'static str {
    match m {
        1 => "january",
        2 => "february",
        3 => "march",
        4 => "april",
        5 => "may",
        6 => "june",
        7 => "july",
        8 => "august",
        9 => "september",
        10 => "october",
        11 => "november",
        12 => "december",
        _ => "",
    }
}

fn is_temporal_query(q: &str) -> bool {
    let low = q.to_ascii_lowercase();
    low.contains("when ")
        || low.contains("what date")
        || low.contains("what year")
        || low.contains("what month")
        || low.contains("how long")
        || low.contains("how many days")
        || low.contains("how many weeks")
        || low.contains("how many months")
        || low.contains("how many years")
        || low.contains("before ")
        || low.contains("after ")
        || low.contains("first ")
        || low.contains("last ")
        || low.contains("order ")
        || low.contains("between ")
        || low.contains("ago")
        || low.contains("since ")
        || low.contains("recent")
        || low.contains("consecutive")
}

fn has_temporal_cue(text: &str) -> bool {
    let low = text.to_ascii_lowercase();
    low.contains("202")
        || low.contains("201")
        || low.contains("yesterday")
        || low.contains("last week")
        || low.contains("next week")
        || low.contains("last month")
        || low.contains("last year")
        || low.contains("weekend")
        || low.contains("ago")
        || low.contains("recently")
        || low.contains("january")
        || low.contains("february")
        || low.contains("march")
        || low.contains("april")
        || low.contains("june")
        || low.contains("july")
        || low.contains("august")
        || low.contains("september")
        || low.contains("october")
        || low.contains("november")
        || low.contains("december")
        || text.contains("May ")
}


// ============================================================================
// U1: Zero-Copy Binary Persistence (.bmem) & MappedMemoryPack
// ============================================================================

const BMEM_MAGIC: [u8; 8] = *b"BMEM\x00\x02\x00\x00";
const BMEM_HEADER_LEN: usize = 40;

fn bmem_fnv1a(bytes: &[u8]) -> u64 {
    let mut h: u64 = 0xcbf2_9ce4_8422_2325;
    for &b in bytes {
        h ^= b as u64;
        h = h.wrapping_mul(0x0100_0000_01b3);
    }
    h
}

fn put_varint(out: &mut Vec<u8>, mut v: u64) {
    while v >= 0x80 {
        out.push(((v as u8) & 0x7f) | 0x80);
        v >>= 7;
    }
    out.push(v as u8);
}

fn get_varint(buf: &[u8], pos: &mut usize) -> std::io::Result<u64> {
    let mut val = 0u64;
    let mut shift = 0u32;
    loop {
        if *pos >= buf.len() || shift >= 64 {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "truncated or malformed varint in .bmem",
            ));
        }
        let b = buf[*pos];
        *pos += 1;
        val |= ((b & 0x7f) as u64) << shift;
        if (b & 0x80) == 0 {
            return Ok(val);
        }
        shift += 7;
    }
}

fn put_str(out: &mut Vec<u8>, s: &str) {
    put_varint(out, s.len() as u64);
    out.extend_from_slice(s.as_bytes());
}

fn get_str<'a>(buf: &'a [u8], pos: &mut usize) -> std::io::Result<&'a str> {
    let len = get_varint(buf, pos)? as usize;
    if *pos + len > buf.len() {
        return Err(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "truncated string in .bmem",
        ));
    }
    let slice = &buf[*pos..*pos + len];
    *pos += len;
    std::str::from_utf8(slice)
        .map_err(|_| std::io::Error::new(std::io::ErrorKind::InvalidData, "invalid UTF-8 in .bmem"))
}

impl MemoryIndex {
    /// Serialize the entire `MemoryIndex` (turns, delta-Varint stem postings,
    /// session CSR, and optional caller lexicon) into a checksummed binary blob (U1).
    pub fn to_bytes(&self) -> Vec<u8> {
        let mut payload = Vec::new();
        // 1. Turns section
        put_varint(&mut payload, self.turns.len() as u64);
        for t in &self.turns {
            payload.extend_from_slice(&t.day.to_le_bytes());
            put_str(&mut payload, &t.session_id);
            put_str(&mut payload, &t.turn_id);
            put_str(&mut payload, &t.norm_text);
            put_varint(&mut payload, t.pos_in_session as u64);
            payload.push(u8::from(t.has_temporal_cue));
        }

        // 2. Sorted stem dictionary + delta-Varint (turn_idx, tf) postings
        let mut stems: Vec<&String> = self.postings.keys().collect();
        stems.sort();
        let postings_section_offset = payload.len() as u64;
        let mut stem_entry_offsets: Vec<u64> = Vec::with_capacity(stems.len());
        put_varint(&mut payload, stems.len() as u64);
        for stem in &stems {
            stem_entry_offsets.push(payload.len() as u64);
            put_str(&mut payload, stem);
            let list = &self.postings[*stem];
            put_varint(&mut payload, list.len() as u64);
            let mut prev = 0usize;
            for &idx in list {
                let delta = idx.saturating_sub(prev);
                put_varint(&mut payload, delta as u64);
                let tf = self.turns[idx].stem_tf.get(*stem).copied().unwrap_or(1);
                put_varint(&mut payload, tf as u64);
                prev = idx;
            }
        }

        // 3. Optional caller-injected lexicon aliases
        let mut alias_keys: Vec<&String> = self.lexicon.keys().collect();
        alias_keys.sort();
        put_varint(&mut payload, alias_keys.len() as u64);
        for k in alias_keys {
            put_str(&mut payload, k);
            let exps = &self.lexicon[k];
            put_varint(&mut payload, exps.len() as u64);
            for e in exps {
                put_str(&mut payload, e);
            }
        }

        // 4. Fixed-width sorted stem offset directory for O(log V) binary search
        let stem_dir_offset = payload.len() as u64;
        for off in &stem_entry_offsets {
            payload.extend_from_slice(&off.to_le_bytes());
        }

        // Assemble 40-byte header + payload
        let checksum = bmem_fnv1a(&payload);
        let mut out = Vec::with_capacity(BMEM_HEADER_LEN + payload.len());
        out.extend_from_slice(&BMEM_MAGIC);
        out.extend_from_slice(&(self.turns.len() as u32).to_le_bytes());
        out.extend_from_slice(&(stems.len() as u32).to_le_bytes());
        out.extend_from_slice(&postings_section_offset.to_le_bytes());
        out.extend_from_slice(&stem_dir_offset.to_le_bytes());
        out.extend_from_slice(&checksum.to_le_bytes());
        out.extend_from_slice(&payload);
        out
    }

    /// Save this `MemoryIndex` to a `.bmem` file on disk.
    pub fn save_to_path(&self, path: &std::path::Path) -> std::io::Result<usize> {
        let bytes = self.to_bytes();
        std::fs::write(path, &bytes)?;
        Ok(bytes.len())
    }

    /// Load a `MemoryIndex` from `.bmem` bytes, verifying magic and FNV-1a checksum.
    pub fn from_bytes<T: Tokenizer>(bytes: &[u8], tokenizer: &T) -> std::io::Result<Self> {
        if bytes.len() < BMEM_HEADER_LEN || bytes[..8] != BMEM_MAGIC {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "invalid .bmem magic or truncated header",
            ));
        }
        let expected_crc = u64::from_le_bytes(bytes[32..40].try_into().unwrap());
        let payload = &bytes[BMEM_HEADER_LEN..];
        if bmem_fnv1a(payload) != expected_crc {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                ".bmem checksum mismatch",
            ));
        }

        let mut pos = 0usize;
        let num_turns = get_varint(payload, &mut pos)? as usize;
        let mut idx = MemoryIndex::new();
        for _ in 0..num_turns {
            if pos + 8 > payload.len() {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::InvalidData,
                    "truncated turn day in .bmem",
                ));
            }
            let day = i64::from_le_bytes(payload[pos..pos + 8].try_into().unwrap());
            pos += 8;
            let session_id = get_str(payload, &mut pos)?.to_string();
            let turn_id = get_str(payload, &mut pos)?.to_string();
            let norm_text = get_str(payload, &mut pos)?.to_string();
            let _pos_in_session = get_varint(payload, &mut pos)?;
            if pos >= payload.len() {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::InvalidData,
                    "truncated temporal flag in .bmem",
                ));
            }
            pos += 1;
            idx.add_turn(tokenizer, &session_id, &turn_id, day, &norm_text);
        }

        // Skip postings section (rebuilt identically by add_turn) and read lexicon
        let num_stems = get_varint(payload, &mut pos)? as usize;
        for _ in 0..num_stems {
            let _stem = get_str(payload, &mut pos)?;
            let count = get_varint(payload, &mut pos)? as usize;
            for _ in 0..count {
                let _delta = get_varint(payload, &mut pos)?;
                let _tf = get_varint(payload, &mut pos)?;
            }
        }
        let num_aliases = get_varint(payload, &mut pos)? as usize;
        for _ in 0..num_aliases {
            let k = get_str(payload, &mut pos)?;
            let n_exp = get_varint(payload, &mut pos)? as usize;
            let mut exps = Vec::with_capacity(n_exp);
            for _ in 0..n_exp {
                exps.push(get_str(payload, &mut pos)?);
            }
            idx.add_alias(k, &exps);
        }
        Ok(idx)
    }

    /// Load a `MemoryIndex` from a `.bmem` file on disk.
    pub fn load_from_path<T: Tokenizer>(
        path: &std::path::Path,
        tokenizer: &T,
    ) -> std::io::Result<Self> {
        let bytes = std::fs::read(path)?;
        Self::from_bytes(&bytes, tokenizer)
    }
}

/// Lightweight zero-copy reader over a `.bmem` file that inspects turns and runs
/// BM25 stem search directly over the delta-Varint postings section without
/// reconstructing the full in-memory `MemoryIndex` (U1).
pub struct MappedMemoryPack {
    bytes: Vec<u8>,
    num_turns: usize,
    num_stems: usize,
    stem_dir_offset: usize,
    turn_offsets: Vec<usize>,
}

impl MappedMemoryPack {
    pub fn open(path: &std::path::Path) -> std::io::Result<Self> {
        let bytes = std::fs::read(path)?;
        Self::from_bytes(bytes)
    }

    pub fn from_bytes(bytes: Vec<u8>) -> std::io::Result<Self> {
        if bytes.len() < BMEM_HEADER_LEN || bytes[..8] != BMEM_MAGIC {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "invalid .bmem magic",
            ));
        }
        let num_turns = u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize;
        let num_stems = u32::from_le_bytes(bytes[12..16].try_into().unwrap()) as usize;
        let raw_stem_off = u64::from_le_bytes(bytes[24..32].try_into().unwrap());
        let stem_dir_offset = usize::try_from(raw_stem_off)
            .ok()
            .and_then(|off| BMEM_HEADER_LEN.checked_add(off))
            .filter(|&end| end <= bytes.len())
            .ok_or_else(|| {
                std::io::Error::new(
                    std::io::ErrorKind::InvalidData,
                    "out-of-bounds stem directory offset in .bmem",
                )
            })?;
        let expected_crc = u64::from_le_bytes(bytes[32..40].try_into().unwrap());
        if bmem_fnv1a(&bytes[BMEM_HEADER_LEN..]) != expected_crc {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                ".bmem checksum mismatch",
            ));
        }

        let n_hint = num_turns.min(bytes.len() / 12);
        let mut turn_offsets = Vec::with_capacity(n_hint);
        let mut pos = BMEM_HEADER_LEN;
        let n = get_varint(&bytes, &mut pos)? as usize;
        for _ in 0..n {
            let Some(after_day) = pos.checked_add(8) else {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::InvalidData,
                    "overflow reading turn day in .bmem",
                ));
            };
            if after_day > bytes.len() {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::InvalidData,
                    "truncated turn day in .bmem",
                ));
            }
            turn_offsets.push(pos);
            pos = after_day;
            let _ = get_str(&bytes, &mut pos)?; // session
            let _ = get_str(&bytes, &mut pos)?; // turn_id
            let _ = get_str(&bytes, &mut pos)?; // norm_text
            let _ = get_varint(&bytes, &mut pos)?; // pos_in_session
            if pos >= bytes.len() {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::InvalidData,
                    "truncated temporal flag in .bmem",
                ));
            }
            pos += 1; // has_temporal_cue
        }

        Ok(Self {
            bytes,
            num_turns,
            num_stems,
            stem_dir_offset,
            turn_offsets,
        })
    }

    /// O(log V) binary search in the sorted stem offset directory; returns the byte
    /// offset right after the matched stem string (pointing at `df` varint).
    fn lookup_stem_postings_offset(&self, target: &str) -> Option<usize> {
        if self.num_stems == 0 {
            return None;
        }
        let mut lo = 0usize;
        let mut hi = self.num_stems;
        while lo < hi {
            let mid = lo + (hi - lo) / 2;
            let dir_pos = mid.checked_mul(8).and_then(|m| self.stem_dir_offset.checked_add(m))?;
            if dir_pos.checked_add(8).map_or(true, |e| e > self.bytes.len()) {
                return None;
            }
            let raw_rel = u64::from_le_bytes(self.bytes[dir_pos..dir_pos + 8].try_into().ok()?);
            let rel_off = usize::try_from(raw_rel).ok()?;
            let mut entry_pos = BMEM_HEADER_LEN.checked_add(rel_off)?;
            let stem = get_str(&self.bytes, &mut entry_pos).ok()?;
            match stem.cmp(target) {
                std::cmp::Ordering::Equal => return Some(entry_pos),
                std::cmp::Ordering::Less => lo = mid + 1,
                std::cmp::Ordering::Greater => hi = mid,
            }
        }
        None
    }

    pub fn num_turns(&self) -> usize {
        self.num_turns
    }

    pub fn num_stems(&self) -> usize {
        self.num_stems
    }

    /// Read `(day, session_id, turn_id, norm_text)` for turn `idx` with zero heap allocation.
    pub fn turn_view(&self, idx: usize) -> Option<(Day, &str, &str, &str)> {
        let mut pos = *self.turn_offsets.get(idx)?;
        let day = i64::from_le_bytes(self.bytes[pos..pos + 8].try_into().ok()?);
        pos += 8;
        let sid = get_str(&self.bytes, &mut pos).ok()?;
        let tid = get_str(&self.bytes, &mut pos).ok()?;
        let txt = get_str(&self.bytes, &mut pos).ok()?;
        Some((day, sid, tid, txt))
    }

    /// Run fast BM25 search directly over the Varint-encoded postings section on disk/bytes.
    pub fn search_bm25(&self, query: &str, top_k: usize) -> Vec<(usize, f64)> {
        if self.num_turns == 0 || top_k == 0 {
            return Vec::new();
        }
        let q_stems: HashSet<String> = content_stems(query).into_iter().collect();
        if q_stems.is_empty() {
            return Vec::new();
        }

        let mut scores: HashMap<usize, f64> = HashMap::new();
        let n_f = self.num_turns as f64;
        for q_stem in &q_stems {
            let Some(mut pos) = self.lookup_stem_postings_offset(q_stem) else {
                continue;
            };
            let Ok(df) = get_varint(&self.bytes, &mut pos) else {
                continue;
            };
            let idf = ((n_f - df as f64 + 0.5) / (df as f64 + 0.5) + 1.0).ln();
            let mut doc = 0usize;
            for _ in 0..df {
                let Ok(delta) = get_varint(&self.bytes, &mut pos) else {
                    break;
                };
                let Ok(tf) = get_varint(&self.bytes, &mut pos) else {
                    break;
                };
                doc += delta as usize;
                let s = bm25_term_score(tf as f64, 12.0, 12.0, idf, 1.2, 0.5);
                *scores.entry(doc).or_insert(0.0) += s;
            }
        }
        let mut ranked: Vec<(usize, f64)> = scores.into_iter().collect();
        ranked.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal));
        ranked.truncate(top_k);
        ranked
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tokenizer::O200kTokenizer;

    #[test]
    fn stemmer_unifies_silent_e_and_doubled_consonants() {
        assert_eq!(light_stem("bike"), light_stem("bikes"));
        assert_eq!(light_stem("bike"), light_stem("biking"));
        assert_eq!(light_stem("bake"), light_stem("baking"));
        assert_eq!(light_stem("movie"), light_stem("movies"));
        assert_eq!(light_stem("jog"), light_stem("jogging"));
        assert_eq!(light_stem("wedding"), light_stem("weddings"));
        assert_eq!(light_stem("broke"), light_stem("broken"));
        assert_eq!(light_stem("volunteer"), light_stem("volunteering"));
        assert_eq!(light_stem("order"), light_stem("ordering"));
    }

    #[test]
    fn memory_index_packs_within_exact_budget_and_recalls_multihop() {
        let tok = O200kTokenizer::try_new().expect("o200k");
        let mut idx = MemoryIndex::new();
        idx.add_turn(
            &tok,
            "D1",
            "D1:1",
            19500,
            "Caroline: I painted a sunrise over the lake yesterday.",
        );
        idx.add_turn(
            &tok,
            "D1",
            "D1:2",
            19500,
            "Mel: That sounds relaxing! Did you use watercolors?",
        );
        idx.add_turn(
            &tok,
            "D2",
            "D2:1",
            19510,
            "Mel: I adopted a rescue puppy named Biscuit last week.",
        );
        idx.add_turn(
            &tok,
            "D3",
            "D3:1",
            19520,
            "Caroline: The weather is nice today.",
        );

        let cfg = MemoryConfig {
            budget_tokens: 60,
            max_excerpt_tokens: 10,
            ..MemoryConfig::default()
        };
        let pack = idx.retrieve_and_pack(
            &tok,
            "What did Caroline paint and what pet did Mel adopt?",
            &cfg,
        );
        assert!(pack.total_tokens <= 60);
        let tids: HashSet<&str> = pack.hits.iter().map(|h| h.turn_id.as_str()).collect();
        assert!(tids.contains("D1:1"), "expected painting turn, got {tids:?}");
        assert!(tids.contains("D2:1"), "expected puppy turn, got {tids:?}");
    }

    #[test]
    fn memory_index_supports_japanese_cjk_bigrams() {
        let tok = O200kTokenizer::new();
        let mut idx = MemoryIndex::new();
        idx.add_turn(&tok, "s1", "t1", 19800, "田中: 来週の火曜日に名古屋駅で打ち合わせします。");
        idx.add_turn(&tok, "s1", "t2", 19800, "佐藤: 了解です、資料を準備しておきます。");
        idx.add_turn(&tok, "s2", "t3", 19805, "田中: 新しいサーバーのメモリは64GBにしました。");

        let cfg = MemoryConfig::default();
        let pack = idx.retrieve_and_pack(&tok, "名古屋駅での打ち合わせはいつ？", &cfg);
        assert!(!pack.hits.is_empty());
        assert_eq!(pack.hits[0].turn_id, "t1");
        assert!(pack.total_tokens <= cfg.budget_tokens);
    }

    #[test]
    fn memory_index_optional_caller_lexicon_expands_without_defaults() {
        let tok = O200kTokenizer::new();
        let mut idx = MemoryIndex::new();
        idx.add_turn(&tok, "s1", "t1", 19800, "Alice: I spent the weekend making ceramic pottery.");
        idx.add_turn(&tok, "s2", "t2", 19802, "Bob: The weather was sunny yesterday.");

        let cfg = MemoryConfig::default();
        // Default index has an empty lexicon (zero hardcoded domain thesaurus).
        let pack_default = idx.retrieve_and_pack(&tok, "What hobby does Alice enjoy?", &cfg);
        assert!(pack_default.hits.iter().all(|h| h.turn_id != "t1" || h.score < 1.0));

        // Opt-in caller-injected domain alias resolves the semantic gap cleanly.
        idx.add_alias("hobby", &["pottery", "hiking"]);
        let pack_lex = idx.retrieve_and_pack(&tok, "What hobby does Alice enjoy?", &cfg);
        assert!(!pack_lex.hits.is_empty());
        assert_eq!(pack_lex.hits[0].turn_id, "t1");
    }

    #[test]
    fn u1_memory_index_bmem_persistence_and_mapped_search() {
        let tok = O200kTokenizer::new();
        let mut idx = MemoryIndex::new();
        idx.add_turn(&tok, "s1", "t1", 19800, "Alice: I bought a red gravel bicycle in Kyoto.");
        idx.add_turn(&tok, "s2", "t2", 19805, "Bob: The Tokyo train schedule changed on Monday.");
        idx.add_alias("bike", &["bicycle"]);

        let dir = std::env::temp_dir().join(format!("babelea_u1_{}", std::process::id()));
        let _ = std::fs::create_dir_all(&dir);
        let path = dir.join("mem.bmem");

        let written = idx.save_to_path(&path).unwrap();
        assert!(written > 32);

        // 1. Full round-trip restore including caller-injected alias
        let restored = MemoryIndex::load_from_path(&path, &tok).unwrap();
        assert_eq!(restored.len(), 2);
        let pack = restored.retrieve_and_pack(&tok, "Where did Alice buy her bike?", &MemoryConfig::default());
        assert!(!pack.hits.is_empty());
        assert_eq!(pack.hits[0].turn_id, "t1");

        // 2. Direct zero-copy MappedMemoryPack BM25 search
        let mapped = MappedMemoryPack::open(&path).unwrap();
        assert_eq!(mapped.num_turns(), 2);
        let hits = mapped.search_bm25("Kyoto gravel bicycle", 2);
        assert!(!hits.is_empty());
        let (_, _, tid, txt) = mapped.turn_view(hits[0].0).unwrap();
        assert_eq!(tid, "t1");
        assert!(txt.contains("Kyoto"));

        let _ = std::fs::remove_dir_all(&dir);
    }
}

