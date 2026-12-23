# External ids
<!-- agent-hint
covers: entry_id, id_from_url, entry_to_extra
source: pywiktionary/ids.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

A Wiktionary entry has no number. Its id here is `<title>#<language>`.

```python
from pywiktionary import entry_id, id_from_url

print(entry_id("water", "English"))
print(id_from_url("https://en.wiktionary.org/wiki/water#Spanish"))
print(id_from_url("https://en.wiktionary.org/wiki/casa"))
```

```text
water#English
water#Spanish
casa
```

`id_from_url` does not decode percent escapes. `entry.url` has them for a title with letters outside ASCII, so decode it with `urllib.parse.unquote` first.

`entry_to_extra(entry)` gives a flat `dict` of text values: `wiktionary_id`, `wiktionary_title`, `wiktionary_lang`, `wiktionary_url`, and, when there is a value, `wiktionary_ipa`, `wiktionary_pos`, `wiktionary_audio`. Lists are joined with a comma and a space.

---
[← Prev](dataset.md) · [Home](index.md)
