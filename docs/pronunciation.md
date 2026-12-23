# Pronunciation parsing

The pronunciation signal is the main output of this client. This page
describes exactly what it captures and how.

## IPA

Wiktionary writes IPA with the `{{IPA}}` template:

```
{{IPA|en|/ˈwɔ.tɚ/|[ˈwɔ.ɾɚ]|a=non-cot-caught}}
```

- The first positional arg is the language code (dropped).
- Each following positional arg that starts with `/` or `[` is a
  transcription: `/…/` phonemic, `[…]` phonetic.
- The `a=` (or `accent=`) named arg is the dialect/region label.

Each transcription becomes one `Pronunciation`:

```python
en = wikt.get_word("water", "English")
for p in en.pronunciations:
    print(p.ipa, "phonemic" if p.phonemic else "phonetic", p.accent)
```

A single `{{IPA}}` call can hold several transcriptions under one accent;
each is emitted separately, all sharing that accent. Named params the model
does not track (`qual=`, `ref=`, `note=`, …) are ignored. The client scans
the entire language section, so per-etymology pronunciation blocks are all
collected.

### Per-language pronunciation templates

Many languages use dedicated macros rather than a literal `{{IPA}}` call.
Common examples: `{{es-pr}}` (Spanish), `{{ru-IPA}}` (Russian), `{{fr-IPA}}`
(French), `{{it-pr}}` (Italian), `{{pt-IPA}}` (Portuguese), `{{pl-p}}`
(Polish), `{{fi-pronunciation}}` (Finnish). A name of the form `<lang>-IPA`,
`<lang>-pr`, `<lang>-pron`, `<lang>-p` or `<lang>-pronunciation` counts.

When no literal `{{IPA}}` is found in a language entry's pronunciation
block, `get_word()` and `get_page()` make one extra `action=expandtemplates`
API call to render those macros into HTML. The client then extracts IPA
values from the resulting `<span class="IPA">` elements. It skips the extra
round-trip for language entries that already carry literal IPA (for example,
English and German).

```python
es = wikt.get_word("agua", "Spanish")
print(es.ipa)   # ['/ˈaɡwa/', '[ˈa.ɣ̞wa]']

ru = wikt.get_word("вода", "Russian")
print(ru.ipa)   # ['[vɐˈda]']
```

Unsupported edge cases: a handful of templates (for example, `{{ja-pron}}`)
produce pronunciation guides that do not use standard IPA delimiters. Those
entries can still yield no IPA after expansion. The client always captures
audio files from `{{audio}}`, regardless of IPA support.

## Audio

Audio recordings come from `{{audio}}`:

```
{{audio|en|En-uk-water.ogg|a=RP}}
```

- Positional arg 1 is the language code (dropped).
- Positional arg 2 is the file name on Wikimedia Commons.
- `a=` is the dialect label.

Each becomes an `Audio` whose `url` is a `Special:FilePath/<file>` link. That
link redirects to the actual media host, so the URL stays stable and
language-neutral:

```python
for a in en.audio:
    print(a.accent, a.filename, a.url)
```

## Convenience accessors

`LanguageEntry.ipa` is the flat list of transcription strings, useful for
quickly building a `(word, lang) -> [ipa]` table:

```python
en = wikt.get_word("water", "English")
print(en.ipa)        # ['/ˈwɔ.tɚ/', '[ˈwɔ.ɾɚ]', ...]
```

This is exactly the shape the [`pronunciations` dataset config](dataset.md)
exports.

---
[← API reference](api.md) · [Home](../README.md) · [Transport →](transport.md)
