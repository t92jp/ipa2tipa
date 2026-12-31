"""Tests for the experimental tipa2ipa package (TIPA -> IPA).

The main property is that to_ipa inverts ipa2tipa:
- shared cases: to_ipa(TIPA) == NFC(IPA) for testdata/ipa2tipa.tsv
- random IPA: to_tipa(to_ipa(to_tipa(s))) == to_tipa(s), i.e. to_ipa
  restores an IPA string with the same TIPA, even where several IPA
  strings share one TIPA form (e.g. "˥" and "˥˥" are both \tone{55})

Run from py/:  python -m unittest discover -s tests
"""
import random
import unittest
from unicodedata import normalize

from ipa2tipa import IPA
from ipa2tipa.data import UNI2TIPA, UNI2TIPA_RTONE, UNI2TIPA_TONE
from test_ipa2tipa import CASES_PATH, load_cases
from tipa2ipa import TIPAParseError, to_ipa


class SharedCasesTest(unittest.TestCase):

    def test_shared_cases_round_trip(self):
        for ipa, tipa, note in load_cases(CASES_PATH):
            with self.subTest(note=note, tipa=tipa):
                self.assertEqual(to_ipa(tipa), normalize("NFC", ipa))


class AmbiguityTest(unittest.TestCase):
    """Where several IPA strings share one TIPA form, the documented one is restored."""

    def test_single_tone_letter(self):
        self.assertEqual(to_ipa(r"\tone{55}"), "˥")

    def test_secondary_stress(self):
        self.assertEqual(to_ipa('""'), "ˌ")

    def test_superscript_prefers_modifier_letter(self):
        self.assertEqual(to_ipa(r"\super{a}"), "ᵃ")  # not U+00AA ª
        self.assertEqual(to_ipa(r"\super{3}"), "ᶟ")  # superscript of ɜ

    def test_accent_prefers_combining_mark(self):
        # \|' is shared by U+02D4 MODIFIER LETTER UP TACK and U+031D COMBINING UP TACK BELOW,
        # \|` by U+02D5 MODIFIER LETTER DOWN TACK and U+031E COMBINING DOWN TACK BELOW.
        self.assertEqual(IPA("e\u02d4 e\u02d5").to_tipa(), r"\|'{e} \|`{e}")
        self.assertEqual(to_ipa(r"\|'{e} \|`{e}"), "e\u031d e\u031e")

    def test_accent_without_tipa_form(self):
        # Accents mapped to an empty TIPA macro cannot be restored.
        self.assertEqual(to_ipa("{o}"), "o")


class RandomRoundTripTest(unittest.TestCase):

    def test_random_round_trip(self):
        chars = [chr(int(code, 16)) for table in UNI2TIPA for code in table]
        chars += [chr(int(code, 16)) for code in (*UNI2TIPA_TONE, *UNI2TIPA_RTONE)]
        chars += ["ʰ", "ⁿ", "ᵊ", "ᵢ", "ã", "あ"]
        # Excluded:
        # - accents with an empty TIPA form produce "{x}", which cannot be inverted
        # - U+02D4/U+02D5 share their accent macros with combining marks, which
        #   are restored instead and reorder under NFC, changing the nesting
        chars = [c for c in chars
                 if UNI2TIPA[1].get(f"{ord(c):04x}", None) != "" and c not in "\u02d4\u02d5"]
        rng = random.Random(0)
        for _ in range(3000):
            s = IPA("".join(rng.choice(chars) for _ in range(rng.randint(1, 6))))
            tipa = s.to_tipa()
            with self.subTest(ipa=ascii(s), tipa=tipa):
                self.assertEqual(IPA(to_ipa(tipa)).to_tipa(), tipa)


class ErrorTest(unittest.TestCase):

    def test_unknown(self):
        for tipa in ["a\u20ac", r"a\foo{b}"]:
            with self.subTest(tipa=tipa), \
                    self.assertRaises(TIPAParseError) as ctx:
                to_ipa(tipa)
            self.assertEqual(ctx.exception.pos, 1)

    def test_unbalanced_braces(self):
        for tipa in [r"\~{a", "a}", r"\t{a}"]:
            with self.subTest(tipa=tipa), self.assertRaises(TIPAParseError):
                to_ipa(tipa)

    def test_invalid_tone(self):
        with self.assertRaises(TIPAParseError):
            to_ipa(r"\tone{9}")


if __name__ == "__main__":
    unittest.main()
