# Reference
<!-- agent-hint
covers: functions, client, models
source: pywiktionary/entry.py, pywiktionary/models.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: external_ids.md
-->

## Functions

All take `transport=`, a [`Transport`](transport.md).

| Call | Result |
| :--- | :--- |
| `get_word(word, lang="English")` | `LanguageEntry` or `None` |
| `get_page(title)` | `Word` or `None` |
| `search(query, *, limit=10)` | list of titles |
| `random_words(*, count=10)` | list of random titles, 500 at most |

`Wiktionary(transport=None, *, flaresolverr_url=None, flaresolverr_timeout_ms=None, wayback=False, wayback_fallback=None)` has the same four methods with one transport. `transport` is a mode name or a `Transport`. With a `Transport`, the other arguments have no effect.

## `Word`

`title`, `entries`, `url`, `languages`, `entry(language)`, `to_dict()`.

## `LanguageEntry`

| Name | Content |
| :--- | :--- |
| `title`, `language` | Identity |
| `pronunciations` | list of `Pronunciation` |
| `audio` | list of `Audio` |
| `senses` | list of `Sense` |
| `etymology` | Text of the first `Etymology` section that has prose, or `None` |
| `url` | Address with the language anchor |
| `ipa`, `pos`, `definitions` | Flat lists from the fields above |

## Parts

| Model | Fields |
| :--- | :--- |
| `Pronunciation` | `ipa` with its `/…/` or `[…]`, `accent`, `phonemic` |
| `Audio` | `filename`, `accent`, `url` (`Special:FilePath`) |
| `Sense` | `pos`, `definitions`, `headword` |

A `Sense` is there only for a part of speech with a definition. The parser knows a fixed list of headings, and drops the others without a message. The senses keep the page order, except that those of less common headings (`Proverb`, `Romanization`, `Han character`, `Syllable` and so on) come last. A `{{romanization of}}` definition reads "Romanization of X". A definition is a line that starts with one `#`. Examples, quotations and sub-senses are left out.

## Errors

See [errors.md](errors.md) for the classes and for what gives `None`.

---
[← Prev](quickstart.md) · [Home](index.md) · [Next →](pronunciation.md)
