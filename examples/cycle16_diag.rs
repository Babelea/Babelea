//! Cycle 16 pack-level diagnosis (HotpotQA corpus): seed-scoring
//! and pack variants measured in one ingest, no reader calls.
//! Each condition exports pack_texts like hotpot_export so the
//! same coverage scorer applies. Variants are diagnostic
//! rescoring of the seed pool (top 512 anchor-weighted) followed
//! by the production bridge expansion and pack, unless noted.
//!
//! Usage: `cargo run --release --example cycle16_diag --
//! <corpus.tsv> <questions.tsv> <out.jsonl>`

use babelea::atomize::SentenceAtomizer;
use babelea::fact::FactId;
use babelea::index::Index;
use babelea::ingest::ingest_with_aliases;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{
    candidates_for_query, content_query_tokens, content_score, expand_bridge_scored,
    kind_weight, query_anchors, retrieve_with_anchors, score, score_with_anchors,
    BRIDGE_DISCOUNT,
};
use babelea::serialize::serialize;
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

/// Bridge scores for every fact reachable in one entity hop from
/// the seeds, seeds included (production `expand_bridge_scored`
/// excludes seeds, so a seed that is also bridge-reachable keeps
/// only its seed score).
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

fn with_bridge(store: &Store, seeds: Vec<(FactId, f64)>) -> Vec<(FactId, f64)> {
    let mut out = seeds.clone();
    out.extend(expand_bridge_scored(store, &seeds));
    out
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let corpus = std::fs::read_to_string(&args[0]).unwrap();
    let questions = std::fs::read_to_string(&args[1]).unwrap();
    let mut store = Store::new();
    let mut index = Index::new();
    for line in corpus.lines() {
        let Some((title, text)) = line.split_once('\t') else { continue };
        let aliases = vec![(title.to_string(), title.to_string())];
        ingest_with_aliases(
            &mut store, &mut index, &SentenceAtomizer, &tok, text, &aliases, title, 20_000,
        );
    }
    // Store statistics for the typed/untyped discriminator.
    let active: Vec<_> = store.active_facts().collect();
    let typed = active.iter().filter(|f| f.subject.is_some()).count();
    let pred_ids = active.iter().filter(|f| !f.predicate_ids.is_empty()).count();
    let avg_len =
        active.iter().map(|f| f.token_len()).sum::<usize>() as f64 / active.len() as f64;
    eprintln!(
        "facts={} subject_typed={typed} predicate_ids={pred_ids} avg_len={avg_len:.1}",
        active.len()
    );

    // Word-level BM25 over fact text + source title (diagnostic
    // ceiling for seed scoring: the raw baseline's scoring applied
    // to Babelea facts).
    let word_toks = |s: &str| -> Vec<String> {
        s.to_lowercase()
            .split(|c: char| !c.is_alphanumeric())
            .filter(|w| !w.is_empty())
            .map(|w| w.to_string())
            .collect()
    };
    let fact_words: HashMap<FactId, Vec<String>> = active
        .iter()
        .map(|f| {
            (
                f.id,
                word_toks(&format!("{}: {}", f.source.pack, tok.decode(&f.block.tokens))),
            )
        })
        .collect();
    let mut df: HashMap<String, usize> = HashMap::new();
    for ws in fact_words.values() {
        for w in ws.iter().collect::<HashSet<_>>() {
            *df.entry(w.clone()).or_insert(0) += 1;
        }
    }
    let n_docs = fact_words.len() as f64;
    let avg_dl = fact_words.values().map(|w| w.len()).sum::<usize>() as f64 / n_docs;

    let mut out = String::new();
    for line in questions.lines() {
        let fields: Vec<&str> = line.splitn(4, '\t').collect();
        if fields.len() < 4 {
            continue;
        }
        let (id, qtype, answer, question) = (fields[0], fields[1], fields[2], fields[3]);
        let qt = tok.encode_text(question);
        let anchors = query_anchors(&tok, question);
        let pool = retrieve_with_anchors(&index, &store, &qt, &anchors, 512);
        let cq = content_query_tokens(&tok, &qt);
        let qset: HashSet<u32> = qt.iter().copied().collect();

        let rescore = |f: &dyn Fn(FactId, f64) -> f64| -> Vec<(FactId, f64)> {
            sort_truncate(pool.iter().map(|(fid, s)| (*fid, f(*fid, *s))).collect(), 64)
        };
        let plain = |fid: FactId| score(&index, store.get(fid).unwrap(), &qt);
        let bonus = |fid: FactId, anchored: f64| anchored - plain(fid);

        let seeds_base: Vec<(FactId, f64)> = pool.iter().take(64).copied().collect();
        let cand_base = with_bridge(&store, seeds_base.clone());

        // bridge-max: seed score raised to its bridge-path score.
        let bscores = bridge_scores_all(&store, &seeds_base);
        let cand_bmax = {
            let mut v: Vec<(FactId, f64)> = seeds_base
                .iter()
                .map(|(fid, s)| (*fid, s.max(bscores.get(fid).copied().unwrap_or(0.0))))
                .collect();
            let seed_ids: HashSet<FactId> = seeds_base.iter().map(|(i, _)| *i).collect();
            v.extend(
                bscores
                    .iter()
                    .filter(|(fid, _)| !seed_ids.contains(fid))
                    .map(|(fid, s)| (*fid, *s)),
            );
            v
        };

        // PRF anchors: entities of the top-5 seeds as extra anchors
        // at full anchor weight (production candidate pipeline).
        let prf_texts: Vec<String> = {
            let mut seen = HashSet::new();
            let mut v = Vec::new();
            for (fid, _) in seeds_base.iter().take(5) {
                if let Some(f) = store.get(*fid) {
                    for e in &f.entities {
                        if seen.insert(e.surface.clone()) {
                            v.push(e.surface.clone());
                        }
                    }
                }
            }
            v
        };
        let (cand_prf5, _) = candidates_for_query(&store, &index, &tok, question, &prf_texts, 64);

        let cand_content = with_bridge(
            &store,
            rescore(&|fid, s| {
                content_score(&index, store.get(fid).unwrap(), &cq) + bonus(fid, s)
            }),
        );
        let cand_noanchor = with_bridge(&store, rescore(&|fid, _| plain(fid)));
        let cand_anchor_half =
            with_bridge(&store, rescore(&|fid, s| plain(fid) + 0.5 * bonus(fid, s)));
        let len_norm = |b: f64| {
            with_bridge(
                &store,
                rescore(&|fid, s| {
                    let dl = store.get(fid).unwrap().token_len() as f64;
                    s / (1.0 - b + b * dl / avg_len)
                }),
            )
        };
        let cand_lennorm50 = len_norm(0.5);
        let cand_lennorm75 = len_norm(0.75);
        // Block-only plain score (title/alias surface excluded).
        let cand_blockonly = with_bridge(
            &store,
            rescore(&|fid, s| {
                let f = store.get(fid).unwrap();
                let mut seen = HashSet::new();
                let mut total = 0.0;
                for &t in &f.block.tokens {
                    if qset.contains(&t) && seen.insert(t) {
                        total += index.surprisal(t);
                    }
                }
                total * kind_weight(f.kind) + bonus(fid, s)
            }),
        );
        // BM25 word scoring over all facts.
        let cand_bm25 = {
            let qw: HashSet<String> = word_toks(question).into_iter().collect();
            let scored: Vec<(FactId, f64)> = fact_words
                .iter()
                .map(|(fid, ws)| {
                    let mut tf: HashMap<&str, usize> = HashMap::new();
                    for w in ws {
                        *tf.entry(w.as_str()).or_insert(0) += 1;
                    }
                    let dl = ws.len() as f64;
                    let s: f64 = qw
                        .iter()
                        .filter_map(|w| {
                            let n = *df.get(w)? as f64;
                            let idf = (1.0 + (n_docs - n + 0.5) / (n + 0.5)).ln();
                            let t = *tf.get(w.as_str())? as f64;
                            Some(idf * t * 2.5 / (t + 1.5 * (0.25 + 0.75 * dl / avg_dl)))
                        })
                        .sum();
                    (*fid, s)
                })
                .collect();
            with_bridge(&store, sort_truncate(scored, 64))
        };
        // Content-only + length norm combined.
        let cand_content_lennorm = with_bridge(
            &store,
            rescore(&|fid, s| {
                let f = store.get(fid).unwrap();
                let dl = f.token_len() as f64;
                (content_score(&index, f, &cq) + bonus(fid, s))
                    / (0.5 + 0.5 * dl / avg_len)
            }),
        );

        // --- BM25 decomposition (word-level variants) ---
        let qw: HashSet<String> = word_toks(question).into_iter().collect();
        let word_variant = |mode: &str| -> Vec<(FactId, f64)> {
            let scored: Vec<(FactId, f64)> = fact_words
                .iter()
                .map(|(fid, ws)| {
                    let mut tf: HashMap<&str, usize> = HashMap::new();
                    for w in ws {
                        *tf.entry(w.as_str()).or_insert(0) += 1;
                    }
                    let dl = ws.len() as f64;
                    let s: f64 = qw
                        .iter()
                        .filter_map(|w| {
                            let n = *df.get(w)? as f64;
                            let t = *tf.get(w.as_str())? as f64;
                            let surprisal = (n_docs / n).log2();
                            let bm25_idf = (1.0 + (n_docs - n + 0.5) / (n + 0.5)).ln();
                            Some(match mode {
                                // distinct words, surprisal idf
                                "word-surprisal" => surprisal,
                                // distinct, BM25 idf
                                "word-bm25idf" => bm25_idf,
                                // tf saturation, surprisal idf, no len norm
                                "word-tf" => {
                                    surprisal * t * 2.5 / (t + 1.5)
                                }
                                // length norm, distinct, surprisal
                                "word-lennorm" => {
                                    surprisal / (0.25 + 0.75 * dl / avg_dl)
                                }
                                // tf + len norm, surprisal idf
                                "word-tf-lennorm" => {
                                    surprisal * t * 2.5
                                        / (t + 1.5 * (0.25 + 0.75 * dl / avg_dl))
                                }
                                _ => bm25_idf * t * 2.5
                                    / (t + 1.5 * (0.25 + 0.75 * dl / avg_dl)),
                            })
                        })
                        .sum();
                    (*fid, s)
                })
                .collect();
            with_bridge(&store, sort_truncate(scored, 64))
        };
        let cand_word_surprisal = word_variant("word-surprisal");
        let cand_word_bm25idf = word_variant("word-bm25idf");
        let cand_word_tf = word_variant("word-tf");
        let cand_word_lennorm = word_variant("word-lennorm");
        let cand_word_tf_lennorm = word_variant("word-tf-lennorm");

        // Length-gated anchor bonus: bonus scaled by
        // min(1, ref_len / fact_len).
        let gated = |ref_len: f64| {
            with_bridge(
                &store,
                rescore(&|fid, s| {
                    let dl = store.get(fid).unwrap().token_len() as f64;
                    plain(fid) + bonus(fid, s) * (ref_len / dl).min(1.0)
                }),
            )
        };
        let cand_gate12 = gated(12.0);
        let cand_gate16 = gated(16.0);
        let cand_gate20 = gated(20.0);

        // Combos with bridge-max applied on rescoring variants.
        let bmax_of = |cand: &Vec<(FactId, f64)>| -> Vec<(FactId, f64)> {
            let seeds: Vec<(FactId, f64)> = cand.iter().take(64).copied().collect();
            let paths = bridge_scores_all(&store, &seeds);
            let seed_ids: HashSet<FactId> = seeds.iter().map(|(i, _)| *i).collect();
            let mut v: Vec<(FactId, f64)> = seeds
                .iter()
                .map(|(fid, s)| (*fid, s.max(paths.get(fid).copied().unwrap_or(0.0))))
                .collect();
            v.extend(
                paths
                    .iter()
                    .filter(|(fid, _)| !seed_ids.contains(fid))
                    .map(|(fid, s)| (*fid, *s)),
            );
            v
        };
        let cand_bm25_bmax = bmax_of(&cand_bm25);
        let cand_noanchor_bmax = bmax_of(&cand_noanchor);
        let cand_gate16_bmax = bmax_of(&cand_gate16);
        let cand_word_tf_lennorm_bmax = bmax_of(&cand_word_tf_lennorm);

        // Case-fold / word-boundary BPE expansion approximations:
        // expanded surface = original surface tokens plus, for
        // each word of text+title, tokens of " word" lowercased;
        // expanded query likewise. Surprisal from the production
        // index (df not recomputed for expanded forms).
        let expanded_surface = |fid: FactId| -> HashSet<u32> {
            let f = store.get(fid).unwrap();
            let mut set: HashSet<u32> = f.surface_tokens.iter().copied().collect();
            let text = format!("{} {}", f.source.pack, tok.decode(&f.block.tokens));
            for w in word_toks(&text) {
                for t in tok.encode_text(&format!(" {w}")) {
                    set.insert(t);
                }
            }
            set
        };
        let expanded_query: HashSet<u32> = {
            let mut set: HashSet<u32> = qt.iter().copied().collect();
            for w in word_toks(question) {
                for t in tok.encode_text(&format!(" {w}")) {
                    set.insert(t);
                }
            }
            set
        };
        // Pool for expanded scoring: top-512 by expanded score is
        // approximated over all facts (diagnostic only).
        let exp_scored: Vec<(FactId, f64)> = active
            .iter()
            .map(|f| {
                let s: f64 = expanded_surface(f.id)
                    .iter()
                    .filter(|t| expanded_query.contains(t))
                    .map(|t| index.surprisal(*t))
                    .sum::<f64>()
                    * kind_weight(f.kind);
                (f.id, s)
            })
            .collect();
        let cand_expanded = with_bridge(&store, sort_truncate(exp_scored.clone(), 64));
        // Expanded + anchor bonus (bonus from production scoring).
        let exp_anchor: Vec<(FactId, f64)> = exp_scored
            .iter()
            .map(|(fid, s)| {
                let anchored = score_with_anchors(
                    &index,
                    store.get(*fid).unwrap(),
                    &qt,
                    &anchors,
                );
                (*fid, s + (anchored - plain(*fid)))
            })
            .collect();
        let cand_expanded_anchor = with_bridge(&store, sort_truncate(exp_anchor, 64));
        // Word-surprisal + anchor bonus.
        let cand_word_anchor = {
            let seeds: Vec<(FactId, f64)> = cand_word_surprisal
                .iter()
                .take(64)
                .map(|(fid, s)| {
                    let anchored = score_with_anchors(
                        &index,
                        store.get(*fid).unwrap(),
                        &qt,
                        &anchors,
                    );
                    (*fid, s + (anchored - plain(*fid)))
                })
                .collect();
            with_bridge(&store, sort_truncate(seeds, 64))
        };
        // Hybrid max of top-normalized channels (BPE anchor vs
        // word-surprisal), over the union pool.
        let cand_hybrid_max = {
            let word_map: HashMap<FactId, f64> =
                cand_word_surprisal.iter().take(64).copied().collect();
            let bpe_top = pool.first().map(|(_, s)| *s).unwrap_or(1.0);
            let word_top = word_map.values().copied().fold(0.0f64, f64::max).max(1e-9);
            let mut ids: HashSet<FactId> = pool.iter().take(64).map(|(i, _)| *i).collect();
            ids.extend(word_map.keys().copied());
            let scored: Vec<(FactId, f64)> = ids
                .into_iter()
                .map(|fid| {
                    let bpe = score_with_anchors(&index, store.get(fid).unwrap(), &qt, &anchors)
                        / bpe_top;
                    let word = word_map.get(&fid).copied().unwrap_or(0.0) / word_top;
                    (fid, bpe.max(word) * bpe_top)
                })
                .collect();
            with_bridge(&store, sort_truncate(scored, 64))
        };
        let cand_hybrid_bmax = bmax_of(&cand_hybrid_max);
        let cand_expanded_bmax = bmax_of(&cand_expanded);

        let cfg = |budget: usize, alpha: f64, floor: f64| PackConfig {
            budget_tokens: budget,
            gain_length_exponent: alpha,
            min_relative_score: floor,
            min_marginal_gain_ratio: floor,
            ..PackConfig::default()
        };
        let conditions: Vec<(String, &Vec<(FactId, f64)>, PackConfig)> = vec![
            ("base250".into(), &cand_base, cfg(250, 1.0, 0.55)),
            ("alpha50".into(), &cand_base, cfg(250, 0.5, 0.55)),
            ("alpha25".into(), &cand_base, cfg(250, 0.25, 0.55)),
            ("alpha25-floor45".into(), &cand_base, cfg(250, 0.25, 0.45)),
            ("alpha25-floor35".into(), &cand_base, cfg(250, 0.25, 0.35)),
            ("alpha25-floor25".into(), &cand_base, cfg(250, 0.25, 0.25)),
            ("alpha25-nofloor".into(), &cand_base, cfg(250, 0.25, 0.0)),
            ("bmax".into(), &cand_bmax, cfg(250, 1.0, 0.55)),
            ("bmax-alpha25".into(), &cand_bmax, cfg(250, 0.25, 0.55)),
            ("bmax-alpha50".into(), &cand_bmax, cfg(250, 0.5, 0.55)),
            ("prf5".into(), &cand_prf5, cfg(250, 1.0, 0.55)),
            ("prf5-alpha25".into(), &cand_prf5, cfg(250, 0.25, 0.55)),
            ("content".into(), &cand_content, cfg(250, 1.0, 0.55)),
            ("content-alpha25".into(), &cand_content, cfg(250, 0.25, 0.55)),
            ("noanchor".into(), &cand_noanchor, cfg(250, 1.0, 0.55)),
            ("noanchor-alpha25".into(), &cand_noanchor, cfg(250, 0.25, 0.55)),
            ("anchorhalf".into(), &cand_anchor_half, cfg(250, 1.0, 0.55)),
            ("anchorhalf-alpha25".into(), &cand_anchor_half, cfg(250, 0.25, 0.55)),
            ("lennorm50".into(), &cand_lennorm50, cfg(250, 1.0, 0.55)),
            ("lennorm75".into(), &cand_lennorm75, cfg(250, 1.0, 0.55)),
            ("lennorm50-alpha25".into(), &cand_lennorm50, cfg(250, 0.25, 0.55)),
            ("blockonly".into(), &cand_blockonly, cfg(250, 1.0, 0.55)),
            ("blockonly-alpha25".into(), &cand_blockonly, cfg(250, 0.25, 0.55)),
            ("bm25".into(), &cand_bm25, cfg(250, 1.0, 0.55)),
            ("bm25-alpha25".into(), &cand_bm25, cfg(250, 0.25, 0.55)),
            ("bm25-alpha25-nofloor".into(), &cand_bm25, cfg(250, 0.25, 0.0)),
            ("content-lennorm".into(), &cand_content_lennorm, cfg(250, 1.0, 0.55)),
            ("bmax500-alpha25".into(), &cand_bmax, cfg(500, 0.25, 0.55)),
            ("alpha25-500".into(), &cand_base, cfg(500, 0.25, 0.55)),
            ("word-surprisal".into(), &cand_word_surprisal, cfg(250, 1.0, 0.55)),
            ("word-bm25idf".into(), &cand_word_bm25idf, cfg(250, 1.0, 0.55)),
            ("word-tf".into(), &cand_word_tf, cfg(250, 1.0, 0.55)),
            ("word-lennorm".into(), &cand_word_lennorm, cfg(250, 1.0, 0.55)),
            ("word-tf-lennorm".into(), &cand_word_tf_lennorm, cfg(250, 1.0, 0.55)),
            ("word-tf-lennorm-alpha25".into(), &cand_word_tf_lennorm, cfg(250, 0.25, 0.55)),
            ("gate12".into(), &cand_gate12, cfg(250, 1.0, 0.55)),
            ("gate16".into(), &cand_gate16, cfg(250, 1.0, 0.55)),
            ("gate20".into(), &cand_gate20, cfg(250, 1.0, 0.55)),
            ("gate16-alpha25".into(), &cand_gate16, cfg(250, 0.25, 0.55)),
            ("gate16-alpha50".into(), &cand_gate16, cfg(250, 0.5, 0.55)),
            ("bm25-bmax".into(), &cand_bm25_bmax, cfg(250, 1.0, 0.55)),
            ("bm25-bmax-alpha25".into(), &cand_bm25_bmax, cfg(250, 0.25, 0.55)),
            ("bm25-bmax-alpha50".into(), &cand_bm25_bmax, cfg(250, 0.5, 0.55)),
            ("noanchor-bmax-alpha25".into(), &cand_noanchor_bmax, cfg(250, 0.25, 0.55)),
            ("gate16-bmax-alpha25".into(), &cand_gate16_bmax, cfg(250, 0.25, 0.55)),
            ("gate16-bmax-alpha50".into(), &cand_gate16_bmax, cfg(250, 0.5, 0.55)),
            ("wtl-bmax-alpha25".into(), &cand_word_tf_lennorm_bmax, cfg(250, 0.25, 0.55)),
            ("expanded".into(), &cand_expanded, cfg(250, 1.0, 0.55)),
            ("expanded-alpha25".into(), &cand_expanded, cfg(250, 0.25, 0.55)),
            ("expanded-bmax-alpha25".into(), &cand_expanded_bmax, cfg(250, 0.25, 0.55)),
            ("expanded-anchor".into(), &cand_expanded_anchor, cfg(250, 1.0, 0.55)),
            ("word-anchor".into(), &cand_word_anchor, cfg(250, 1.0, 0.55)),
            ("hybrid-max".into(), &cand_hybrid_max, cfg(250, 1.0, 0.55)),
            ("hybrid-max-alpha25".into(), &cand_hybrid_max, cfg(250, 0.25, 0.55)),
            ("hybrid-bmax-alpha25".into(), &cand_hybrid_bmax, cfg(250, 0.25, 0.55)),
            ("hybrid-bmax-alpha50".into(), &cand_hybrid_bmax, cfg(250, 0.5, 0.55)),
        ];
        for (condition, candidates, c) in &conditions {
            let packed = pack(&store, &index, &tok, &qt, candidates, c);
            let evidence = tok.decode(&serialize(&store, &packed, tok.delimiter()));
            let pack_texts: Vec<String> = packed
                .facts
                .iter()
                .filter_map(|fid| store.get(*fid))
                .map(|f| tok.decode(&f.block.tokens))
                .collect();
            let texts_json = pack_texts
                .iter()
                .map(|t| format!("\"{}\"", json_escape(t)))
                .collect::<Vec<_>>()
                .join(",");
            out.push_str(&format!(
                "{{\"id\":\"{}\",\"category\":\"{}\",\"condition\":\"{}\",\"gold\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"evidence\":\"{}\",\"pack_texts\":[{}]}}\n",
                json_escape(id),
                json_escape(qtype),
                condition,
                json_escape(answer),
                packed.facts.len(),
                packed.total_tokens,
                json_escape(&evidence),
                texts_json,
            ));
        }
        let _ = score_with_anchors;
    }
    std::fs::write(&args[2], out).unwrap();
    eprintln!("wrote {}", args[2]);
}
