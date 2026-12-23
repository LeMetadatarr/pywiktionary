"""pywiktionary — typed Python client for the Wiktionary MediaWiki API.

The English Wiktionary (``en.wiktionary.org``) is a multilingual dictionary:
one *title* (spelling) can hold sections for many languages, each with its
pronunciation (IPA), audio recordings, parts of speech, definitions and
etymology. This client reads that data **directly from the MediaWiki API**
(``/w/api.php``) and parses the page wikitext into typed dataclasses — a
multilingual pronunciation / IPA corpus for TTS and phonemics.

Quick start::

    import pywiktionary as wikt

    # One language section of a word
    en = wikt.get_word("water", "English")
    print(en.ipa)                 # ['/ˈwɔ.tɚ/', '/ˈwɑ.tɚ/', ...]
    print(en.pos)                 # ['Noun', 'Verb']
    print([a.url for a in en.audio])

    # Every language on the page
    w = wikt.get_page("water")
    print(w.languages)            # ['English', 'Afrikaans', 'Dutch', ...]

    # Search the title index
    wikt.search("pronunciation", limit=5)

Build a Hugging-Face-shaped pronunciation corpus with
:mod:`pywiktionary.dataset` (configs ``pronunciations`` and ``entries``).
"""
from pywiktionary.errors import (
    AccessDenied,
    NotFound,
    Unavailable,
    UnreadableReply,
    WiktionaryError,
)
from pywiktionary.models import (
    Audio,
    LanguageEntry,
    Pronunciation,
    Sense,
    Word,
)
from pywiktionary.entry import (
    Wiktionary,
    get_page,
    get_word,
    random_words,
    search,
)
from pywiktionary.transport import Transport
from pywiktionary.ids import entry_id, entry_to_extra, id_from_url
from pywiktionary.version import __version__

__all__ = [
    "Word",
    "LanguageEntry",
    "Pronunciation",
    "Audio",
    "Sense",
    "Wiktionary",
    "Transport",
    "get_word",
    "get_page",
    "search",
    "random_words",
    "entry_id",
    "entry_to_extra",
    "id_from_url",
    "WiktionaryError",
    "NotFound",
    "Unavailable",
    "AccessDenied",
    "UnreadableReply",
    "__version__",
]
