# Quickstart
<!-- agent-hint
covers: get_word, get_page, search, random_words
source: pywiktionary/entry.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

All calls on this page send requests to `en.wiktionary.org`.

```py
import pywiktionary as wikt
```

## One language of a word

```py
entry = wikt.get_word("water", "English")
if entry:
    print(entry.ipa, entry.pos, entry.definitions[:1], entry.etymology)
```

The language is the English name of the heading on the page, for example `Spanish` or `Ancient Greek`. Upper case and lower case are the same. The result is `None` when there is no page or no section for the language.

## All languages of a page

```py
word = wikt.get_page("water")
print(word.languages)
dutch = word.entry("Dutch")
```

`get_page` can send one more request for each language without a literal IPA, see [Pronunciation](pronunciation.md).

## Titles

```py
wikt.search("pronunciation", limit=5)
wikt.random_words(count=20)
```

## Errors

An HTTP status of error raises the exception of `requests`. A reply of the API that holds an `error` gives `None` from `get_word` and `get_page`, the same as a page that does not exist.

---
[← Prev](index.md) · [Home](index.md) · [Next →](api.md)
