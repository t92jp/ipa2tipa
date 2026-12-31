"""Inverse mapping tables for TIPA -> IPA, derived from the ipa2tipa tables.

Nothing here is hand-written per character: everything comes from
uni2tipa/*.tsv (via ipa2tipa.data) and the Unicode <super>/<sub>
decompositions. Where several characters share one TIPA form, a fixed
rule picks the one to restore (see `_prefer`).
"""
import unicodedata

from ipa2tipa.data import UNI2TIPA, UNI2TIPA_RTONE, UNI2TIPA_SUPSUB, UNI2TIPA_TONE

# Tie-breakers that the general rule cannot express.
# \super{3}: U+1D4C and U+1D9F both decompose to <super> U+025C, but only
# U+1D9F is the superscript form of U+025C (REVERSED OPEN E).
_OVERRIDES = {("<super>", "\u025c"): "\u1d9f"}


def _prefer(chars: list[str]) -> str:
    """Pick the character to restore among those sharing one TIPA form:
    combining marks and modifier letters first, then the lowest codepoint."""
    rank = {"Mn": 0, "Lm": 0}
    return min(chars, key=lambda c: (rank.get(unicodedata.category(c), 1), ord(c)))


def _invert(table: dict[str, str]) -> dict[str, str]:
    """{codepoint hex: tipa} -> {tipa: char}, skipping empty TIPA forms."""
    groups: dict[str, list[str]] = {}
    for code, tipa in table.items():
        if tipa:
            groups.setdefault(tipa, []).append(chr(int(code, 16)))
    return {tipa: _prefer(chars) for tipa, chars in groups.items()}


#: TIPA forms of single characters, e.g. "a", "\textg{}", '""' -> "ˌ".
ZERO_ARY = _invert(UNI2TIPA[0])
#: Accent macros -> combining characters, e.g. "\~" -> U+0303.
ONE_ARY = _invert(UNI2TIPA[1])
#: Tie bar macros -> tie bars, e.g. "\t" -> U+0361.
TWO_ARY = _invert(UNI2TIPA[2])
#: Tone digits -> tone letters, e.g. "5" -> "˥".
TONE = _invert(UNI2TIPA_TONE)
RTONE = _invert(UNI2TIPA_RTONE)
#: Superscript/subscript macros -> decomposition tags, e.g. "\super" -> "<super>".
SUPSUB_TAG = {macro: tag for tag, macro in UNI2TIPA_SUPSUB.items()}


def _supsub_chars() -> dict[tuple[str, str], str]:
    groups: dict[tuple[str, str], list[str]] = {}
    for cp in range(0x110000):
        parts = unicodedata.decomposition(chr(cp)).split()
        if len(parts) == 2 and parts[0] in UNI2TIPA_SUPSUB:
            groups.setdefault((parts[0], chr(int(parts[1], 16))), []).append(chr(cp))
    table = {key: _prefer(chars) for key, chars in groups.items()}
    table.update(_OVERRIDES)
    return table


#: (tag, base character) -> superscript/subscript character, e.g. ("<super>", "h") -> "ʰ".
SUPSUB_CHAR = _supsub_chars()
