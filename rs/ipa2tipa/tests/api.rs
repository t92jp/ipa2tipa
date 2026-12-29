//! Rust-specific tests of the public API.

use ipa2tipa::{convert, Token};

#[test]
fn unknown_characters_are_reported_as_tokens() {
    assert_eq!(
        convert("aあb"),
        vec![
            Token::Known("a".into()),
            Token::Unknown('あ'),
            Token::Known("b".into()),
        ]
    );
}
