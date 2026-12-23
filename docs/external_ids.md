# External IDs

`pywiktionary.ids` converts a `LanguageEntry` into a flat dict of
`wiktionary_`-namespaced keys, suitable for cross-referencing entries from
other systems.

## The canonical anchor

A Wiktionary lexical entry has no opaque numeric ID. It is identified by its
page title plus language. The canonical anchor is therefore:

```
wiktionary_id = "<title>#<language>"      # e.g. "water#English"
```

the same shape as the page's section URL fragment.

```python
from pywiktionary import entry_id
entry_id("water", "English")     # 'water#English'
```

## From an entry

```python
import pywiktionary as wikt
from pywiktionary import entry_to_extra

en = wikt.get_word("water", "English")
extra = entry_to_extra(en)
# {
#   'wiktionary_id': 'water#English',
#   'wiktionary_title': 'water',
#   'wiktionary_lang': 'English',
#   'wiktionary_url': 'https://en.wiktionary.org/wiki/water#English',
#   'wiktionary_ipa': '/ˈwɔ.tɚ/, [ˈwɔ.ɾɚ], ...',
#   'wiktionary_pos': 'Noun, Verb',
#   'wiktionary_audio': 'https://.../En-us-water.ogg, ...',
# }
```

List-valued fields (IPA, POS, audio URLs) are comma-joined so the dict stays
flat and string-valued.

## From a URL

`id_from_url` recovers the anchor from any Wiktionary page URL, with or
without a language fragment. It decodes percent escapes, so it also reverses
`LanguageEntry.url` for a title that is not ASCII:

```python
from pywiktionary import id_from_url
id_from_url("https://en.wiktionary.org/wiki/water#Spanish")  # 'water#Spanish'
id_from_url("https://en.wiktionary.org/wiki/casa")           # 'casa'
```

---
[← Dataset export](dataset.md) · [Home](../README.md)
