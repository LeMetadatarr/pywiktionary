# pywiktionary

Typed Python client for the **English Wiktionary MediaWiki API**
(`en.wiktionary.org`). It reads pages **directly from the API** (`/w/api.php`)
and parses the wikitext into dataclasses — a multilingual **IPA / pronunciation
corpus for TTS and phonemics**.

One spelling can be many languages at once. Per language section the client
captures:

- **IPA** transcriptions (from `{{IPA|lang|/…/}}`) with dialect/accent labels;
- **audio** recordings (from `{{audio|lang|file}}`);
- **parts of speech** and their **definitions**;
- the **etymology** prose.

## Install

```bash
pip install pywiktionary
pip install pywiktionary[stealth]   # adds curl-cffi TLS impersonation
pip install pywiktionary[test]      # adds pytest
```

## 30-second tour

```python
import pywiktionary as wikt

# One language section of a word
en = wikt.get_word("water", "English")
print(en.ipa)          # ['/ˈwɔ.tɚ/', '[ˈwɔ.ɾɚ]', '/ˈwɑ.tɚ/', ...]
print(en.pos)          # ['Noun', 'Verb']
for a in en.audio:
    print(a.accent, a.url)

# Every language on the page
w = wikt.get_page("water")
print(w.languages)     # ['English', 'Afrikaans', 'Dutch', 'French', ...]

# Search the title index
wikt.search("pronunciation", limit=5)
```

## What you can fetch

| Function | Returns | Source |
|---|---|---|
| `get_word("water", "English")` | `LanguageEntry` / `None` | one language section |
| `get_page("water")` | `Word` / `None` | every language section |
| `search("ipa", limit=10)` | `List[str]` | MediaWiki title search |
| `random_words(count=10)` | `List[str]` | random titles (corpus seeding) |

A `LanguageEntry` carries `pronunciations: List[Pronunciation]`,
`audio: List[Audio]`, `senses: List[Sense]` (POS + definitions) and
`etymology`, with `ipa` / `pos` / `definitions` convenience accessors.

## Pronunciation corpus

```python
from pywiktionary import dataset
dataset.build_corpus("corpus", ["water", "fire", "agua"], delay=1.0)
```

Two Hugging-Face-shaped JSONL configs: `pronunciations`
(`word, lang, ipa[], audio[]`) and `entries` (the fuller lexical record). See
[docs/dataset.md](docs/dataset.md).

## Documentation

- [docs/quickstart.md](docs/quickstart.md) — the essentials
- [docs/api.md](docs/api.md) — every function and model field
- [docs/pronunciation.md](docs/pronunciation.md) — how IPA and audio are parsed
- [docs/transport.md](docs/transport.md) — transport modes / Wayback / FlareSolverr
- [docs/dataset.md](docs/dataset.md) — the dataset configs this client produces
- [docs/external_ids.md](docs/external_ids.md) — external ID helpers (`wiktionary_`-namespaced keys)

Runnable, numbered scripts live in [examples/](examples/). Source, licensing
and limits are in [PROVENANCE.md](PROVENANCE.md).
