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

> Some languages render pronunciation from spelling via a language-specific
> template (e.g. `{{es-IPA}}`, `{{ru-IPA}}`) rather than an explicit `{{IPA}}`.
> Those produce no transcription string in the wikitext, so they are not
> captured — this client reports only the IPA actually present in the source.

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
