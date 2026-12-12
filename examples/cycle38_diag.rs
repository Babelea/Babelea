//! Cycle 38 diagnostic: candidate-pool (seed k) widening priced
//! against symptom reach / precision / production impact.
//! Ingests each patch alone and prod+all-patches full mix once,
//! then prices k in {64,128,256,512} in-process on in-set and
//! sealed fresh symptom queries, plus production gold. Also
//! reports the first gold fact's rank in the scored candidate
//! list at k=512 (seed surfacing vs pack-floor separation).
//! Usage: cycle38_diag <statements.txt> <name=facts=inset=fresh>...

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0) / 86_400) as Day
}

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

struct Patch { name: String, raws: Vec<RawFact>, inset: Vec<(String,String,String)>, fresh: Vec<(String,String,String)> }

fn load_queries(path: &str) -> Vec<(String,String,String)> {
    std::fs::read_to_string(path).unwrap().lines().filter(|l| !l.trim().is_empty()).map(|l| {
        let f: Vec<&str> = l.split('\t').collect();
        (f[0].into(), f[1].into(), f.get(2).unwrap_or(&"").to_string())
    }).collect()
}

fn load_patch(spec: &str) -> Patch {
    let p: Vec<&str> = spec.splitn(4, '=').collect();
    assert!(p.len() == 4, "name=facts=inset=fresh: {spec}");
    let raws = std::fs::read_to_string(p[1]).unwrap().lines().filter_map(|line| {
        let f: Vec<&str> = line.splitn(4, '\t').collect();
        if f.len() < 3 { return None; }
        let aliases = if f.len() == 4 {
            f[3].split(';').filter(|a| !a.is_empty()).filter_map(|a| a.split_once('='))
                .map(|(s,a)| (s.to_string(), a.to_string())).collect()
        } else { Vec::new() };
        Some(RawFact { statement: f[2].into(), source_span: (0,0), aliases, title: Some(f[1].into()) })
    }).collect();
    Patch { name: p[0].into(), raws, inset: load_queries(p[2]), fresh: load_queries(p[3]) }
}

fn is_gold(text: &str, gold: &str) -> bool {
    !gold.is_empty() && (text.starts_with(&format!("{gold} ")) || text.starts_with(&format!("{gold}::")))
}

fn run(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig,
       label: &str, queries: &[(String,String,String)], own: &str, diag_rank: bool) {
    for k in if std::env::var("K_ONLY").is_ok() { vec![64usize] } else { vec![64,128,256,512] } {
        let t0 = Instant::now();
        let (mut reach, mut n, mut prec_sum, mut prec_n, mut tok_sum, mut foreign, mut packed_tot, mut leaked, mut unrel) =
            (0,0,0.0f64,0,0usize,0usize,0usize,0usize,0usize);
        let mut misses = Vec::new();
        for (cat, query, gold) in queries {
            let qt = tok.encode_text(query);
            let (scored, seeds) = candidates_for_query(store, index, tok, query, &[], k);
            if diag_rank && k == 512 && cat != "unrelated" {
                let rank = scored.iter().position(|(id,_)| store.get(*id)
                    .map(|f| is_gold(&tok.decode(&f.block.tokens), gold)).unwrap_or(false));
                println!("  RANK {label} gold={gold} rank={:?} seeds={seeds} cand={} q={query}",
                         rank.map(|r| r+1), scored.len());
            }
            let packed = pack(store, index, tok, &qt, &scored, cfg);
            let (mut g, mut rel, mut fo) = (0,0,0);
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
                if g > 0 { reach += 1; } else { misses.push(query.clone()); }
                if !packed.facts.is_empty() { prec_sum += rel as f64 / packed.facts.len() as f64; prec_n += 1; }
            }
        }
        let ms = t0.elapsed().as_secs_f64() * 1000.0 / queries.len().max(1) as f64;
        println!("{label} k={k}: reach {reach}/{n} prec {:.3} meantok {:.0} foreign {foreign}/{packed_tot} leaked {leaked}/{unrel} {ms:.1}ms/q",
                 if prec_n>0 { prec_sum/prec_n as f64 } else { 0.0 },
                 if n>0 { tok_sum as f64 / n as f64 } else { 0.0 });
        if k == 64 || k == 512 {
            for m in &misses { println!("  MISS k={k} {m}"); }
        }
    }
}

fn run_prod(tok: &O200kTokenizer, store: &Store, index: &Index, cfg: &PackConfig, label: &str) {
    for k in if std::env::var("K_ONLY").is_ok() { vec![64usize] } else { vec![64,128,256,512] } {
        let (mut reach, mut prec_sum, mut foreign, mut packed_tot) = (0, 0.0f64, 0, 0);
        for (query, gold, subject) in PROD {
            let qt = tok.encode_text(query);
            let (scored, _) = candidates_for_query(store, index, tok, query, &[], k);
            let packed = pack(store, index, tok, &qt, &scored, cfg);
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
        println!("{label} k={k}: reach {reach}/16 prec {:.3} foreign {foreign}/{packed_tot}", prec_sum / 16.0);
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let base = today();
    let cfg = PackConfig { budget_tokens: 500, reference_day: Some(base), ..PackConfig::default() };
    let patches: Vec<Patch> = args[1..].iter().map(|s| load_patch(s)).collect();
    let prod_text = std::fs::read_to_string(&args[0]).unwrap();

    let floor_sweep = std::env::var("FLOOR_SWEEP").is_ok();
    for p in &patches {
        let mut store = Store::new(); let mut index = Index::new();
        ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base);
        println!("== {} alone facts={}", p.name, store.len());
        if floor_sweep {
            for floor in [0.55f64, 0.45, 0.35, 0.25, 0.15] {
                let fcfg = PackConfig { min_relative_score: floor,
                    min_marginal_gain_ratio: floor, ..cfg };
                // reuse run() k-loop but only k=64 line is read
                run(&tok, &store, &index, &fcfg,
                    &format!("{} fresh/alone floor={floor}", p.name), &p.fresh, &p.name, false);
                run(&tok, &store, &index, &fcfg,
                    &format!("{} inset/alone floor={floor}", p.name), &p.inset, &p.name, false);
            }
            continue;
        }
        run(&tok, &store, &index, &cfg, &format!("{} fresh/alone", p.name), &p.fresh, &p.name, true);
        run(&tok, &store, &index, &cfg, &format!("{} inset/alone", p.name), &p.inset, &p.name, false);
    }
    if floor_sweep { return; }
    // prod only
    let mut store = Store::new(); let mut index = Index::new();
    for line in prod_text.lines().filter(|l| !l.trim().is_empty()) {
        ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line, "wikidata-batch-003", base);
    }
    println!("== prod-only facts={}", store.len());
    run_prod(&tok, &store, &index, &cfg, "PROD/prod-only");
    // full mix
    for p in &patches { ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base); }
    println!("== full-mix facts={}", store.len());
    for p in &patches {
        run(&tok, &store, &index, &cfg, &format!("{} fresh/fullmix", p.name), &p.fresh, &p.name, false);
        run(&tok, &store, &index, &cfg, &format!("{} inset/fullmix", p.name), &p.inset, &p.name, false);
    }
    run_prod(&tok, &store, &index, &cfg, "PROD/fullmix");
}
