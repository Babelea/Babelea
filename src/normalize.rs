//! Ingest-boundary text normalization & additive relative-date grounding.

use crate::fact::Day;
use crate::resolve::{civil_from_days, days_from_civil, find_dates, month_abbr};

/// Full-width -> half-width for ASCII letters, digits, and space.
fn to_halfwidth(text: &str) -> String {
    text.chars()
        .map(|c| match c {
            '０'..='９' => (b'0' + (c as u32 - '０' as u32) as u8) as char,
            'Ａ'..='Ｚ' => (b'A' + (c as u32 - 'Ａ' as u32) as u8) as char,
            'ａ'..='ｚ' => (b'a' + (c as u32 - 'ａ' as u32) as u8) as char,
            '　' => ' ',
            _ => c,
        })
        .collect()
}

/// Canonical date string for a resolved day: `YYYY, Mon DD`.
pub fn canonical_date(day: Day) -> String {
    let (y, m, d) = civil_from_days(day);
    format!("{y}, {} {d}", month_abbr(m))
}

/// Canonical ISO-8601 date string (`YYYY-MM-DD`) for a resolved day.
pub fn canonical_iso_date(day: Day) -> String {
    let (y, m, d) = civil_from_days(day);
    format!("{y:04}-{m:02}-{d:02}")
}

/// Parses an ISO-8601 `YYYY-MM-DD` date prefix into [`Day`] (days since 1970-01-01).
pub fn parse_iso_day(s: &str) -> Option<Day> {
    let b = s.trim().as_bytes();
    if b.len() < 10 || b[4] != b'-' || b[7] != b'-' {
        return None;
    }
    let y: i64 = std::str::from_utf8(&b[0..4]).ok()?.parse().ok()?;
    let m: u32 = std::str::from_utf8(&b[5..7]).ok()?.parse().ok()?;
    let d: u32 = std::str::from_utf8(&b[8..10]).ok()?.parse().ok()?;
    if !(1..=12).contains(&m) || !(1..=31).contains(&d) {
        return None;
    }
    Some(days_from_civil(y, m, d))
}

fn parse_relative_n_days(line: &str, lower: &str) -> Option<i64> {
    if let Some(idx) = line.find("日前") {
        let digits: String = line[..idx]
            .chars()
            .rev()
            .take_while(|c| c.is_ascii_digit())
            .collect::<String>()
            .chars()
            .rev()
            .collect();
        if let Ok(n) = digits.parse::<i64>() {
            return Some(-n);
        }
    }
    if let Some(idx) = line.find("日後") {
        let digits: String = line[..idx]
            .chars()
            .rev()
            .take_while(|c| c.is_ascii_digit())
            .collect::<String>()
            .chars()
            .rev()
            .collect();
        if let Ok(n) = digits.parse::<i64>() {
            return Some(n);
        }
    }
    if let Some(idx) = lower.find(" days ago") {
        let digits: String = lower[..idx]
            .trim_end()
            .chars()
            .rev()
            .take_while(|c| c.is_ascii_digit())
            .collect::<String>()
            .chars()
            .rev()
            .collect();
        if let Ok(n) = digits.parse::<i64>() {
            return Some(-n);
        }
    }
    if let Some(idx) = lower.find("in ") {
        let rest = &lower[idx + 3..];
        let digits: String = rest.chars().take_while(|c| c.is_ascii_digit()).collect();
        if !digits.is_empty() && rest[digits.len()..].starts_with(" days") {
            if let Ok(n) = digits.parse::<i64>() {
                return Some(n);
            }
        }
    }
    None
}

/// Non-destructive relative-date grounding (`yesterday` / `昨日` / `翌日` / `3日前` / `in 2 days`):
/// preserves original phrasing while appending ` [YYYY-MM-DD]` anchored against `base_day`.
pub fn resolve_relative_date_additive(line: &str, base_day: Day) -> String {
    let base_iso = canonical_iso_date(base_day);
    if line.contains(&base_iso) || line.contains('[') {
        return line.to_string();
    }
    let half = to_halfwidth(line);
    let lower = half.to_ascii_lowercase();
    let offset = if half.contains("一昨日") {
        Some(-2)
    } else if half.contains("明後日") || lower.contains("day after tomorrow") {
        Some(2)
    } else if half.contains("昨日") || lower.contains("yesterday") {
        Some(-1)
    } else if half.contains("明日") || half.contains("翌日") || lower.contains("tomorrow") {
        Some(1)
    } else if half.contains("今日") || half.contains("本日") || lower.contains("today") {
        Some(0)
    } else if half.contains("来週") || lower.contains("next week") {
        Some(7)
    } else if half.contains("先週") || lower.contains("last week") {
        Some(-7)
    } else if half.contains("来月") || lower.contains("next month") {
        Some(30)
    } else if half.contains("先月") || lower.contains("last month") {
        Some(-30)
    } else if half.contains("来年") || lower.contains("next year") {
        Some(365)
    } else if half.contains("去年") || half.contains("昨年") || lower.contains("last year") {
        Some(-365)
    } else {
        parse_relative_n_days(&half, &lower)
    };

    if let Some(delta) = offset {
        let iso = canonical_iso_date(base_day + delta);
        if line.contains(&iso) {
            line.to_string()
        } else {
            format!("{line} [{iso}]")
        }
    } else {
        line.to_string()
    }
}

fn group_digits(run: &str) -> String {
    let n = run.len();
    let mut out = String::with_capacity(n + n / 3);
    for (i, c) in run.chars().enumerate() {
        if i > 0 && (n - i) % 3 == 0 {
            out.push(',');
        }
        out.push(c);
    }
    out
}

fn group_numbers(text: &str) -> String {
    let bytes = text.as_bytes();
    let mut out = String::with_capacity(text.len());
    let mut i = 0usize;
    while i < bytes.len() {
        if bytes[i].is_ascii_digit() {
            let start = i;
            while i < bytes.len() && bytes[i].is_ascii_digit() {
                i += 1;
            }
            let run = &text[start..i];
            let prev = if start > 0 {
                text[..start].chars().last()
            } else {
                None
            };
            let next = text[i..].chars().next();
            let eligible = run.len() >= 5
                && prev != Some('.')
                && next != Some('.')
                && !prev.map(|c| c.is_ascii_alphabetic()).unwrap_or(false)
                && !next.map(|c| c.is_ascii_alphabetic()).unwrap_or(false);
            if eligible {
                out.push_str(&group_digits(run));
            } else {
                out.push_str(run);
            }
        } else {
            let ch_len = text[i..].chars().next().map(|c| c.len_utf8()).unwrap_or(1);
            out.push_str(&text[i..i + ch_len]);
            i += ch_len;
        }
    }
    out
}

/// Normalize statement text for tokenization.
pub fn normalize_text(text: &str, base: Day) -> String {
    let half = to_halfwidth(text);
    let mut out = half.clone();
    for m in find_dates(&half, base).iter().rev() {
        out.replace_range(m.start..m.end, &canonical_date(m.day));
    }
    group_numbers(&out)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::resolve::days_from_civil;

    #[test]
    fn fullwidth_becomes_halfwidth() {
        assert_eq!(normalize_text("ＡＢＣ１２３　ｘ", 0), "ABC123 x");
        assert_eq!(normalize_text("テスト１２３", 0), "テスト123");
    }

    #[test]
    fn long_numbers_are_grouped() {
        assert_eq!(normalize_text("price 12345 yen", 0), "price 12,345 yen");
        assert_eq!(normalize_text("total 1234567", 0), "total 1,234,567");
        assert_eq!(normalize_text("１２３４５", 0), "12,345");
    }

    #[test]
    fn short_and_special_numbers_untouched() {
        assert_eq!(normalize_text("in 2026 there were 999", 0), "in 2026 there were 999");
        assert_eq!(normalize_text("pi is 3.14159", 0), "pi is 3.14159");
        assert_eq!(normalize_text("id abc12345 end", 0), "id abc12345 end");
    }

    #[test]
    fn dates_unify_to_canonical_form() {
        let want = "date 2026, Dec 9 end";
        for s in [
            "date 2026-12-09 end",
            "date 2026/12/9 end",
            "date 2026年12月9日 end",
            "date Dec 9, 2026 end",
            "date December 9, 2026 end",
            "date 9 Dec 2026 end",
        ] {
            assert_eq!(normalize_text(s, 0), want, "input {s}");
        }
    }

    #[test]
    fn relative_dates_resolve_against_base() {
        let base = days_from_civil(2026, 12, 9);
        assert_eq!(
            normalize_text("期限は明日です", base),
            "期限は2026, Dec 10です"
        );
        assert_eq!(
            normalize_text("met yesterday", base),
            "met 2026, Dec 8"
        );
    }

    #[test]
    fn additive_relative_dates_preserve_phrasing_and_append_iso() {
        let base = parse_iso_day("2026-12-14").unwrap();
        assert_eq!(
            resolve_relative_date_additive("昨日バグを直した", base),
            "昨日バグを直した [2026-12-13]"
        );
        assert_eq!(
            resolve_relative_date_additive("明後日にリリース", base),
            "明後日にリリース [2026-12-16]"
        );
        assert_eq!(
            resolve_relative_date_additive("3日前から動いている", base),
            "3日前から動いている [2026-12-11]"
        );
        assert_eq!(
            resolve_relative_date_additive("Fixed 5 days ago", base),
            "Fixed 5 days ago [2026-12-09]"
        );
        assert_eq!(
            resolve_relative_date_additive("Deploy in 2 days", base),
            "Deploy in 2 days [2026-12-16]"
        );
    }
}
