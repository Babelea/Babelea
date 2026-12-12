//! Cycle 43 diagnostic: bridge-candidate query-relevant rescoring: candidate-score quality under paraphrase
//! distance, priced against sealed fresh symptom sets (old fresh
//! from cycles 31-38 plus the cycle-40 sealed fresh sets).
//! Two candidate-score families, each with its own control:
//!  - word channel forced on typed surfaces: RegimeParams with
//!    trigger=1, prose anchor = typed anchor (3.0), bridge gamma
//!    fixed 1.0, veto off, word hybrid weight swept. `word0` is
//!    the control isolating the word channel from the regime
//!    trigger itself; adoption form would decouple word fusion
//!    from the prose regime in the library.
//!  - fact-kind candidate-score weight: base candidates rescaled
//!    by the facts.tsv kind column (purpose boost, optionally
//!    signature/kind discount). Kind is not in the store, so this
//!    prices the lever in the harness; adoption would carry kind
//!    into the store (library change).
//! Modes:
//!   cycle40_diag coding <statements.txt> <name=facts=inset=oldfresh=newfresh>...
//!   cycle40_diag hotpot <corpus.tsv> <questions.tsv> <out.jsonl>

use babelea::atomize::SentenceAtomizer;
use babelea::fact::{Day, FactId};
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, ingest_with_title, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query_params, folded_word_tokens, score as bpe_score, RegimeParams};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashMap;
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0) / 86_400) as Day
}

/// One priced variant (cycle 43): bridge-tail rescoring by the
/// candidate's own query relevance. Own scores: word channel
/// (distinct-word surprisal, fact.word_hashes) and plain BPE
/// score (surface tokens incl. folded query tokens), each
/// normalised by the max own score among the seeds, capped at
/// 1, scaled by the top candidate score. Modes:
///  Max(alpha):    bridge' = max(bridge, alpha*own_ratio*top)
///  Boost(beta):   bridge' = bridge * (1 + beta*own_ratio)
///  Replace(alpha):bridge' = alpha*own_ratio*top (bridge is
///                 candidate generation only)
///  Geo(alpha):    bridge' = sqrt(bridge * alpha*own_ratio*top)
/// Channel: Word, Bpe, or Fused (max(bpe_ratio, 1.25*word_ratio),
/// mirroring the code-shaped seed fusion weight).
#[derive(Clone, Copy, PartialEq)]
enum Chan { Word, Bpe, Fused, WordLen, WordIdf2, Subject, SubjectWord }
#[derive(Clone, Copy, PartialEq)]
enum Mode { Base, Max(Chan, f64), Boost(Chan, f64), Replace(Chan, f64), Geo(Chan, f64), PathCap(f64), MaxPath(Chan, f64, f64), MaxTopK(Chan, f64, usize) }
struct Variant { name: &'static str, params: RegimeParams, mode: Mode }

fn variants() -> Vec<Variant> {
    let adopted = RegimeParams::adopted();
    let v = |name, mode| Variant { name, params: adopted, mode };
    let all = vec![
        v("base", Mode::Base),
        v("maxw035", Mode::Max(Chan::Word, 0.35)),
        v("maxw050", Mode::Max(Chan::Word, 0.50)),
        v("maxw065", Mode::Max(Chan::Word, 0.65)),
        v("maxw080", Mode::Max(Chan::Word, 0.80)),
        v("boostw1", Mode::Boost(Chan::Word, 1.0)),
        v("boostw2", Mode::Boost(Chan::Word, 2.0)),
        v("boostw4", Mode::Boost(Chan::Word, 4.0)),
        v("repw065", Mode::Replace(Chan::Word, 0.65)),
        v("geow065", Mode::Geo(Chan::Word, 0.65)),
        v("maxb050", Mode::Max(Chan::Bpe, 0.50)),
        v("maxb065", Mode::Max(Chan::Bpe, 0.65)),
        v("maxf050", Mode::Max(Chan::Fused, 0.50)),
        v("maxf065", Mode::Max(Chan::Fused, 0.65)),
        v("maxw100", Mode::Max(Chan::Word, 1.0)),
        v("maxw130", Mode::Max(Chan::Word, 1.3)),
        v("maxlen065", Mode::Max(Chan::WordLen, 0.65)),
        v("maxidf065", Mode::Max(Chan::WordIdf2, 0.65)),
        v("maxsubj065", Mode::Max(Chan::Subject, 0.65)),
        v("pathcap15", Mode::PathCap(1.5)),
        v("pathcap2", Mode::PathCap(2.0)),
        v("pathcap3", Mode::PathCap(3.0)),
        v("maxf065path2", Mode::MaxPath(Chan::Fused, 0.65, 2.0)),
        v("maxsubj050", Mode::Max(Chan::Subject, 0.50)),
        v("maxsubj080", Mode::Max(Chan::Subject, 0.80)),
        v("maxsubj100", Mode::Max(Chan::Subject, 1.0)),
        v("maxsw065", Mode::Max(Chan::SubjectWord, 0.65)),
        v("maxsw080", Mode::Max(Chan::SubjectWord, 0.80)),
        v("boostsubj2", Mode::Boost(Chan::Subject, 2.0)),
        v("subj065k8", Mode::MaxTopK(Chan::Subject, 0.65, 8)),
        v("subj065k16", Mode::MaxTopK(Chan::Subject, 0.65, 16)),
        v("subj065k32", Mode::MaxTopK(Chan::Subject, 0.65, 32)),
        v("subj080k16", Mode::MaxTopK(Chan::Subject, 0.80, 16)),
        v("word100k16", Mode::MaxTopK(Chan::Word, 1.0, 16)),
        v("sw065k16", Mode::MaxTopK(Chan::SubjectWord, 0.65, 16)),
    ];
    let sel = std::env::var("C43_VARIANTS").unwrap_or_default();
    if sel.is_empty() { return all; }
    all.into_iter().filter(|x| sel.split(',').any(|n| n == x.name)).collect()
}
fn hotpot_variants() -> Vec<Variant> { variants() }

const PROD: [(&str, &[&str], &str); 16] = [
    ("Where was Albert Einstein born?", &["Einstein was born in", "Ulm"], "Einstein"),
    ("When was Albert Einstein born?", &["Einstein was born on", "1879"], "Einstein"),
    ("Where did Albert Einstein die?", &["Einstein died in"], "Einstein"),
    ("What is Albert Einstein's occupation?", &["Einstein's occupation is"], "Einstein"),
    ("What is the capital of France?", &["capital of France is", "Paris"], "France"),
    ("What is the official language of France?", &["official language of France is", "French"], "France"),
    ("What is the capital of Germany?", &["capital of Germany is", "Berlin"], "Germany"),
    ("Where was Karl Marx born?", &["Karl Marx was born in", "Trier"], "Karl Marx"),
    ("When was Karl Marx born?", &["Karl Marx was born on", "1818"], "Karl Marx"),
    ("What is the capital of Japan?", &["capital of Japan is", "Tokyo"], "Japan"),
    ("What is the official language of Japan?", &["official language of Japan is", "Japanese"], "Japan"),
    ("Where was Isaac Newton born?", &["Newton was born in"], "Newton"),
    ("What is Isaac Newton's occupation?", &["Newton's occupation is"], "Newton"),
    ("What is the capital of Italy?", &["capital of Italy is", "Rome"], "Italy"),
    ("What is the capital of Odisha?", &["capital of Odisha is", "Bhubaneswar"], "Odisha"),
    ("What is the capital of the country where Albert Einstein was born?", &["capital of Germany is", "Berlin"], "Einstein"),
];

fn load_queries(path: &str) -> Vec<(String, String, String)> {
    std::fs::read_to_string(path).unwrap().lines().filter(|l| !l.trim().is_empty()).map(|l| {
        let f: Vec<&str> = l.split('\t').collect();
        (f[0].into(), f[1].into(), f.get(2).unwrap_or(&"").to_string())
    }).collect()
}

fn is_gold(text: &str, gold: &str) -> bool {
    !gold.is_empty() && (text.starts_with(&format!("{gold} ")) || text.starts_with(&format!("{gold}::")))
}

type Scored = Vec<(FactId, f64)>;

/// Own word/BPE scores for one fact against the query.
fn own_scores(tok: &O200kTokenizer, index: &Index, store: &Store, id: FactId,
              qhashes: &std::collections::HashSet<u64>, qtokens: &[babelea::fact::TokenId]) -> (f64, f64) {
    let Some(f) = store.get(id) else { return (0.0, 0.0) };
    let word: f64 = f.word_hashes.iter().filter(|h| qhashes.contains(h))
        .map(|h| index.word_surprisal(*h)).sum();
    (word, bpe_score(index, f, qtokens))
}

/// Extended own channels (cycle 43 second family): word score
/// length-normalised by sqrt(word count), idf-squared word
/// score, and subject-name word overlap only.
fn own_ext(index: &Index, store: &Store, id: FactId,
           qhashes: &std::collections::HashSet<u64>) -> (f64, f64, f64) {
    let Some(f) = store.get(id) else { return (0.0, 0.0, 0.0) };
    let mut word = 0.0; let mut idf2 = 0.0;
    for h in &f.word_hashes {
        if qhashes.contains(h) {
            let w = index.word_surprisal(*h);
            word += w; idf2 += w * w;
        }
    }
    let len_norm = word / (f.word_hashes.len().max(1) as f64).sqrt();
    let subj = f.subject.as_deref().unwrap_or("");
    let subj_hashes = babelea::fact::word_hashes(&subj.replace("::", " "));
    let subj_score: f64 = subj_hashes.iter().filter(|h| qhashes.contains(h))
        .map(|h| index.word_surprisal(*h)).sum();
    (len_norm, idf2, subj_score)
}

/// Bridge path aggregation (cycle 43): per tail fact, sum/max of
/// seed_score*specificity over distinct (seed, entity) paths,
/// replicating bridge_path_scores_indexed at gamma 1 (the coding
/// alone stores are below the gamma ramp; full-mix/Hotpot gamma
/// differs, so this prices the aggregation shape, and adoption
/// would aggregate inside the library at the true gamma).
fn path_sum_max(store: &Store, index: &Index, seeds: &[(FactId, f64)])
    -> HashMap<FactId, (f64, f64)> {
    let n_active = store.active_facts().count();
    let mut out: HashMap<FactId, (f64, f64)> = HashMap::new();
    if n_active <= 1 { return out; }
    let log_n = (n_active as f64).log2();
    let mut active_lists: HashMap<&str, Vec<FactId>> = HashMap::new();
    for (seed_id, seed_score) in seeds {
        let Some(seed) = store.get(*seed_id) else { continue };
        let mut seen = std::collections::HashSet::new();
        for e in &seed.entities {
            if !seen.insert(e.surface.as_str()) { continue; }
            let ids = active_lists.entry(e.surface.as_str()).or_insert_with(|| {
                index.entity_postings.get(e.surface.as_str()).map(|list| {
                    list.iter().copied().filter(|id| {
                        store.get(*id).map(|f| f.superseded_by.is_none()).unwrap_or(false)
                    }).collect()
                }).unwrap_or_default()
            });
            let deg = ids.len();
            if deg == 0 { continue; }
            let specificity = ((n_active as f64 / deg as f64).log2() / log_n).clamp(0.0, 1.0);
            let path = seed_score * specificity;
            for id in ids.iter() {
                if id == seed_id { continue; }
                let entry = out.entry(*id).or_insert((0.0, 0.0));
                entry.0 += path;
                if path > entry.1 { entry.1 = path; }
            }
        }
    }
    out
}

fn candidates(tok: &O200kTokenizer, store: &Store, index: &Index, q: &str,
              v: &Variant, _kind_of: &HashMap<String, String>) -> Scored {
    let (mut scored, seed_count) = candidates_for_query_params(store, index, tok, q, &[], 64, &v.params);
    if v.mode == Mode::Base { return scored; }
    let qhashes: std::collections::HashSet<u64> =
        babelea::fact::word_hashes(q).into_iter().collect();
    let mut qtokens = tok.encode_text(q);
    for t in folded_word_tokens(tok, q) {
        if !qtokens.contains(&t) { qtokens.push(t); }
    }
    let (mut word_top, mut bpe_top) = (1e-9f64, 1e-9f64);
    let (mut len_top, mut idf_top, mut subj_top) = (1e-9f64, 1e-9f64, 1e-9f64);
    for (id, _) in scored.iter().take(seed_count) {
        let (w, b) = own_scores(tok, index, store, *id, &qhashes, &qtokens);
        word_top = word_top.max(w); bpe_top = bpe_top.max(b);
        let (l, i2, sj) = own_ext(index, store, *id, &qhashes);
        len_top = len_top.max(l); idf_top = idf_top.max(i2); subj_top = subj_top.max(sj);
    }
    let paths = match v.mode {
        Mode::PathCap(_) | Mode::MaxPath(..) =>
            path_sum_max(store, index, &scored[..seed_count]),
        _ => HashMap::new(),
    };
    let top = scored.first().map(|(_, s)| *s).unwrap_or(1.0).max(1e-9);
    // Top-K gate (cycle 43): only the K tail facts with the
    // highest own ratio get the max raise; the rest keep the
    // bridge score, bounding the flood the ungated form showed
    // in full-mix foreign counts.
    let topk_ids: std::collections::HashSet<FactId> = match v.mode {
        Mode::MaxTopK(chan, _, k) => {
            let mut tail: Vec<(FactId, f64)> = scored.iter().skip(seed_count)
                .map(|(id, _)| {
                    let (w, b) = own_scores(tok, index, store, *id, &qhashes, &qtokens);
                    let (ln, i2, sj) = own_ext(index, store, *id, &qhashes);
                    let r = match chan {
                        Chan::Word => w / word_top,
                        Chan::Bpe => b / bpe_top,
                        Chan::Fused => (b / bpe_top).max(1.25 * w / word_top),
                        Chan::WordLen => ln / len_top,
                        Chan::WordIdf2 => i2 / idf_top,
                        Chan::Subject => sj / subj_top,
                        Chan::SubjectWord => (sj / subj_top).max(w / word_top),
                    }.min(1.0);
                    (*id, r)
                }).filter(|(_, r)| *r > 0.0).collect();
            tail.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal).then(a.0.cmp(&b.0)));
            tail.into_iter().take(k).map(|(id, _)| id).collect()
        }
        _ => std::collections::HashSet::new(),
    };
    for (i, (id, sc)) in scored.iter_mut().enumerate() {
        if i < seed_count { continue; }
        let (w, b) = own_scores(tok, index, store, *id, &qhashes, &qtokens);
        let (ln, i2, sj) = own_ext(index, store, *id, &qhashes);
        let ratio = |chan: Chan| -> f64 {
            let r = match chan {
                Chan::Word => w / word_top,
                Chan::Bpe => b / bpe_top,
                Chan::Fused => (b / bpe_top).max(1.25 * w / word_top),
                Chan::WordLen => ln / len_top,
                Chan::WordIdf2 => i2 / idf_top,
                Chan::Subject => sj / subj_top,
                Chan::SubjectWord => (sj / subj_top).max(w / word_top),
            };
            r.min(1.0)
        };
        let path_factor = |cap: f64| -> f64 {
            match paths.get(id) {
                Some((sum, max)) if *max > 0.0 => (sum / max).min(cap),
                _ => 1.0,
            }
        };
        *sc = match v.mode {
            Mode::Base => *sc,
            Mode::Max(chan, a) => sc.max(a * ratio(chan) * top),
            Mode::Boost(chan, beta) => *sc * (1.0 + beta * ratio(chan)),
            Mode::Replace(chan, a) => a * ratio(chan) * top,
            Mode::Geo(chan, a) => (*sc * a * ratio(chan) * top).sqrt(),
            Mode::PathCap(cap) => *sc * path_factor(cap),
            Mode::MaxPath(chan, a, cap) =>
                (*sc * path_factor(cap)).max(a * ratio(chan) * top),
            Mode::MaxTopK(chan, a, _) =>
                if topk_ids.contains(id) { sc.max(a * ratio(chan) * top) } else { *sc },
        };
    }
    scored.sort_by(|a, b| b.1.partial_cmp(&a.1).unwrap_or(std::cmp::Ordering::Equal).then(a.0.cmp(&b.0)));
    scored
}

fn run(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig,
       label: &str, queries: &[(String, String, String)], own: &str,
       kind_of: &HashMap<String, String>) {
    let vars = variants();
    let pre: Vec<_> = queries.iter().map(|(cat, q, gold)| {
        let qt = tok.encode_text(q);
        let per_var: Vec<Scored> = vars.iter()
            .map(|v| candidates(tok, store, index, q, v, kind_of)).collect();
        (cat.clone(), gold.clone(), qt, per_var)
    }).collect();
    for (vi, v) in vars.iter().enumerate() {
        let (mut reach, mut n, mut prec_sum, mut prec_n, mut tok_sum, mut foreign, mut packed_tot, mut leaked, mut unrel) =
            (0, 0, 0.0f64, 0, 0usize, 0usize, 0usize, 0usize, 0usize);
        let mut cat_reach: HashMap<&str, (usize, usize)> = Default::default();
        for (cat, gold, qt, per_var) in &pre {
            let packed = pack(store, index, tok, qt, &per_var[vi], cfg);
            let (mut g, mut rel, mut fo) = (0, 0, 0);
            for id in &packed.facts {
                if let Some(f) = store.get(*id) {
                    let text = tok.decode(&f.block.tokens);
                    if is_gold(&text, gold) { g += 1; rel += 1; }
                    if f.source.pack != own { fo += 1; }
                }
            }
            foreign += fo; packed_tot += packed.facts.len();
            if cat == "unrelated" {
                unrel += 1;
                if !packed.facts.is_empty() { leaked += 1; }
            } else {
                n += 1; tok_sum += packed.total_tokens;
                let e = cat_reach.entry(cat.as_str()).or_default();
                e.1 += 1;
                if g > 0 { reach += 1; e.0 += 1; }
                if !packed.facts.is_empty() { prec_sum += rel as f64 / packed.facts.len() as f64; prec_n += 1; }
            }
        }
        let cats: Vec<String> = ["named", "symptom", "constraint"].iter()
            .filter_map(|c| cat_reach.get(c).map(|(r, t)| format!("{c} {r}/{t}"))).collect();
        println!("{label} [{}]: reach {reach}/{n} ({}) prec {:.3} meantok {:.0} foreign {foreign}/{packed_tot} leaked {leaked}/{unrel}",
                 v.name, cats.join(" "),
                 if prec_n > 0 { prec_sum / prec_n as f64 } else { 0.0 },
                 if n > 0 { tok_sum as f64 / n as f64 } else { 0.0 });
    }
}

/// Base-variant gold candidate-rank diagnosis for fresh queries:
/// where the best gold fact sits before packing begins.
fn gold_rank_diag(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig,
                  label: &str, queries: &[(String, String, String)]) {
    let adopted = RegimeParams::adopted();
    let (mut in_seeds, mut bridge_only, mut absent, mut in_pack) = (0, 0, 0, 0);
    let mut ranks: Vec<usize> = Vec::new();
    // Bridge-only unpacked diagnosis buckets by gold score ratio
    // to top candidate, against the effective pack floor.
    let (mut b_below035, mut b_035_055, mut b_above_floor_unpacked, mut b_packed) = (0, 0, 0, 0);
    let mut ratios: Vec<f64> = Vec::new();
    let mut own_word_ratios: Vec<f64> = Vec::new();
    let mut own_bpe_ratios: Vec<f64> = Vec::new();
    let mut own_tail_above: Vec<usize> = Vec::new();
    for (_cat, _q, gold) in queries {
        let (scored, seed_count) =
            candidates_for_query_params(store, index, tok, _q, &[], 64, &adopted);
        let qt = tok.encode_text(_q);
        let packed = pack(store, index, tok, &qt, &scored, cfg);
        let packed_gold = packed.facts.iter().any(|id| {
            store.get(*id).map(|f| is_gold(&tok.decode(&f.block.tokens), gold)).unwrap_or(false)
        });
        if packed_gold { in_pack += 1; }
        let best = scored.iter().position(|(id, _)| {
            store.get(*id).map(|f| is_gold(&tok.decode(&f.block.tokens), gold)).unwrap_or(false)
        });
        // Effective floor: prose floor 0.35 when median top-64
        // candidate length >= 22, else 0.55 (pack.rs).
        let mut lens: Vec<usize> = scored.iter().take(64)
            .filter_map(|(id, _)| store.get(*id).map(|f| f.token_len())).collect();
        lens.sort_unstable();
        let median_len = if lens.is_empty() { 0 } else { lens[lens.len() / 2] };
        let eff_floor = if median_len >= 22 { 0.35 } else { 0.55 };
        match best {
            Some(r) if r < seed_count => { in_seeds += 1; ranks.push(r + 1); }
            Some(r) => {
                bridge_only += 1; ranks.push(r + 1);
                let top = scored.first().map(|(_, s)| *s).unwrap_or(1.0);
                let ratio = scored[r].1 / top;
                ratios.push(ratio);
                {
                    let qhashes: std::collections::HashSet<u64> =
                        babelea::fact::word_hashes(_q).into_iter().collect();
                    let mut qtoks = tok.encode_text(_q);
                    for t in folded_word_tokens(tok, _q) {
                        if !qtoks.contains(&t) { qtoks.push(t); }
                    }
                    let (mut wt, mut bt) = (1e-9f64, 1e-9f64);
                    for (id, _) in scored.iter().take(seed_count) {
                        let (w, b) = own_scores(tok, index, store, *id, &qhashes, &qtoks);
                        wt = wt.max(w); bt = bt.max(b);
                    }
                    let (gw, gb) = own_scores(tok, index, store, scored[r].0, &qhashes, &qtoks);
                    own_word_ratios.push((gw / wt).min(1.0));
                    own_bpe_ratios.push((gb / bt).min(1.0));
                    let above = scored.iter().skip(seed_count)
                        .filter(|(id, _)| own_scores(tok, index, store, *id, &qhashes, &qtoks).0 > gw)
                        .count();
                    own_tail_above.push(above);
                    if std::env::var("C43_DETAIL").is_ok() {
                        println!("  own-detail {label} gold={gold} word_ratio={:.3} bpe_ratio={:.3} tail_own_above={above} tail_n={}",
                                 (gw / wt).min(1.0), (gb / bt).min(1.0), scored.len() - seed_count);
                    }
                }
                if packed_gold { b_packed += 1; }
                else if ratio < 0.35 { b_below035 += 1; }
                else if ratio < eff_floor { b_035_055 += 1; }
                else { b_above_floor_unpacked += 1; }
                if std::env::var("C43_DETAIL").is_ok() {
                    println!("  bridge-detail {label} gold={gold} rank={} ratio={ratio:.3} eff_floor={eff_floor} median_len={median_len} packed_gold={packed_gold} pack_tok={} pack_n={} cand_n={}",
                             r + 1, packed.total_tokens, packed.facts.len(), scored.len());
                }
            }
            None => absent += 1,
        }
    }
    ranks.sort_unstable();
    let median = if ranks.is_empty() { 0 } else { ranks[ranks.len() / 2] };
    ratios.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let med_ratio = if ratios.is_empty() { 0.0 } else { ratios[ratios.len() / 2] };
    let med = |mut xs: Vec<f64>| -> f64 {
        xs.sort_by(|a, b| a.partial_cmp(b).unwrap());
        if xs.is_empty() { 0.0 } else { xs[xs.len() / 2] }
    };
    let mut above_sorted = own_tail_above.clone();
    above_sorted.sort_unstable();
    let med_above = if above_sorted.is_empty() { 0 } else { above_sorted[above_sorted.len() / 2] };
    println!("{label} gold-rank/base: n={} in_pack {in_pack} gold_in_seeds {in_seeds} bridge_only {bridge_only} absent {absent} median_best_rank {median} bridge_med_ratio {med_ratio:.3} bridge_packed {b_packed} bridge_below0.35 {b_below035} bridge_0.35_to_floor {b_035_055} bridge_above_floor_unpacked {b_above_floor_unpacked} own_word_med_ratio {:.3} own_bpe_med_ratio {:.3} own_tail_above_med {med_above}",
             queries.len(), med(own_word_ratios), med(own_bpe_ratios));
}

fn run_prod(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig,
            label: &str, kind_of: &HashMap<String, String>) {
    let vars = variants();
    let pre: Vec<_> = PROD.iter().map(|(q, gold, subj)| {
        let qt = tok.encode_text(q);
        let per_var: Vec<Scored> = vars.iter()
            .map(|v| candidates(tok, store, index, q, v, kind_of)).collect();
        (*gold, *subj, qt, per_var)
    }).collect();
    for (vi, v) in vars.iter().enumerate() {
        let (mut reach, mut prec_sum, mut foreign, mut packed_tot) = (0, 0.0f64, 0, 0);
        for (gold, subject, qt, per_var) in &pre {
            let packed = pack(store, index, tok, qt, &per_var[vi], cfg);
            let (mut g, mut rel) = (0, 0);
            for id in &packed.facts {
                if let Some(f) = store.get(*id) {
                    let text = tok.decode(&f.block.tokens);
                    if gold.iter().all(|s| text.contains(s)) { g += 1; }
                    if text.contains(subject) { rel += 1; }
                    if f.source.pack != "wikidata-batch-003" { foreign += 1; }
                }
            }
            packed_tot += packed.facts.len();
            if g > 0 { reach += 1; }
            if !packed.facts.is_empty() { prec_sum += rel as f64 / packed.facts.len() as f64; }
        }
        println!("{label} [{}]: reach {reach}/16 prec {:.3} foreign {foreign}/{packed_tot}",
                 v.name, prec_sum / 16.0);
    }
}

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

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let base_day = today();
    match args[0].as_str() {
        "coding" => {
            let cfg = PackConfig { budget_tokens: 500, reference_day: Some(base_day), ..PackConfig::default() };
            struct Patch {
                name: String,
                raws: Vec<RawFact>,
                kind_of: HashMap<String, String>,
                inset: Vec<(String, String, String)>,
                old_fresh: Vec<(String, String, String)>,
                new_fresh: Vec<(String, String, String)>,
            }
            let patches: Vec<Patch> = args[2..].iter().map(|spec| {
                let p: Vec<&str> = spec.splitn(5, '=').collect();
                let mut kind_of: HashMap<String, String> = HashMap::new();
                let raws = std::fs::read_to_string(p[1]).unwrap().lines().filter_map(|line| {
                    let f: Vec<&str> = line.splitn(4, '\t').collect();
                    if f.len() < 3 { return None; }
                    kind_of.entry(f[2].to_string()).or_insert_with(|| f[0].to_string());
                    let aliases = if f.len() == 4 {
                        f[3].split(';').filter(|a| !a.is_empty()).filter_map(|a| a.split_once('='))
                            .map(|(s, a)| (s.to_string(), a.to_string())).collect()
                    } else { Vec::new() };
                    Some(RawFact { statement: f[2].into(), source_span: (0, 0), aliases, title: Some(f[1].into()) })
                }).collect();
                Patch {
                    name: p[0].into(), raws, kind_of,
                    inset: load_queries(p[2]),
                    old_fresh: load_queries(p[3]),
                    new_fresh: load_queries(p[4]),
                }
            }).collect();
            // Combined kind map for the full mix (statement-keyed).
            let mut all_kind: HashMap<String, String> = HashMap::new();
            for p in &patches {
                for (k, v) in &p.kind_of { all_kind.entry(k.clone()).or_insert_with(|| v.clone()); }
            }
            let skip_alone = std::env::var("C40_SKIP_ALONE").is_ok();
            let skip_fullmix = std::env::var("C40_SKIP_FULLMIX").is_ok();
            let alone_filter = std::env::var("C43_ALONE_FILTER").unwrap_or_default();
            let skip_new = std::env::var("C43_SKIP_NEW").is_ok();
            let skip_old = std::env::var("C43_SKIP_OLD").is_ok();
            for p in &patches {
                if skip_alone { break; }
                if !alone_filter.is_empty() && !alone_filter.split(',').any(|f| p.name.contains(f)) { continue; }
                let mut store = Store::new(); let mut index = Index::new();
                ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base_day);
                println!("== {} alone facts={}", p.name, store.len());
                if !skip_old {
                    gold_rank_diag(&tok, &store, &index, &cfg,
                                   &format!("{} oldfresh/alone", p.name), &p.old_fresh);
                    run(&tok, &store, &index, &cfg, &format!("{} oldfresh/alone", p.name),
                        &p.old_fresh, &p.name, &p.kind_of);
                }
                if !skip_new {
                    gold_rank_diag(&tok, &store, &index, &cfg,
                                   &format!("{} newfresh/alone", p.name), &p.new_fresh);
                    run(&tok, &store, &index, &cfg, &format!("{} newfresh/alone", p.name),
                        &p.new_fresh, &p.name, &p.kind_of);
                }
                run(&tok, &store, &index, &cfg, &format!("{} inset/alone", p.name),
                    &p.inset, &p.name, &p.kind_of);
            }
            if skip_fullmix { return; }
            let prod_text = std::fs::read_to_string(&args[1]).unwrap();
            let mut store = Store::new(); let mut index = Index::new();
            for line in prod_text.lines().filter(|l| !l.trim().is_empty()) {
                ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line, "wikidata-batch-003", base_day);
            }
            println!("== prod-only facts={}", store.len());
            run_prod(&tok, &store, &index, &cfg, "PROD/prod-only", &all_kind);
            for p in &patches { ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base_day); }
            println!("== full-mix facts={}", store.len());
            let patch_filter = std::env::var("C40_PATCH_FILTER").unwrap_or_default();
            for p in &patches {
                if !patch_filter.is_empty() && !p.name.contains(&patch_filter) { continue; }
                if !skip_old {
                    run(&tok, &store, &index, &cfg, &format!("{} oldfresh/fullmix", p.name),
                        &p.old_fresh, &p.name, &all_kind);
                }
                if !skip_new {
                    run(&tok, &store, &index, &cfg, &format!("{} newfresh/fullmix", p.name),
                        &p.new_fresh, &p.name, &all_kind);
                }
                run(&tok, &store, &index, &cfg, &format!("{} inset/fullmix", p.name),
                    &p.inset, &p.name, &all_kind);
            }
            run_prod(&tok, &store, &index, &cfg, "PROD/fullmix", &all_kind);
        }
        "hotpot" => {
            let mut store = Store::new(); let mut index = Index::new();
            for line in std::fs::read_to_string(&args[1]).unwrap().lines() {
                let Some((title, text)) = line.split_once('\t') else { continue };
                ingest_with_title(&mut store, &mut index, &SentenceAtomizer, &tok, text, title, title, base_day);
            }
            eprintln!("hotpot store facts={}", store.len());
            let vars = hotpot_variants();
            let empty_kind: HashMap<String, String> = HashMap::new();
            let mut out = String::new();
            for line in std::fs::read_to_string(&args[2]).unwrap().lines() {
                let f: Vec<&str> = line.split('\t').collect();
                if f.len() < 4 { continue; }
                let (id, cat, q) = (f[0], f[1], f[3]);
                let qt = tok.encode_text(q);
                for v in &vars {
                    let scored = candidates(&tok, &store, &index, q, v, &empty_kind);
                    for budget in [100usize, 250, 500] {
                        let cfg = PackConfig { budget_tokens: budget, ..PackConfig::default() };
                        let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
                        let texts: Vec<String> = packed.facts.iter()
                            .filter_map(|fid| store.get(*fid))
                            .map(|fact| tok.decode(&fact.block.tokens))
                            .collect();
                        let texts_json: Vec<String> = texts.iter()
                            .map(|t| format!("\"{}\"", json_escape(t))).collect();
                        out.push_str(&format!(
                            "{{\"id\":\"{id}\",\"category\":\"{cat}\",\"condition\":\"babelea{budget}-{}\",\"pack_tokens\":{},\"candidates\":{},\"pack_texts\":[{}]}}\n",
                            v.name, packed.total_tokens, scored.len(), texts_json.join(",")));
                    }
                }
            }
            std::fs::write(&args[3], out).unwrap();
        }
        other => panic!("unknown mode {other}"),
    }
}
