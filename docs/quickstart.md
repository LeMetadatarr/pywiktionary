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

`get_page` can send one more request for each pronunciation section without a literal IPA, see [Pronunciation](pronunciation.md).

## Titles

```py
wikt.search("pronunciation", limit=5)
wikt.random_words(count=20)
```

## Errors

`get_word` and `get_page` give `None` for a page that does not exist. A failed request or an error of the API raises a class of `pywiktionary.errors`, which is also the exception of `requests` for that failure. See [Errors](errors.md).

---
[← Prev](index.md) · [Home](index.md) · [Next →](api.md)
