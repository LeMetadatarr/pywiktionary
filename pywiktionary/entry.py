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
the generic ``{{IPA|lang|/…/}}`` template.  For each Pronunciation section that has
such a macro and no literal IPA, :func:`get_page` / :func:`get_word` make one extra
``action=expandtemplates`` call to render it and extract IPA from the resulting
HTML spans.  A section with literal IPA costs no extra request.
"""
from __future__ import annotations

import dataclasses
import logging
from typing import List, Optional

from pywiktionary._parse import (
    _parse_pronunciation_block,
    _split_languages,
    parse_language_entry,
)
from pywiktionary._template_ipa import (
    has_lang_pron_templates,
    render_pronunciation_templates,
)
from pywiktionary.errors import AccessDenied, Unavailable, UnreadableReply
from pywiktionary.models import LanguageEntry, Word
from pywiktionary.transport import Transport, default_transport

# The pronunciation section heading, level 3 or 4; a page can number them ("Pronunciation 2", "2a").
import re as _re
_PRON_HEADING_RE = _re.compile(r"(={3,4})\s*Pronunciation(\s*\d+[a-z]?)?\s*={3,4}", _re.I)


def _pronunciation_sections(lang_body: str) -> List[str]:
    """The text of each pronunciation section. A numbered one keeps its
    subsections; another one ends at the next heading."""
    sections = []
    for heading in _PRON_HEADING_RE.finditer(lang_body):
        end = rf"^={{2,{len(heading[1])}}}(?!=)" if heading[2] else r"={2,}"
        found = _re.compile(end, _re.M).search(lang_body, heading.end())
        sections.append(lang_body[heading.end():found.start() if found else None])
    return sections


def _t(transport: Optional[Transport]) -> Transport:
    return transport or default_transport()


log = logging.getLogger(__name__)

# API error codes that say "there is no such page"
_NO_PAGE = {"missingtitle", "invalidtitle", "pagecannotexist", "nosuchpageid"}
# API error codes for an argument that the API refuses
_BAD_ARGUMENT = {"badvalue", "badinteger", "integeroutofrange", "missingparam",
                 "paramempty", "toomanyvalues"}


def _api_error(what: str, error) -> Exception:
    """The exception for the ``error`` object of an API reply."""
    code = str(error.get("code")) if isinstance(error, dict) else str(error)
    message = f"{what}: API error {code}"
    if code in _BAD_ARGUMENT:
        return ValueError(message)
    if code in ("readapidenied", "permissiondenied"):
        return AccessDenied(message)
    return Unavailable(message)


def _reply(transport: Transport, what: str, **params) -> dict:
    data = transport.get_json(**params)
    if not isinstance(data, dict):
        raise UnreadableReply(f"{what}: not a JSON object")
    return data


def _fetch_wikitext(title: str, transport: Transport) -> Optional[str]:
    """Fetch raw page wikitext for *title*, or ``None`` if the page is missing."""
    if title is None or not str(title).strip():
        return None
    what = f"page {title!r}"
    data = _reply(transport, what,
                  action="parse", page=title, prop="wikitext", redirects="1")
    if "error" in data:
        error = data["error"]
        if isinstance(error, dict) and error.get("code") in _NO_PAGE:
            return None
        raise _api_error(what, error)
    parse = data.get("parse")
    wikitext = parse.get("wikitext") if isinstance(parse, dict) else None
    if not isinstance(wikitext, str):
        raise UnreadableReply(f"{what}: no wikitext in the reply")
    return wikitext


def _listing(transport: Transport, what: str, name: str, **params) -> List[str]:
    """The titles of an ``action=query`` list."""
    data = _reply(transport, what, action="query", list=name, **params)
    if "error" in data:
        raise _api_error(what, data["error"])
    query = data.get("query")
    hits = query.get(name) if isinstance(query, dict) else None
    if not isinstance(hits, list):
        raise UnreadableReply(f"{what}: no list in the reply")
    return [h["title"] for h in hits if isinstance(h, dict) and "title" in h]


def _fill_template_ipa(entry: LanguageEntry, lang_body: str,
                       transport: Transport) -> LanguageEntry:
    """Add the IPA of per-language pronunciation templates to *entry*.

    Each Pronunciation section without literal IPA is expanded with one API
    call; its values come after those that the entry has. When the entry has no
    value and no section has a pronunciation template, the whole language
    section is expanded. A section that cannot be expanded is left out, with a
    warning.

    Returns a new :class:`LanguageEntry` (audio is unchanged), or the original
    entry if nothing was found.
    """
    blocks = _pronunciation_sections(lang_body)
    if not entry.pronunciations and not any(map(has_lang_pron_templates, blocks)):
        blocks = [lang_body]

    pronunciations = list(entry.pronunciations)
    for block in blocks:
        if _parse_pronunciation_block(block)[0] or not has_lang_pron_templates(block):
            continue
        try:
            rendered = render_pronunciation_templates(block, entry.title, transport)
        except Exception as exc:  # one failed section does not cost the entry
            log.warning("no template IPA for %r (%s): %s",
                        entry.title, entry.language, exc)
            continue
        pronunciations += [p for p in rendered if p not in pronunciations]

    if len(pronunciations) == len(entry.pronunciations):
        return entry
    return dataclasses.replace(entry, pronunciations=pronunciations)


def get_page(title: str, *, transport: Optional[Transport] = None) -> Optional[Word]:
    """Fetch *title* and parse every language section into a :class:`Word`.

    Returns ``None`` when the page does not exist. A failed request or reply
    raises a :class:`~pywiktionary.errors.WiktionaryError`.

    For language entries whose pronunciation section uses per-language macros
    (e.g. ``{{es-pr}}``, ``{{ru-IPA}}``, ``{{fr-IPA}}``, ``{{it-pr}}``,
    ``{{pt-IPA}}``) rather than a literal ``{{IPA|lang|/…/}}`` template, one
    extra ``action=expandtemplates`` call is made for each such section to render
    the macro and extract IPA from the resulting HTML spans.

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
    ``{{pt-IPA}}``), one extra ``action=expandtemplates`` call is made for each
    Pronunciation section without literal ``{{IPA}}``, to render the macro and
    extract IPA from the resulting HTML spans.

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
    if query is None or not str(query).strip():
        return []
    return _listing(_t(transport), f"search {query!r}", "search",
                    srsearch=query, srlimit=limit, srnamespace=0)


def random_words(*, count: int = 10,
                 transport: Optional[Transport] = None) -> List[str]:
    """Return up to *count* random main-namespace titles (corpus seeding)."""
    return _listing(_t(transport), "random titles", "random",
                    rnnamespace=0, rnlimit=min(count, 500))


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
