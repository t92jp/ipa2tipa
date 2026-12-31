r"""TIPA -> IPA conversion: the inverse of ipa2tipa.

The parser reads exactly the TIPA that ipa2tipa produces:

    unit := ZERO_ARY form            "a", "\textg{}", '"'
          | ONE_ARY macro "{" unit "}"          -> unit + combining mark
          | SUPSUB macro "{" unit "}"           -> superscript/subscript of unit
          | TWO_ARY macro "{" unit unit "}"     -> unit + tie bar + unit
          | ("\tone" | "\rtone") "{" digits "}" -> tone letters
          | "{" unit "}"                        -> unit (accent with no TIPA form)
          | "\*" char                           -> char (no TIPA mapping)

At each position the longest matching form wins, so "\super{P}" (U+02C0)
beats "\super{", and '""' (ˌ) beats '"' (ˈ).
"""
from typing import Literal, assert_never
from unicodedata import normalize

from ipa2tipa import IPA

from . import tables


class TIPAParseError(ValueError):
    """The input is not TIPA that ipa2tipa could have produced."""

    def __init__(self, message: str, text: str, pos: int):
        super().__init__(f"{message} at position {pos}: {text[pos:pos + 20]!r}")
        self.text = text
        self.pos = pos


_Kind = Literal["zero", "one", "supsub", "two", "tone", "rtone", "group", "unknown"]

# (prefix, kind, value); prefixes of group-taking forms include the "{".
# value is the character, mark, tag or tie bar; "" for kinds that need none.
_FORMS: list[tuple[str, _Kind, str]] = [
    *((tipa, "zero", char) for tipa, char in tables.ZERO_ARY.items()),
    *((macro + "{", "one", mark) for macro, mark in tables.ONE_ARY.items()),
    *((macro + "{", "supsub", tag) for macro, tag in tables.SUPSUB_TAG.items()),
    *((macro + "{", "two", tie) for macro, tie in tables.TWO_ARY.items()),
    ("\\tone{", "tone", ""),
    ("\\rtone{", "rtone", ""),
    ("{", "group", ""),
    ("\\*", "unknown", ""),
]
_FORMS.sort(key=lambda form: -len(form[0]))


class _Parser:
    def __init__(self, text: str):
        self.text = text
        self.pos = 0

    def error(self, message: str) -> TIPAParseError:
        return TIPAParseError(message, self.text, self.pos)

    def parse(self) -> str:
        units = self.units()
        if self.pos < len(self.text):
            raise self.error("unexpected '}'")
        return "".join(units)

    def units(self) -> list[str]:
        """Parse units up to the end of input or a closing brace."""
        units = []
        while self.pos < len(self.text) and self.text[self.pos] != "}":
            units.append(self.unit())
        return units

    def group(self, count: int) -> list[str]:
        """Parse exactly `count` units followed by "}" (the "{" is already consumed)."""
        start = self.pos
        units = self.units()
        if self.pos >= len(self.text):
            raise self.error("missing '}'")
        if len(units) != count:
            self.pos = start
            raise self.error(f"expected {count} unit(s) in braces, found {len(units)}")
        self.pos += 1
        return units

    def unit(self) -> str:
        for prefix, kind, value in _FORMS:
            if self.text.startswith(prefix, self.pos):
                break
        else:
            raise self.error("unknown TIPA")
        self.pos += len(prefix)

        if kind == "zero":
            return value
        if kind == "unknown":
            if self.pos >= len(self.text):
                raise self.error("missing character after \\*")
            self.pos += 1
            return self.text[self.pos - 1]
        if kind == "group":
            return self.group(1)[0]
        if kind == "one":
            return self.group(1)[0] + value
        if kind == "two":
            first, second = self.group(2)
            return first + value + second
        if kind == "supsub":
            return self.supsub(value)
        if kind == "tone":
            return self.tone(tables.TONE)
        if kind == "rtone":
            return self.tone(tables.RTONE)
        assert_never(kind)

    def supsub(self, tag: str) -> str:
        start = self.pos
        inner = self.group(1)[0]
        # The tag applies to the base character; any marks inside stay after it.
        char = tables.SUPSUB_CHAR.get((tag, inner[0]))
        if char is None:
            self.pos = start
            raise self.error(f"no {tag} form of {inner[0]!r}")
        return char + inner[1:]

    def tone(self, letters: dict[str, str]) -> str:
        end = self.text.find("}", self.pos)
        if end < 0:
            raise self.error("missing '}'")
        digits = self.text[self.pos:end]
        if not digits or any(d not in letters for d in digits):
            raise self.error(f"invalid tone digits {digits!r}")
        self.pos = end + 1
        # ipa2tipa writes a single tone letter as a doubled digit ("˥" -> "55").
        if len(digits) == 2 and digits[0] == digits[1]:
            digits = digits[0]
        return "".join(letters[d] for d in digits)


def to_ipa(tipa: str) -> IPA:
    """Convert TIPA produced by ipa2tipa back to IPA (NFC).

    Raises TIPAParseError for input ipa2tipa could not have produced.
    """
    return IPA(normalize("NFC", _Parser(tipa).parse()))
