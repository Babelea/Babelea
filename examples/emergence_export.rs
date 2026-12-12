//! Cycle-18 emergence measurement (SPEC §12.18): held-out
//! compositional tasks over a fictional corpus
//! (`bench/emergence/generate.py`). Pack-level separation first:
//! premise presence (all needed premises in pack, mean premise
//! recall), conclusion presence (a materialized derived fact
//! stating the conclusion is in pack), and reach (all premises
//! OR conclusion). Reader prompts are exported for none /
//! babelea250 / babelea500 / oracle (premises only — the reader
//! derivation ceiling given premises guaranteed); raw BM25 is
//! added on the Python side at the same budget.
//!
//! Usage: `cargo run --release --example emergence_export --
//! <corpus.txt> <tasks.tsv> <prompts_out.jsonl>`
//! `BABELEA_EMERGE=0` disables the cycle-18 derivation algebra
//! (before/after with one binary).

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::candidates_for_query;
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashMap;
use std::time::{Instant, SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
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

fn prompt(question: &str, evidence: Option<&str>) -> String {
    match evidence {
        None => format!(
            "Answer the question. Reply with only the answer, nothing else.\n\nQuestion: {question}\nAnswer:"
        ),
        Some(ev) => format!(
            "Answer the question using only the evidence below. Reply with only the answer, nothing else.\n\nEvidence:\n{ev}\n\nQuestion: {question}\nAnswer:"
        ),
    }
}

struct Task {
    id: String,
    family: String,
    answer_type: String,
    answer: String,
    conclusion: String,
    question: String,
    premises: Vec<String>,
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 3 {
        eprintln!("usage: emergence_export <corpus.txt> <tasks.tsv> <prompts_out.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let corpus_text = std::fs::read_to_string(&args[0]).unwrap();
    let lines: Vec<&str> = corpus_text
        .lines()
        .filter(|l| !l.trim().is_empty())
        .collect();
    let tasks_text = std::fs::read_to_string(&args[1]).unwrap();
    let tasks: Vec<Task> = tasks_text
        .lines()
        .filter(|l| !l.trim().is_empty())
        .map(|l| {
            let f: Vec<&str> = l.split('\t').collect();
            Task {
                id: f[0].to_string(),
                family: f[1].to_string(),
                answer_type: f[2].to_string(),
                answer: f[3].to_string(),
                conclusion: f[4].to_string(),
                question: f[5].to_string(),
                premises: f[6].split('\u{1f}').map(|s| s.to_string()).collect(),
            }
        })
        .collect();

    let base = today();
    let mut store = Store::new();
    let mut index = Index::new();
    let t0 = Instant::now();
    for line in &lines {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            line,
            "emergence",
            base,
        );
    }
    let ingest_secs = t0.elapsed().as_secs_f64();
    let derived: Vec<_> = store
        .active_facts()
        .filter(|f| !f.derived_from.is_empty())
        .collect();
    let mut by_kind: HashMap<String, usize> = HashMap::new();
    let mut by_depth: HashMap<u8, usize> = HashMap::new();
    for f in &derived {
        let kind = match &f.relation {
            Some(r) => format!("{:?}", r.kind),
            None => format!("terminal:{}", f.predicate.as_deref().unwrap_or("?")),
        };
        *by_kind.entry(kind).or_default() += 1;
        *by_depth.entry(f.derivation_depth).or_default() += 1;
    }
    let mut kinds: Vec<_> = by_kind.into_iter().collect();
    kinds.sort();
    let mut depths: Vec<_> = by_depth.into_iter().collect();
    depths.sort();
    println!(
        "store facts={} active={} derived_active={} corpus={} ingest_seconds={:.3}",
        store.len(),
        store.active_facts().count(),
        derived.len(),
        lines.len(),
        ingest_secs
    );
    println!("derived by kind: {kinds:?} by depth: {depths:?}");

    // Conclusion existence in store (before packing): the
    // materialization rate, separate from pack presence.
    let active_texts: Vec<String> = store
        .active_facts()
        .map(|f| tok.decode(&f.block.tokens))
        .collect();

    let mut out = String::new();
    // family -> [n, all_premises250, premise_hits, premise_total,
    //             conclusion250, reach250, all_premises500,
    //             conclusion500, reach500, conclusion_in_store,
    //             conclusion_defined, pack_tok250]
    let mut fam: HashMap<String, [usize; 12]> = HashMap::new();
    for task in &tasks {
        let row = fam.entry(task.family.clone()).or_default();
        row[0] += 1;
        if !task.conclusion.is_empty() {
            row[10] += 1;
            if active_texts.iter().any(|t| t == &task.conclusion) {
                row[9] += 1;
            }
        }
        for (budget, slot) in [(250usize, 0usize), (500usize, 1usize)] {
            let cfg = PackConfig {
                budget_tokens: budget,
                reference_day: Some(base),
                ..PackConfig::default()
            };
            let qt = tok.encode_text(&task.question);
            let (scored, _seeds) =
                candidates_for_query(&store, &index, &tok, &task.question, &[], 64);
            let packed = pack(&store, &index, &tok, &qt, &scored, &cfg);
            if budget == 250
                && std::env::var("BABELEA_EMERGE_DEBUG").is_ok_and(|v| v == task.id)
            {
                println!("DEBUG {} q={}", task.id, task.question);
                for e in babelea::entities::extract_entities(&task.question, &tok) {
                    println!("  entity {:?} {:?}", e.surface, e.kind);
                }
                for (id, score) in scored.iter().take(20) {
                    let text = store
                        .get(*id)
                        .map(|f| tok.decode(&f.block.tokens))
                        .unwrap_or_default();
                    println!(
                        "  cand {score:.3} packed={} premise={} {text}",
                        packed.facts.contains(id),
                        task.premises.contains(&text)
                    );
                }
            }
            let pack_texts: Vec<String> = packed
                .facts
                .iter()
                .filter_map(|id| store.get(*id))
                .map(|f| tok.decode(&f.block.tokens))
                .collect();
            let hits = task
                .premises
                .iter()
                .filter(|p| pack_texts.iter().any(|t| t == *p))
                .count();
            let all_prem = hits == task.premises.len();
            let concl = !task.conclusion.is_empty()
                && pack_texts.iter().any(|t| t == &task.conclusion);
            let row = fam.entry(task.family.clone()).or_default();
            if slot == 0 {
                row[1] += all_prem as usize;
                row[2] += hits;
                row[3] += task.premises.len();
                row[4] += concl as usize;
                row[5] += (all_prem || concl) as usize;
                row[11] += packed.total_tokens;
            } else {
                row[6] += all_prem as usize;
                row[7] += concl as usize;
                row[8] += (all_prem || concl) as usize;
            }
            // Reader prompts: babelea at both budgets.
            let evidence = pack_texts.join("\n");
            out.push_str(&format!(
                "{{\"id\":\"{}\",\"family\":\"{}\",\"condition\":\"babelea{}\",\"gold\":\"{}\",\"answer_type\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"premises_in_pack\":{},\"premises_total\":{},\"conclusion_in_pack\":{},\"prompt\":\"{}\"}}\n",
                json_escape(&task.id),
                json_escape(&task.family),
                budget,
                json_escape(&task.answer),
                json_escape(&task.answer_type),
                packed.facts.len(),
                packed.total_tokens,
                hits,
                task.premises.len(),
                concl,
                json_escape(&prompt(&task.question, Some(&evidence))),
            ));
        }
        // none + oracle prompts.
        out.push_str(&format!(
            "{{\"id\":\"{}\",\"family\":\"{}\",\"condition\":\"none\",\"gold\":\"{}\",\"answer_type\":\"{}\",\"pack_facts\":0,\"pack_tokens\":0,\"premises_in_pack\":0,\"premises_total\":{},\"conclusion_in_pack\":false,\"prompt\":\"{}\"}}\n",
            json_escape(&task.id),
            json_escape(&task.family),
            json_escape(&task.answer),
            json_escape(&task.answer_type),
            task.premises.len(),
            json_escape(&prompt(&task.question, None)),
        ));
        let oracle_evidence = task.premises.join("\n");
        let oracle_tokens: usize = task
            .premises
            .iter()
            .map(|p| tok.encode_text(p).len())
            .sum();
        out.push_str(&format!(
            "{{\"id\":\"{}\",\"family\":\"{}\",\"condition\":\"oracle\",\"gold\":\"{}\",\"answer_type\":\"{}\",\"pack_facts\":{},\"pack_tokens\":{},\"premises_in_pack\":{},\"premises_total\":{},\"conclusion_in_pack\":false,\"prompt\":\"{}\"}}\n",
            json_escape(&task.id),
            json_escape(&task.family),
            json_escape(&task.answer),
            json_escape(&task.answer_type),
            task.premises.len(),
            oracle_tokens,
            task.premises.len(),
            task.premises.len(),
            json_escape(&prompt(&task.question, Some(&oracle_evidence))),
        ));
    }
    std::fs::write(&args[2], out).unwrap();

    let mut fams: Vec<_> = fam.into_iter().collect();
    fams.sort();
    let mut tot = [0usize; 12];
    for (name, r) in &fams {
        for i in 0..12 {
            tot[i] += r[i];
        }
        println!(
            "FAMILY {name:12} n={} all_prem250={} prem_recall250={:.3} concl250={} reach250={} all_prem500={} concl500={} reach500={} concl_store={}/{} avg_tok250={:.0}",
            r[0], r[1], r[2] as f64 / r[3].max(1) as f64, r[4], r[5],
            r[6], r[7], r[8], r[9], r[10], r[11] as f64 / r[0] as f64
        );
    }
    println!(
        "TOTAL n={} all_prem250={} prem_recall250={:.3} concl250={} reach250={} all_prem500={} concl500={} reach500={} concl_store={}/{} avg_tok250={:.0}",
        tot[0], tot[1], tot[2] as f64 / tot[3].max(1) as f64, tot[4],
        tot[5], tot[6], tot[7], tot[8], tot[9], tot[10],
        tot[11] as f64 / tot[0] as f64
    );
}
