"""Experimental TIPA -> IPA conversion.

This package is kept separate from ``ipa2tipa`` on purpose: it depends on
``ipa2tipa`` (types and mapping tables), but ``ipa2tipa`` never depends on it.
"""
from .tipa2ipa import to_ipa

__all__ = ["to_ipa"]
