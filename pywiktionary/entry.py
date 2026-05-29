"""Word lookup functions backed by the Wiktionary MediaWiki API.

- :func:`get_page` fetches a title and parses *every* language section on it;
- :func:`get_word` fetches a title and returns a single :class:`LanguageEntry`
  for one language;
- :func:`search` queries the MediaWiki search index for matching titles;
- :func:`random_words` pulls random main-namespace titles (corpus seeding).

All of these go through the shared :class:`pywiktionary.transport.Transport`;
pass your own to control the transport mode (curl_cffi / wayback / flaresolverr).
"""
from __future__ import annotations

from typing import List, Optional

from pywiktionary._parse import parse_word
from pywiktionary.models import LanguageEntry, Word
from pywiktionary.transport import Transport, default_transport


def _t(transport: Optional[Transport]) -> Transport:
    return transport or default_transport()


def _fetch_wikitext(title: str, transport: Transport) -> Optional[str]:
    """Fetch raw page wikitext for *title*, or ``None`` if the page is missing."""
    data = transport.get_json(
        action="parse", page=title, prop="wikitext", redirects="1")
    if "error" in data:
        return None
    return (data.get("parse") or {}).get("wikitext")


def get_page(title: str, *, transport: Optional[Transport] = None) -> Optional[Word]:
    """Fetch *title* and parse every language section into a :class:`Word`.

    Returns ``None`` when the page does not exist.

    Example::

        import pywiktionary as wikt
        w = wikt.get_page("water")
        print(w.languages)            # ['English', 'Afrikaans', 'Dutch', ...]
    """
    t = _t(transport)
    wikitext = _fetch_wikitext(title, t)
    if wikitext is None:
        return None
    return parse_word(title, wikitext)


def get_word(word: str, lang: str = "English", *,
             transport: Optional[Transport] = None) -> Optional[LanguageEntry]:
    """Fetch *word* and return its :class:`LanguageEntry` for *lang*.

    *lang* accepts the full English language name as Wiktionary spells its
    level-2 headings (``"English"``, ``"Spanish"``, ``"Portuguese"``, …),
    matched case-insensitively. Returns ``None`` when the page is missing or has
    no section for that language.

    Example::

        import pywiktionary as wikt
        en = wikt.get_word("water", "English")
        print(en.ipa)                 # ['/ˈwɔ.tɚ/', '/ˈwɑ.tɚ/', ...]
        print(en.pos)                 # ['Noun', 'Verb']
    """
    t = _t(transport)
    wikitext = _fetch_wikitext(word, t)
    if wikitext is None:
        return None
    parsed = parse_word(word, wikitext, language=lang)
    return parsed.entries[0] if parsed.entries else None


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
