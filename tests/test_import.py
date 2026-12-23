def test_public_api():
    import pywiktionary as wikt

    for name in (
        "Word", "LanguageEntry", "Pronunciation", "Audio", "Sense",
        "Wiktionary", "Transport",
        "get_word", "get_page", "search", "random_words",
        "entry_id", "entry_to_extra", "id_from_url", "__version__",
    ):
        assert hasattr(wikt, name), name
        assert name in wikt.__all__


def test_version():
    from importlib.metadata import version

    import pywiktionary

    assert pywiktionary.__version__ == version("pywiktionary")
