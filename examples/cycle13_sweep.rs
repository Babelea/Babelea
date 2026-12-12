//! Cycle-13 sweep: person-subject band volume (SPEC §9.7 open
//! item, §12.13). Same measurement sets as cycle7_sweep plus a
//! person-query column (the 8 PROD queries whose subject is a
//! person: Einstein x4, Marx x2, Newton x2) and a pack dump for
//! the adopted row's person queries.
//!
//! One measurement, every candidate: production precision 16
//! (plain store, reference day), two-hop 20 (alias store,
//! reference day), Japanese gold 30 / predicate-less 22 / leaks
//! 24 and English predicate-less 6 / leaks 10 (alias store, no
//! reference day — the japanese_gate configuration). Variants
//! transform the candidate pipeline in this harness where the
//! rule is not a PackConfig field: derived seed-score discount
//! before the top-64 truncation, direct-first tie-break,
//! tie-inclusive truncation, bridge degree over direct facts
//! only, post-truncation derived score discount (pack-gain
//! proxy), and a derived-only relative floor (candidate filter).
//!
//! The adopted rules now live in the defaults (anchor parity in
//! `retrieve::score_with_anchors`, subject-scoped exemption in
//! `PackConfig`, `retrieve::DERIVED_SCORE_DISCOUNT = 0.70`), so
//! a rerun measures variants on top of them: the `no-SAE` row is
//! parity + discount with the subject scope off, `adopted`
//! is the adopted configuration. The cycle-6 column is
//! reproduced with `BABELEA_ANCHOR_PARITY=0
//! BABELEA_DERIVED_DISCOUNT=1` on the `no-SAE` row. Full round-1/round-2 tables are in
//! SPEC §9.7.
//!
//! Usage: `cargo run --release --example cycle7_sweep --
//! <statements.txt> <aliases.jsonl>`
#[path = "shared/alias_file.rs"]
mod alias_file;

use babelea::atomize::SentenceAtomizer;
use babelea::fact::{Day, FactId};
use babelea::index::Index;
use babelea::ingest::{ingest, ingest_with_aliases};
use babelea::pack::{pack, Pack, PackConfig};
use babelea::retrieve::{
    expand_bridge_scored, query_anchors, retrieve_with_anchors, BRIDGE_DISCOUNT,
};
use babelea::store::Store;
use babelea::tokenizer::{O200kTokenizer, Tokenizer};
use std::collections::HashMap;
use std::time::{SystemTime, UNIX_EPOCH};

fn today() -> Day {
    (SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
        / 86_400) as Day
}

#[derive(Clone, Copy)]
struct Variant {
    name: &'static str,
    derived_not_exempt: bool,
    subject_anchor_exempt: bool,
    /// Multiplier on derived facts' seed scores, before top-64.
    seed_discount: f64,
    /// Multiplier on derived candidates' scores after truncation
    /// (pack gain + relative floor, no seed rescue).
    pack_discount: f64,
    /// Derived candidates below this fraction of top are dropped.
    derived_floor: f64,
    saturation: f64,
    entity_saturation: f64,
    predicate_class: bool,
    relative_floor: f64,
    marginal_floor: f64,
    bridge_degree_direct: bool,
    direct_first_tie: bool,
    tie_inclusive: bool,
}

impl Variant {
    fn base(name: &'static str) -> Self {
        Variant {
            name,
            derived_not_exempt: false,
            subject_anchor_exempt: false,
            seed_discount: 1.0,
            pack_discount: 1.0,
            derived_floor: 0.0,
            saturation: 0.7,
            entity_saturation: 0.98,
            predicate_class: false,
            relative_floor: 0.55,
            marginal_floor: 0.55,
            bridge_degree_direct: false,
            direct_first_tie: false,
            tie_inclusive: false,
        }
    }
}

/// Bridge expansion with entity degree counted over direct facts
/// only (the cycle-6 rejected variant excluded derived facts
/// from df *and* degree; this isolates degree).
fn expand_bridge_direct_degree(store: &Store, seeds: &[(FactId, f64)]) -> Vec<(FactId, f64)> {
    let seed_ids: std::collections::HashSet<FactId> = seeds.iter().map(|(id, _)| *id).collect();
    let mut degree: HashMap<&str, usize> = HashMap::new();
    let mut by_surface: HashMap<&str, Vec<FactId>> = HashMap::new();
    let mut n_active = 0usize;
    for f in store.active_facts() {
        n_active += 1;
        let mut seen = std::collections::HashSet::new();
        for e in &f.entities {
            if seen.insert(e.surface.as_str()) {
                if f.derived_from.is_empty() {
                    *degree.entry(e.surface.as_str()).or_insert(0) += 1;
                }
                by_surface.entry(e.surface.as_str()).or_default().push(f.id);
            }
        }
    }
    if n_active <= 1 {
        return Vec::new();
    }
    let log_n = (n_active as f64).log2();
    let mut best: HashMap<FactId, f64> = HashMap::new();
    for (seed_id, seed_score) in seeds {
        let Some(seed) = store.get(*seed_id) else {
            continue;
        };
        let mut seen = std::collections::HashSet::new();
        for e in &seed.entities {
            if !seen.insert(e.surface.as_str()) {
                continue;
            }
            let deg = degree.get(e.surface.as_str()).copied().unwrap_or(0);
            if deg == 0 {
                continue;
            }
            let specificity = ((n_active as f64 / deg as f64).log2() / log_n).clamp(0.0, 1.0);
            let bridge_score = seed_score * BRIDGE_DISCOUNT * specificity;
            if bridge_score <= 0.0 {
                continue;
            }
            if let Some(ids) = by_surface.get(e.surface.as_str()) {
                for id in ids {
                    if seed_ids.contains(id) {
                        continue;
                    }
                    let entry = best.entry(*id).or_insert(0.0);
                    if bridge_score > *entry {
                        *entry = bridge_score;
                    }
                }
            }
        }
    }
    let mut out: Vec<(FactId, f64)> = best.into_iter().collect();
    out.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(std::cmp::Ordering::Equal)
            .then(a.0.cmp(&b.0))
    });
    out
}

struct Ctx<'a> {
    tok: &'a O200kTokenizer,
    base: Day,
}

impl Ctx<'_> {
    fn run(&self, store: &Store, index: &Index, query: &str, v: &Variant, refday: bool) -> Pack {
        let qt = self.tok.encode_text(query);
        let anchors = query_anchors(self.tok, query);
        // Retrieve wide, apply seed-side variant, truncate to 64:
        // exactly candidates_for_query when the variant is base.
        let mut seeds = retrieve_with_anchors(index, store, &qt, &anchors, 4096);
        let is_derived = |id: FactId| {
            store
                .get(id)
                .map(|f| !f.derived_from.is_empty())
                .unwrap_or(false)
        };
        if v.seed_discount != 1.0 {
            for (id, s) in seeds.iter_mut() {
                if is_derived(*id) {
                    *s *= v.seed_discount;
                }
            }
        }
        seeds.sort_by(|a, b| {
            b.1.partial_cmp(&a.1)
                .unwrap_or(std::cmp::Ordering::Equal)
                .then(if v.direct_first_tie {
                    is_derived(a.0).cmp(&is_derived(b.0))
                } else {
                    std::cmp::Ordering::Equal
                })
                .then(a.0.cmp(&b.0))
        });
        if v.tie_inclusive && seeds.len() > 64 {
            let cutoff = seeds[63].1;
            seeds.retain(|(_, s)| *s >= cutoff);
        } else {
            seeds.truncate(64);
        }
        let mut scored = seeds.clone();
        if v.bridge_degree_direct {
            scored.extend(expand_bridge_direct_degree(store, &seeds));
        } else {
            scored.extend(expand_bridge_scored(store, &seeds));
        }
        if v.pack_discount != 1.0 {
            for (id, s) in scored.iter_mut() {
                if is_derived(*id) {
                    *s *= v.pack_discount;
                }
            }
        }
        if v.derived_floor > 0.0 {
            let top = scored.iter().map(|(_, s)| *s).fold(0.0f64, f64::max);
            scored.retain(|(id, s)| !is_derived(*id) || *s >= top * v.derived_floor);
        }
        let cfg = PackConfig {
            reference_day: if refday { Some(self.base) } else { None },
            saturation: v.saturation,
            entity_saturation: v.entity_saturation,
            predicate_class_saturation: v.predicate_class,
            min_relative_score: v.relative_floor,
            min_marginal_gain_ratio: v.marginal_floor,
            derived_predicate_exempt: !v.derived_not_exempt,
            predicate_exempt_requires_subject_anchor: v.subject_anchor_exempt,
            ..PackConfig::default()
        };
        pack(store, index, self.tok, &qt, &scored, &cfg)
    }

    fn gold_in(&self, store: &Store, p: &Pack, gold: &[&str]) -> bool {
        p.facts.iter().filter_map(|id| store.get(*id)).any(|f| {
            let t = self.tok.decode(&f.block.tokens);
            gold.iter().filter(|s| !s.is_empty()).all(|s| t.contains(s))
        })
    }
}

const PROD: [(&str, &[&str], &str); 16] = [
    (
        "Where was Albert Einstein born?",
        &["Einstein was born in", "Ulm"],
        "Einstein",
    ),
    (
        "When was Albert Einstein born?",
        &["Einstein was born on", "1879"],
        "Einstein",
    ),
    (
        "Where did Albert Einstein die?",
        &["Einstein died in"],
        "Einstein",
    ),
    (
        "What is Albert Einstein's occupation?",
        &["Einstein's occupation is"],
        "Einstein",
    ),
    (
        "What is the capital of France?",
        &["capital of France is", "Paris"],
        "France",
    ),
    (
        "What is the official language of France?",
        &["official language of France is", "French"],
        "France",
    ),
    (
        "What is the capital of Germany?",
        &["capital of Germany is", "Berlin"],
        "Germany",
    ),
    (
        "Where was Karl Marx born?",
        &["Karl Marx was born in", "Trier"],
        "Karl Marx",
    ),
    (
        "When was Karl Marx born?",
        &["Karl Marx was born on", "1818"],
        "Karl Marx",
    ),
    (
        "What is the capital of Japan?",
        &["capital of Japan is", "Tokyo"],
        "Japan",
    ),
    (
        "What is the official language of Japan?",
        &["official language of Japan is", "Japanese"],
        "Japan",
    ),
    (
        "Where was Isaac Newton born?",
        &["Newton was born in"],
        "Newton",
    ),
    (
        "What is Isaac Newton's occupation?",
        &["Newton's occupation is"],
        "Newton",
    ),
    (
        "What is the capital of Italy?",
        &["capital of Italy is", "Rome"],
        "Italy",
    ),
    (
        "What is the capital of Odisha?",
        &["capital of Odisha is", "Bhubaneswar"],
        "Odisha",
    ),
    (
        "What is the capital of the country where Albert Einstein was born?",
        &["capital of Germany is", "Berlin"],
        "Einstein",
    ),
];

/// (query, answer substrings) — reach = answer in pack (the
/// cycle-6 state; both-chain reach is reported by two_hop.rs).
const TWO_HOP: [(&str, &[&str]); 20] = [
    (
        "In which country was Barack Obama born?",
        &["Barack Obama was born in United States"],
    ),
    (
        "In which country was Wolfgang Amadeus Mozart born?",
        &["Wolfgang Amadeus Mozart was born in Austria"],
    ),
    (
        "In which country was Franz Kafka born?",
        &["Franz Kafka was born in Czech Republic"],
    ),
    (
        "In which country was Ludwig van Beethoven born?",
        &["Ludwig van Beethoven was born in Germany"],
    ),
    (
        "In which country did Karl Marx die?",
        &["Karl Marx died in United Kingdom"],
    ),
    (
        "In which country did Mahatma Gandhi die?",
        &["Mahatma Gandhi died in India"],
    ),
    (
        "In which country is UNESCO headquartered?",
        &["UNESCO is headquartered in France"],
    ),
    (
        "In which country is NATO headquartered?",
        &["NATO is headquartered in Belgium"],
    ),
    (
        "In which country is the World Health Organization headquartered?",
        &["World Health Organization is headquartered in Switzerland"],
    ),
    (
        "In which US state is the Statue of Liberty located?",
        &["Statue of Liberty is located in New York."],
    ),
    (
        "In which county is Hollywood located?",
        &["Hollywood is located in Los Angeles County"],
    ),
    (
        "In which province is Hagia Sophia located?",
        &["Hagia Sophia is located in Istanbul Province"],
    ),
    (
        "What is the capital of the country Vladimir Putin is a citizen of?",
        &["Vladimir Putin", "capital", "Moscow"],
    ),
    (
        "What is the capital of the country Napoleon is a citizen of?",
        &["Napoleon", "capital", "Paris"],
    ),
    (
        "What is the capital of the country Pablo Picasso is a citizen of?",
        &["Pablo Picasso", "capital", "Madrid"],
    ),
    (
        "Where was the creator of Linux born?",
        &["Linux", "Helsinki"],
    ),
    (
        "Where was the creator of Mickey Mouse born?",
        &["Mickey Mouse", "Chicago"],
    ),
    (
        "Where was the creator of Facebook born?",
        &["Facebook", "White Plains"],
    ),
    (
        "What is the capital of the country of origin of pizza?",
        &["pizza", "capital", "Rome"],
    ),
    (
        "What is the capital of the country of origin of anime?",
        &["anime", "capital", "Tokyo"],
    ),
];

const JA: [(&str, [&str; 2]); 30] = [
    (
        "オディシャ州の首都は？",
        ["capital of Odisha is", "Bhubaneswar"],
    ),
    (
        "アインシュタインはどこで生まれた？",
        ["Einstein was born in", "Ulm"],
    ),
    (
        "アインシュタインはいつ生まれた？",
        ["Einstein was born on", "1879"],
    ),
    ("フランスの首都は？", ["capital of France is", "Paris"]),
    (
        "フランスの公用語は？",
        ["official language of France is", "French"],
    ),
    ("ドイツの首都は？", ["capital of Germany is", "Berlin"]),
    (
        "カール・マルクスはどこで生まれた？",
        ["Karl Marx was born in", "Trier"],
    ),
    ("日本の首都は？", ["capital of Japan is", "Tokyo"]),
    (
        "アイザック・ニュートンの職業は？",
        ["Newton's occupation is", ""],
    ),
    ("イタリアの首都は？", ["capital of Italy is", "Rome"]),
    (
        "オリッサ州の首都は？",
        ["capital of Odisha is", "Bhubaneswar"],
    ),
    (
        "イギリスの首都は？",
        ["capital of United Kingdom is", "London"],
    ),
    (
        "アメリカ合衆国の首都は？",
        ["capital of United States is", "Washington"],
    ),
    ("ロシアの首都は？", ["capital of Russia is", "Moscow"]),
    ("スペインの首都は？", ["capital of Spain is", "Madrid"]),
    ("カナダの首都は？", ["capital of Canada is", "Ottawa"]),
    (
        "オーストラリアの首都は？",
        ["capital of Australia is", "Canberra"],
    ),
    ("韓国の首都は？", ["capital of South Korea is", "Seoul"]),
    ("インドの首都は？", ["capital of India is", "New Delhi"]),
    ("ブラジルの首都は？", ["capital of Brazil is", "Brasília"]),
    ("エジプトの首都は？", ["capital of Egypt is", "Cairo"]),
    ("トルコの首都は？", ["capital of Turkey is", "Ankara"]),
    (
        "メキシコの首都は？",
        ["capital of Mexico is", "Mexico City"],
    ),
    (
        "アルゼンチンの首都は？",
        ["capital of Argentina is", "Buenos Aires"],
    ),
    (
        "日本の公用語は？",
        ["official language of Japan is", "Japanese"],
    ),
    (
        "ドイツの公用語は？",
        ["official language of Germany is", "German"],
    ),
    (
        "イタリアの公用語は？",
        ["official language of Italy is", "Italian"],
    ),
    (
        "スペインの公用語は？",
        ["official language of Spain is", "Spanish"],
    ),
    (
        "ウィリアム・シェイクスピアの職業は？",
        ["Shakespeare's occupation is", ""],
    ),
    (
        "アイザック・ニュートンはどこで生まれた？",
        ["Newton was born in", "Woolsthorpe"],
    ),
];

const JA_NOPRED: [(&str, [&str; 2]); 22] = [
    (
        "フランスの言語は？",
        ["official language of France is", "French"],
    ),
    (
        "フランスでは何語が話されている？",
        ["official language of France is", "French"],
    ),
    (
        "ドイツの言語は？",
        ["official language of Germany is", "German"],
    ),
    (
        "日本では何語が話されている？",
        ["official language of Japan is", "Japanese"],
    ),
    ("パリはどこにある？", ["Paris is located in", "France"]),
    ("東京はどこにある？", ["Tokyo is located in", "Japan"]),
    (
        "ベルリンはどこにある？",
        ["Berlin is located in", "Germany"],
    ),
    (
        "エッフェル塔はどこにある？",
        ["Eiffel Tower is located in", "France"],
    ),
    (
        "アインシュタインが亡くなったのはどこ？",
        ["Einstein died in", "Princeton"],
    ),
    ("ニュートンが亡くなったのはどこ？", ["Newton died in", ""]),
    (
        "アインシュタインが亡くなったのはいつ？",
        ["Einstein died on", "1955"],
    ),
    (
        "ニュートンが亡くなったのはいつ？",
        ["Newton died on", "1727"],
    ),
    (
        "エッフェル塔はいつできた？",
        ["Eiffel Tower was founded on", "1887"],
    ),
    (
        "ウィキペディアはいつできた？",
        ["Wikipedia was founded on", "2001"],
    ),
    (
        "自由の女神像は誰が作った？",
        ["Statue of Liberty was created by", ""],
    ),
    (
        "ウィキペディアは誰が作った？",
        ["Wikipedia was created by", "Jimmy Wales"],
    ),
    (
        "ミッキーマウスは誰が作った？",
        ["Mickey Mouse was created by", "Walt Disney"],
    ),
    (
        "ニュートンは何をしていた人？",
        ["Newton's occupation is", ""],
    ),
    (
        "シェイクスピアは何をしていた人？",
        ["Shakespeare's occupation is", ""],
    ),
    (
        "アインシュタインはどこの国の人？",
        ["Einstein is a citizen of", ""],
    ),
    (
        "フランスの中心都市はどこ？",
        ["capital of France is", "Paris"],
    ),
    (
        "ドイツの中心都市はどこ？",
        ["capital of Germany is", "Berlin"],
    ),
];

const JA_UNRELATED: [&str; 24] = [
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

const EN_NOPRED: [(&str, [&str; 2]); 6] = [
    (
        "What language do people speak in France?",
        ["official language of France is", "French"],
    ),
    ("Where is Paris?", ["Paris is located in", "France"]),
    ("When did Einstein die?", ["Einstein died on", "1955"]),
    (
        "Who created Wikipedia?",
        ["Wikipedia was created by", "Jimmy Wales"],
    ),
    (
        "What did Newton do for a living?",
        ["Newton's occupation is", ""],
    ),
    (
        "In which country is Tokyo?",
        ["Tokyo is located in", "Japan"],
    ),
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

fn variants() -> Vec<Variant> {
    let mut out = vec![];
    let mut add = |name: &'static str, f: &dyn Fn(&mut Variant)| {
        let mut v = Variant::base(name);
        v.subject_anchor_exempt = true;
        f(&mut v);
        out.push(v);
    };
    add("adopted", &|_| {});
    
    add("class-sat .7", &|v| v.predicate_class = true);
    for (name, s) in [("class-sat .6", 0.6), ("class-sat .5", 0.5)] {
        add(name, &move |v| {
            v.predicate_class = true;
            v.saturation = s;
        });
    }

    out
}

const PERSON: [&str; 8] = [
    "Where was Albert Einstein born?",
    "When was Albert Einstein born?",
    "Where did Albert Einstein die?",
    "What is Albert Einstein's occupation?",
    "Where was Karl Marx born?",
    "When was Karl Marx born?",
    "Where was Isaac Newton born?",
    "What is Isaac Newton's occupation?",
];

fn main() {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let tok = O200kTokenizer::new();
    let text = std::fs::read_to_string(&args[0]).unwrap();
    let lines: Vec<&str> = text.lines().filter(|l| !l.trim().is_empty()).collect();
    let aliases = alias_file::read_aliases(&args[1]);
    let base = today();
    let (mut plain, mut plain_index) = (Store::new(), Index::new());
    for line in &lines {
        ingest(
            &mut plain,
            &mut plain_index,
            &SentenceAtomizer,
            &tok,
            line,
            "wikidata",
            base,
        );
    }
    let (mut alias, mut alias_index) = (Store::new(), Index::new());
    for (i, line) in lines.iter().enumerate() {
        let pairs = aliases.get(i).cloned().unwrap_or_default();
        ingest_with_aliases(
            &mut alias,
            &mut alias_index,
            &SentenceAtomizer,
            &tok,
            line,
            &pairs,
            "wikidata",
            base,
        );
    }
    let ctx = Ctx { tok: &tok, base };
    println!("plain facts={} alias facts={}", plain.len(), alias.len());
    println!(
        "{:<24} {:>7} {:>6} {:>9} {:>7} {:>7} {:>9} {:>7} {:>9} {:>6} {:>5} {:>6} {:>5}",
        "variant",
        "prod",
        "rel",
        "prodAvg",
        "capTok",
        "2hop",
        "2hopAvg",
        "ja",
        "jaAvg",
        "jaNP",
        "jaLeak",
        "enNP",
        "enLeak"
    );
    for v in variants() {
        // Production precision (plain, refday).
        let (mut gold_q, mut facts, mut toks, mut related, mut cap_toks, mut cap_n) =
            (0usize, 0usize, 0usize, 0usize, 0usize, 0usize);
        let (mut person_toks, mut person_facts, mut person_max) = (0usize, 0usize, 0usize);
        for (q, gold, subject) in PROD {
            let p = ctx.run(&plain, &plain_index, q, &v, true);
            gold_q += ctx.gold_in(&plain, &p, gold) as usize;
            facts += p.facts.len();
            toks += p.total_tokens;
            related += p
                .facts
                .iter()
                .filter_map(|id| plain.get(*id))
                .filter(|f| tok.decode(&f.block.tokens).contains(subject))
                .count();
            if PERSON.contains(&q) {
                person_toks += p.total_tokens;
                person_facts += p.facts.len();
                person_max = person_max.max(p.total_tokens);
                if v.name == "adopted" || v.name == "class-sat .7" {
                    println!("PERSON [{}] {} {}f/{}t", v.name, q, p.facts.len(), p.total_tokens);
                    for id in &p.facts {
                        if let Some(f) = plain.get(*id) {
                            // fact dump omitted in final sweep
                        }
                    }
                }
            }
            if q.contains("capital of") && !q.contains("country where") && !q.contains("Odisha") {
                cap_toks += p.total_tokens;
                cap_n += 1;
            }
        }
        // Two-hop (alias, refday).
        let (mut answer, mut th_toks) = (0usize, 0usize);
        for (q, gold) in TWO_HOP {
            let p = ctx.run(&alias, &alias_index, q, &v, true);
            answer += ctx.gold_in(&alias, &p, gold) as usize;
            th_toks += p.total_tokens;
        }
        // Japanese / English (alias, no refday).
        let (mut ja_gold, mut ja_toks) = (0usize, 0usize);
        for (q, gold) in JA {
            let p = ctx.run(&alias, &alias_index, q, &v, false);
            ja_gold += ctx.gold_in(&alias, &p, &gold) as usize;
            ja_toks += p.total_tokens;
        }
        let mut ja_np = 0usize;
        for (q, gold) in JA_NOPRED {
            let p = ctx.run(&alias, &alias_index, q, &v, false);
            ja_np += ctx.gold_in(&alias, &p, &gold) as usize;
        }
        let ja_leak = JA_UNRELATED
            .iter()
            .filter(|q| !ctx.run(&alias, &alias_index, q, &v, false).facts.is_empty())
            .count();
        let (mut en_np, mut paris) = (0usize, false);
        for (q, gold) in EN_NOPRED {
            let p = ctx.run(&alias, &alias_index, q, &v, false);
            let hit = ctx.gold_in(&alias, &p, &gold);
            en_np += hit as usize;
            if q.contains("Paris") {
                paris = hit;
            }
        }
        let en_leak = EN_UNRELATED
            .iter()
            .filter(|q| !ctx.run(&alias, &alias_index, q, &v, false).facts.is_empty())
            .count();
        println!("{:<24} {:>4}/16 {:>6.3} {:>4.1}/{:<4.0} {:>7.0} {:>4.1}/{:<4.0}/{:<4} {:>4}/20 {:>7.0} {:>4}/30 {:>7.0} {:>4}/22 {:>5} {:>3}/6{} {:>5}",
                 v.name, gold_q, related as f64 / facts.max(1) as f64,
                 facts as f64 / 16.0, toks as f64 / 16.0,
                 cap_toks as f64 / cap_n.max(1) as f64,
                 person_facts as f64 / 8.0, person_toks as f64 / 8.0, person_max,
                 answer, th_toks as f64 / 20.0,
                 ja_gold, ja_toks as f64 / 30.0,
                 ja_np, ja_leak, en_np, if paris { "P" } else { "-" }, en_leak);
    }
}
