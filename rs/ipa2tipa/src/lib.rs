use std::collections::HashMap;
use std::sync::LazyLock;
use unicode_normalization::UnicodeNormalization;

// --- Data Structures ---

type CodeMap = HashMap<u32, String>;

static MAP_0: LazyLock<CodeMap> = LazyLock::new(|| parse_tsv(include_str!("../../../uni2tipa/uni2tipa0.tsv")));
static MAP_1: LazyLock<CodeMap> = LazyLock::new(|| parse_tsv(include_str!("../../../uni2tipa/uni2tipa1.tsv")));
static MAP_2: LazyLock<CodeMap> = LazyLock::new(|| parse_tsv(include_str!("../../../uni2tipa/uni2tipa2.tsv")));
static MAP_TONE: LazyLock<CodeMap> = LazyLock::new(|| parse_tsv(include_str!("../../../uni2tipa/uni2tipa-tone.tsv")));
static MAP_RTONE: LazyLock<CodeMap> = LazyLock::new(|| parse_tsv(include_str!("../../../uni2tipa/uni2tipa-rtone.tsv")));
static MAP_SUPSUB: LazyLock<CodeMap> = LazyLock::new(|| parse_tsv(include_str!("../../../uni2tipa/uni2tipa-supsub.tsv")));

fn parse_tsv(content: &str) -> CodeMap {
    content.lines()
        .filter(|l| !l.is_empty())
        .filter_map(|line| {
            let mut parts = line.split('\t');
            let hex = parts.next()?;
            let val = parts.next()?;
            let code = u32::from_str_radix(hex, 16).ok()?;
            Some((code, val.to_string()))
        })
        .collect()
}

/// A unit of TIPA output.
#[derive(Clone, Debug, PartialEq)]
pub enum Token {
    /// A TIPA fragment converted from IPA.
    Known(String),
    /// A character with no TIPA mapping.
    Unknown(char),
}

struct Unit {
    base: u32,
    modifiers: Vec<u32>,
}

// --- Public API ---

/// Convert IPA to a sequence of TIPA tokens.
///
/// Characters that have no TIPA mapping are returned as [`Token::Unknown`].
pub fn convert(input: &str) -> Vec<Token> {
    IpaConverter::convert(input)
}

/// Convert IPA to a TIPA string. Unknown characters are rendered as `\*<char>`.
pub fn to_tipa(input: &str) -> String {
    convert(input).iter().map(Token::to_string).collect()
}

// --- Converter Logic ---

struct IpaConverter;

impl IpaConverter {
    pub fn convert(input: &str) -> Vec<Token> {
        // decompose
        let codes: Vec<u32> = input.chars()
            .flat_map(|c| c.nfd())
            .map(|c| c as u32)
            .collect();
        
        // group unicodes (base + modifiers)
        let units = Self::group_units(codes);
        
        // translate units to TIPA tokens
        let mut tokens = Self::translate_units(units);
        
        // process binary modifiers (tie bars)
        Self::post_process(&mut tokens);
        
        tokens
    }

    fn group_units(codes: Vec<u32>) -> Vec<Unit> {
        let mut units = Vec::new();
        let mut i = codes.len() as isize - 1;

        while i >= 0 {
            let curr = codes[i as usize];
            let mut modifiers = Vec::new();

            if MAP_RTONE.contains_key(&curr) {
                // Reverse tonal grouping
                let base = curr;
                i -= 1;
                while i >= 0 && MAP_RTONE.contains_key(&codes[i as usize]) {
                    modifiers.push(codes[i as usize]);
                    i -= 1;
                }
                modifiers.reverse();
                units.push(Unit { base, modifiers });
            } else if MAP_TONE.contains_key(&curr) {
                // Tonal grouping
                let base = curr;
                i -= 1;
                while i >= 0 && MAP_TONE.contains_key(&codes[i as usize]) {
                    modifiers.push(codes[i as usize]);
                    i -= 1;
                }
                modifiers.reverse();
                units.push(Unit { base, modifiers });
            } else {
                // Standard grouping
                while i >= 0 && MAP_1.contains_key(&codes[i as usize]) {
                    modifiers.push(codes[i as usize]);
                    i -= 1;
                }
                modifiers.reverse();
                
                let mut base_opt = None;
                if i >= 0 {
                    base_opt = Some(codes[i as usize]);
                    i -= 1;
                }

                if i >= 0 && MAP_SUPSUB.contains_key(&codes[i as usize]) {
                    modifiers.push(codes[i as usize]);
                    i -= 1;
                }

                if let Some(base) = base_opt {
                    units.push(Unit { base, modifiers });
                } else {
                    // Dangling modifiers
                    for m in modifiers.into_iter().rev() {
                        units.push(Unit { base: m, modifiers: Vec::new() });
                    }
                }
            }
        }
        units.reverse();
        units
    }

    fn translate_units(units: Vec<Unit>) -> Vec<Token> {
        units.into_iter().map(|u| {
            // Common logic for rtone and tone
            let tone_maps = vec![
                (MAP_RTONE.clone(), "rtone"),
                (MAP_TONE.clone(), "tone"),
            ];
            
            for (tone_map, macro_name) in tone_maps {
                if tone_map.contains_key(&u.base) {
                    let mut tone_str = u.modifiers.iter()
                        .filter_map(|m| tone_map.get(m))
                        .cloned()
                        .collect::<String>();
                    tone_str.push_str(tone_map.get(&u.base).unwrap());
                    // If only one digit, duplicate it
                    if tone_str.len() == 1 {
                        tone_str = tone_str.repeat(2);
                    }
                    return Token::Known(format!("\\{}{{{}}}", macro_name, tone_str));
                }
            }
            
            // Not a tone character, process as regular character
            match MAP_0.get(&u.base) {
                Some(base_tipa) => {
                    let res = u.modifiers.iter()
                        .fold(base_tipa.clone(), |acc, m| {
                            if let Some(mod_tipa) = MAP_1.get(m) {
                                format!("{}{{{}}}", mod_tipa, acc)
                            } else if let Some(mod_tipa) = MAP_SUPSUB.get(m) {
                                format!("{}{{{}}}", mod_tipa, acc)
                            } else {
                                acc
                            }
                        });
                    Token::Known(res)
                }
                None => Token::Unknown(std::char::from_u32(u.base).unwrap_or('?')),
            }
        }).collect()
    }

    fn post_process(tokens: &mut Vec<Token>) {
        let mut i = 0;
        while i + 1 < tokens.len() {
            let mut merged = false;
            if let Token::Unknown(c) = tokens[i] {
                if let Some(cmd) = MAP_2.get(&(c as u32)) {
                    if i > 0 && i + 1 < tokens.len() {
                        let prev = tokens[i-1].raw();
                        let next = tokens[i+1].raw();
                        tokens[i-1] = Token::Known(format!("{}{{{}{}}}", cmd, prev, next));
                        tokens.remove(i);
                        tokens.remove(i);
                        merged = true;
                    }
                }
            }
            if !merged { i += 1; }
        }
    }
}

impl Token {
    fn raw(&self) -> String {
        match self {
            Token::Known(s) => s.clone(),
            Token::Unknown(c) => format!("\\*{}", c),
        }
    }
}

impl std::fmt::Display for Token {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.raw())
    }
}
