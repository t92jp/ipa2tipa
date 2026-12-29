"""Tests for the experimental tipa2ipa package.

Known limitations are recorded as expected failures, so fixing one of
them makes the test suite report an unexpected success.

Run from py/:  python -m unittest discover -s tests
"""
import unittest
from unicodedata import normalize

from ipa2tipa import IPA
from tipa2ipa import to_ipa


def nfd(s: str) -> str:
    return normalize("NFD", s)


class ToIPATest(unittest.TestCase):

    def test_returns_ipa(self):
        self.assertIsInstance(to_ipa("ti"), IPA)

    def test_superscript_and_stress(self):
        self.assertEqual(to_ipa(r'"t\super{h}i:'), "ˈtʰiː")

    def test_tone(self):
        self.assertEqual(to_ipa(r"t\super{h}jEn\tone{35}"), "tʰjɛn˧˥")

    def test_round_trip_nasalization(self):
        ipa = "nãɪ̃"
        self.assertEqual(nfd(to_ipa(IPA(ipa).to_tipa())), nfd(ipa))

    @unittest.expectedFailure
    def test_tie_bar(self):
        self.assertEqual(to_ipa(r"\t{dZ}eI"), "d͡ʒeɪ")

    @unittest.expectedFailure
    def test_reverse_tone(self):
        self.assertEqual(to_ipa(r"\rtone{11}a"), "꜖a")

    @unittest.expectedFailure
    def test_stacked_diacritics(self):
        self.assertEqual(nfd(to_ipa(r"\'{\~{o}}")), nfd("ṍ"))


if __name__ == "__main__":
    unittest.main()
