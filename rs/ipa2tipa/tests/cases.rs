//! Runs the shared test cases in testdata/ipa2tipa.tsv against the public API.

const CASES: &str = include_str!("../../../testdata/ipa2tipa.tsv");

#[test]
fn shared_cases() {
    let mut failures = Vec::new();
    let mut count = 0;
    for line in CASES.lines() {
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let mut cols = line.split('\t');
        let (ipa, expected) = match (cols.next(), cols.next()) {
            (Some(ipa), Some(expected)) => (ipa, expected),
            _ => panic!("malformed line: {line:?}"),
        };
        let note = cols.next().unwrap_or("");
        count += 1;
        let actual = ipa2tipa::to_tipa(ipa);
        if actual != expected {
            failures.push(format!("{note}: {ipa:?}\n  expected: {expected}\n  actual:   {actual}"));
        }
    }
    assert!(count > 0, "no test cases found");
    assert!(failures.is_empty(), "{} of {count} cases failed:\n{}", failures.len(), failures.join("\n"));
}
