//! Shared deterministic text normalization, morphological stemming, CJK bigram
//! tokenization, BM25 term scoring, and submodular marginal gain primitives.
//!
//! Used across `MemoryIndex`, `OverlayEngine`, `FederatedMount`, and AST/fact
//! retrieval paths so lexical normalization and submodular scoring remain
//! consistent across the entire crate with zero external dependencies.

use std::collections::HashSet;

/// Common English function words excluded from content stems.
pub fn is_stopword(w: &str) -> bool {
    matches!(
        w,
        "a" | "an" | "the" | "is" | "are" | "was" | "were" | "be" | "been" | "being"
            | "have" | "has" | "had" | "do" | "does" | "did" | "will" | "would" | "could"
            | "should" | "can" | "may" | "might" | "to" | "of" | "in" | "for" | "on" | "at"
            | "by" | "with" | "from" | "as" | "into" | "about" | "that" | "this" | "these"
            | "those" | "it" | "its" | "and" | "or" | "but" | "if" | "so" | "not" | "no"
            | "yes" | "what" | "when" | "where" | "who" | "whom" | "which" | "why" | "how"
            | "i" | "you" | "he" | "she" | "we" | "they" | "me" | "him" | "her" | "us"
            | "them" | "my" | "your" | "his" | "our" | "their" | "there" | "here" | "just"
            | "very" | "really" | "also" | "too" | "some" | "any" | "all" | "both" | "each"
            | "get" | "got" | "like" | "know" | "think" | "going" | "went" | "go" | "one"
            | "two" | "much" | "many" | "more" | "most" | "other" | "out" | "up" | "down"
            | "over" | "after" | "before" | "then" | "than" | "now" | "well" | "oh" | "hey"
            | "hi" | "yeah" | "wow" | "thanks" | "thank" | "sure" | "okay" | "ok"
    )
}

/// Core English irregular verb and noun lemmatization table.
pub fn irregular_lemma(w: &str) -> Option<&'static str> {
    Some(match w {
        "broke" | "broken" => "break",
        "bought" => "buy",
        "ate" | "eaten" => "eat",
        "saw" | "seen" => "see",
        "took" | "taken" => "tak",
        "gave" | "given" => "giv",
        "made" => "mak",
        "ran" => "run",
        "swam" | "swum" => "swim",
        "wrote" | "written" => "writ",
        "drove" | "driven" => "driv",
        "flew" | "flown" => "fly",
        "found" => "find",
        "won" => "win",
        "met" => "meet",
        "spent" => "spend",
        "built" => "build",
        "grew" | "grown" => "grow",
        "held" => "hold",
        "kept" => "keep",
        "left" => "leav",
        "lost" => "los",
        "paid" => "pay",
        "sent" => "send",
        "sold" => "sell",
        "taught" => "teach",
        "wore" | "worn" => "wear",
        "sang" | "sung" => "sing",
        "chose" | "chosen" => "choos",
        "spoke" | "spoken" => "speak",
        "fell" | "fallen" => "fall",
        "felt" => "feel",
        "children" => "child",
        "mice" => "mous",
        "teeth" => "tooth",
        "feet" => "foot",
        _ => return None,
    })
}

/// 4-pass deterministic morphological stemmer:
/// 1. Plural `-ies/-es/-s`
/// 2. Inflectional `-ied/-ing/-ed` followed by derivational suffixes
/// 3. Doubled final consonant collapse (`jogg -> jog`, `runn -> run`)
/// 4. Trailing silent `-e` strip and trailing `-y -> -i` normalization
pub fn light_stem(w: &str) -> String {
    let mut s = w.to_ascii_lowercase();
    if let Some(lem) = irregular_lemma(&s) {
        return lem.to_string();
    }
    if s.len() >= 5 && s.ends_with("ies") {
        s.truncate(s.len() - 3);
        s.push('i');
    } else if s.len() >= 4 && s.ends_with("es") && !s.ends_with("ss") {
        s.truncate(s.len() - 2);
    } else if s.len() >= 4
        && s.ends_with('s')
        && !s.ends_with("ss")
        && !s.ends_with("us")
        && !s.ends_with("is")
    {
        s.truncate(s.len() - 1);
    }
    if let Some(lem) = irregular_lemma(&s) {
        return lem.to_string();
    }

    let mut stripped_doubleable = false;
    if s.len() >= 5 && s.ends_with("ied") {
        s.truncate(s.len() - 3);
        s.push('i');
    } else if s.len() >= 5 && s.ends_with("ing") {
        s.truncate(s.len() - 3);
        stripped_doubleable = true;
    } else if s.len() >= 4 && s.ends_with("ed") {
        s.truncate(s.len() - 2);
        stripped_doubleable = true;
    }

    for (suf, rep, min_len, doubleable) in [
        ("ational", "ate", 9, false),
        ("tional", "tion", 8, false),
        ("ization", "ize", 9, false),
        ("fulness", "ful", 9, false),
        ("iveness", "ive", 9, false),
        ("ousness", "ous", 9, false),
        ("ologist", "olog", 9, false),
        ("ology", "olog", 7, false),
        ("grapher", "graph", 9, false),
        ("graphy", "graph", 8, false),
        ("ically", "ic", 8, false),
        ("ement", "", 7, false),
        ("ation", "", 7, false),
        ("ition", "", 7, false),
        ("hood", "", 7, false),
        ("ship", "", 7, false),
        ("ment", "", 6, false),
        ("ness", "", 6, false),
        ("able", "", 6, false),
        ("ible", "", 6, false),
        ("ance", "", 6, false),
        ("ence", "", 6, false),
        ("ical", "", 6, false),
        ("ious", "", 6, false),
        ("tion", "", 6, false),
        ("sion", "", 6, false),
        ("ist", "", 5, false),
        ("ism", "", 5, false),
        ("ity", "", 5, false),
        ("ive", "", 5, false),
        ("ous", "", 5, false),
        ("ly", "", 5, false),
        ("er", "", 5, true),
        ("or", "", 5, false),
        ("al", "", 5, false),
        ("ic", "", 5, false),
    ] {
        if s.len() >= min_len && s.ends_with(suf) {
            s.truncate(s.len() - suf.len());
            s.push_str(rep);
            if doubleable {
                stripped_doubleable = true;
            }
            break;
        }
    }

    if stripped_doubleable && s.len() >= 4 {
        let b = s.as_bytes();
        let last = b[b.len() - 1];
        if last == b[b.len() - 2]
            && matches!(last, b'b' | b'd' | b'f' | b'g' | b'm' | b'n' | b'p' | b'r' | b't')
        {
            s.pop();
        }
    }

    if s.len() >= 4
        && s.ends_with('e')
        && !s.ends_with("ee")
        && !s.ends_with("oe")
        && !s.ends_with("ye")
    {
        s.pop();
    }
    if s.len() >= 4 && s.ends_with('y') {
        s.pop();
        s.push('i');
    }

    s
}

/// Extract content stems (ASCII morphological stems + hyphen-joined compounds +
/// overlapping non-ASCII/CJK character bigrams for multilingual text).
pub fn content_stems(text: &str) -> Vec<String> {
    let mut out = Vec::new();
    for raw in text.split_whitespace() {
        let trimmed = raw.trim_matches(|c: char| !c.is_alphanumeric());
        if trimmed.len() < 2 {
            continue;
        }
        if trimmed.contains('-') {
            let joined: String = trimmed
                .chars()
                .filter(|c| c.is_alphanumeric())
                .map(|c| c.to_ascii_lowercase())
                .collect();
            if joined.len() >= 3 && !is_stopword(&joined) {
                out.push(light_stem(&joined));
            }
        }
        for tok in trimmed.split(|c: char| !c.is_alphanumeric()) {
            if tok.is_empty() {
                continue;
            }
            if tok.is_ascii() {
                if tok.len() < 2 {
                    continue;
                }
                let low = tok.to_ascii_lowercase();
                if !is_stopword(&low) {
                    out.push(light_stem(&low));
                }
            } else {
                let chars: Vec<char> = tok.chars().flat_map(|c| c.to_lowercase()).collect();
                if chars.len() == 1 {
                    out.push(chars[0].to_string());
                } else {
                    for w in chars.windows(2) {
                        let mut bg = String::with_capacity(8);
                        bg.push(w[0]);
                        bg.push(w[1]);
                        out.push(bg);
                    }
                }
            }
        }
    }
    out
}

/// ASCII character trigrams for OOV fuzzy matching.
pub fn char_trigrams(s: &str) -> HashSet<[u8; 3]> {
    let b = s.as_bytes();
    let mut out = HashSet::new();
    for w in b.windows(3) {
        out.insert([w[0], w[1], w[2]]);
    }
    out
}

/// Standard Okapi BM25 single-term contribution.
#[inline]
pub fn bm25_term_score(tf: f64, dl: f64, avgdl: f64, idf: f64, k1: f64, b: f64) -> f64 {
    idf * (tf * (k1 + 1.0)) / (tf + k1 * (1.0 - b + b * dl / avgdl.max(1.0)))
}

/// Submodular diminishing-returns marginal coverage gain for one candidate.
#[inline]
pub fn submodular_marginal_gain(
    term_idfs: &[f64],
    matched_indices: &[usize],
    covered: &[u32],
    gamma: f64,
) -> f64 {
    let mut cov = 0.0f64;
    for &qi in matched_indices {
        cov += term_idfs[qi] * gamma.powi(covered[qi] as i32);
    }
    cov
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn shared_stemmer_and_submodular_primitives_work() {
        assert_eq!(light_stem("volunteering"), light_stem("volunteer"));
        assert_eq!(light_stem("jogging"), light_stem("jog"));
        let ja = content_stems("名古屋駅で打ち合わせ");
        assert!(ja.contains(&"名古".to_string()));
        assert!(ja.contains(&"古屋".to_string()));

        let idfs = [3.0, 2.0];
        let g0 = submodular_marginal_gain(&idfs, &[0, 1], &[0, 0], 0.2);
        let g1 = submodular_marginal_gain(&idfs, &[0, 1], &[1, 0], 0.2);
        assert!(g0 > g1);
    }
}
