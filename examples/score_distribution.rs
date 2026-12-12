//! Scratch measurement: top seed score distribution for relevant vs
//! weak/unrelated queries, on (A) the probe corpus (naive tokenizer)
//! and (B) a small coding-knowledge corpus (naive tokenizer).
//! Used to calibrate the relevance-gate default. Run:
//! `cargo run --example score_distribution`

use babelea::atomize::SentenceAtomizer;
use babelea::index::Index;
use babelea::ingest::ingest;
use babelea::retrieve::retrieve;
use babelea::store::Store;
use babelea::tokenizer::{NaiveTokenizer, Tokenizer};

fn top_score(store: &Store, index: &Index, tok: &NaiveTokenizer, q: &str) -> f64 {
    let qt = tok.encode_text(q);
    retrieve(index, store, &qt, 512)
        .iter()
        .map(|(_, s)| *s)
        .fold(0.0, f64::max)
}

fn stats(label: &str, mut scores: Vec<f64>) {
    scores.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let n = scores.len();
    let min = scores.first().copied().unwrap_or(0.0);
    let med = scores[n / 2];
    let max = scores.last().copied().unwrap_or(0.0);
    println!("{label}: n={n} min={min:.3} median={med:.3} max={max:.3}");
}

fn main() {
    let tok = NaiveTokenizer;

    // ---- Corpus A: probe-style (48 entities x 22 facts + 200 fillers)
    let mut store = Store::new();
    let mut index = Index::new();
    const ATTRS: [(&str, &str); 19] = [
        ("works", "City"),
        ("lives", "Town"),
        ("plays", "Sport"),
        ("reads", "Book"),
        ("drives", "Car"),
        ("speaks", "Lang"),
        ("owns", "Pet"),
        ("wears", "Hat"),
        ("cooks", "Meal"),
        ("paints", "Art"),
        ("sings", "Song"),
        ("grows", "Plant"),
        ("fixes", "Tool"),
        ("rides", "Bike"),
        ("collects", "Coin"),
        ("watches", "Film"),
        ("writes", "Poem"),
        ("builds", "Model"),
        ("sails", "Boat"),
    ];
    for i in 0..48 {
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            &format!("Ent{i} likes Bev{i} daily special"),
            "probe",
            0,
        );
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            &format!("Ent{i} likes Snack{i} daily special"),
            "probe",
            0,
        );
        for (verb, obj) in ATTRS {
            ingest(
                &mut store,
                &mut index,
                &SentenceAtomizer,
                &tok,
                &format!("Ent{i} {verb} {obj}{i} daily special"),
                "probe",
                0,
            );
        }
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            &format!("the chef serves Bev{i} with Dish{i}"),
            "probe",
            0,
        );
    }
    const VOCAB: [&str; 8] = [
        "market", "garden", "harbor", "timber", "velvet", "copper", "meadow", "lantern",
    ];
    let mut state = 0xBABE_1EA5u64;
    let mut next = move || {
        state = state
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        (state >> 11) as usize
    };
    for _ in 0..200 {
        let a = VOCAB[next() % 8];
        let b = VOCAB[next() % 8];
        let c = VOCAB[next() % 8];
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            &tok,
            &format!("{a} {b} {c} report"),
            "probe",
            0,
        );
    }
    println!("corpus A facts: {}", store.len());
    let direct: Vec<f64> = (0..48)
        .map(|i| top_score(&store, &index, &tok, &format!("Ent{i} likes")))
        .collect();
    let para: Vec<f64> = (0..48)
        .map(|i| top_score(&store, &index, &tok, &format!("Ent{i} enjoys")))
        .collect();
    let bridge: Vec<f64> = (0..48)
        .map(|i| top_score(&store, &index, &tok, &format!("Dish{i} chef")))
        .collect();
    stats("A relevant direct (Ent{i} likes)", direct);
    stats("A relevant paraphrase (entity token only)", para);
    stats("A relevant bridge seed (Dish{i} chef)", bridge);
    // Weak: shares only corpus-generic tokens (daily/special/the/with/report).
    let weak: Vec<f64> = [
        "daily special",
        "the with",
        "daily report",
        "special report",
        "the daily",
    ]
    .iter()
    .map(|q| top_score(&store, &index, &tok, q))
    .collect();
    stats("A weak (generic tokens only)", weak);
    let none: Vec<f64> = ["zebra quantum waffle", "unrelated cooking recipe"]
        .iter()
        .map(|q| top_score(&store, &index, &tok, q))
        .collect();
    stats("A unrelated (no shared token)", none);

    // ---- Corpus B: the repack-demo coding corpus (16 content facts
    // + the same 40 deterministic fillers as examples/repack_demo.rs)
    let (store_b, index_b) = repack_demo_corpus(&tok);
    println!("corpus B facts: {}", store_b.len());
    let rel: Vec<f64> = [
        // stage repack query (request + keys from code so far)
        "make a simple platformer game check_aabb_collision hitbox take_damage",
        // error repack query (request + keys from the error log)
        "make a simple platformer game E0382 borrow moved value velocity_y",
    ]
    .iter()
    .map(|q| top_score(&store_b, &index_b, &tok, q))
    .collect();
    stats("B relevant (repack queries)", rel);
    let weak_b: Vec<f64> = ["push the branch and merge the remote git"]
        .iter()
        .map(|q| top_score(&store_b, &index_b, &tok, q))
        .collect();
    stats("B unrelated (generic tokens only)", weak_b);
    let init_b: Vec<f64> = ["make a simple platformer game"]
        .iter()
        .map(|q| top_score(&store_b, &index_b, &tok, q))
        .collect();
    stats(
        "B initial request only (generic pack, no target fact)",
        init_b,
    );
}

/// Corpus B sentences (kept in sync with examples/repack_demo.rs).
pub fn repack_demo_corpus(tok: &NaiveTokenizer) -> (Store, Index) {
    let mut store = Store::new();
    let mut index = Index::new();
    for s in DEMO_FACTS {
        ingest(&mut store, &mut index, &SentenceAtomizer, tok, s, "demo", 0);
    }
    const VOCAB: [&str; 8] = [
        "market", "garden", "harbor", "timber", "velvet", "copper", "meadow", "lantern",
    ];
    for i in 0..40 {
        let a = VOCAB[i % 8];
        let b = VOCAB[(i / 8) % 8];
        ingest(
            &mut store,
            &mut index,
            &SentenceAtomizer,
            tok,
            &format!("the {a} and the {b} report"),
            "demo",
            0,
        );
    }
    (store, index)
}

pub const DEMO_FACTS: [&str; 16] = [
    "check_aabb_collision returns true when the hitbox of one entity overlaps the hitbox of another entity on both axes",
    "apply_gravity increases velocity_y by the gravity constant each frame and clamps the fall speed",
    "take_damage reduces health by the damage amount and starts the invincibility timer",
    "spawn_particles emits a burst of particles at the position where an enemy is destroyed",
    "play_jump_sound plays the jump sound effect through the audio mixer channel",
    "load_tilemap parses the tilemap file and builds the static collision grid",
    "the player character runs and jumps across platforms in the game world",
    "the game loop updates the world and renders the frame at a fixed timestep",
    "tomato soup improves with basil and a slow simmer in the pot",
    "the chef seasons the soup and tastes the broth before serving",
    "a library card lets the reader borrow books from the public library",
    "the train timetable lists the morning departures from the central station",
    "photosynthesis converts sunlight and water into sugar inside the leaf",
    "the committee approved the budget and published the annual report",
    "visitors admire the paintings and the sculptures in the museum hall",
    "the orchestra performed the symphony and the audience applauded",
];
