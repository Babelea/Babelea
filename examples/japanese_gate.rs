//! Japanese gate calibration (SPEC §11.7 open question, cycle 3):
//! ingest the production statements with the Japanese alias sidecar
//! and measure, per query, the gate evidence distribution — best
//! content score, shared content tokens, entity-shared flag — plus
//! pack size and gold presence, for three Japanese sets (relevant;
//! unrelated how-to naming store entities; unrelated with no store
//! entity) and the English production-gate sets as invariance
//! control. Anchors extracted from each query are printed too, so
//! whether anchor weighting reaches Japanese entity names is
//! measured, not assumed.
//!
//! Usage: `cargo run --release --example japanese_gate --
//! <statements.txt> <aliases.jsonl>`

#[path = "shared/alias_file.rs"]
mod alias_file;

use babelea::atomize::SentenceAtomizer;
use babelea::fact::Day;
use babelea::index::Index;
use babelea::ingest::ingest_with_aliases;
use babelea::pack::{pack, PackConfig};
use babelea::retrieve::{candidates_for_query, content_query_tokens, gate_evidence, query_anchors};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::time::{SystemTime, UNIX_EPOCH};

/// Cycle-4 sweep overrides (SPEC §12.7):
/// BABELEA_ENTITY_SAT=<f>, BABELEA_MARGINAL_RATIO=<f>,
/// BABELEA_PRED_EXEMPT=1 (before = ENTITY_SAT=1,
/// MARGINAL_RATIO=0).
fn cycle4_overrides(cfg: &mut PackConfig) {
    if let Ok(v) = std::env::var("BABELEA_ENTITY_SAT") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.entity_saturation = f;
        }
    }
    if std::env::var("BABELEA_MARGINAL_FLOOR").is_ok_and(|v| v == "1") {
        cfg.min_marginal_gain_ratio = cfg.min_relative_score;
    }
    if let Ok(v) = std::env::var("BABELEA_MARGINAL_RATIO") {
        if let Ok(f) = v.parse::<f64>() {
            cfg.min_marginal_gain_ratio = f;
        }
    }
    if std::env::var("BABELEA_PRED_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.predicate_evidence_exempt = true;
    }
    if std::env::var("BABELEA_DERIVED_EXEMPT").is_ok_and(|v| v == "0") {
        cfg.derived_predicate_exempt = false;
    }
    if std::env::var("BABELEA_DERIVED_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.derived_predicate_exempt = true;
    }
    if std::env::var("BABELEA_SUBJECT_EXEMPT").is_ok_and(|v| v == "1") {
        cfg.predicate_exempt_requires_subject_anchor = true;
    }
    if std::env::var("BABELEA_SUBJECT_EXEMPT").is_ok_and(|v| v == "0") {
        cfg.predicate_exempt_requires_subject_anchor = false;
    }
}

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

/// Japanese relevant: the §11.7 set of 11 plus capitals / languages /
/// occupations whose gold facts and Japanese surfaces are verified
/// in the batch-3 store. Gold = substrings that must all appear in
/// one packed fact.
const JA_RELEVANT: [(&str, [&str; 2]); 30] = [
    ("オディシャ州の首都は？", ["capital of Odisha is", "Bhubaneswar"]),
    ("アインシュタインはどこで生まれた？", ["Einstein was born in", "Ulm"]),
    ("アインシュタインはいつ生まれた？", ["Einstein was born on", "1879"]),
    ("フランスの首都は？", ["capital of France is", "Paris"]),
    ("フランスの公用語は？", ["official language of France is", "French"]),
    ("ドイツの首都は？", ["capital of Germany is", "Berlin"]),
    ("カール・マルクスはどこで生まれた？", ["Karl Marx was born in", "Trier"]),
    ("日本の首都は？", ["capital of Japan is", "Tokyo"]),
    ("アイザック・ニュートンの職業は？", ["Newton's occupation is", ""]),
    ("イタリアの首都は？", ["capital of Italy is", "Rome"]),
    ("オリッサ州の首都は？", ["capital of Odisha is", "Bhubaneswar"]),
    ("イギリスの首都は？", ["capital of United Kingdom is", "London"]),
    ("アメリカ合衆国の首都は？", ["capital of United States is", "Washington"]),
    ("ロシアの首都は？", ["capital of Russia is", "Moscow"]),
    ("スペインの首都は？", ["capital of Spain is", "Madrid"]),
    ("カナダの首都は？", ["capital of Canada is", "Ottawa"]),
    ("オーストラリアの首都は？", ["capital of Australia is", "Canberra"]),
    ("韓国の首都は？", ["capital of South Korea is", "Seoul"]),
    ("インドの首都は？", ["capital of India is", "New Delhi"]),
    ("ブラジルの首都は？", ["capital of Brazil is", "Brasília"]),
    ("エジプトの首都は？", ["capital of Egypt is", "Cairo"]),
    ("トルコの首都は？", ["capital of Turkey is", "Ankara"]),
    ("メキシコの首都は？", ["capital of Mexico is", "Mexico City"]),
    ("アルゼンチンの首都は？", ["capital of Argentina is", "Buenos Aires"]),
    ("日本の公用語は？", ["official language of Japan is", "Japanese"]),
    ("ドイツの公用語は？", ["official language of Germany is", "German"]),
    ("イタリアの公用語は？", ["official language of Italy is", "Italian"]),
    ("スペインの公用語は？", ["official language of Spain is", "Spanish"]),
    ("ウィリアム・シェイクスピアの職業は？", ["Shakespeare's occupation is", ""]),
    ("アイザック・ニュートンはどこで生まれた？", ["Newton was born in", "Woolsthorpe"]),
];

/// Unrelated, type A: how-to / advice questions naming everyday
/// things that are themselves store entities with Japanese
/// surfaces. No stored fact answers them; any pack is leakage.
const JA_UNRELATED_ENTITY: [&str; 12] = [
    "チョコレートケーキの作り方は？",
    "自転車のタイヤはどうやって交換する？",
    "ギターを上手に弾くコツは？",
    "ピアノを上手に弾くにはどうすればいい？",
    "コーヒーの美味しい淹れ方は？",
    "犬のしつけ方は？",
    "車のオイル交換の方法は？",
    "パンの焼き方は？",
    "寿司の握り方は？",
    "サッカーが上手くなる練習法は？",
    "写真を綺麗に撮るコツは？",
    "スマホのバッテリーを長持ちさせるには？",
];

/// Unrelated, type B: no store entity named; ephemeral, personal,
/// or general-advice questions. Any pack is leakage.
const JA_UNRELATED_PLAIN: [&str; 12] = [
    "明日の天気はどうなる？",
    "宝くじの当選番号を教えて",
    "近くのコンビニはどこにある？",
    "頭痛がする時はどうすればいい？",
    "眠れない夜の対処法は？",
    "ダイエットのコツを教えて",
    "英語の勉強法を教えて",
    "お金持ちになる方法は？",
    "彼女を作るにはどうすればいい？",
    "今日の晩ご飯は何がいい？",
    "筋肉を大きくするには何を食べればいい？",
    "集中力を高める方法は？",
];

/// Japanese relevant WITHOUT a registered predicate word (cycle 4):
/// the query asks about a stored relation through an interrogative
/// or relation-class expression （どこ/いつ/誰/何語/言語/何をしていた/
/// どこの国/中心都市はどこ) instead of the property's Japanese label
/// （首都/公用語/職業/生まれ...). On the cycle-3 gate these pack empty
/// (predicate-word evidence fails); gold facts and Japanese surfaces
/// are verified in the batch-3 store. `pred=` in the output must read
/// false for every row — that is what makes the set predicate-less.
const JA_NOPRED: [(&str, [&str; 2]); 22] = [
    ("フランスの言語は？", ["official language of France is", "French"]),
    ("フランスでは何語が話されている？", ["official language of France is", "French"]),
    ("ドイツの言語は？", ["official language of Germany is", "German"]),
    ("日本では何語が話されている？", ["official language of Japan is", "Japanese"]),
    ("パリはどこにある？", ["Paris is located in", "France"]),
    ("東京はどこにある？", ["Tokyo is located in", "Japan"]),
    ("ベルリンはどこにある？", ["Berlin is located in", "Germany"]),
    ("エッフェル塔はどこにある？", ["Eiffel Tower is located in", "France"]),
    ("アインシュタインが亡くなったのはどこ？", ["Einstein died in", "Princeton"]),
    ("ニュートンが亡くなったのはどこ？", ["Newton died in", ""]),
    ("アインシュタインが亡くなったのはいつ？", ["Einstein died on", "1955"]),
    ("ニュートンが亡くなったのはいつ？", ["Newton died on", "1727"]),
    ("エッフェル塔はいつできた？", ["Eiffel Tower was founded on", "1887"]),
    ("ウィキペディアはいつできた？", ["Wikipedia was founded on", "2001"]),
    ("自由の女神像は誰が作った？", ["Statue of Liberty was created by", ""]),
    ("ウィキペディアは誰が作った？", ["Wikipedia was created by", "Jimmy Wales"]),
    ("ミッキーマウスは誰が作った？", ["Mickey Mouse was created by", "Walt Disney"]),
    ("ニュートンは何をしていた人？", ["Newton's occupation is", ""]),
    ("シェイクスピアは何をしていた人？", ["Shakespeare's occupation is", ""]),
    ("アインシュタインはどこの国の人？", ["Einstein is a citizen of", ""]),
    ("フランスの中心都市はどこ？", ["capital of France is", "Paris"]),
    ("ドイツの中心都市はどこ？", ["capital of Germany is", "Berlin"]),
];

/// English predicate-less relevant (cycle 4 control): the same
/// shapes in English, to measure whether English has the same
/// defect (its gate has no predicate-word condition, so the
/// expectation is no — measured, not assumed).
const EN_NOPRED: [(&str, [&str; 2]); 6] = [
    ("What language do people speak in France?", ["official language of France is", "French"]),
    ("Where is Paris?", ["Paris is located in", "France"]),
    ("When did Einstein die?", ["Einstein died on", "1955"]),
    ("Who created Wikipedia?", ["Wikipedia was created by", "Jimmy Wales"]),
    ("What did Newton do for a living?", ["Newton's occupation is", ""]),
    ("In which country is Tokyo?", ["Tokyo is located in", "Japan"]),
];

const EN_RELEVANT: [&str; 14] = [
    "Where was Albert Einstein born?",
    "When was Albert Einstein born?",
    "Where did Albert Einstein die?",
    "What is Albert Einstein's occupation?",
    "What is the capital of France?",
    "What is the official language of France?",
    "What is the capital of Germany?",
    "Where was Karl Marx born?",
    "When was Karl Marx born?",
    "What is the capital of Japan?",
    "What is the official language of Japan?",
    "Where was Isaac Newton born?",
    "What is Isaac Newton's occupation?",
    "What is the capital of Italy?",
];

const EN_UNRELATED: [&str; 10] = [
    "How do I bake a chocolate cake?",
    "How do I fix a leaking faucet?",
    "What is the best way to learn guitar?",
    "How do I change a bicycle tire?",
    "What is a good recipe for pancakes?",
    "How can I improve my credit score?",
    "How do I remove a stripped screw?",
    "What should I pack for a beach vacation?",
    "How do I stop my dog from barking?",
    "How can I fall asleep faster?",
];

struct Row {
    pack_facts: usize,
    pack_tokens: usize,
    /// Best content score over candidates, and that fact's shared /
    /// entity flags and shared token texts.
    best_content: f64,
    best_shared: usize,
    best_entity: bool,
    shared_texts: Vec<String>,
    /// Best content score among facts satisfying the evidence
    /// condition (shared >= 2 or entity-shared); 0 if none.
    best_qualifying: f64,
    anchors: usize,
    gold: Option<bool>,
    /// Whether any candidate shares a whole registered predicate
    /// word with the query (the §11.7 gate condition).
    predicate_word: bool,
    /// Whether any candidate's property id matches the query's
    /// interrogative class with a whole entity alias in the query
    /// (the cycle-4 gate route).
    interrogative: bool,
}

fn measure(
    tok: &O200kTokenizer,
    store: &Store,
    index: &Index,
    query: &str,
    gold: Option<&[&str]>,
    cfg: &PackConfig,
) -> Row {
    let qt = tok.encode_text(query);
    let cq = content_query_tokens(tok, &qt);
    let (scored, _seeds) = candidates_for_query(store, index, tok, query, &[], cand_k());
    let mut best = (0.0f64, 0usize, false, Vec::new());
    let mut best_qualifying = 0.0f64;
    let mut predicate_word = false;
    let mut interrogative = false;
    for (id, _) in &scored {
        let Some(f) = store.get(*id) else { continue };
        if f.superseded_by.is_some() {
            continue;
        }
        let ev = gate_evidence(index, f, &cq, &qt, tok);
        if ev.shared_content >= 2 || ev.entity_shared {
            best_qualifying = best_qualifying.max(ev.content_score);
        }
        predicate_word |= ev.predicate_word_shared;
        interrogative |= ev.interrogative_shared && ev.whole_entity_shared;
        if ev.content_score > best.0 {
            let mut seen = std::collections::HashSet::new();
            let texts: Vec<String> = f
                .surface_tokens
                .iter()
                .filter(|t| cq.contains(t) && seen.insert(**t))
                .map(|t| tok.decode(&[*t]))
                .collect();
            best = (ev.content_score, ev.shared_content, ev.entity_shared, texts);
        }
    }
    let p = pack(store, index, tok, &qt, &scored, cfg);
    let gold = gold.map(|g| {
        p.facts.iter().filter_map(|id| store.get(*id)).any(|f| {
            let text = tok.decode(&f.block.tokens);
            g.iter().filter(|s| !s.is_empty()).all(|s| text.contains(s))
        })
    });
    Row {
        pack_facts: p.facts.len(),
        pack_tokens: p.total_tokens,
        best_content: best.0,
        best_shared: best.1,
        best_entity: best.2,
        shared_texts: best.3,
        best_qualifying,
        anchors: query_anchors(tok, query).len(),
        gold,
        predicate_word,
        interrogative,
    }
}

fn summary(label: &str, rows: &[Row]) {
    let mut contents: Vec<f64> = rows.iter().map(|r| r.best_content).collect();
    contents.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let mut quals: Vec<f64> = rows.iter().map(|r| r.best_qualifying).collect();
    quals.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let packs = rows.iter().filter(|r| r.pack_facts > 0).count();
    let avg_facts = rows.iter().map(|r| r.pack_facts).sum::<usize>() as f64 / rows.len() as f64;
    let avg_tok = rows.iter().map(|r| r.pack_tokens).sum::<usize>() as f64 / rows.len() as f64;
    let pred = rows.iter().filter(|r| r.predicate_word).count();
    let inter = rows.iter().filter(|r| r.interrogative).count();
    println!("   predicate-word shared: {pred}/{} interrogative route: {inter}/{}", rows.len(), rows.len());
    println!(
        "== {label}: n={} packs_nonempty={packs} avg_pack={avg_facts:.1}facts/{avg_tok:.0}tok \
         content[min/med/max]={:.2}/{:.2}/{:.2} qualifying[min/med/max]={:.2}/{:.2}/{:.2}",
        rows.len(),
        contents.first().copied().unwrap_or(0.0),
        contents[contents.len() / 2],
        contents.last().copied().unwrap_or(0.0),
        quals.first().copied().unwrap_or(0.0),
        quals[quals.len() / 2],
        quals.last().copied().unwrap_or(0.0),
    );
}

fn cand_k() -> usize {
    // Bench-side pricing knob (cycle 68): CAND_K env, default 64
    // (the library caller default); no library behavior change.
    std::env::var("CAND_K")
        .ok()
        .and_then(|v| v.parse().ok())
        .unwrap_or(64)
}

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.len() < 2 {
        eprintln!("usage: japanese_gate <statements.txt> <aliases.jsonl>");
        std::process::exit(2);
    }
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(&args[0]).unwrap();
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();
    let aliases = alias_file::read_aliases(&args[1]);
    let base = today();
    let mut store = Store::new();
    let mut index = Index::new();
    for (i, line) in lines.iter().enumerate() {
        let pairs = aliases.get(i).cloned().unwrap_or_default();
        ingest_with_aliases(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            line,
            &pairs,
            "wikidata",
            base,
        );
    }
    println!(
        "store: facts={} active={} statements={} alias_lines={}",
        store.len(),
        store.active_facts().count(),
        lines.len(),
        aliases.len()
    );
    let mut cfg = PackConfig::default();
    cycle4_overrides(&mut cfg);

    let mut rows = Vec::new();
    let mut gold_ok = 0usize;
    println!("\nJA RELEVANT");
    for (q, gold) in JA_RELEVANT {
        let r = measure(&tok, &store, &index, q, Some(&gold),&cfg);
        gold_ok += r.gold.unwrap_or(false) as usize;
        println!(
            "  pack={:3} content={:6.2} qual={:6.2} shared={} entity={} anchors={} gold={} pred={} shared_tokens={:?} {q}",
            r.pack_facts,
            r.best_content,
            r.best_qualifying,
            r.best_shared,
            r.best_entity,
            r.anchors,
            if r.gold.unwrap_or(false) { "YES" } else { "no" },
            r.predicate_word,
            r.shared_texts,
        );
        rows.push(r);
    }
    summary("JA RELEVANT", &rows);
    println!("JA RELEVANT gold {gold_ok}/{}", JA_RELEVANT.len());

    let mut rows = Vec::new();
    let mut gold_ok = 0usize;
    println!("\nJA NOPRED (predicate-word-less relevant, cycle 4)");
    for (q, gold) in JA_NOPRED {
        let r = measure(&tok, &store, &index, q, Some(&gold), &cfg);
        gold_ok += r.gold.unwrap_or(false) as usize;
        println!(
            "  pack={:3} content={:6.2} qual={:6.2} shared={} entity={} anchors={} gold={} pred={} shared_tokens={:?} {q}",
            r.pack_facts,
            r.best_content,
            r.best_qualifying,
            r.best_shared,
            r.best_entity,
            r.anchors,
            if r.gold.unwrap_or(false) { "YES" } else { "no" },
            r.predicate_word,
            r.shared_texts,
        );
        rows.push(r);
    }
    summary("JA NOPRED", &rows);
    println!("JA NOPRED gold {gold_ok}/{}", JA_NOPRED.len());

    let mut rows = Vec::new();
    let mut gold_ok = 0usize;
    println!("\nEN NOPRED (predicate-less relevant control, cycle 4)");
    for (q, gold) in EN_NOPRED {
        let r = measure(&tok, &store, &index, q, Some(&gold), &cfg);
        gold_ok += r.gold.unwrap_or(false) as usize;
        println!(
            "  pack={:3} content={:6.2} qual={:6.2} shared={} entity={} anchors={} gold={} pred={} {q}",
            r.pack_facts,
            r.best_content,
            r.best_qualifying,
            r.best_shared,
            r.best_entity,
            r.anchors,
            if r.gold.unwrap_or(false) { "YES" } else { "no" },
            r.predicate_word,
        );
        rows.push(r);
    }
    summary("EN NOPRED", &rows);
    println!("EN NOPRED gold {gold_ok}/{}", EN_NOPRED.len());

    for (label, queries) in [
        ("JA UNRELATED entity-howto", &JA_UNRELATED_ENTITY[..]),
        ("JA UNRELATED plain", &JA_UNRELATED_PLAIN[..]),
    ] {
        println!("\n{label}");
        let mut rows = Vec::new();
        for q in queries {
            let r = measure(&tok, &store, &index, q, None,&cfg);
            println!(
                "  pack={:3} content={:6.2} qual={:6.2} shared={} entity={} anchors={} pred={} shared_tokens={:?} {q}",
                r.pack_facts, r.best_content, r.best_qualifying, r.best_shared, r.best_entity,
                r.anchors, r.predicate_word, r.shared_texts,
            );
            rows.push(r);
        }
        summary(label, &rows);
    }

    if let Some(q) = args.get(2) {
        let (scored, seeds) = candidates_for_query(&store, &index, &tok, q, &[], cand_k());
        println!("\nDEBUG {q} seeds={seeds} candidates={}", scored.len());
        for (i, (id, s)) in scored.iter().take(25).enumerate() {
            let f = store.get(*id).unwrap();
            println!("  {i} score={s:.2} {}", tok.decode(&f.block.tokens));
        }
        let qt = tok.encode_text(q);
        let p = pack(&store, &index, &tok, &qt, &scored, &cfg);
        println!("pack {} facts:", p.facts.len());
        for id in &p.facts {
            println!("  {}", tok.decode(&store.get(*id).unwrap().block.tokens));
        }
    }
    for (label, queries) in [
        ("EN RELEVANT", &EN_RELEVANT[..]),
        ("EN UNRELATED", &EN_UNRELATED[..]),
    ] {
        let rows: Vec<Row> = queries
            .iter()
            .map(|q| measure(&tok, &store, &index, q, None,&cfg))
            .collect();
        for (q, r) in queries.iter().zip(&rows) {
            println!("  pack={} content={:.2} shared={} entity={} pred={} {q}", r.pack_facts, r.best_content, r.best_shared, r.best_entity, r.predicate_word);
        }
        summary(label, &rows);
    }
}
