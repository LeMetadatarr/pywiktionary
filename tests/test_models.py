from pywiktionary.models import Audio, LanguageEntry, Pronunciation, Sense, Word


def _entry():
    return LanguageEntry(
        title="water",
        language="English",
        pronunciations=[Pronunciation(ipa="/ˈwɔ.tɚ/", accent="US")],
        audio=[Audio(filename="En-us-water.ogg", accent="US")],
        senses=[
            Sense(pos="Noun", definitions=["A liquid."]),
            Sense(pos="Verb", definitions=["To irrigate."]),
        ],
        etymology="From Old English wæter.",
    )


def test_entry_convenience_accessors():
    e = _entry()
    assert e.ipa == ["/ˈwɔ.tɚ/"]
    assert e.pos == ["Noun", "Verb"]
    assert e.definitions == ["A liquid.", "To irrigate."]
    assert e.url == "https://en.wiktionary.org/wiki/water#English"


def test_audio_filepath_url_encodes_spaces():
    a = Audio(filename="LL Q1860 water.wav")
    assert a.url.endswith("Special:FilePath/LL_Q1860_water.wav")


def test_entry_to_dict_roundtrips_shape():
    d = _entry().to_dict()
    assert d["title"] == "water"
    assert d["pronunciations"][0]["ipa"] == "/ˈwɔ.tɚ/"
    assert d["audio"][0]["url"].endswith("En-us-water.ogg")
    assert {s["pos"] for s in d["senses"]} == {"Noun", "Verb"}


def test_word_languages_and_lookup():
    w = Word(title="water", entries=[_entry()])
    assert w.languages == ["English"]
    assert w.entry("English").language == "English"
    assert w.url == "https://en.wiktionary.org/wiki/water"
