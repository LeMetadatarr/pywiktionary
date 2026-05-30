"""Word lookup functions backed by the Wiktionary MediaWiki API.

- :func:`get_page` fetches a title and parses *every* language section on it;
- :func:`get_word` fetches a title and returns a single :class:`LanguageEntry`
  for one language;
- :func:`search` queries the MediaWiki search index for matching titles;
- :func:`random_words` pulls random main-namespace titles (corpus seeding).

All of these go through the shared :class:`pywiktionary.transport.Transport`;
pass your own to control the transport mode (curl_cffi / wayback / flaresolverr).

**Template-rendered IPA** — languages such as Spanish (``{{es-pr}}``), Russian
(``{{ru-IPA}}``), French (``{{fr-IPA}}``), Italian (``{{it-pr}}``), Portuguese
(``{{pt-IPA}}``) and many others use per-language pronunciation macros rather than
the generic ``{{IPA|lang|/…/}}`` template.  When the offline parser finds no literal
IPA in a language entry, :func:`get_page` / :func:`get_word` make one extra
``action=expandtemplates`` call to render those macros and extract IPA from the
resulting HTML spans.  The extra round-trip is skipped when literal IPA is already
present, keeping the common English path unchanged.
"""
from __future__ import annotations

import dataclasses
from typing import List, Optional

from pywiktionary._parse import _split_languages, parse_language_entry
from pywiktionary._template_ipa import (
    has_lang_pron_templates,
    render_pronunciation_templates,
)
from pywiktionary.models import LanguageEntry, Word
from pywiktionary.transport import Transport, default_transport

# The pronunciation section heading text (level 3).
import re as _re
_PRON_BLOCK_RE = _re.compile(
    r"={3,4}\s*Pronunciation\s*={3,4}(.*?)(?=={2,}|\Z)", _re.S | _re.I
)


def _t(transport: Optional[Transport]) -> Transport:
    return transport or default_transport()


def _fetch_wikitext(title: str, transport: Transport) -> Optional[str]:
    """Fetch raw page wikitext for *title*, or ``None`` if the page is missing."""
    data = transport.get_json(
        action="parse", page=title, prop="wikitext", redirects="1")
    if "error" in data:
        return None
    return (data.get("parse") or {}).get("wikitext")


def _fill_template_ipa(entry: LanguageEntry, lang_body: str,
                       transport: Transport) -> LanguageEntry:
    """If *entry* has no IPA, try to obtain it by expanding per-language
    pronunciation templates in *lang_body* via the MediaWiki API.

    Returns a new :class:`LanguageEntry` with the filled-in pronunciations
    (audio is unchanged), or the original entry if nothing was found.
    """
    if entry.pronunciations:
        return entry  # already have IPA — skip the extra round-trip

    # Extract the pronunciation block text from the language body.
    m = _PRON_BLOCK_RE.search(lang_body)
    pron_block = m.group(1) if m else lang_body

    if not has_lang_pron_templates(pron_block):
        return entry  # no per-language templates to expand

    rendered = render_pronunciation_templates(pron_block, entry.title, transport)
    if not rendered:
        return entry

    return dataclasses.replace(entry, pronunciations=rendered)


def get_page(title: str, *, transport: Optional[Transport] = None) -> Optional[Word]:
    """Fetch *title* and parse every language section into a :class:`Word`.

    Returns ``None`` when the page does not exist.

    For language entries whose pronunciation section uses per-language macros
    (e.g. ``{{es-pr}}``, ``{{ru-IPA}}``, ``{{fr-IPA}}``, ``{{it-pr}}``,
    ``{{pt-IPA}}``) rather than a literal ``{{IPA|lang|/…/}}`` template, one
    extra ``action=expandtemplates`` call is made per such entry to render the
    macro and extract IPA from the resulting HTML spans.

    Example::

        import pywiktionary as wikt
        w = wikt.get_page("water")
        print(w.languages)            # ['English', 'Afrikaans', 'Dutch', ...]
    """
    t = _t(transport)
    wikitext = _fetch_wikitext(title, t)
    if wikitext is None:
        return None
    lang_bodies = _split_languages(wikitext)
    entries = []
    for lang_name, body in lang_bodies.items():
        entry = parse_language_entry(title, lang_name, body)
        entry = _fill_template_ipa(entry, body, t)
        entries.append(entry)
    return Word(title=title, entries=entries)


def get_word(word: str, lang: str = "English", *,
             transport: Optional[Transport] = None) -> Optional[LanguageEntry]:
    """Fetch *word* and return its :class:`LanguageEntry` for *lang*.

    *lang* accepts the full English language name as Wiktionary spells its
    level-2 headings (``"English"``, ``"Spanish"``, ``"Portuguese"``, …),
    matched case-insensitively. Returns ``None`` when the page is missing or has
    no section for that language.

    For language entries whose pronunciation section uses per-language macros
    (e.g. ``{{es-pr}}``, ``{{ru-IPA}}``, ``{{fr-IPA}}``, ``{{it-pr}}``,
    ``{{pt-IPA}}``), one extra ``action=expandtemplates`` call is made to render
    the macro and extract IPA from the resulting HTML spans.  The extra
    round-trip is skipped when the literal ``{{IPA}}`` template is already
    present (common for English).

    Example::

        import pywiktionary as wikt
        en = wikt.get_word("water", "English")
        print(en.ipa)                 # ['/ˈwɔ.tɚ/', '/ˈwɑ.tɚ/', ...]
        print(en.pos)                 # ['Noun', 'Verb']

        es = wikt.get_word("agua", "Spanish")
        print(es.ipa)                 # ['/ˈaɡwa/', '[ˈa.ɣ̞wa]']
    """
    t = _t(transport)
    wikitext = _fetch_wikitext(word, t)
    if wikitext is None:
        return None
    want = lang.strip().lower()
    lang_bodies = _split_languages(wikitext)
    for lang_name, body in lang_bodies.items():
        if lang_name.lower() != want:
            continue
        entry = parse_language_entry(word, lang_name, body)
        entry = _fill_template_ipa(entry, body, t)
        return entry
    return None


def search(query: str, *, limit: int = 10,
           transport: Optional[Transport] = None) -> List[str]:
    """Search the Wiktionary title index, returning matching page titles.

    Example::

        import pywiktionary as wikt
        wikt.search("pronunci", limit=5)
    """
    t = _t(transport)
    data = t.get_json(action="query", list="search", srsearch=query,
                      srlimit=limit, srnamespace=0)
    hits = ((data.get("query") or {}).get("search")) or []
    return [h["title"] for h in hits if "title" in h]


def random_words(*, count: int = 10,
                 transport: Optional[Transport] = None) -> List[str]:
    """Return up to *count* random main-namespace titles (corpus seeding)."""
    t = _t(transport)
    data = t.get_json(action="query", list="random", rnnamespace=0,
                      rnlimit=min(count, 500))
    items = ((data.get("query") or {}).get("random")) or []
    return [it["title"] for it in items if "title" in it]


class Wiktionary:
    """High-level client with a configurable transport.

    Mirrors the module-level functions, but every call uses the transport you
    configure here.

    Args:
        transport:            ``"requests"`` / ``"curl_cffi"`` / ``"wayback"`` /
                              ``"flaresolverr"``, or a ready :class:`Transport`.
        flaresolverr_url:     FlareSolverr base URL; setting it selects the
                              ``flaresolverr`` transport.
        flaresolverr_timeout_ms: per-request solve budget.
        wayback:              force the Internet Archive.
        wayback_fallback:     fall back to the archive on any live failure.

    Example::

        import pywiktionary as wikt
        client = wikt.Wiktionary()
        es = client.get_word("agua", "Spanish")
    """

    def __init__(self, transport=None, *, flaresolverr_url: Optional[str] = None,
                 flaresolverr_timeout_ms: Optional[int] = None,
                 wayback: bool = False,
                 wayback_fallback: Optional[bool] = None) -> None:
        if isinstance(transport, Transport):
            self.transport = transport
        else:
            mode = "wayback" if wayback else transport
            self.transport = Transport(
                mode=mode,
                flaresolverr_url=flaresolverr_url,
                flaresolverr_timeout_ms=flaresolverr_timeout_ms,
                wayback_fallback=wayback_fallback,
            )

    def get_page(self, title: str) -> Optional[Word]:
        return get_page(title, transport=self.transport)

    def get_word(self, word: str, lang: str = "English") -> Optional[LanguageEntry]:
        return get_word(word, lang, transport=self.transport)

    def search(self, query: str, *, limit: int = 10) -> List[str]:
        return search(query, limit=limit, transport=self.transport)

    def random_words(self, *, count: int = 10) -> List[str]:
        return random_words(count=count, transport=self.transport)
