# Pronunciation parsing

The whole point of this client is the pronunciation signal. Here is exactly
what it captures and how.

## IPA

Wiktionary writes IPA with the `{{IPA}}` template:

```
{{IPA|en|/ˈwɔ.tɚ/|[ˈwɔ.ɾɚ]|a=non-cot-caught}}
```

- the first positional arg is the **language code** (dropped);
- each following positional arg that starts with `/` or `[` is a
  **transcription** — `/…/` phonemic, `[…]` phonetic;
- the `a=` (or `accent=`) named arg is the **dialect / region label**.

Each transcription becomes one `Pronunciation`:

```python
en = wikt.get_word("water", "English")
for p in en.pronunciations:
    print(p.ipa, "phonemic" if p.phonemic else "phonetic", p.accent)
```

A single `{{IPA}}` call can hold several transcriptions under one accent — each
is emitted separately, all sharing that accent. Named params the model does not
track (`qual=`, `ref=`, `note=`, …) are ignored. The entire language section is
scanned, so per-etymology pronunciation blocks are all collected.

### Per-language pronunciation templates

Many languages use dedicated macros rather than a literal `{{IPA}}` call.
Common examples: `{{es-pr}}` (Spanish), `{{ru-IPA}}` (Russian), `{{fr-IPA}}`
(French), `{{it-pr}}` (Italian), `{{pt-IPA}}` (Portuguese).

When no literal `{{IPA}}` is found in a language entry's pronunciation block,
`get_word()` and `get_page()` make one extra `action=expandtemplates` API call
to render those macros into HTML.  IPA values are then extracted from the
resulting `<span class="IPA">` elements.  The extra round-trip is skipped for
language entries that already carry literal IPA (e.g. English, German).

```python
es = wikt.get_word("agua", "Spanish")
print(es.ipa)   # ['/ˈaɡwa/', '[ˈa.ɣ̞wa]']

ru = wikt.get_word("вода", "Russian")
print(ru.ipa)   # ['[vɐˈda]']
```

Unsupported edge cases: a handful of templates (e.g. `{{ja-pron}}`) produce
pronunciation guides that are not standard IPA delimiters — those entries may
still yield no IPA after expansion.  Audio files from `{{audio}}` are always
captured regardless.

## Audio

Audio recordings come from `{{audio}}`:

```
{{audio|en|En-uk-water.ogg|a=RP}}
```

- positional arg 1 is the language code (dropped);
- positional arg 2 is the **file name** on Wikimedia Commons;
- `a=` is the dialect label.

Each becomes an `Audio` whose `url` is a `Special:FilePath/<file>` link that
redirects to the actual media host (so the URL is stable and language-neutral):

```python
for a in en.audio:
    print(a.accent, a.filename, a.url)
```

## Convenience accessors

`LanguageEntry.ipa` is the flat list of transcription strings — handy for
quickly building a `(word, lang) -> [ipa]` table:

```python
en = wikt.get_word("water", "English")
print(en.ipa)        # ['/ˈwɔ.tɚ/', '[ˈwɔ.ɾɚ]', ...]
```

This is exactly the shape the [`pronunciations` dataset config](dataset.md)
exports.
