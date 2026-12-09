//! Rule-based entity typing, v1.
//!
//! Deterministic surface rules only — no model, no dictionary files:
//!
//! - **Dates**: spans found by [`crate::resolve::find_dates`].
//! - **Numbers**: digit runs, including comma-grouped and decimal forms.
//! - **English proper nouns**: runs of capitalized words. A single
//!   capitalized word counts only when it is not sentence-initial
//!   (draft rule: a lone sentence-initial capital is too ambiguous);
//!   runs of 2+ count anywhere. Runs containing an organization word
//!   (University, Inc, ...) are Organizations, otherwise Persons.
//!   Month names are excluded (they belong to dates).
//! - **Japanese suffix patterns**: a CJK run before さん/氏/先生 is a
//!   Person (surface excludes the honorific); before 県/市/区/町/村/駅
//!   a Place (suffix included); before 株式会社/大学/学校 an
//!   Organization (suffix included); 株式会社 as a prefix also starts
//!   an Organization. The run is the maximal CJK sequence before the
//!   suffix, at most [`MAX_RUN`] chars, and stops at particle characters
//!   (は/が/を/に/の/も/と/へ/で), which act as boundaries (draft rule).
//!
//! Overlaps resolve in favour of the earliest, then longest, span.
//! Results are in text order, deduplicated by (surface, kind).

use crate::fact::{Entity, EntityKind};
use crate::resolve::find_dates;
use crate::tokenizer::Tokenizer;

/// Maximum CJK run length taken as an entity stem (draft rule).
const MAX_RUN: usize = 12;

const PARTICLES: [char; 9] = ['は', 'が', 'を', 'に', 'の', 'も', 'と', 'へ', 'で'];

const ORG_WORDS: [&str; 10] = [
    "University",
    "Inc",
    "Corp",
    "Corporation",
    "Company",
    "Institute",
    "School",
    "College",
    "Labs",
    "Systems",
];

const MONTH_WORDS: [&str; 23] = [
    "Jan", "January", "Feb", "February", "Mar", "March", "Apr", "April", "May", "Jun", "June",
    "Jul", "July", "Aug", "August", "Sep", "September", "Oct", "October", "Nov", "November",
    "Dec", "December",
];

fn is_cjk(c: char) -> bool {
    matches!(c,
        '\u{3040}'..='\u{30FF}'   // hiragana + katakana
        | '\u{4E00}'..='\u{9FFF}' // kanji
        | '\u{FF66}'..='\u{FF9D}' // halfwidth katakana
    )
}

struct Candidate {
    start: usize,
    end: usize,
    surface: String,
    kind: EntityKind,
}

/// Char-index table for `text`: (byte position, char) in order.
fn char_table(text: &str) -> Vec<(usize, char)> {
    text.char_indices().collect()
}

fn hits_barrier(barriers: &[(usize, usize)], start: usize, end: usize) -> bool {
    barriers.iter().any(|(s, e)| start < *e && end > *s)
}

/// Maximal CJK run ending just before byte `end` (exclusive), walking
/// backwards; stops at particles, non-CJK, and already-claimed entity
/// spans (`barriers`), and caps at MAX_RUN chars.
/// Returns (start byte, surface).
fn cjk_run_before(
    chars: &[(usize, char)],
    text: &str,
    end: usize,
    barriers: &[(usize, usize)],
) -> Option<(usize, String)> {
    // Index of the last char starting before `end`.
    let mut idx = chars.iter().rposition(|(b, _)| *b < end)?;
    let mut start = end;
    let mut count = 0;
    loop {
        let (b, c) = chars[idx];
        if !is_cjk(c)
            || PARTICLES.contains(&c)
            || count >= MAX_RUN
            || hits_barrier(barriers, b, b + c.len_utf8())
        {
            break;
        }
        start = b;
        count += 1;
        if idx == 0 {
            break;
        }
        idx -= 1;
    }
    if count == 0 {
        return None;
    }
    Some((start, text[start..end].to_string()))
}

/// Maximal CJK run starting at byte `start`; stops at particles,
/// non-CJK, and already-claimed spans, caps at MAX_RUN chars.
/// Returns (end byte, surface).
fn cjk_run_after(
    chars: &[(usize, char)],
    text: &str,
    start: usize,
    barriers: &[(usize, usize)],
) -> Option<(usize, String)> {
    let idx = chars.iter().position(|(b, _)| *b == start)?;
    let mut end = start;
    let mut count = 0;
    for &(b, c) in &chars[idx..] {
        if !is_cjk(c)
            || PARTICLES.contains(&c)
            || count >= MAX_RUN
            || hits_barrier(barriers, b, b + c.len_utf8())
        {
            break;
        }
        end = b + c.len_utf8();
        count += 1;
    }
    if count == 0 {
        return None;
    }
    Some((end, text[start..end].to_string()))
}

fn japanese_candidates(text: &str) -> Vec<Candidate> {
    let chars = char_table(text);
    let mut out = Vec::new();

    // Suffix rules: (suffix, kind, include suffix in surface).
    const SUFFIXES: [(&str, EntityKind, bool); 12] = [
        ("さん", EntityKind::Person, false),
        ("先生", EntityKind::Person, false),
        ("氏", EntityKind::Person, false),
        ("県", EntityKind::Place, true),
        ("市", EntityKind::Place, true),
        ("区", EntityKind::Place, true),
        ("町", EntityKind::Place, true),
        ("村", EntityKind::Place, true),
        ("駅", EntityKind::Place, true),
        ("株式会社", EntityKind::Organization, true),
        ("大学", EntityKind::Organization, true),
        ("学校", EntityKind::Organization, true),
    ];
    // Process occurrences in text order; each accepted candidate's full
    // span (stem + suffix) becomes a barrier so a later suffix's stem
    // cannot swallow an earlier entity (e.g. 田中氏は東京大学: the stem
    // of 大学 stops at the claimed 田中氏 span).
    let mut occurrences: Vec<(usize, &str, EntityKind, bool)> = Vec::new();
    for (suffix, kind, include) in SUFFIXES {
        for (pos, _) in text.match_indices(suffix) {
            occurrences.push((pos, suffix, kind, include));
        }
    }
    occurrences.sort_by_key(|(pos, _, _, _)| *pos);

    let mut barriers: Vec<(usize, usize)> = Vec::new();
    for (pos, suffix, kind, include) in occurrences {
        if hits_barrier(&barriers, pos, pos + suffix.len()) {
            continue;
        }
        if let Some((start, stem)) = cjk_run_before(&chars, text, pos, &barriers) {
            let full_end = pos + suffix.len();
            barriers.push((start, full_end));
            if include {
                out.push(Candidate {
                    start,
                    end: full_end,
                    surface: format!("{stem}{suffix}"),
                    kind,
                });
            } else {
                out.push(Candidate {
                    start,
                    end: full_end,
                    surface: stem,
                    kind,
                });
            }
        }
    }

    // 株式会社 as a prefix: 株式会社 + following CJK run.
    for (pos, _) in text.match_indices("株式会社") {
        let after = pos + "株式会社".len();
        if hits_barrier(&barriers, pos, after) {
            continue;
        }
        if let Some((end, run)) = cjk_run_after(&chars, text, after, &barriers) {
            barriers.push((pos, end));
            out.push(Candidate {
                start: pos,
                end,
                surface: format!("株式会社{run}"),
                kind: EntityKind::Organization,
            });
        }
    }

    out
}

fn number_candidates(text: &str, taken: &[(usize, usize)]) -> Vec<Candidate> {
    let bytes = text.as_bytes();
    let mut out = Vec::new();
    let mut i = 0usize;
    while i < bytes.len() {
        if bytes[i].is_ascii_digit() {
            let start = i;
            let mut seen_dot = false;
            while i < bytes.len()
                && (bytes[i].is_ascii_digit()
                    || bytes[i] == b','
                    || (bytes[i] == b'.' && !seen_dot))
            {
                if bytes[i] == b'.' {
                    seen_dot = true;
                }
                i += 1;
            }
            // Trim trailing separators so "123." at sentence end is "123".
            let mut end = i;
            while end > start && (bytes[end - 1] == b',' || bytes[end - 1] == b'.') {
                end -= 1;
            }
            if end > start && !taken.iter().any(|(s, e)| start < *e && end > *s) {
                out.push(Candidate {
                    start,
                    end,
                    surface: text[start..end].to_string(),
                    kind: EntityKind::Number,
                });
            }
        } else {
            i += 1;
        }
    }
    out
}

/// One whitespace-delimited word.
struct Word {
    /// Byte offset of the word's first char.
    start: usize,
    text: String,
    sentence_initial: bool,
}

fn words_of(text: &str) -> Vec<Word> {
    let mut spans: Vec<(usize, usize)> = Vec::new();
    let mut start: Option<usize> = None;
    for (b, c) in text.char_indices() {
        if c.is_whitespace() {
            if let Some(s) = start.take() {
                spans.push((s, b));
            }
        } else if start.is_none() {
            start = Some(b);
        }
    }
    if let Some(s) = start.take() {
        spans.push((s, text.len()));
    }
    let out = spans;
    out.into_iter()
        .map(|(s, e)| {
            // Sentence-initial: nothing before, or the previous
            // non-space char is a sentence terminator.
            let before = text[..s].trim_end();
            let sentence_initial = before.is_empty()
                || before.ends_with(['.', '!', '?', '。', '．']);
            Word {
                start: s,
                text: text[s..e].to_string(),
                sentence_initial,
            }
        })
        .collect()
}

fn english_candidates(text: &str) -> Vec<Candidate> {
    let words = words_of(text);
    // Qualify each word as a capitalized proper-noun component.
    let qualifies: Vec<Option<String>> = words
        .iter()
        .map(|w| {
            let core = w
                .text
                .trim_end_matches(['.', ',', ';', ':', '!', '?', ')', '"']);
            if core.len() >= 2
                && core.chars().next().map(|c| c.is_ascii_uppercase()).unwrap_or(false)
                && core.chars().any(|c| c.is_ascii_alphabetic())
                && !MONTH_WORDS.contains(&core)
            {
                Some(core.to_string())
            } else {
                None
            }
        })
        .collect();

    let mut out = Vec::new();
    let mut i = 0usize;
    while i < words.len() {
        if qualifies[i].is_none() {
            i += 1;
            continue;
        }
        let mut j = i;
        while j + 1 < words.len() && qualifies[j + 1].is_some() {
            j += 1;
        }
        let run_len = j - i + 1;
        let sentence_initial = words[i].sentence_initial;
        if run_len >= 2 || !sentence_initial {
            let parts: Vec<String> = (i..=j).map(|k| qualifies[k].clone().unwrap()).collect();
            let kind = if parts.iter().any(|p| ORG_WORDS.contains(&p.as_str())) {
                EntityKind::Organization
            } else {
                EntityKind::Person
            };
            out.push(Candidate {
                start: words[i].start,
                end: words[j].start + parts[run_len - 1].len(),
                surface: parts.join(" "),
                kind,
            });
        }
        i = j + 1;
    }
    out
}

/// Extract typed entities from statement text (post-normalization).
pub fn extract_entities<T: Tokenizer>(text: &str, tokenizer: &T) -> Vec<Entity> {
    let mut candidates: Vec<Candidate> = Vec::new();

    // Dates first: their spans are reserved.
    let mut taken: Vec<(usize, usize)> = Vec::new();
    for m in find_dates(text, 0) {
        taken.push((m.start, m.end));
        candidates.push(Candidate {
            start: m.start,
            end: m.end,
            surface: text[m.start..m.end].to_string(),
            kind: EntityKind::Date,
        });
    }

    candidates.extend(japanese_candidates(text));
    candidates.extend(number_candidates(text, &taken));
    candidates.extend(english_candidates(text));

    // Resolve overlaps: earliest start wins, then longest span.
    candidates.sort_by(|a, b| a.start.cmp(&b.start).then(b.end.cmp(&a.end)));
    let mut accepted: Vec<Candidate> = Vec::new();
    for c in candidates {
        if accepted
            .iter()
            .any(|a: &Candidate| c.start < a.end && c.end > a.start)
        {
            continue;
        }
        accepted.push(c);
    }
    accepted.sort_by_key(|c| c.start);

    let mut seen = std::collections::HashSet::new();
    let mut out = Vec::new();
    for c in accepted {
        if seen.insert((c.surface.clone(), c.kind)) {
            out.push(Entity {
                token_ids: tokenizer.encode_text(&c.surface),
                surface: c.surface,
                kind: c.kind,
            });
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::tokenizer::NaiveTokenizer;

    fn kinds(entities: &[Entity]) -> Vec<(&str, EntityKind)> {
        entities.iter().map(|e| (e.surface.as_str(), e.kind)).collect()
    }

    #[test]
    fn english_person_sequence() {
        let tok = NaiveTokenizer;
        let es = extract_entities("Alice Smith met Bob Jones in the park.", &tok);
        assert!(kinds(&es).contains(&("Alice Smith", EntityKind::Person)));
        assert!(kinds(&es).contains(&("Bob Jones", EntityKind::Person)));
    }

    #[test]
    fn english_single_mid_sentence_and_org() {
        let tok = NaiveTokenizer;
        let es = extract_entities("the report cites Carol and Kyoto University.", &tok);
        assert!(kinds(&es).contains(&("Carol", EntityKind::Person)));
        assert!(kinds(&es).contains(&("Kyoto University", EntityKind::Organization)));
    }

    #[test]
    fn english_date_and_number() {
        let tok = NaiveTokenizer;
        let es = extract_entities("On 2026-12-09 the price was 12,345 yen.", &tok);
        assert!(kinds(&es).contains(&("2026-12-09", EntityKind::Date)));
        assert!(kinds(&es).contains(&("12,345", EntityKind::Number)));
    }

    #[test]
    fn japanese_person_and_place() {
        let tok = NaiveTokenizer;
        let es = extract_entities("田中さんは京都市に行った", &tok);
        assert!(kinds(&es).contains(&("田中", EntityKind::Person)));
        assert!(kinds(&es).contains(&("京都市", EntityKind::Place)));
    }

    #[test]
    fn japanese_org_suffix_and_prefix() {
        let tok = NaiveTokenizer;
        let es = extract_entities("田中氏は東京大学の教授だ", &tok);
        assert!(kinds(&es).contains(&("田中", EntityKind::Person)));
        assert!(kinds(&es).contains(&("東京大学", EntityKind::Organization)));

        let es2 = extract_entities("株式会社トヨタが発表した", &tok);
        assert!(kinds(&es2).contains(&("株式会社トヨタ", EntityKind::Organization)));
    }

    #[test]
    fn japanese_station_place() {
        let tok = NaiveTokenizer;
        let es = extract_entities("私は東京駅で降りた", &tok);
        assert!(kinds(&es).contains(&("東京駅", EntityKind::Place)));
    }
}
