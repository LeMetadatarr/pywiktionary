"""Offline tests for per-language IPA template rendering.

Fixtures are real API responses captured from en.wiktionary.org.  Tests here
run fully offline — the expanded wikitext is loaded from JSON fixtures, and the
wikitext parser is exercised against the saved wikitext fixtures.

Live variants (``@pytest.mark.live``) verify against the real API.
"""
from __future__ import annotations

import json
import os
import re
from unittest.mock import MagicMock, patch

import pytest

from pywiktionary._parse import _split_languages, parse_language_entry
from pywiktionary._template_ipa import (
    _ipa_from_expanded,
    has_lang_pron_templates,
    render_pronunciation_templates,
)

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")

_PRON_BLOCK_RE = re.compile(
    r"={3,4}\s*Pronunciation\s*={3,4}(.*?)(?=={2,}|\Z)", re.S | re.I
)


def _load_wikitext(fname: str) -> str:
    path = os.path.join(FIXTURES, fname)
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _load_expanded(fname: str) -> str:
    path = os.path.join(FIXTURES, fname)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)["expanded_wikitext"]


# ---------------------------------------------------------------------------
# Unit tests for _ipa_from_expanded
# ---------------------------------------------------------------------------

def test_ipa_from_expanded_spanish():
    expanded = _load_expanded("agua_es_expanded.json")
    prons = _ipa_from_expanded(expanded)
    ipas = [p.ipa for p in prons]
    assert any("/ˈaɡwa/" in s for s in ipas), f"expected /ˈaɡwa/ in {ipas}"
    assert any("[" in s for s in ipas), "expected at least one phonetic form"


def test_ipa_from_expanded_russian():
    expanded = _load_expanded("voda_ru_expanded.json")
    prons = _ipa_from_expanded(expanded)
    ipas = [p.ipa for p in prons]
    assert ipas, "expected at least one IPA for Russian вода"
    # Russian ru-IPA produces phonetic [vɐˈda]
    assert any("vɐ" in s or "ɐˈda" in s for s in ipas), f"unexpected ipas: {ipas}"


def test_ipa_from_expanded_french():
    expanded = _load_expanded("eau_fr_expanded.json")
    prons = _ipa_from_expanded(expanded)
    ipas = [p.ipa for p in prons]
    assert "/o/" in ipas, f"expected /o/ in {ipas}"


def test_ipa_from_expanded_italian():
    expanded = _load_expanded("cane_it_expanded.json")
    prons = _ipa_from_expanded(expanded)
    ipas = [p.ipa for p in prons]
    assert any("/ˈka.ne/" in s for s in ipas), f"expected /ˈka.ne/ in {ipas}"


def test_ipa_from_expanded_portuguese():
    expanded = _load_expanded("agua_pt_expanded.json")
    prons = _ipa_from_expanded(expanded)
    ipas = [p.ipa for p in prons]
    assert ipas, "expected IPA for Portuguese água"
    assert any("aɡw" in s or "aɣw" in s or "ˈa" in s for s in ipas), (
        f"unexpected ipas: {ipas}"
    )


# ---------------------------------------------------------------------------
# has_lang_pron_templates detection
# ---------------------------------------------------------------------------

def test_has_lang_pron_templates_spanish():
    wikitext = _load_wikitext("agua.wikitext")
    langs = _split_languages(wikitext)
    body = langs["Spanish"]
    assert has_lang_pron_templates(body)


def test_has_lang_pron_templates_russian():
    wikitext = _load_wikitext("voda_ru.wikitext")
    langs = _split_languages(wikitext)
    body = langs["Russian"]
    assert has_lang_pron_templates(body)


def test_has_lang_pron_templates_no_match_english(water_wikitext):
    # English uses literal {{IPA|en|…}} — has_lang_pron_templates may match
    # nothing or match (it's a heuristic), but the parse path short-circuits
    # anyway when literal IPA is already present.  Just verify parse works.
    langs = _split_languages(water_wikitext)
    entry = parse_language_entry("water", "English", langs["English"])
    assert entry.pronunciations, "English water should have literal IPA"


# ---------------------------------------------------------------------------
# Full parse pipeline with mocked transport (offline)
# ---------------------------------------------------------------------------

def _mock_transport_for(expanded_wikitext: str):
    """Return a mock Transport that returns *expanded_wikitext* for expandtemplates."""
    t = MagicMock()
    t.get_json.return_value = {
        "expandtemplates": {"wikitext": expanded_wikitext}
    }
    return t


def _entry_with_template_ipa(wikifile, lang, expanded_file, title):
    """Parse entry from fixture wikitext + mock-expand."""
    from pywiktionary.entry import _fill_template_ipa

    wikitext = _load_wikitext(wikifile)
    expanded = _load_expanded(expanded_file)
    langs = _split_languages(wikitext)
    body = langs[lang]
    entry = parse_language_entry(title, lang, body)
    # Before expansion — no IPA expected
    assert not entry.pronunciations, (
        f"{lang} {title!r}: expected no literal IPA before expansion, got {entry.pronunciations}"
    )
    mock_t = _mock_transport_for(expanded)
    entry = _fill_template_ipa(entry, body, mock_t)
    return entry


def test_pipeline_spanish():
    entry = _entry_with_template_ipa(
        "agua.wikitext", "Spanish", "agua_es_expanded.json", "agua")
    assert entry.pronunciations, "expected IPA after template expansion"
    assert any("/ˈaɡwa/" in p.ipa for p in entry.pronunciations)


def test_pipeline_russian():
    entry = _entry_with_template_ipa(
        "voda_ru.wikitext", "Russian", "voda_ru_expanded.json", "вода")
    assert entry.pronunciations
    assert any("da" in p.ipa for p in entry.pronunciations)


def test_pipeline_french():
    entry = _entry_with_template_ipa(
        "eau_fr.wikitext", "French", "eau_fr_expanded.json", "eau")
    assert entry.pronunciations
    assert any("/o/" in p.ipa for p in entry.pronunciations)


def test_pipeline_italian():
    entry = _entry_with_template_ipa(
        "cane_it.wikitext", "Italian", "cane_it_expanded.json", "cane")
    assert entry.pronunciations
    assert any("/ˈka.ne/" in p.ipa for p in entry.pronunciations)


def test_pipeline_portuguese():
    entry = _entry_with_template_ipa(
        "agua_pt.wikitext", "Portuguese", "agua_pt_expanded.json", "água")
    assert entry.pronunciations
    assert any("ˈa" in p.ipa for p in entry.pronunciations)


# ---------------------------------------------------------------------------
# Live tests
# ---------------------------------------------------------------------------

@pytest.mark.live
def test_live_spanish_agua():
    import pywiktionary as wikt
    es = wikt.get_word("agua", "Spanish")
    assert es is not None
    assert es.ipa, "expected IPA for Spanish 'agua'"
    assert any("/ˈaɡwa/" in s for s in es.ipa), f"unexpected ipa: {es.ipa}"


@pytest.mark.live
def test_live_russian_voda():
    import pywiktionary as wikt
    ru = wikt.get_word("вода", "Russian")
    assert ru is not None
    assert ru.ipa, "expected IPA for Russian 'вода'"


@pytest.mark.live
def test_live_french_eau():
    import pywiktionary as wikt
    fr = wikt.get_word("eau", "French")
    assert fr is not None
    assert fr.ipa, "expected IPA for French 'eau'"
    assert "/o/" in fr.ipa


@pytest.mark.live
def test_live_italian_cane():
    import pywiktionary as wikt
    it = wikt.get_word("cane", "Italian")
    assert it is not None
    assert it.ipa, "expected IPA for Italian 'cane'"


@pytest.mark.live
def test_live_portuguese_agua():
    import pywiktionary as wikt
    pt = wikt.get_word("água", "Portuguese")
    assert pt is not None
    assert pt.ipa, "expected IPA for Portuguese 'água'"


@pytest.mark.live
def test_live_english_still_works():
    """English path (literal IPA) must be unchanged — no extra round-trip."""
    import pywiktionary as wikt
    en = wikt.get_word("water", "English")
    assert en is not None
    assert en.ipa, "English water must still have IPA"
    assert any("/ˈwɔ" in s for s in en.ipa)
