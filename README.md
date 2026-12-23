# pywiktionary
<!-- agent-hint
covers: what the package does, install, one example, links
source: pywiktionary/__init__.py, pywiktionary/entry.py, pyproject.toml
generated: no
verify: python ../.github/scripts/check_examples.py
see: docs/index.md
-->

pywiktionary reads pages of the English Wiktionary through its MediaWiki API. It gives the IPA, the audio files, the parts of speech, the definitions and the etymology of each language section of a page.

## Install

Python 3.11 or later. Install from a clone. Do not install `pywiktionary` from PyPI: that is another project.

```bash
git clone https://github.com/LeMetadatarr/pywiktionary
cd pywiktionary
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

The extra `stealth` adds `curl_cffi`, for the TLS fingerprint of a browser.

## Use

This code sends requests to `en.wiktionary.org`.

```py
import pywiktionary as wikt

entry = wikt.get_word("agua", "Spanish")
print(entry.ipa, entry.pos)
```

## Without the network

A transport of its own gives the page. This page is made up, and nothing goes to the site.

```python
import pywiktionary as wikt

TEXT = """==English==
===Pronunciation===
* {{IPA|en|/mʌɡ/|a=UK}}
* {{audio|en|made-up.ogg|a=UK}}
===Noun===
{{en-noun}}

# A [[cup]] with a handle.
"""


class MadeUp(wikt.Transport):
    def get_json(self, **params):
        return {"parse": {"wikitext": TEXT}}


entry = wikt.get_word("mug", "English", transport=MadeUp())
print(entry.ipa, entry.pos, entry.definitions)
print(entry.audio[0].accent, entry.audio[0].filename)
print(wikt.entry_to_extra(entry)["wiktionary_id"])
```

```text
['/mʌɡ/'] ['Noun'] ['A cup with a handle.']
UK made-up.ogg
mug#English
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Index](docs/index.md) | The reading order |
| [Quickstart](docs/quickstart.md) | Words, pages, search |
| [Reference](docs/api.md) | Functions and models |
| [Pronunciation](docs/pronunciation.md) | Which IPA and audio come out |
| [Transport](docs/transport.md) | Modes and variables |
| [Dataset](docs/dataset.md) | JSONL export |
| [External ids](docs/external_ids.md) | Ids for other systems |

[`examples/`](examples/) has numbered scripts. [PROVENANCE.md](PROVENANCE.md) has the source and the licences of the texts.

## Terms

You are responsible for the terms of Wiktionary.

## Licence

Apache-2.0.
