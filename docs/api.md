# API reference

## Lookup functions

All accept an optional `transport=` keyword (a
[`Transport`](transport.md)); omit it to use the shared default.

| Function | Returns | Notes |
|---|---|---|
| `get_word(word, lang="English")` | `LanguageEntry` / `None` | one language section of a page |
| `get_page(title)` | `Word` / `None` | every language section on a page |
| `search(query, limit=10)` | `List[str]` | MediaWiki title-index search |
| `random_words(count=10)` | `List[str]` | random main-namespace titles |

`None` is returned when a page does not exist, or, for `get_word`, when the
page has no section for the requested language.

## `Wiktionary` client

A thin wrapper that binds one transport to every call:

```python
client = wikt.Wiktionary(transport="wayback")
en = client.get_word("water", "English")
client.search("ipa", limit=3)
```

Constructor kwargs mirror `Transport`: `transport`, `flaresolverr_url`,
`flaresolverr_timeout_ms`, `wayback`, `wayback_fallback`.

## Models

### `Word`

A page: a `title` and all of its per-language entries.

| Field / prop | Type | Meaning |
|---|---|---|
| `title` | `str` | page title |
| `entries` | `List[LanguageEntry]` | one per language section |
| `url` | `str` | canonical page URL |
| `languages` | `List[str]` | language names, in page order |
| `entry(language)` | `LanguageEntry` / `None` | case-insensitive lookup |
| `to_dict()` | `dict` | JSON-serializable |

### `LanguageEntry`

All data for one title in one language.

| Field / prop | Type | Meaning |
|---|---|---|
| `title`, `language` | `str` | identity |
| `pronunciations` | `List[Pronunciation]` | parsed IPA transcriptions |
| `audio` | `List[Audio]` | audio file links |
| `senses` | `List[Sense]` | POS blocks with definitions |
| `etymology` | `str` / `None` | cleaned etymology prose |
| `url` | `str` | page URL with the `#Language` anchor |
| `ipa` | `List[str]` | flat list of transcription strings |
| `pos` | `List[str]` | distinct parts of speech, in order |
| `definitions` | `List[str]` | flat list across all senses |

### `Pronunciation`

| Field | Type | Meaning |
|---|---|---|
| `ipa` | `str` | transcription with its delimiters (`/…/` or `[…]`) |
| `accent` | `str` / `None` | dialect/region label from the template `a=` arg |
| `phonemic` | `bool` | `True` for `/…/`, `False` for `[…]` |

### `Audio`

| Field / prop | Type | Meaning |
|---|---|---|
| `filename` | `str` | media file name on Commons |
| `accent` | `str` / `None` | dialect/region label |
| `url` | `str` | `Special:FilePath/<file>` direct-download URL |

### `Sense`

| Field | Type | Meaning |
|---|---|---|
| `pos` | `str` | normalized part of speech (`"Noun"`, …) |
| `definitions` | `List[str]` | cleaned gloss strings |
| `headword` | `str` / `None` | best-effort headword line |

The senses keep the page order, except that those of less common headings
(`Proverb`, `Romanization`, `Han character`, `Syllable` and so on) come last.

## IDs

See [external_ids.md](external_ids.md): `entry_id(title, language)`,
`id_from_url(url)`, `entry_to_extra(entry)`.

---
[← Quickstart](quickstart.md) · [Home](../README.md) · [Pronunciation →](pronunciation.md)
