use babelea::serve::{parse_json, JsonVal};

#[test]
fn multibyte_runs_and_escaped_characters_round_trip() {
    let payload = "測定😀\tです。\\\"".repeat(4096);
    let input = JsonVal::Str(payload);
    assert_eq!(parse_json(&input.to_json_string()).unwrap(), input);
    let parsed =
        parse_json(r#"{"x":"前\uD83D\uDE00\u0000後","max":18446744073709551615}"#).unwrap();
    assert_eq!(parsed.get("x").unwrap().as_str(), Some("前😀\0後"));
    assert_eq!(parsed.get("max"), Some(&JsonVal::UInt(u64::MAX)));
}

#[test]
fn invalid_strings_are_rejected() {
    for input in [
        r#""\uD83D\u0041""#,
        r#""\uD83D\uE000""#,
        r#""\uD83D""#,
        r#""\uDC00""#,
        r#""\u+041""#,
        "\"raw\nnewline\"",
        "\"unterminated",
    ] {
        assert!(parse_json(input).is_err(), "{input:?}");
    }
}

#[test]
fn one_complete_value_with_finite_numbers() {
    for input in [
        "{} false",
        "[1] extra",
        "1e400",
        "01",
        "1.",
        "-.2",
        "1.e3",
        "1e+",
    ] {
        assert!(parse_json(input).is_err(), "{input}");
    }
    let parsed = parse_json(" \t-1.25E+2\r\n").unwrap();
    assert_eq!(parsed, JsonVal::Num(-125.0));
}

#[test]
fn nesting_limit_counts_arrays_and_objects_together() {
    let nested = |n| format!("{}null{}", r#"[{"v":"#.repeat(n), "}]".repeat(n));
    assert!(parse_json(&nested(64)).is_ok());
    assert!(parse_json(&format!("[{}]", nested(64))).is_err());
    assert!(parse_json(&format!("[{}]", "[],".repeat(200) + "[]")).is_ok());
}
