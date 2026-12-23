"""Offline wikitext parser for Wiktionary entry pages.

The English Wiktionary stores each page as MediaWiki wikitext with a strict
heading hierarchy:

- ``== Language ==`` (level 2) — one section per language;
- ``=== Pronunciation / Etymology N / Noun / Verb / … ===`` (level 3+) within a
  language; parts of speech sometimes nest one level deeper under
  ``=== Etymology N ===``.

This module turns that wikitext into the typed models in
:mod:`pywiktionary.models`. It is independent of how the wikitext was fetched
(see :mod:`pywiktionary.transport`).

The two template families a pronunciation corpus cares about:

- ``{{IPA|<lang>|/transcription/|[transcription]|a=accent}}`` — one or more
  transcriptions, optional ``a=`` accent label;
- ``{{audio|<lang>|<file>|a=accent}}`` — an audio pronunciation file.
"""
from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from pywiktionary._clean import clean_or_none, clean_wikitext, split_template_args
from pywiktionary.models import (
    Audio,
    LanguageEntry,
    Pronunciation,
    Sense,
    Word,
)

# canonical parts of speech recognised as level-3/4 headings
_POS_HEADINGS = {
    "Noun", "Verb", "Adjective", "Adverb", "Pronoun", "Preposition",
    "Conjunction", "Interjection", "Determiner", "Article", "Numeral",
    "Particle", "Postposition", "Proper noun", "Proper Noun", "Phrase",
    "Prepositional phrase", "Suffix", "Prefix", "Infix", "Affix", "Root",
    "Letter", "Symbol", "Contraction", "Abbreviation", "Initialism",
    "Acronym", "Idiom", "Participle", "Counter", "Classifier", "Ordinal number",
}
# senses of these come after those of the headings above
_OTHER_HEADINGS = {
    "Proverb", "Romanization", "Definitions", "Han character", "Hanzi", "Kanji",
    "Hanja", "Syllable", "Logogram", "Number", "Punctuation mark",
    "Diacritical mark", "Interfix", "Circumfix", "Circumposition",
    "Ambiposition", "Adnominal", "Preverb", "Ideophone", "Predicative",
    "Clitic", "Combining form", "Relative",
}

_HEADING = re.compile(r"^(={2,6})\s*(.+?)\s*\1\s*$", re.M)
_IPA_TPL = re.compile(r"\{\{\s*IPA\b", re.I)
_AUDIO_TPL = re.compile(r"\{\{\s*[Aa]udio\b")
_IPA_TOKEN = re.compile(r"[/\[][^/\[\]]+[/\]]")


def _find_templates(text: str, opener: "re.Pattern[str]") -> List[str]:
    """Return the inner bodies of every top-level ``{{name|...}}`` matched by
    *opener* (which must match at the ``{{`` of the call)."""
    out: List[str] = []
    for m in opener.finditer(text):
        i = m.start()
        depth = 0
        j = i
        while j < len(text):
            if text[j:j + 2] == "{{":
                depth += 1
                j += 2
                continue
            if text[j:j + 2] == "}}":
                depth -= 1
                j += 2
                if depth == 0:
                    out.append(text[i + 2:j - 2])
                    break
                continue
            j += 1
    return out


def parse_ipa(body: str) -> List[Pronunciation]:
    """Parse one ``IPA`` template body (without ``{{ }}``) into pronunciations.

    The body still carries the template name as ``args[0]`` (``IPA``) and the
    language code as ``args[1]``; transcriptions and named params follow.
    """
    args = split_template_args(body)
    accent: Optional[str] = None
    transcriptions: List[str] = []
    for a in args[2:]:  # skip template name + language code
        a = a.strip()
        if not a:
            continue
        if a.startswith("a=") or a.startswith("accent="):
            accent = a.split("=", 1)[1].strip() or None
            continue
        if "=" in a and not (a.startswith("/") or a.startswith("[")):
            continue  # named param we don't model (qual=, note=, ref=, ...)
        token = a.strip()
        if token.startswith("/") or token.startswith("["):
            transcriptions.append(token)
    out: List[Pronunciation] = []
    for t in transcriptions:
        out.append(Pronunciation(ipa=t, accent=accent, phonemic=t.startswith("/")))
    return out


def parse_audio(body: str) -> Optional[Audio]:
    """Parse one ``audio`` template body into an :class:`Audio`."""
    args = split_template_args(body)
    accent: Optional[str] = None
    filename: Optional[str] = None
    positional: List[str] = []
    for a in args[2:]:  # skip template name + language code
        a = a.strip()
        if a.startswith("a=") or a.startswith("accent="):
            accent = a.split("=", 1)[1].strip() or None
        elif "=" in a:
            continue
        elif a:
            positional.append(a)
    if positional:
        filename = positional[0]
    if not filename:
        return None
    return Audio(filename=filename, accent=accent)


def _parse_pronunciation_block(text: str) -> Tuple[List[Pronunciation], List[Audio]]:
    prons: List[Pronunciation] = []
    audios: List[Audio] = []
    for body in _find_templates(text, _IPA_TPL):
        prons.extend(parse_ipa(body))
    for body in _find_templates(text, _AUDIO_TPL):
        a = parse_audio(body)
        if a is not None:
            audios.append(a)
    return prons, audios


def _parse_definitions(text: str) -> List[str]:
    """Collect cleaned top-level definition lines (``# ...``) from a POS block."""
    defs: List[str] = []
    for line in text.splitlines():
        # a definition is a line starting with a single '#' (not '#:' usage
        # examples, '#*' quotations, or '##' sub-senses we flatten away).
        if re.match(r"^#(?![#:*])", line):
            cleaned = clean_wikitext(line[1:])
            if cleaned:
                defs.append(cleaned)
    return defs


def _headword(text: str) -> Optional[str]:
    """The first non-empty cleaned line above the definitions (the headword
    line, e.g. a ``{{head}}`` rendering) — best effort."""
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        cleaned = clean_or_none(line)
        if cleaned:
            return cleaned
    return None


def _sections(text: str) -> List[Tuple[int, str, int, int]]:
    """Return ``(level, title, body_start, body_end)`` for each heading.

    A section's body extends to the next heading of the *same or shallower*
    level, so a section's body contains its own sub-sections (the natural
    nesting MediaWiki implies).
    """
    heads = list(_HEADING.finditer(text))
    out: List[Tuple[int, str, int, int]] = []
    for i, m in enumerate(heads):
        level = len(m.group(1))
        title = m.group(2).strip()
        start = m.end()
        end = len(text)
        for nxt in heads[i + 1:]:
            if len(nxt.group(1)) <= level:
                end = nxt.start()
                break
        out.append((level, title, start, end))
    return out


def _own_text(section: str) -> str:
    """The text of a section *before* its first sub-heading (its own content)."""
    mh = _HEADING.search(section)
    return section[:mh.start()] if mh else section


def _prose(section: str) -> str:
    """Prose paragraphs of a section: its own text with list/quote/definition
    lines (``*``, ``#``, ``:``, ``;``) and template-only lines dropped."""
    lines: List[str] = []
    for raw in _own_text(section).splitlines():
        stripped = raw.strip()
        if not stripped or stripped[0] in "*#:;|}{":
            continue
        lines.append(raw)
    return "\n".join(lines)


def _split_languages(wikitext: str) -> Dict[str, str]:
    """Map each level-2 language heading to its section body, in page order."""
    langs: Dict[str, str] = {}
    for level, title, start, end in _sections(wikitext):
        if level == 2:
            langs[title] = wikitext[start:end]
    return langs


def parse_language_entry(title: str, language: str, body: str) -> LanguageEntry:
    """Build a :class:`LanguageEntry` from one language section *body*."""
    prons, audios = _parse_pronunciation_block(body)
    etymology: Optional[str] = None
    senses: List[Sense] = []

    for level, sec_title, start, end in _sections(body):
        name = sec_title.strip()
        section = body[start:end]
        base = re.sub(r"\s*\d+\s*$", "", name).strip()  # "Etymology 1" -> "Etymology"
        if base == "Etymology" and etymology is None:
            etymology = clean_or_none(_prose(section))
        if base in _POS_HEADINGS or base in _OTHER_HEADINGS:
            own = _own_text(section)
            defs = _parse_definitions(own)
            if defs:
                senses.append(Sense(pos=base, definitions=defs,
                                    headword=_headword(own)))

    senses.sort(key=lambda sense: sense.pos in _OTHER_HEADINGS)

    return LanguageEntry(
        title=title,
        language=language,
        pronunciations=prons,
        audio=audios,
        senses=senses,
        etymology=etymology,
    )


def parse_word(title: str, wikitext: str, language: Optional[str] = None) -> Word:
    """Parse a full page *wikitext* into a :class:`Word`.

    Args:
        title:    the page title.
        wikitext: the raw page wikitext.
        language: when given, keep only that language's section
                  (case-insensitive); otherwise parse every language.
    """
    langs = _split_languages(wikitext)
    entries: List[LanguageEntry] = []
    want = language.strip().lower() if language else None
    for lang_name, body in langs.items():
        if want is not None and lang_name.lower() != want:
            continue
        entries.append(parse_language_entry(title, lang_name, body))
    return Word(title=title, entries=entries)
