"""Tests for the ipa2tipa package, using only its public API.

Run from py/:  python -m unittest discover -s tests
"""
import os
import unittest

import ipa2tipa.data
from gen_data import load_tables
from ipa2tipa import IPA, TIPA

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CASES_PATH = os.path.join(ROOT_DIR, "testdata", "ipa2tipa.tsv")


def load_cases(path: str) -> list[tuple[str, str, str]]:
    cases = []
    with open(path, encoding="utf-8", newline="") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line or line.startswith("#"):
                continue
            ipa, expected, *rest = line.split("\t")
            cases.append((ipa, expected, rest[0] if rest else ""))
    return cases


class SharedCasesTest(unittest.TestCase):
    """Cases shared with the Rust implementation (testdata/ipa2tipa.tsv)."""

    def test_shared_cases(self):
        cases = load_cases(CASES_PATH)
        self.assertTrue(cases, "no test cases found")
        for ipa, expected, note in cases:
            with self.subTest(note=note, ipa=ipa):
                self.assertEqual(IPA(ipa).to_tipa(), expected)


class TypesTest(unittest.TestCase):
    """IPA and TIPA behave as str subclasses."""

    def test_ipa_is_str(self):
        ipa = IPA("tʰiː")
        self.assertIsInstance(ipa, str)
        self.assertEqual(len(ipa), 4)
        self.assertTrue(ipa.startswith("t"))

    def test_to_tipa_returns_tipa(self):
        tipa = IPA("ti").to_tipa()
        self.assertIsInstance(tipa, TIPA)
        self.assertIsInstance(tipa, str)


class DataTest(unittest.TestCase):
    """ipa2tipa/data.py must match uni2tipa/*.tsv (regenerate with gen_data.py)."""

    def test_data_matches_tsv(self):
        tables = load_tables()
        for name, expected in tables.items():
            with self.subTest(table=name):
                self.assertEqual(
                    getattr(ipa2tipa.data, name),
                    expected,
                    "data.py is out of date; run `python gen_data.py`",
                )


if __name__ == "__main__":
    unittest.main()
