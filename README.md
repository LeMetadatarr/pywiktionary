# pywiktionary

`pywiktionary` is a typed Python client for the English Wiktionary MediaWiki
API (`en.wiktionary.org`). It reads pages directly from the API
(`/w/api.php`) and parses the wikitext into dataclasses, building a
multilingual IPA/pronunciation corpus for TTS and phonemics.

One spelling can hold entries for many languages. For each language section,
the client captures:

- **IPA** transcriptions with dialect/accent labels. These come both from
  literal `{{IPA|lang|/…/}}` templates and from per-language macros such as
  `{{es-pr}}`, `{{ru-IPA}}`, `{{fr-IPA}}`, `{{it-pr}}`, and `{{pt-IPA}}`
  (rendered on demand via `action=expandtemplates`).
- **Audio** recordings, from `{{audio|lang|file}}`.
- **Parts of speech** and their **definitions**.
- The **etymology** prose.

## Install

Install from a clone. Do not install `pywiktionary` from PyPI: that is another project.

```bash
git clone https://github.com/LeMetadatarr/pywiktionary
cd pywiktionary
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
uv pip install --prerelease=allow ".[stealth]"   # adds curl-cffi TLS impersonation
uv pip install --prerelease=allow ".[test]"   # adds pytest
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

# Template-rendered IPA languages work too
es = wikt.get_word("agua", "Spanish")
print(es.ipa)          # ['/ˈaɡwa/', '[ˈa.ɣ̞wa]']
ru = wikt.get_word("вода", "Russian")
print(ru.ipa)          # ['[vɐˈda]']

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

A `LanguageEntry` holds `pronunciations: List[Pronunciation]`,
`audio: List[Audio]`, `senses: List[Sense]` (POS and definitions), and
`etymology`, with `ipa` / `pos` / `definitions` convenience accessors.

## Pronunciation corpus

```python
from pywiktionary import dataset
dataset.build_corpus("corpus", ["water", "fire", "agua"], delay=1.0)
```

This writes two Hugging-Face-shaped JSONL configs: `pronunciations`
(`word, lang, ipa[], audio[]`) and `entries` (the fuller lexical record). See
[docs/dataset.md](docs/dataset.md).

## Related projects

- [LeMetadatarr/pyportaldalingua](https://github.com/LeMetadatarr/pyportaldalingua): a complementary IPA source, limited to Portuguese.
- [LeMetadatarr/pywod](https://github.com/LeMetadatarr/pywod): the Wiktionary provider for word-of-the-day. It reads the same wikitext with its own cleaner.
- [LeMetadatarr/unblock_requests](https://github.com/LeMetadatarr/unblock_requests): the transport this client uses to reach the MediaWiki API.

## Documentation

- [docs/quickstart.md](docs/quickstart.md): the essentials
- [docs/api.md](docs/api.md): every function and model field
- [docs/pronunciation.md](docs/pronunciation.md): how IPA and audio are parsed
- [docs/transport.md](docs/transport.md): transport modes, Wayback, FlareSolverr
- [docs/dataset.md](docs/dataset.md): the dataset configs this client produces
- [docs/external_ids.md](docs/external_ids.md): external ID helpers (`wiktionary_`-namespaced keys)

Runnable, numbered scripts live in [examples/](examples/). Source, licensing,
and limits are in [PROVENANCE.md](PROVENANCE.md).
