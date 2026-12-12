//! Coding-corpus measurement (cycle 30, SPEC §12.30; multi-patch
//! since cycle 31, §12.31): ingest each coding patch
//! (ts_atomize.py facts.tsv schema) alone, all coding patches
//! together, the production statements alone, and production +
//! all coding patches; run each patch's gold queries on its own
//! store, the coding-mix store, and the full-mix store, and the
//! production gold set on prod-only and full-mix, reporting gold
//! reach, pack precision (facts about the gold subject / packed
//! facts), pack tokens, and foreign-pack contamination. The
//! mixed-vs-alone deltas are the noise price of mixing patches.
//! Finally patches are removed one by one (reverse order) and
//! production gold re-run after each removal; the final counts
//! must equal prod-only exactly.
//!
//! Usage: `cargo run --release --example coding_corpus_bench --
//!   <production_statements.txt>
//!   <patch_name>=<facts.tsv>=<queries.tsv> [...]`
//! queries.tsv: category \t query \t gold-subject (empty = unrelated)
//! BUDGET=<n> and DUMP=<substring> env overrides. Cycle 32
//! pricing knobs: CAND_K=<n> (candidate list size, default 64)
//! and OWNER_CAP=<n> (keep at most n scored candidates per
//! subject owner, the statement's first `::` segment, before
//! packing; 0 = off). Bench-side pricing only; no library
//! behavior changes.

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_raw_facts, remove_patch, RawFact};
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{Instant, SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

/// Production gold set, copied from pack_precision.rs (§12.5):
/// (query, gold substrings that must co-occur in one fact, subject).
const PROD_QUERIES: [(&str, &[&str], &str); 16] = [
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
    (
        "What is the capital of the country where Albert Einstein was born?",
        &["capital of Germany is", "Berlin"],
        "Einstein",
    ),
];

struct Row {
    category: String,
    query: String,
    pack_facts: usize,
    pack_tokens: usize,
    gold_facts: usize,
    relevant: usize,
    owner_relevant: usize,
    foreign: usize,
}

fn run_queries(
    tok: &O200kTokenizer,
    store: &Store,
    index: &Index,
    cfg: &PackConfig,
    queries: &[(String, String, String)],
    own_pack: &str,
) -> Vec<Row> {
    let mut rows = Vec::new();
    for (category, query, gold) in queries {
        let qt = tok.encode_text(query);
        let cand_k: usize = std::env::var("CAND_K")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(64);
        let (scored, _seeds) = candidates_for_query(store, index, tok, query, &[], cand_k);
        let owner_cap: usize = std::env::var("OWNER_CAP")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(0);
        let scored: Vec<(babelea::fact::FactId, f64)> = if owner_cap > 0 {
            let mut per_owner: std::collections::HashMap<String, usize> =
                std::collections::HashMap::new();
            scored
                .into_iter()
                .filter(|(id, _)| {
                    let Some(f) = store.get(*id) else { return false };
                    let text = tok.decode(&f.block.tokens);
                    let subj = text.split(' ').next().unwrap_or("");
                    let owner = subj.split("::").next().unwrap_or(subj).to_string();
                    let n = per_owner.entry(owner).or_insert(0);
                    *n += 1;
                    *n <= owner_cap
                })
                .collect()
        } else {
            scored
        };
        let packed = pack(store, index, tok, &qt, &scored, cfg);
        let (mut gold_n, mut relevant, mut owner_relevant, mut foreign) = (0, 0, 0, 0);
        let owner = gold.split("::").next().unwrap_or("");
        for id in &packed.facts {
            let Some(f) = store.get(*id) else { continue };
            let text = tok.decode(&f.block.tokens);
            // Subject identity (cycle 45): the statement's leading
            // subject token is the gold subject, a qualified form
            // ending in it (`stdlib::malloc` for bare gold
            // `malloc`, the C subject-convention pricing), or a
            // member of it (`{gold}::member`, the historical
            // prefix rule). Verified identical on the seven-patch
            // base before use (SPEC §12.45).
            let subj = text.split(' ').next().unwrap_or("");
            if !gold.is_empty()
                && (subj == gold
                    || subj.ends_with(&format!("::{gold}"))
                    || subj.starts_with(&format!("{gold}::")))
            {
                gold_n += 1;
                relevant += 1;
            }
            if !owner.is_empty()
                && (subj == owner || subj.starts_with(&format!("{owner}::")))
            {
                owner_relevant += 1;
            }
            if f.source.pack != own_pack {
                foreign += 1;
            }
        }
        if std::env::var("DUMP").is_ok_and(|d| query.contains(&d)) {
            println!("DUMP {query} own={own_pack}");
            for id in &packed.facts {
                if let Some(f) = store.get(*id) {
                    println!("  [{}] {}", f.source.pack, tok.decode(&f.block.tokens));
                }
            }
        }
        rows.push(Row {
            category: category.clone(),
            query: query.clone(),
            pack_facts: packed.facts.len(),
            pack_tokens: packed.total_tokens,
            gold_facts: gold_n,
            relevant,
            owner_relevant,
            foreign,
        });
    }
    rows
}

fn summarize(label: &str, rows: &[Row]) {
    let gold_rows: Vec<&Row> = rows.iter().filter(|r| r.category != "unrelated").collect();
    let reach = gold_rows.iter().filter(|r| r.gold_facts > 0).count();
    let prec: Vec<f64> = gold_rows
        .iter()
        .filter(|r| r.pack_facts > 0)
        .map(|r| r.relevant as f64 / r.pack_facts as f64)
        .collect();
    let oprec: Vec<f64> = gold_rows
        .iter()
        .filter(|r| r.pack_facts > 0)
        .map(|r| r.owner_relevant as f64 / r.pack_facts as f64)
        .collect();
    let mean_oprec = if oprec.is_empty() {
        0.0
    } else {
        oprec.iter().sum::<f64>() / oprec.len() as f64
    };
    let mean_prec = if prec.is_empty() {
        0.0
    } else {
        prec.iter().sum::<f64>() / prec.len() as f64
    };
    let mean_tok = if gold_rows.is_empty() {
        0.0
    } else {
        gold_rows.iter().map(|r| r.pack_tokens).sum::<usize>() as f64 / gold_rows.len() as f64
    };
    let foreign: usize = rows.iter().map(|r| r.foreign).sum();
    let packed_total: usize = rows.iter().map(|r| r.pack_facts).sum();
    let leaked = rows
        .iter()
        .filter(|r| r.category == "unrelated" && r.pack_facts > 0)
        .count();
    let unrelated_n = rows.iter().filter(|r| r.category == "unrelated").count();
    println!(
        "{label}: gold reach {reach}/{} mean precision {mean_prec:.3} owner precision {mean_oprec:.3} \
         mean pack tokens {mean_tok:.0} foreign facts {foreign}/{packed_total} \
         unrelated leaked {leaked}/{unrelated_n}",
        gold_rows.len()
    );
    for cat in ["named", "symptom", "constraint"] {
        let sub: Vec<&&Row> = gold_rows.iter().filter(|r| r.category == cat).collect();
        if !sub.is_empty() {
            let r = sub.iter().filter(|x| x.gold_facts > 0).count();
            println!("  {cat}: reach {r}/{}", sub.len());
        }
    }
    for r in rows {
        if r.category != "unrelated" && r.gold_facts == 0 {
            println!("  MISS [{}] pack={} tok={} {}", r.category, r.pack_facts, r.pack_tokens, r.query);
        }
        if r.category == "unrelated" && r.pack_facts > 0 {
            println!("  LEAK pack={} tok={} {}", r.pack_facts, r.pack_tokens, r.query);
        }
    }
}

struct Patch {
    name: String,
    raws: Vec<RawFact>,
    queries: Vec<(String, String, String)>,
}

fn load_patch(spec: &str, tok: &O200kTokenizer) -> Patch {
    let parts: Vec<&str> = spec.splitn(3, '=').collect();
    assert!(parts.len() == 3, "patch spec name=facts.tsv=queries.tsv: {spec}");
    let facts_text = std::fs::read_to_string(parts[1]).unwrap();
    let mut raws: Vec<RawFact> = Vec::new();
    for line in facts_text.lines() {
        let f: Vec<&str> = line.splitn(4, '\t').collect();
        if f.len() < 3 {
            continue;
        }
        let aliases = if f.len() == 4 {
            f[3].split(';')
                .filter(|a| !a.is_empty())
                .filter_map(|a| a.split_once('='))
                .map(|(s, a)| (s.to_string(), a.to_string()))
                .collect()
        } else {
            Vec::new()
        };
        raws.push(RawFact {
            statement: f[2].to_string(),
            source_span: (0, 0),
            aliases,
            title: Some(f[1].to_string()),
        });
    }
    let stmt_tokens: usize = raws.iter().map(|r| tok.encode_text(&r.statement).len()).sum();
    println!(
        "{}: {} statements, {} statement tokens (o200k, titles excluded)",
        parts[0],
        raws.len(),
        stmt_tokens
    );
    let queries = std::fs::read_to_string(parts[2])
        .unwrap()
        .lines()
        .filter(|l| !l.trim().is_empty())
        .map(|l| {
            let f: Vec<&str> = l.split('\t').collect();
            (
                f[0].to_string(),
                f[1].to_string(),
                f.get(2).unwrap_or(&"").to_string(),
            )
        })
        .collect();
    Patch {
        name: parts[0].to_string(),
        raws,
        queries,
    }
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 2 {
        eprintln!(
            "usage: coding_corpus_bench <statements.txt> <name=facts.tsv=queries.tsv> [...]"
        );
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let base = today();
    let budget: usize = std::env::var("BUDGET")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(500);
    let cfg = PackConfig {
        budget_tokens: budget,
        reference_day: Some(base),
        ..PackConfig::default()
    };
    println!("budget={budget}");

    let patches: Vec<Patch> = args[1..].iter().map(|s| load_patch(s, &tok)).collect();
    let prod_text = std::fs::read_to_string(&args[0]).unwrap();
    let ingest_prod = |store: &mut Store, index: &mut Index| {
        for line in prod_text.lines().filter(|l| !l.trim().is_empty()) {
            ingest(store, index, &SentenceAtomizer, &tok, line, "wikidata-batch-003", base);
        }
    };
    let store_stats = |label: &str, store: &Store, t0: Instant| {
        println!(
            "{label}: facts={} active={} superseded={} in {:.2}s",
            store.len(),
            store.active_facts().count(),
            store.len() - store.active_facts().count(),
            t0.elapsed().as_secs_f64()
        );
    };

    // Each patch alone.
    for p in &patches {
        let t0 = Instant::now();
        let mut store = Store::new();
        let mut index = Index::new();
        ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base);
        store_stats(&format!("{}-only store", p.name), &store, t0);
        let rows = run_queries(&tok, &store, &index, &cfg, &p.queries, &p.name);
        summarize(&format!("{} queries / {}-only", p.name, p.name), &rows);
    }

    // All coding patches together (no production).
    if patches.len() > 1 {
        let t0 = Instant::now();
        let mut store = Store::new();
        let mut index = Index::new();
        for p in &patches {
            ingest_raw_facts(&mut store, &mut index, &tok, &p.raws, &p.name, base);
        }
        store_stats("coding-mix store", &store, t0);
        for p in &patches {
            let rows = run_queries(&tok, &store, &index, &cfg, &p.queries, &p.name);
            summarize(&format!("{} queries / coding-mix", p.name), &rows);
        }
    }

    // Production alone.
    let t0 = Instant::now();
    let mut pstore = Store::new();
    let mut pindex = Index::new();
    ingest_prod(&mut pstore, &mut pindex);
    store_stats("prod-only store", &pstore, t0);
    let prod_rows = run_prod(&tok, &pstore, &pindex, &cfg);
    summarize("PROD queries / prod-only", &prod_rows);

    // Full mix: production first, then coding patches in arg order.
    let t0 = Instant::now();
    let mut mstore = Store::new();
    let mut mindex = Index::new();
    ingest_prod(&mut mstore, &mut mindex);
    for p in &patches {
        ingest_raw_facts(&mut mstore, &mut mindex, &tok, &p.raws, &p.name, base);
    }
    store_stats("full-mix store", &mstore, t0);
    for p in &patches {
        let rows = run_queries(&tok, &mstore, &mindex, &cfg, &p.queries, &p.name);
        summarize(&format!("{} queries / full-mix", p.name), &rows);
    }
    let prod_rows = run_prod(&tok, &mstore, &mindex, &cfg);
    summarize("PROD queries / full-mix", &prod_rows);

    // Patch removal, reverse order: production gold after each
    // removal; final counts must equal prod-only exactly.
    for p in patches.iter().rev() {
        let removed = remove_patch(&mut mstore, &mut mindex, &p.name, &tok, base);
        println!(
            "after remove_patch({}): removed={removed} facts={} active={}",
            p.name,
            mstore.len(),
            mstore.active_facts().count()
        );
        let prod_rows = run_prod(&tok, &mstore, &mindex, &cfg);
        summarize(
            &format!("PROD queries / after {} removal", p.name),
            &prod_rows,
        );
    }
    println!(
        "final counts_equal_prod_only={} (facts={} active={} vs prod-only facts={} active={})",
        mstore.len() == pstore.len()
            && mstore.active_facts().count() == pstore.active_facts().count(),
        mstore.len(),
        mstore.active_facts().count(),
        pstore.len(),
        pstore.active_facts().count()
    );
}

fn run_prod(
    tok: &O200kTokenizer,
    store: &Store,
    index: &Index,
    cfg: &PackConfig,
) -> Vec<Row> {
    let mut rows = Vec::new();
    for (query, gold, subject) in PROD_QUERIES {
        let qt = tok.encode_text(query);
        let cand_k: usize = std::env::var("CAND_K")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(64);
        let (scored, _seeds) = candidates_for_query(store, index, tok, query, &[], cand_k);
        let owner_cap: usize = std::env::var("OWNER_CAP")
            .ok()
            .and_then(|v| v.parse().ok())
            .unwrap_or(0);
        let scored: Vec<(babelea::fact::FactId, f64)> = if owner_cap > 0 {
            let mut per_owner: std::collections::HashMap<String, usize> =
                std::collections::HashMap::new();
            scored
                .into_iter()
                .filter(|(id, _)| {
                    let Some(f) = store.get(*id) else { return false };
                    let text = tok.decode(&f.block.tokens);
                    let subj = text.split(' ').next().unwrap_or("");
                    let owner = subj.split("::").next().unwrap_or(subj).to_string();
                    let n = per_owner.entry(owner).or_insert(0);
                    *n += 1;
                    *n <= owner_cap
                })
                .collect()
        } else {
            scored
        };
        let packed = pack(store, index, tok, &qt, &scored, cfg);
        let (mut gold_n, mut relevant, mut foreign) = (0, 0, 0);
        for id in &packed.facts {
            let Some(f) = store.get(*id) else { continue };
            let text = tok.decode(&f.block.tokens);
            if gold.iter().all(|g| text.contains(g)) {
                gold_n += 1;
            }
            if text.contains(subject) {
                relevant += 1;
            }
            if f.source.pack != "wikidata-batch-003" {
                foreign += 1;
            }
        }
        rows.push(Row {
            category: "prod".to_string(),
            query: query.to_string(),
            pack_facts: packed.facts.len(),
            pack_tokens: packed.total_tokens,
            gold_facts: gold_n,
            relevant,
            owner_relevant: relevant,
            foreign,
        });
    }
    rows
}
