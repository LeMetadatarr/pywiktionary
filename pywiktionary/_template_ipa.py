"""Render per-language IPA templates via the MediaWiki ``expandtemplates`` API.

Many Wiktionary language sections use dedicated pronunciation macros rather
than the generic ``{{IPA|lang|/…/}}`` template.  Common examples:

- ``{{es-pr}}`` (Spanish)
- ``{{ru-IPA}}`` (Russian)
- ``{{fr-IPA}}`` (French)
- ``{{it-pr}}`` (Italian)
- ``{{pt-IPA}}`` (Portuguese)
- ``{{de-IPA}}`` (German — rare fallback when ``{{IPA}}`` absent)
- ``{{ja-pron}}`` (Japanese)
- ``{{ko-IPA}}`` (Korean)
- ``{{ar-IPA}}`` (Arabic)

The ``expandtemplates`` action returns wikitext-with-HTML-spans. IPA values
appear inside ``<span class="IPA …">…</span>`` elements.  This module detects
those templates in a pronunciation block's wikitext and calls the API to
expand them, then extracts IPA from the resulting spans.

This path is only taken for a pronunciation section without literal IPA, and
adds one HTTP round-trip for each such section.
"""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, List, Optional

from pywiktionary.errors import Unavailable
from pywiktionary.models import Pronunciation

if TYPE_CHECKING:
    from pywiktionary.transport import Transport

# Matches the IPA content inside the rendered span elements.
_IPA_SPAN = re.compile(
    r'<span[^>]+class="[^"]*\bIPA\b[^"]*"[^>]*>(.*?)</span>',
    re.S,
)

# Matches per-language pronunciation template openers.
# We look for templates whose names follow the pattern  <lang>-IPA  or
# <lang>-pr, <lang>-pron, <lang>-p or <lang>-pronunciation  (case-insensitive, lang part = 1-8 word chars).
# This is intentionally broad — the API will simply return empty wikitext for
# unknown templates, which is harmless.
_LANG_PRON_TPL = re.compile(
    r"\{\{\s*[a-z][a-z0-9_-]{0,10}(?:-IPA|-pr\b|-pron\b|(?:-p|-pronunciation)(?=\s*[|}]))",
    re.I,
)

# Loose HTML-entity / tag cleaner for span content.
_HTML_ENTITIES = {
    "&amp;": "&", "&lt;": "<", "&gt;": ">",
    "&apos;": "'", "&quot;": '"', "&#32;": " ",
}
_ENTITY_RE = re.compile("|".join(re.escape(k) for k in _HTML_ENTITIES))
_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
    text = _TAG_RE.sub("", text)
    text = _ENTITY_RE.sub(lambda m: _HTML_ENTITIES[m.group()], text)
    return text.strip()


def _ipa_from_expanded(wikitext: str) -> List[Pronunciation]:
    """Extract ``Pronunciation`` objects from expanded (HTML-containing) wikitext."""
    out: List[Pronunciation] = []
    for m in _IPA_SPAN.finditer(wikitext):
        raw = _strip_html(m.group(1)).strip()
        if not raw:
            continue
        # Filter out Rhymes entries (e.g. "-aɡwa") — they start with "-"
        # and are not phonemic/phonetic transcriptions.
        if raw.startswith("-"):
            continue
        # Accept only strings that look like IPA: delimited by / or [, or
        # contain at least one Unicode IPA character (>= U+0250).
        phonemic = raw.startswith("/") and raw.endswith("/")
        phonetic = raw.startswith("[") and raw.endswith("]")
        if phonemic or phonetic or any(ord(c) >= 0x0250 for c in raw):
            out.append(Pronunciation(
                ipa=raw,
                accent=None,
                phonemic=phonemic,
            ))
    return out


def has_lang_pron_templates(pron_block: str) -> bool:
    """Return ``True`` when *pron_block* contains per-language IPA templates."""
    return bool(_LANG_PRON_TPL.search(pron_block))


def render_pronunciation_templates(
    pron_block: str,
    page_title: str,
    transport: "Transport",
) -> List[Pronunciation]:
    """Expand every per-language pronunciation template in *pron_block* and
    return the IPA pronunciations found in the rendered output.

    Makes a single ``action=expandtemplates`` call with the full pronunciation
    block text so that accent/dialect context in sibling templates is preserved.

    Returns an empty list when the reply yields no IPA.

    Raises:
        WiktionaryError: the call fails, or the API answers with an error.
    """
    data = transport.get_json(
        action="expandtemplates",
        text=pron_block,
        prop="wikitext",
        title=page_title,
    )
    if "error" in data:
        raise Unavailable(f"expandtemplates {page_title!r}: API error")
    expanded = (data.get("expandtemplates") or {}).get("wikitext") or ""
    return _ipa_from_expanded(expanded)
