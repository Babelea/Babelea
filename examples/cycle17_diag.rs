//! Cycle 17 pack-level diagnosis (HotpotQA corpus): title-prefix
//! redundancy variants, word-channel / hybrid candidate ranking,
//! and prose-regime knobs (anchor weight, bridge discount, floor
//! ratio, gain alpha), measured in one ingest, no reader calls.
//! Each condition exports pack_texts like hotpot_export so the
//! same coverage scorer applies.
//!
//! Usage: `cargo run --release --example cycle17_diag --
//! <corpus.tsv> <questions.tsv> <out.jsonl>`

use babelea::atomize::SentenceAtomizer;
use babelea::fact::FactId;
use babelea::index::Index;
use babelea::ingest::ingest_with_title;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{
    candidates_for_query, expand_bridge_scored, folded_word_tokens, query_anchors,
    retrieve_with_anchors, score, BRIDGE_DISCOUNT,
};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::{HashMap, HashSet};

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    for c in s.chars() {
        match c {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

fn sort_truncate(mut v: Vec<(FactId, f64)>, k: usize) -> Vec<(FactId, f64)> {
    v.retain(|(_, s)| *s > 0.0);
    v.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then(a.0.cmp(&b.0))
    });
    v.truncate(k);
    v
}

/// Bridge-path scores for every fact reachable in one entity hop
/// from the seeds, seeds included (production
/// `expand_bridge_scored` excludes seeds).
fn bridge_scores_all(store: &Store, seeds: &[(FactId, f64)]) -> HashMap<FactId, f64> {
    let mut degree: HashMap<&str, usize> = HashMap::new();
    let mut by_surface: HashMap<&str, Vec<FactId>> = HashMap::new();
    let mut n_active = 0usize;
    for f in store.active_facts() {
        n_active += 1;
        let mut seen = HashSet::new();
        for e in &f.entities {
            if seen.insert(e.surface.as_str()) {
                *degree.entry(e.surface.as_str()).or_insert(0) += 1;
                by_surface.entry(e.surface.as_str()).or_default().push(f.id);
            }
        }
    }
    let log_n = (n_active as f64).log2();
    let mut best: HashMap<FactId, f64> = HashMap::new();
    for (seed_id, seed_score) in seeds {
        let Some(seed) = store.get(*seed_id) else { continue };
        let mut seen = HashSet::new();
        for e in &seed.entities {
            if !seen.insert(e.surface.as_str()) {
                continue;
            }
            let deg = degree.get(e.surface.as_str()).copied().unwrap_or(0);
            if deg == 0 {
                continue;
            }
            let specificity =
                ((n_active as f64 / deg as f64).log2() / log_n).clamp(0.0, 1.0);
            let bs = seed_score * BRIDGE_DISCOUNT * specificity;
            if bs <= 0.0 {
                continue;
            }
            if let Some(ids) = by_surface.get(e.surface.as_str()) {
                for id in ids {
                    if id == seed_id {
                        continue;
                    }
                    let entry = best.entry(*id).or_insert(0.0);
                    if bs > *entry {
                        *entry = bs;
                    }
                }
            }
        }
    }
    best
}

/// Seeds + bridge expansion + bridge-max, with the bridge-path
/// scores scaled by `bridge_scale` (1.0 = production).
fn with_bridge_scaled(
    store: &Store,
    seeds: Vec<(FactId, f64)>,
    bridge_scale: f64,
) -> Vec<(FactId, f64)> {
    let paths = bridge_scores_all(store, &seeds);
    let seed_ids: HashSet<FactId> = seeds.iter().map(|(i, _)| *i).collect();
    let mut out: Vec<(FactId, f64)> = seeds
        .iter()
        .map(|(fid, s)| {
            (
                *fid,
                s.max(paths.get(fid).copied().unwrap_or(0.0) * bridge_scale),
            )
        })
        .collect();
    if (bridge_scale - 1.0).abs() < f64::EPSILON {
        out.extend(expand_bridge_scored(store, &seeds));
    } else {
        out.extend(
            paths
                .iter()
                .filter(|(fid, _)| !seed_ids.contains(fid))
                .map(|(fid, s)| (*fid, *s * bridge_scale)),
        );
    }
    out
}

fn build_store(tok: &O200kTokenizer, corpus: &str) -> (Store, Index) {
    let mut store = Store::new();
    let mut index = Index::new();
    for line in corpus.lines() {
        let Some((title, text)) = line.split_once('\t') else { continue };
        ingest_with_title(
            &mut store, &mut index, &SentenceAtomizer, tok, text, title, title, 20_000,
        );
    }
    (store, index)
}

fn word_toks(s: &str) -> Vec<String> {
    s.to_lowercase()
        .split(|c: char| !c.is_alphanumeric())
        .filter(|w| !w.is_empty())
        .map(|w| w.to_string())
        .collect()
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let corpus = std::fs::read_to_string(&args[0]).unwrap();
    let questions = std::fs::read_to_string(&args[1]).unwrap();
    let (store, index) = build_store(&tok, &corpus);

    // Title-redundancy variant stores: title cleared where the
    // statement already names it (full substring / all words).
    let mut store_skip_full = build_store(&tok, &corpus).0;
    let mut store_skip_words = build_store(&tok, &corpus).0;
    for (st, mode) in [
        (&mut store_skip_full, "full"),
        (&mut store_skip_words, "words"),
    ] {
        let ids: Vec<FactId> = st.active_facts().map(|f| f.id).collect();
        let mut cleared = 0usize;
        for id in ids {
            let (title, text) = {
                let f = st.get(id).unwrap();
                (
                    f.source.title.clone().unwrap_or_default(),
                    tok.decode(&f.block.tokens).to_lowercase(),
                )
            };
            let redundant = if mode == "full" {
                text.contains(&title.to_lowercase())
            } else {
                let words: HashSet<String> = word_toks(&text).into_iter().collect();
                word_toks(&title).iter().all(|w| words.contains(w))
            };
            if redundant {
                st.fact_mut(id).unwrap().source.title = None;
                cleared += 1;
            }
        }
        eprintln!("title-skip-{mode}: cleared {cleared} titles");
    }

    // Word channel statistics: distinct-word surprisal and BM25
    // over title+statement words, and statement-only words.
    let active: Vec<_> = store.active_facts().collect();
    let fact_words_title: HashMap<FactId, Vec<String>> = active
        .iter()
        .map(|f| {
            (
                f.id,
                word_toks(&format!(
                    "{}: {}",
                    f.source.title.as_deref().unwrap_or(""),
                    tok.decode(&f.block.tokens)
                )),
            )
        })
        .collect();
    let fact_words_stmt: HashMap<FactId, Vec<String>> = active
        .iter()
        .map(|f| (f.id, word_toks(&tok.decode(&f.block.tokens))))
        .collect();
    let df_of = |fw: &HashMap<FactId, Vec<String>>| -> HashMap<String, usize> {
        let mut df: HashMap<String, usize> = HashMap::new();
        for ws in fw.values() {
            for w in ws.iter().collect::<HashSet<_>>() {
                *df.entry(w.clone()).or_insert(0) += 1;
            }
        }
        df
    };
    let df_title = df_of(&fact_words_title);
    let df_stmt = df_of(&fact_words_stmt);
    let n_docs = fact_words_title.len() as f64;
    let avg_dl =
        fact_words_title.values().map(|w| w.len()).sum::<usize>() as f64 / n_docs;

    let cfg250 = PackConfig {
        budget_tokens: 250,
        ..PackConfig::default()
    };
    let cfg500 = PackConfig {
        budget_tokens: 500,
        ..PackConfig::default()
    };
    let cfg250_notitle = PackConfig {
        serialize_fact_titles: false,
        ..cfg250
    };

    let mut out = String::new();
    for line in questions.lines() {
        let fields: Vec<&str> = line.splitn(4, '\t').collect();
        if fields.len() < 4 {
            continue;
        }
        let (id, qtype, answer, question) = (fields[0], fields[1], fields[2], fields[3]);
        let qt_plain = tok.encode_text(question);
        let mut qt = qt_plain.clone();
        for t in folded_word_tokens(&tok, question) {
            if !qt.contains(&t) {
                qt.push(t);
            }
        }
        let anchors = query_anchors(&tok, question);
        let (cand_base, _) = candidates_for_query(&store, &index, &tok, question, &[], 64);
        let (cand_k128, _) = candidates_for_query(&store, &index, &tok, question, &[], 128);
        let pool = retrieve_with_anchors(&index, &store, &qt, &anchors, 256);
        let seeds64: Vec<(FactId, f64)> = pool.iter().take(64).copied().collect();

        // Word-channel scores over all facts.
        let qw: HashSet<String> = word_toks(question).into_iter().collect();
        let word_scores = |fw: &HashMap<FactId, Vec<String>>,
                           df: &HashMap<String, usize>,
                           bm25: bool|
         -> Vec<(FactId, f64)> {
            let scored: Vec<(FactId, f64)> = fw
                .iter()
                .map(|(fid, ws)| {
                    let mut s = 0.0;
                    if bm25 {
                        let mut tf: HashMap<&str, usize> = HashMap::new();
                        for w in ws {
                            *tf.entry(w.as_str()).or_insert(0) += 1;
                        }
                        for w in &qw {
                            if let Some(&c) = tf.get(w.as_str()) {
                                let n = *df.get(w).unwrap_or(&0) as f64;
                                let idf = (1.0 + (n_docs - n + 0.5) / (n + 0.5)).ln();
                                let dl = ws.len() as f64;
                                s += idf * (c as f64 * 2.5)
                                    / (c as f64 + 1.5 * (0.25 + 0.75 * dl / avg_dl));
                            }
                        }
                    } else {
                        for w in ws.iter().collect::<HashSet<_>>() {
                            if qw.contains(w) {
                                let n = *df.get(w).unwrap_or(&1) as f64;
                                s += (n_docs / n).log2();
                            }
                        }
                    }
                    (*fid, s)
                })
                .collect();
            sort_truncate(scored, 256)
        };
        let word_title = word_scores(&fact_words_title, &df_title, false);
        let word_stmt = word_scores(&fact_words_stmt, &df_stmt, false);
        let word_bm25 = word_scores(&fact_words_title, &df_title, true);

        // Hybrid fusions over the union pool, channels normalised
        // by their top score, rescaled to the BPE top.
        let bpe_top = pool.first().map(|(_, s)| *s).unwrap_or(1.0).max(1e-9);
        let hybrid = |word: &[(FactId, f64)], mode: &str, w: f64| -> Vec<(FactId, f64)> {
            let bpe_map: HashMap<FactId, f64> = pool.iter().copied().collect();
            let word_map: HashMap<FactId, f64> = word.iter().copied().collect();
            let word_top = word.first().map(|(_, s)| *s).unwrap_or(1.0).max(1e-9);
            let bpe_rank: HashMap<FactId, usize> =
                pool.iter().enumerate().map(|(i, (f, _))| (*f, i)).collect();
            let word_rank: HashMap<FactId, usize> =
                word.iter().enumerate().map(|(i, (f, _))| (*f, i)).collect();
            let mut ids: HashSet<FactId> = bpe_map.keys().copied().collect();
            ids.extend(word_map.keys().copied());
            let scored: Vec<(FactId, f64)> = ids
                .into_iter()
                .map(|fid| {
                    let b = bpe_map.get(&fid).copied().unwrap_or(0.0) / bpe_top;
                    let wd = word_map.get(&fid).copied().unwrap_or(0.0) / word_top;
                    let s = match mode {
                        "max" => b.max(w * wd),
                        "sum" => b + w * wd,
                        "rrf" => {
                            let rb = bpe_rank.get(&fid).map(|r| 1.0 / (60.0 + *r as f64)).unwrap_or(0.0);
                            let rw = word_rank.get(&fid).map(|r| 1.0 / (60.0 + *r as f64)).unwrap_or(0.0);
                            (rb + w * rw) * 61.0
                        }
                        _ => b,
                    };
                    (fid, s * bpe_top)
                })
                .collect();
            with_bridge_scaled(&store, sort_truncate(scored, 64), 1.0)
        };

        // Anchor-weight rescoring (approximate: bonus scaled).
        let anchor_variant = |w: f64| -> Vec<(FactId, f64)> {
            let rescored: Vec<(FactId, f64)> = pool
                .iter()
                .map(|(fid, anchored)| {
                    let plain = score(&index, store.get(*fid).unwrap(), &qt);
                    let bonus = anchored - plain;
                    (*fid, plain + bonus * (w - 1.0) / 2.0)
                })
                .collect();
            with_bridge_scaled(&store, sort_truncate(rescored, 64), 1.0)
        };

        let word_only = with_bridge_scaled(
            &store,
            word_title
                .iter()
                .take(64)
                .map(|(fid, s)| (*fid, s / word_title[0].1 * bpe_top))
                .collect(),
            1.0,
        );

        type Cond = (String, Vec<(FactId, f64)>, PackConfig, u8);
        // store selector: 0 = base, 1 = skip-full, 2 = skip-words
        let mut conds: Vec<Cond> = vec![
            ("base250".into(), cand_base.clone(), cfg250, 0),
            ("base500".into(), cand_base.clone(), cfg500, 0),
            ("base250-notitle".into(), cand_base.clone(), cfg250_notitle, 0),
            ("skipfull250".into(), cand_base.clone(), cfg250, 1),
            ("skipfull500".into(), cand_base.clone(), cfg500, 1),
            ("skipwords250".into(), cand_base.clone(), cfg250, 2),
            ("skipwords500".into(), cand_base.clone(), cfg500, 2),
            ("k128-250".into(), cand_k128.clone(), cfg250, 0),
            ("word-only250".into(), word_only, cfg250, 0),
        ];
        for (name, word) in [
            ("wt", &word_title),
            ("ws", &word_stmt),
            ("wb", &word_bm25),
        ] {
            for (mode, w) in [
                ("max", 0.5),
                ("max", 0.75),
                ("max", 1.0),
                ("max", 1.25),
                ("sum", 0.25),
                ("sum", 0.5),
                ("sum", 1.0),
                ("rrf", 1.0),
            ] {
                conds.push((
                    format!("hyb-{name}-{mode}{w}-250"),
                    hybrid(word, mode, w),
                    cfg250,
                    0,
                ));
            }
            conds.push((
                format!("hyb-{name}-max1-500"),
                hybrid(word, "max", 1.0),
                cfg500,
                0,
            ));
            conds.push((
                format!("hyb-{name}-max1-250-notitle"),
                hybrid(word, "max", 1.0),
                cfg250_notitle,
                0,
            ));
        }
        for w in [1.0, 1.5, 2.0, 2.5] {
            conds.push((format!("anchor{w}-250"), anchor_variant(w), cfg250, 0));
            conds.push((
                format!("anchor{w}-250-notitle"),
                anchor_variant(w),
                cfg250_notitle,
                0,
            ));
        }
        for s in [1.25, 1.5] {
            conds.push((
                format!("bridge{s}-250"),
                with_bridge_scaled(&store, seeds64.clone(), s),
                cfg250,
                0,
            ));
        }
        for r in [0.0, 0.25, 0.30, 0.40] {
            conds.push((
                format!("floor{r}-250"),
                cand_base.clone(),
                PackConfig {
                    prose_floor_ratio: r,
                    ..cfg250
                },
                0,
            ));
        }
        for a in [0.0, 0.5, 1.0] {
            conds.push((
                format!("alpha{a}-250"),
                cand_base.clone(),
                PackConfig {
                    gain_length_exponent: a,
                    ..cfg250
                },
                0,
            ));
        }

        // Combinations: anchor reduction x hybrid x title-skip.
        let anchor_pool = |w: f64| -> Vec<(FactId, f64)> {
            pool.iter()
                .map(|(fid, anchored)| {
                    let plain = score(&index, store.get(*fid).unwrap(), &qt);
                    (*fid, plain + (anchored - plain) * (w - 1.0) / 2.0)
                })
                .collect()
        };
        let hybrid_from = |bpe_pool: &[(FactId, f64)], word: &[(FactId, f64)], w: f64| -> Vec<(FactId, f64)> {
            let bpe_map: HashMap<FactId, f64> = bpe_pool.iter().copied().collect();
            let word_map: HashMap<FactId, f64> = word.iter().copied().collect();
            let bt = bpe_pool.iter().map(|(_, s)| *s).fold(0.0f64, f64::max).max(1e-9);
            let wt = word.first().map(|(_, s)| *s).unwrap_or(1.0).max(1e-9);
            let mut ids: HashSet<FactId> = bpe_map.keys().copied().collect();
            ids.extend(word_map.keys().copied());
            let scored: Vec<(FactId, f64)> = ids
                .into_iter()
                .map(|fid| {
                    let b = bpe_map.get(&fid).copied().unwrap_or(0.0) / bt;
                    let wd = word_map.get(&fid).copied().unwrap_or(0.0) / wt;
                    (fid, b.max(w * wd) * bt)
                })
                .collect();
            with_bridge_scaled(&store, sort_truncate(scored, 64), 1.0)
        };
        for w in [1.25, 1.5, 1.75] {
            conds.push((format!("anchor{w}-500"), anchor_variant(w), cfg500, 0));
            conds.push((format!("anchor{w}-skipwords250"), anchor_variant(w), cfg250, 2));
            conds.push((format!("anchor{w}-skipwords500"), anchor_variant(w), cfg500, 2));
            conds.push((
                format!("anchor{w}-hybwt250"),
                hybrid_from(&anchor_pool(w), &word_title, 1.0),
                cfg250,
                0,
            ));
            conds.push((
                format!("anchor{w}-hybwt-skipwords250"),
                hybrid_from(&anchor_pool(w), &word_title, 1.0),
                cfg250,
                2,
            ));
            conds.push((
                format!("anchor{w}-hybwt250-notitle"),
                hybrid_from(&anchor_pool(w), &word_title, 1.0),
                cfg250_notitle,
                0,
            ));
        }
        conds.push(("hybwt-skipwords250".into(), hybrid(&word_title, "max", 1.0), cfg250, 2));
        conds.push(("hybwb-skipwords250".into(), hybrid(&word_bm25, "max", 1.0), cfg250, 2));

        for (condition, candidates, cfg, which) in &conds {
            let st = match which {
                1 => &store_skip_full,
                2 => &store_skip_words,
                _ => &store,
            };
            let packed = pack(st, &index, &tok, &qt_plain, candidates, cfg);
            let pack_texts: Vec<String> = packed
                .facts
                .iter()
                .filter_map(|fid| st.get(*fid))
                .map(|f| tok.decode(&f.block.tokens))
                .collect();
            let texts_json = pack_texts
                .iter()
                .map(|t| format!("\"{}\"", json_escape(t)))
                .collect::<Vec<_>>()
                .join(",");
            out.push_str(&format!(
                "{{\"id\":\"{}\",\"category\":\"{}\",\"condition\":\"{}\",\"gold\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"pack_texts\":[{}]}}\n",
                json_escape(id),
                json_escape(qtype),
                condition,
                json_escape(answer),
                packed.facts.len(),
                packed.total_tokens,
                texts_json,
            ));
        }
    }
    std::fs::write(&args[2], out).unwrap();
    eprintln!("wrote {}", args[2]);
}
