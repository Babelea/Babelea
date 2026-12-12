//! Shared reader for the production alias sidecar (`aliases.jsonl`,
//! produced by `tools/wikidata_fetch.py`, SPEC §11.7): one JSON
//! array per statements.txt line, each entry a
//! `[entity surface, alias text]` pair. The file format is a
//! two-level string array, so a minimal hand parser suffices — the
//! crate's only dependency stays tiktoken-rs.

/// Parse one sidecar line into (surface, alias) pairs.
fn parse_pairs(line: &str) -> Vec<(String, String)> {
    let chars: Vec<char> = line.chars().collect();
    let mut pos = 0usize;

    fn skip_ws(chars: &[char], pos: &mut usize) {
        while *pos < chars.len() && chars[*pos].is_whitespace() {
            *pos += 1;
        }
    }

    fn parse_string(chars: &[char], pos: &mut usize) -> String {
        // Assumes chars[*pos] == '"'.
        *pos += 1;
        let mut out = String::new();
        while *pos < chars.len() {
            let c = chars[*pos];
            *pos += 1;
            match c {
                '"' => break,
                '\\' => {
                    if *pos >= chars.len() {
                        break;
                    }
                    let e = chars[*pos];
                    *pos += 1;
                    match e {
                        '"' => out.push('"'),
                        '\\' => out.push('\\'),
                        '/' => out.push('/'),
                        'n' => out.push('\n'),
                        't' => out.push('\t'),
                        'r' => out.push('\r'),
                        'b' => out.push('\u{0008}'),
                        'f' => out.push('\u{000C}'),
                        'u' => {
                            let hex: String =
                                chars[*pos..(*pos + 4).min(chars.len())].iter().collect();
                            *pos += hex.len();
                            let mut code = u32::from_str_radix(&hex, 16).unwrap_or(0xFFFD);
                            // Surrogate pair: combine with a following \uXXXX low half.
                            if (0xD800..0xDC00).contains(&code)
                                && *pos + 1 < chars.len()
                                && chars[*pos] == '\\'
                                && chars[*pos + 1] == 'u'
                            {
                                *pos += 2;
                                let hex2: String =
                                    chars[*pos..(*pos + 4).min(chars.len())].iter().collect();
                                *pos += hex2.len();
                                let low = u32::from_str_radix(&hex2, 16).unwrap_or(0);
                                code = 0x10000 + ((code - 0xD800) << 10) + (low - 0xDC00);
                            }
                            out.push(char::from_u32(code).unwrap_or('\u{FFFD}'));
                        }
                        _ => out.push(e),
                    }
                }
                _ => out.push(c),
            }
        }
        out
    }

    let mut pairs = Vec::new();
    skip_ws(&chars, &mut pos);
    if pos >= chars.len() || chars[pos] != '[' {
        return pairs;
    }
    pos += 1;
    loop {
        skip_ws(&chars, &mut pos);
        if pos >= chars.len() || chars[pos] == ']' {
            break;
        }
        if chars[pos] == ',' {
            pos += 1;
            continue;
        }
        if chars[pos] != '[' {
            break;
        }
        pos += 1;
        let mut pair: Vec<String> = Vec::new();
        loop {
            skip_ws(&chars, &mut pos);
            if pos >= chars.len() || chars[pos] == ']' {
                pos += 1;
                break;
            }
            if chars[pos] == ',' {
                pos += 1;
                continue;
            }
            if chars[pos] == '"' {
                pair.push(parse_string(&chars, &mut pos));
            } else {
                break;
            }
        }
        if pair.len() == 2 {
            pairs.push((pair[0].clone(), pair[1].clone()));
        }
    }
    pairs
}

/// Read the whole sidecar: one entry per line, in file order.
pub fn read_aliases(path: &str) -> Vec<Vec<(String, String)>> {
    let text = std::fs::read_to_string(path).unwrap_or_else(|e| {
        eprintln!("cannot read {path}: {e}");
        std::process::exit(1);
    });
    text.lines().map(parse_pairs).collect()
}
