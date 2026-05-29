from pywiktionary.ids import entry_id, entry_to_extra, id_from_url
from pywiktionary.models import Audio, LanguageEntry, Pronunciation, Sense


def test_entry_id_anchor():
    assert entry_id("water", "English") == "water#English"


def test_id_from_url_with_language_anchor():
    assert id_from_url(
        "https://en.wiktionary.org/wiki/water#Spanish") == "water#Spanish"


def test_id_from_url_without_anchor():
    assert id_from_url("https://en.wiktionary.org/wiki/casa") == "casa"


def test_id_from_url_unrecognised():
    assert id_from_url("https://example.com/foo") is None


def test_entry_to_extra_keys_namespaced():
    e = LanguageEntry(
        title="water", language="English",
        pronunciations=[Pronunciation(ipa="/ˈwɔ.tɚ/")],
        audio=[Audio(filename="En-us-water.ogg")],
        senses=[Sense(pos="Noun", definitions=["A liquid."])],
    )
    extra = entry_to_extra(e)
    assert extra["wiktionary_id"] == "water#English"
    assert extra["wiktionary_title"] == "water"
    assert extra["wiktionary_lang"] == "English"
    assert extra["wiktionary_ipa"] == "/ˈwɔ.tɚ/"
    assert extra["wiktionary_pos"] == "Noun"
    assert "Special:FilePath" in extra["wiktionary_audio"]
    assert all(k.startswith("wiktionary_") for k in extra)
