//! Cycle 39 diagnostic: pack gain/budget allocation variants priced
//! against sealed fresh symptom sets. Variants are PackConfig-only
//! (predicate/template saturation, per-entity saturation = owner
//! diversity, gain length exponent); candidates are computed once
//! per query and re-packed per variant.
//! Modes:
//!   cycle39_diag coding <statements.txt> <name=facts=inset=fresh>...
//!   cycle39_diag hotpot <corpus.tsv> <questions.tsv> <out.jsonl>

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, ingest_with_title, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0) / 86_400) as Day
}

fn variants(base: &PackConfig) -> Vec<(&'static str, PackConfig)> {
    vec![
        ("base", *base),
        ("sat0.50", PackConfig { saturation: 0.50, ..*base }),
        ("sat0.85", PackConfig { saturation: 0.85, ..*base }),
        ("sat1.00", PackConfig { saturation: 1.00, ..*base }),
        ("ent0.90", PackConfig { entity_saturation: 0.90, ..*base }),
        ("ent0.85", PackConfig { entity_saturation: 0.85, ..*base }),
        ("alpha0", PackConfig { gain_length_exponent: 0.0, ..*base }),
        ("alpha0.5", PackConfig { gain_length_exponent: 0.5, ..*base }),
        ("alpha1.0", PackConfig { gain_length_exponent: 1.0, ..*base }),
        ("sat0.50+ent0.90", PackConfig { saturation: 0.50, entity_saturation: 0.90, ..*base }),
    ]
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

fn load_queries(path: &str) -> Vec<(String, String, String)> {
    std::fs::read_to_string(path).unwrap().lines().filter(|l| !l.trim().is_empty()).map(|l| {
        let f: Vec<&str> = l.split('\t').collect();
        (f[0].into(), f[1].into(), f.get(2).unwrap_or(&"").to_string())
    }).collect()
}

fn is_gold(text: &str, gold: &str) -> bool {
    !gold.is_empty() && (text.starts_with(&format!("{gold} ")) || text.starts_with(&format!("{gold}::")))
}

/// Precompute candidates once, pack per variant, print one line each.
fn run(tok: &O200kTokenizer, store: &Store, index: &Index, base: &PackConfig,
       label: &str, queries: &[(String, String, String)], own: &str) {
    let pre: Vec<_> = queries.iter().map(|(cat, q, gold)| {
        let qt = tok.encode_text(q);
        let (scored, _) = candidates_for_query(store, index, tok, q, &[], 64);
        (cat.clone(), q.clone(), gold.clone(), qt, scored)
    }).collect();
    for (vname, cfg) in variants(base) {
        let (mut reach, mut n, mut prec_sum, mut prec_n, mut tok_sum, mut foreign, mut packed_tot, mut leaked, mut unrel) =
            (0, 0, 0.0f64, 0, 0usize, 0usize, 0usize, 0usize, 0usize);
        let mut cat_reach: std::collections::HashMap<&str, (usize, usize)> = Default::default();
        for (cat, _q, gold, qt, scored) in &pre {
            let packed = pack(store, index, tok, qt, scored, &cfg);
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
        println!("{label} [{vname}]: reach {reach}/{n} ({}) prec {:.3} meantok {:.0} foreign {foreign}/{packed_tot} leaked {leaked}/{unrel}",
                 cats.join(" "),
                 if prec_n > 0 { prec_sum / prec_n as f64 } else { 0.0 },
                 if n > 0 { tok_sum as f64 / n as f64 } else { 0.0 });
    }
}

fn run_prod(tok: &O200kTokenizer, store: &Store, index: &Index, base: &PackConfig, label: &str) {
    let pre: Vec<_> = PROD.iter().map(|(q, gold, subj)| {
        let qt = tok.encode_text(q);
        let (scored, _) = candidates_for_query(store, index, tok, q, &[], 64);
        (*q, *gold, *subj, qt, scored)
    }).collect();
    for (vname, cfg) in variants(base) {
        let (mut reach, mut prec_sum, mut foreign, mut packed_tot) = (0, 0.0f64, 0, 0);
        for (_q, gold, subject, qt, scored) in &pre {
            let packed = pack(store, index, tok, qt, scored, &cfg);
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
        println!("{label} [{vname}]: reach {reach}/16 prec {:.3} foreign {foreign}/{packed_tot}", prec_sum / 16.0);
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
            struct Patch { name: String, raws: Vec<RawFact>, inset: Vec<(String, String, String)>, fresh: Vec<(String, String, String)> }
            let patches: Vec<Patch> = args[2..].iter().map(|spec| {
                let p: Vec<&str> = spec.splitn(4, '=').collect();
                let raws = std::fs::read_to_string(p[1]).unwrap().lines().filter_map(|line| {
                    let f: Vec<&str> = line.splitn(4, '\t').collect();
                    if f.len() < 3 { return None; }
                    let aliases = if f.len() == 4 {
                        f[3].split(';').filter(|a| !a.is_empty()).filter_map(|a| a.split_once('='))
                            .map(|(s, a)| (s.to_string(), a.to_string())).collect()
                    } else { Vec::new() };
                    Some(RawFact { statement: f[2].into(), source_span: (0, 0), aliases, title: Some(f[1].into()) })
                }).collect();
                Patch { name: p[0].into(), raws, inset: load_queries(p[2]), fresh: load_queries(p[3]) }
            }).collect();
            for p in &patches {
                let mut store = Store::new(); let mut index = Index::new();
                ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base_day);
                println!("== {} alone facts={}", p.name, store.len());
                run(&tok, &store, &index, &cfg, &format!("{} fresh/alone", p.name), &p.fresh, &p.name);
                run(&tok, &store, &index, &cfg, &format!("{} inset/alone", p.name), &p.inset, &p.name);
            }
            let prod_text = std::fs::read_to_string(&args[1]).unwrap();
            let mut store = Store::new(); let mut index = Index::new();
            for line in prod_text.lines().filter(|l| !l.trim().is_empty()) {
                ingest(&mut store, &mut index, &SentenceAtomizer, &tok, line, "wikidata-batch-003", base_day);
            }
            println!("== prod-only facts={}", store.len());
            run_prod(&tok, &store, &index, &cfg, "PROD/prod-only");
            for p in &patches { ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base_day); }
            println!("== full-mix facts={}", store.len());
            for p in &patches {
                run(&tok, &store, &index, &cfg, &format!("{} fresh/fullmix", p.name), &p.fresh, &p.name);
                run(&tok, &store, &index, &cfg, &format!("{} inset/fullmix", p.name), &p.inset, &p.name);
            }
            run_prod(&tok, &store, &index, &cfg, "PROD/fullmix");
        }
        "hotpot" => {
            let mut store = Store::new(); let mut index = Index::new();
            for line in std::fs::read_to_string(&args[1]).unwrap().lines() {
                let Some((title, text)) = line.split_once('\t') else { continue };
                ingest_with_title(&mut store, &mut index, &SentenceAtomizer, &tok, text, title, title, base_day);
            }
            eprintln!("hotpot store facts={}", store.len());
            let mut out = String::new();
            for line in std::fs::read_to_string(&args[2]).unwrap().lines() {
                let f: Vec<&str> = line.split('\t').collect();
                if f.len() < 4 { continue; }
                let (id, cat, q) = (f[0], f[1], f[3]);
                let qt = tok.encode_text(q);
                let (scored, _) = candidates_for_query(&store, &index, &tok, q, &[], 64);
                for budget in [100usize, 250, 500] {
                    let cfg = PackConfig { budget_tokens: budget, ..PackConfig::default() };
                    for (vname, vcfg) in variants(&cfg) {
                        let packed = pack(&store, &index, &tok, &qt, &scored, &vcfg);
                        let texts: Vec<String> = packed.facts.iter()
                            .filter_map(|fid| store.get(*fid))
                            .map(|fact| tok.decode(&fact.block.tokens))
                            .collect();
                        let texts_json: Vec<String> = texts.iter().map(|t| format!("\"{}\"", json_escape(t))).collect();
                        out.push_str(&format!(
                            "{{\"id\":\"{id}\",\"category\":\"{cat}\",\"condition\":\"babelea{budget}-{vname}\",\"pack_tokens\":{},\"candidates\":{},\"pack_texts\":[{}]}}\n",
                            packed.total_tokens, scored.len(), texts_json.join(",")));
                    }
                }
            }
            std::fs::write(&args[3], out).unwrap();
        }
        other => panic!("unknown mode {other}"),
    }
}
