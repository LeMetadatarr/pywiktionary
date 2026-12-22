# Quickstart

`pywiktionary` reads the English Wiktionary (`en.wiktionary.org`) directly
from the MediaWiki API and parses each page's wikitext into typed
dataclasses, building a multilingual IPA/pronunciation corpus for TTS and
phonemics.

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

## One language section of a word

```python
import pywiktionary as wikt

en = wikt.get_word("water", "English")
print(en.ipa)          # ['/ˈwɔ.tɚ/', '[ˈwɔ.ɾɚ]', '/ˈwɑ.tɚ/', ...]
print(en.pos)          # ['Noun', 'Verb']
print(en.definitions[0])
for a in en.audio:
    print(a.accent, a.url)
print(en.etymology)
```

`get_word` returns a [`LanguageEntry`](api.md) or `None` if the page is
missing or has no section for that language. The `lang` argument is the full
English language name exactly as Wiktionary spells its level-2 headings, for
example `"English"`, `"Spanish"`, `"Portuguese"`, `"Ancient Greek"`, matched
case-insensitively.

## Every language on a page

The same spelling can be many languages at once:

```python
w = wikt.get_page("water")
print(w.languages)               # ['English', 'Afrikaans', 'Dutch', 'French', ...]
nl = w.entry("Dutch")
print(nl.ipa)
```

## Search and seed

```python
wikt.search("pronunciation", limit=5)   # title index search
wikt.random_words(count=20)             # random titles, for corpus seeding
```

## Next

- [api.md](api.md): every function and model field
- [pronunciation.md](pronunciation.md): how IPA and audio are parsed
- [transport.md](transport.md): transport modes, Wayback, FlareSolverr
- [dataset.md](dataset.md): the HF dataset configs this client produces
- [external_ids.md](external_ids.md): external ID helpers (`wiktionary_`-namespaced keys)

---
[Home](../README.md) · [API reference →](api.md)
