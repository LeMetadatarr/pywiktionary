---
name: pywiktionary
description: Look up Wiktionary definitions, senses, and IPA pronunciation for accessible voice-first access on behalf of users who cannot navigate the website.
---
# pywiktionary — Wiktionary for agents

## When to use

Use this skill when a user asks:

- "What does _X_ mean?" — look up definitions and part of speech.
- "How do you pronounce _X_?" — retrieve IPA and read it aloud phonetically.
- "Is _X_ a noun or a verb?" — check the `pos` list on the `LanguageEntry`.
- "Give me the Spanish/French/Russian pronunciation of _X_." — IPA is resolved for template-rendered languages (Spanish `{{es-pr}}`, Russian `{{ru-IPA}}`, French `{{fr-IPA}}`, Italian `{{it-pr}}`, Portuguese `{{pt-IPA}}`, etc.) via an extra API round-trip when needed.

Especially useful for blind and vision-impaired users who rely on a voice interface and cannot navigate the Wiktionary website independently.

## Install

Install from a clone. Do not install `pywiktionary` from PyPI: that is another project.

```bash
git clone https://github.com/LeMetadatarr/pywiktionary
cd pywiktionary
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Core operations

### `get_word(word, lang="English") -> LanguageEntry | None`

Fetch one language section for a word.

```python
import pywiktionary as wikt

en = wikt.get_word("water", "English")
print(en.ipa)         # ['/ˈwɔ.tɚ/', '/ˈwɑ.tɚ/']
print(en.pos)         # ['Noun', 'Verb']
print(en.definitions) # ['A clear liquid...', ...]

es = wikt.get_word("agua", "Spanish")
print(es.ipa)         # ['/ˈaɡwa/', '[ˈa.ɣ̞wa]']
```

Returns a `LanguageEntry` or `None` when the page/language section is absent.

**`LanguageEntry` fields:**

| Field | Type | Description |
|---|---|---|
| `title` | `str` | The word as spelled on Wiktionary |
| `language` | `str` | Language section name (e.g. `"English"`) |
| `pronunciations` | `list[Pronunciation]` | IPA entries with optional dialect label |
| `audio` | `list[Audio]` | Audio file links |
| `senses` | `list[Sense]` | POS blocks, each with definitions |
| `etymology` | `str \| None` | Etymology text |
| `.ipa` | property | Flat list of IPA strings |
| `.pos` | property | Distinct parts of speech in page order; less common ones (`Proverb`, `Romanization`) last |
| `.definitions` | property | Flat list of all definition glosses |
| `.url` | property | Canonical Wiktionary URL (with language anchor) |

**`Pronunciation` fields:** `ipa` (str), `accent` (str|None, e.g. `"US"`, `"RP"`), `phonemic` (bool).

**`Sense` fields:** `pos` (str), `definitions` (list[str]), `headword` (str|None).

---

### `get_page(title) -> Word | None`

Fetch all language sections on a Wiktionary page.

```python
w = wikt.get_page("water")
print(w.languages)          # ['English', 'Afrikaans', 'Dutch', ...]

en = w.entry("English")     # LanguageEntry (case-insensitive lookup)
print(en.ipa)
```

**`Word` fields:** `title`, `entries` (list[LanguageEntry]), `.languages` (property), `.url` (property), `.entry(lang)` method.

---

### `search(query, *, limit=10) -> list[str]`

Search the Wiktionary title index; returns matching page titles.

```python
titles = wikt.search("ephemeral", limit=5)
# ['ephemeral', 'ephemerally', ...]
```

---

### `random_words(*, count=10) -> list[str]`

Return random main-namespace titles, useful for corpus seeding or trivia.

```python
words = wikt.random_words(count=5)
```

---

## Access notes

Uses the official English Wiktionary MediaWiki API (`en.wiktionary.org/w/api.php`) — no API key required. All requests are plain JSON via `action=parse`, `action=query`, and `action=expandtemplates`.

## Speaking the results (accessibility)

- **Definitions:** Read the part of speech first, then the first one or two senses: "Water — noun. A clear liquid, H₂O, essential for life."
- **Pronunciation:** Read IPA strings as a pronunciation guide and offer to spell them out phonetically: "Pronounced /ˈwɔ.tɚ/ — WAH-ter."
- **"How do you pronounce X?"** — call `get_word(x)`, read `en.ipa` and the first `Pronunciation.accent` label if present (e.g. "US: /ˈwɔ.tɚ/").
- **Multilingual users:** Pass the language name explicitly — `get_word("eau", "French")` — so the agent answers in the user's target language.
