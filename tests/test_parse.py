from pywiktionary._parse import parse_audio, parse_ipa, parse_word
from pywiktionary.models import Word


def test_parse_ipa_multiple_with_accent():
    prons = parse_ipa("IPA|en|/ˈwɔː.tə/|[wo̞ː.tʰə]|a=RP")
    assert [p.ipa for p in prons] == ["/ˈwɔː.tə/", "[wo̞ː.tʰə]"]
    assert all(p.accent == "RP" for p in prons)
    assert prons[0].phonemic is True
    assert prons[1].phonemic is False


def test_parse_ipa_skips_named_params():
    prons = parse_ipa("IPA|en|/a/|qual=careful|ref=foo")
    assert [p.ipa for p in prons] == ["/a/"]


def test_parse_audio_filename_and_accent():
    a = parse_audio("audio|en|En-uk-water.ogg|a=RP")
    assert a is not None
    assert a.filename == "En-uk-water.ogg"
    assert a.accent == "RP"
    assert a.url.endswith("Special:FilePath/En-uk-water.ogg")


def test_parse_word_water_fixture(water_wikitext):
    word = parse_word("water", water_wikitext)
    assert isinstance(word, Word)
    assert word.title == "water"
    assert "English" in word.languages
    assert "Dutch" in word.languages

    en = word.entry("English")
    assert en is not None
    # IPA captured
    assert any(t.startswith("/ˈwɔ") for t in en.ipa)
    assert len(en.ipa) > 5
    # audio captured with real filenames
    assert any(a.filename.endswith(".ogg") or a.filename.endswith(".wav")
               for a in en.audio)
    # parts of speech
    assert en.pos == ["Noun", "Verb"]
    # definitions cleaned
    assert en.definitions
    assert "{{" not in en.definitions[0]
    # etymology resolved (no empty "From , from ")
    assert en.etymology
    assert ", ," not in en.etymology


def test_parse_word_language_filter(water_wikitext):
    word = parse_word("water", water_wikitext, language="dutch")
    assert word.languages == ["Dutch"]


def test_entry_lookup_case_insensitive(water_wikitext):
    word = parse_word("water", water_wikitext)
    assert word.entry("english") is word.entry("English")
    assert word.entry("Klingon") is None
