"""Live smoke test — hits the real Wiktionary API.

Run explicitly with ``pytest -m live``; skipped by default selections that
exclude the ``live`` marker.
"""
import pytest

import pywiktionary as wikt

pytestmark = pytest.mark.live


def test_live_get_word_water():
    en = wikt.get_word("water", "English")
    assert en is not None
    assert en.title == "water"
    assert en.language == "English"
    assert en.ipa, "expected at least one IPA transcription"
    assert "Noun" in en.pos
    assert en.definitions


def test_live_get_page_multilingual():
    w = wikt.get_page("water")
    assert w is not None
    assert "English" in w.languages
    assert len(w.languages) > 3


def test_live_search():
    titles = wikt.search("pronunciation", limit=3)
    assert titles
    assert all(isinstance(t, str) for t in titles)
