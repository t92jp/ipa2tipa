# IPA2TIPA

Convert International Phonetic Alphabet (IPA) to TeX IPA (TIPA).

Try me from [t92.jp/ipa2tipa](https://t92.jp/ipa2tipa)

# Project layout

| Path | Layer | Description |
| :--- | :---- | :---------- |
| uni2tipa/ | specification | Mapping tables shared by all implementations |
| testdata/ | specification | Expected IPA -> TIPA input/output pairs shared by all implementations |
| py/ipa2tipa/ | implementation | Python library (IPA -> TIPA) |
| py/tipa2ipa/ | implementation | Experimental TIPA -> IPA conversion (Python) |
| py/tests/ | verification | Python tests |
| rs/ipa2tipa/ | implementation | Rust library (IPA -> TIPA) |
| rs/ipa2tipa/tests/ | verification | Rust tests |
| rs/app/ | application | Dioxus 0.7 web app using the Rust library |

The IPA -> TIPA libraries never depend on experimental code, and tests use only the public API.

## uni2tipa (mapping tables)

Shared mapping tables used by both implementations.

| File name | Description |
| :-------- | :---------- |
| uni2tipa0.tsv | TIPA macro taking 0 args (codepoint -> macro) |
| uni2tipa1.tsv | TIPA macro taking 1 arg (codepoint -> macro) |
| uni2tipa2.tsv | TIPA macro taking 2 args (codepoint -> macro) |
| uni2tipa-tone.tsv | Tone letters (codepoint -> tone number) |
| uni2tipa-rtone.tsv | Reverse tone letters (codepoint -> tone number) |
| uni2tipa-supsub.tsv | Superscript/subscript (decomposition tag -> macro) |

Input is decomposed with NFD and then looked up in these tables. Superscript/subscript letters whose
Unicode decomposition is `<super>`/`<sub>` + a base character (e.g. `ʰ` = `<super>` + `h`) are converted
from their base character (`\super{h}`), so they need no entries of their own.

## testdata (shared test cases)

`testdata/ipa2tipa.tsv` lists IPA inputs and the expected TIPA output (tab-separated, with a note column).
Both the Python and Rust tests run every case in this file.

## py (Python library)

Run from `py/`:

```python
from ipa2tipa import IPA

print(IPA("ˈtʰiː").to_tipa())
```

Examples:

```python
from ipa2tipa import IPA

print(IPA("tʰiː").to_tipa())     # t\super{h}i:
print(IPA("nãɪ̃").to_tipa())     # n\~{a}\~{I}
print(IPA("tʰjɛn˧˥").to_tipa()) # t\super{h}jEn\tone{35}
```

`py/ipa2tipa/data.py` is generated from `uni2tipa/*.tsv`. After editing the tables, regenerate it:

```bash
cd py
python gen_data.py
```

Tests:

```bash
cd py
python -m unittest discover -s tests
```

### tipa2ipa (experimental)

`py/tipa2ipa` converts TIPA produced by `ipa2tipa` back to IPA (NFC). It derives its tables from the same
`uni2tipa/*.tsv`, and depends on `ipa2tipa`, but not the other way around.

```python
from tipa2ipa import to_ipa

print(to_ipa(r'"t\super{h}i:'))  # ˈtʰiː
print(to_ipa(r'\t{dZ}eI'))      # d͡ʒeɪ
```

Where several IPA strings share one TIPA form, a fixed one is restored: `\tone{55}` -> `˥` (not `˥˥`),
`""` -> `ˌ` (not `ˈˈ`), accent macros -> combining marks, superscripts -> modifier letters.
Input that `ipa2tipa` could not have produced raises `TIPAParseError`.

## rs (Rust library and web app)

`rs/` is a Cargo workspace with the `ipa2tipa` library crate and the web app.

```rust
println!("{}", ipa2tipa::to_tipa("tʰiː")); // t\super{h}i:
```

Tests:

```bash
cd rs
cargo test
```

Rust has no built-in access to Unicode decomposition tags, so `rs/ipa2tipa/src/supsub.rs` embeds the
superscript/subscript characters. It is generated from Python's `unicodedata`; to update it to a newer
Unicode version, run `python rs/ipa2tipa/gen_supsub.py` with a newer Python.

Web app:

```bash
cd rs/app
# requires dioxus-cli matching the dioxus version in rs/Cargo.lock
# e.g. cargo binstall dioxus-cli@<version>
dx serve
```

`sh rs/app/build.sh` builds the release version into `out/ipa2tipa` (the Cloudflare Workers build command).

## License

MIT
