use dioxus::prelude::*;
use ipa2tipa::Token;

const FONT_CSS: &str = "https://fonts.googleapis.com/css2?family=Gentium+Book+Plus:ital,wght@0,400;0,700;1,400;1,700&display=swap";

fn main() {
    launch(App);
}

#[component]
fn App() -> Element {
    let mut ipa_input = use_signal(|| "ˈtʰiː ˌnãɪ̃ɾ̃iˈtʰu̟ː ˈd͡ʒeɪ ˈpʰiː".to_string());
    let tokens = use_memo(move || ipa2tipa::convert(&ipa_input.read()));
    
    rsx! {
        document::Stylesheet { href: FONT_CSS }
        div {
            style: "padding: 20px; max-width: 800px; margin: 0 auto; font-family: 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;",
            h1 { style: "color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 10px; margin-top: 0;", "IPA to TIPA" }
            
            div { style: "margin: 25px 0;",
                label { display: "block", margin_bottom: "10px", font_weight: "600", color: "#34495e", "IPA Input" }
                textarea {
                    value: "{ipa_input}",
                    oninput: move |evt| ipa_input.set(evt.value()),
                    // Font set to Gentium Book Plus
                    style: "width: 100%; height: 120px; padding: 15px; border: 1px solid #bdc3c7; border-radius: 8px; font-size: 20px; box-sizing: border-box; transition: border-color 0.2s; outline: none; font-family: 'Gentium Book Plus', serif;",
                }
            }

            div { style: "margin: 25px 0;",
                label { display: "block", margin_bottom: "10px", font_weight: "600", color: "#34495e", "TIPA Output" }
                div {
                    style: "width: 100%; min-height: 100px; padding: 15px; border: 1px solid #bdc3c7; border-radius: 8px; background: #fdfdfd; font-size: 18px; white-space: pre-wrap; font-family: 'Cascadia Code', 'Fira Code', 'Courier New', monospace; line-height: 1.6;",
                    for token in tokens.read().iter() {
                        match token {
                            Token::Known(s) => rsx! { span { "{s}" } },
                            Token::Unknown(c) => rsx! { span { style: "color: #e74c3c; font-weight: bold; background: #fee2e2; padding: 1px 3px; border-radius: 3px; font-family: 'Gentium Book Plus', serif;", "\\*{c}" } },
                        }
                    }
                }
            }
        }
    }
}
