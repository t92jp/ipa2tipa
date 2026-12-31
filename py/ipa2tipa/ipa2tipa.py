from unicodedata import decomposition, normalize
from .typedefs import UnicodeUnit, IPA
from .data import UNI2TIPA, UNI2TIPA_TONE, UNI2TIPA_RTONE, UNI2TIPA_SUPSUB


class _IPAToTIPAConverter:
    def convert(self, ipa_string: str) -> str:
        xords = self._decompose(ipa_string)
        chars = self._group_characters(xords)
        return self._to_tipa(chars)

    @staticmethod
    def _decompose(text: str) -> list[str]:
        """Decompose into codepoints (NFD), except that a superscript/subscript
        character becomes its decomposition tag (e.g. "<super>") followed by
        its base character."""
        xords = []
        pending = ""

        def flush():
            xords.extend(f"{ord(c):04x}" for c in normalize("NFD", pending))

        for c in text:
            parts = decomposition(c).split()
            if len(parts) == 2 and parts[0] in UNI2TIPA_SUPSUB:
                # Superscripts/subscripts are starters (combining class 0), so
                # splitting the NFD input here keeps the canonical ordering.
                flush()
                pending = ""
                xords.extend([parts[0], parts[1].lower()])
            else:
                pending += c
        flush()
        return xords
    
    def _group_characters(self, xords: list[str]) -> list[UnicodeUnit]:
        chars = []
        i = len(xords) - 1
        
        while i >= 0:
            modifiers = []
            base = None
            
            if xords[i] in UNI2TIPA_RTONE:
                base = xords[i]
                i -= 1
                while i >= 0 and xords[i] in UNI2TIPA_RTONE:
                    modifiers.insert(0, xords[i])
                    i -= 1
            elif xords[i] in UNI2TIPA_TONE:
                base = xords[i]
                i -= 1
                while i >= 0 and xords[i] in UNI2TIPA_TONE:
                    modifiers.insert(0, xords[i])
                    i -= 1
            else:
                while i >= 0 and xords[i] in UNI2TIPA[1]:
                    modifiers.insert(0, xords[i])
                    i -= 1
                # Tone letters cannot take modifiers; leave them to the tone
                # branches and treat the modifiers as dangling.
                if i >= 0 and xords[i] not in UNI2TIPA_TONE and xords[i] not in UNI2TIPA_RTONE:
                    base = xords[i]
                    i -= 1
                    if i >= 0 and xords[i] in UNI2TIPA_SUPSUB:
                        modifiers.append(xords[i])
                        i -= 1

            if base is not None:
                chars.insert(0, UnicodeUnit(base, modifiers) if modifiers else UnicodeUnit(base))
            else:
                # Dangling modifiers (no base character before them) are kept
                # as standalone characters instead of being dropped.
                chars[0:0] = [UnicodeUnit(m) for m in modifiers]
        
        return chars
    
    def _to_tipa(self, chars: list[UnicodeUnit]) -> str:
        result = []
        
        for char in chars:
            # Check rtone and tone together
            for tone_map, macro_name in [(UNI2TIPA_RTONE, "rtone"), (UNI2TIPA_TONE, "tone")]:
                if char.base in tone_map:
                    tone = "".join(tone_map.get(m, r"\*" + chr(int(m, 16))) for m in char.modifiers)
                    tone += tone_map.get(char.base, r"\*" + chr(int(char.base, 16)))
                    # If only one digit, duplicate it
                    if len(tone) == 1:
                        tone = tone + tone
                    result.append(rf"\{macro_name}{{{tone}}}")
                    break
            else:
                # Not a tone character, process as regular character
                if char.base in UNI2TIPA[0]:
                    base = UNI2TIPA[0][char.base]
                elif char.base in UNI2TIPA[2] and not char.modifiers:
                    # Kept as a code; joined with its neighbors below.
                    base = char.base
                else:
                    base = r"\*" + chr(int(char.base, 16))

                for modifier in char.modifiers:
                    if modifier in UNI2TIPA[1]:
                        base = f"{UNI2TIPA[1][modifier]}{{{base}}}"
                    elif modifier in UNI2TIPA_SUPSUB:
                        base = f"{UNI2TIPA_SUPSUB[modifier]}{{{base}}}"
                    else:
                        base = rf"\*{chr(int(modifier, 16))}{{{base}}}"
                result.append(base)

        # Binary macros (tie bars) join the characters on both sides.
        # A tie bar that cannot be joined is kept as an unknown character.
        def unjoined(x: str) -> str:
            return r"\*" + chr(int(x, 16)) if x in UNI2TIPA[2] else x

        i = 0
        while i < len(result):
            if result[i] in UNI2TIPA[2]:
                if 0 < i < len(result) - 1:
                    prev, next_ = unjoined(result[i-1]), unjoined(result[i+1])
                    result[i-1] = f"{UNI2TIPA[2][result[i]]}{{{prev}{next_}}}"
                    result = result[:i] + result[i+2:]
                    continue
                result[i] = unjoined(result[i])
            i += 1

        return ''.join(result)


if __name__ == "__main__":
    print("# IPA sequence")
    ipa = IPA("ˈtʰiː ˌnãɪ̃ɾ̃iˈtʰu̟ː ˈd͡ʒeɪ ˈpʰiː")
    tipa = ipa.to_tipa()
    print(f"IPA: {ipa}")
    print(f"TIPA: {tipa}")
    converter = _IPAToTIPAConverter()
    print(converter._group_characters(converter._decompose("tʰiː")))
    print()
    
    print("# tonal")
    ipa2 = IPA("tʰjɛn˧˥ ʈʂʊŋ˥ pɑŋ˥ pʰɤŋ˧˥")
    print(f"IPA: {ipa2}")
    print(f"TIPA: {ipa2.to_tipa()}")
    print()
    
    print("# string manipulation")
    ipa3 = IPA("ko̞ko̞")
    print(f"Length: {len(ipa3)}")
    print(f"Upper: {ipa3.upper()}")
    print(f"Concatenation: {ipa3 + ' test'}")
