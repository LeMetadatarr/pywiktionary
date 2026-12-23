"""External ID helpers for Wiktionary entries.

These convert a :class:`~pywiktionary.models.LanguageEntry` into a flat
``extra`` dict of ``wiktionary_``-namespaced keys, suitable for cross-referencing
entries from other systems.

A Wiktionary record has no opaque numeric ID — a lexical entry is identified by
its **page title plus language**. The canonical anchor is therefore
``wiktionary_id = "<title>#<language>"`` (the same shape as the page's section
URL fragment), with ``wiktionary_title`` and ``wiktionary_lang`` kept alongside.
"""
from __future__ import annotations

from typing import Optional
from urllib.parse import unquote

from pywiktionary.models import LanguageEntry


def entry_id(title: str, language: str) -> str:
    """The canonical Wiktionary entry anchor: ``"<title>#<language>"``."""
    return f"{title}#{language}"


def id_from_url(url: str) -> Optional[str]:
    """Extract a ``"<title>#<language>"`` anchor from a Wiktionary page URL.

    Percent escapes are decoded, so it reverses ``LanguageEntry.url``.

    Handles ``/wiki/<title>`` and ``/wiki/<title>#<Language>`` forms. Returns
    ``None`` when the URL is not a recognisable Wiktionary entry URL.
    """
    if not url or "/wiki/" not in url:
        return None
    tail = url.split("/wiki/", 1)[1]
    frag: Optional[str] = None
    if "#" in tail:
        tail, frag = tail.split("#", 1)
    title = unquote(tail).replace("_", " ")
    if not title:
        return None
    if frag:
        return entry_id(title, unquote(frag).replace("_", " "))
    return title


def entry_to_extra(entry: LanguageEntry) -> dict:
    """Convert a :class:`LanguageEntry` to a flat ``wiktionary_``-keyed dict.

    Keys written:

    - ``wiktionary_id`` — canonical ``"<title>#<language>"`` anchor
    - ``wiktionary_title`` — page title
    - ``wiktionary_lang`` — language name
    - ``wiktionary_url`` — canonical section URL
    - ``wiktionary_ipa`` — comma-joined IPA transcriptions
    - ``wiktionary_pos`` — comma-joined parts of speech
    - ``wiktionary_audio`` — comma-joined audio file URLs
    """
    extra: dict = {
        "wiktionary_id": entry_id(entry.title, entry.language),
        "wiktionary_title": entry.title,
        "wiktionary_lang": entry.language,
        "wiktionary_url": entry.url,
    }
    if entry.ipa:
        extra["wiktionary_ipa"] = ", ".join(entry.ipa)
    if entry.pos:
        extra["wiktionary_pos"] = ", ".join(entry.pos)
    if entry.audio:
        extra["wiktionary_audio"] = ", ".join(a.url for a in entry.audio)
    return extra
