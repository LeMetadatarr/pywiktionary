"""Typed dataclass models for pywiktionary.

A Wiktionary page (one *title*) carries one or more **language sections** — the
same spelling can be an English noun, a Dutch verb and a French interjection on
the same page. :class:`LanguageEntry` is the per-language record; a
:class:`Word` bundles all the language entries for a title.

Per language entry we capture what a TTS / phonemics corpus needs:

- :class:`Pronunciation` — IPA transcriptions (from ``{{IPA|lang|/../}}``) with
  optional accent label, plus audio file links (from ``{{audio|lang|file}}``);
- :class:`Sense` — a part-of-speech block with its definitions (glosses);
- the etymology text.

Shared interface on the headline models:

- ``to_dict()`` — a JSON-serialisable plain ``dict``;
- ``Word.url`` / ``LanguageEntry.url`` — the canonical Wiktionary page (with the
  language section anchor where applicable).
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import quote

BASE = "https://en.wiktionary.org/wiki"


def _page_url(title: str, anchor: Optional[str] = None) -> str:
    url = f"{BASE}/{quote(title.replace(' ', '_'))}"
    if anchor:
        url += "#" + quote(anchor.replace(" ", "_"))
    return url


@dataclass
class Pronunciation:
    """A single pronunciation: one IPA transcription with optional metadata.

    ``ipa`` is the raw transcription string including its delimiters
    (``/.../`` phonemic or ``[...]`` phonetic). ``accent`` is the dialect /
    region label from the template's ``a=`` argument (e.g. ``"RP"``, ``"US"``).
    """

    ipa: str
    accent: Optional[str] = None
    phonemic: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in dataclasses.asdict(self).items() if v is not None}


@dataclass
class Audio:
    """An audio pronunciation file linked from a ``{{audio}}`` template."""

    filename: str
    accent: Optional[str] = None

    @property
    def url(self) -> str:
        """Direct ``Special:FilePath`` URL for the audio file (follows to the
        media host, language-independent)."""
        return f"https://en.wiktionary.org/wiki/Special:FilePath/{quote(self.filename.replace(' ', '_'))}"

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {"filename": self.filename, "url": self.url}
        if self.accent:
            d["accent"] = self.accent
        return d


@dataclass
class Sense:
    """A part-of-speech block with its definitions.

    ``pos`` is the normalised part of speech (``"Noun"``, ``"Verb"``, …);
    ``definitions`` are the cleaned gloss strings in page order.
    """

    pos: str
    definitions: List[str] = field(default_factory=list)
    headword: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {"pos": self.pos, "definitions": list(self.definitions)}
        if self.headword:
            d["headword"] = self.headword
        return d


@dataclass
class LanguageEntry:
    """All Wiktionary data for one *title* in one *language*."""

    title: str
    language: str
    pronunciations: List[Pronunciation] = field(default_factory=list)
    audio: List[Audio] = field(default_factory=list)
    senses: List[Sense] = field(default_factory=list)
    etymology: Optional[str] = None

    @property
    def url(self) -> str:
        return _page_url(self.title, self.language)

    @property
    def ipa(self) -> List[str]:
        """Flat list of IPA transcription strings (convenience accessor)."""
        return [p.ipa for p in self.pronunciations]

    @property
    def pos(self) -> List[str]:
        """Distinct parts of speech present in this entry, in page order."""
        seen: List[str] = []
        for s in self.senses:
            if s.pos not in seen:
                seen.append(s.pos)
        return seen

    @property
    def definitions(self) -> List[str]:
        """Flat list of every definition across all senses."""
        return [d for s in self.senses for d in s.definitions]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "language": self.language,
            "url": self.url,
            "pronunciations": [p.to_dict() for p in self.pronunciations],
            "audio": [a.to_dict() for a in self.audio],
            "senses": [s.to_dict() for s in self.senses],
            "etymology": self.etymology,
        }


@dataclass
class Word:
    """A Wiktionary page: a *title* and all of its per-language entries.

    Obtain via :func:`pywiktionary.get_word` (one language) or
    :func:`pywiktionary.get_page` (all languages on the page).

    Example::

        import pywiktionary as wikt
        w = wikt.get_page("water")
        print([e.language for e in w.entries])
        en = w.entry("English")
        print(en.ipa)              # ['/ˈwɔ.tɚ/', '/ˈwɑ.tɚ/', ...]
    """

    title: str
    entries: List[LanguageEntry] = field(default_factory=list)

    @property
    def url(self) -> str:
        return _page_url(self.title)

    @property
    def languages(self) -> List[str]:
        return [e.language for e in self.entries]

    def entry(self, language: str) -> Optional[LanguageEntry]:
        """Return the :class:`LanguageEntry` for *language*, case-insensitively."""
        low = language.strip().lower()
        for e in self.entries:
            if e.language.lower() == low:
                return e
        return None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "entries": [e.to_dict() for e in self.entries],
        }


__all__ = [
    "Pronunciation",
    "Audio",
    "Sense",
    "LanguageEntry",
    "Word",
]
