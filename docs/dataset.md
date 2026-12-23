# Dataset export

`pywiktionary.dataset` turns crawled `Word` objects into Hugging-Face-shaped
JSON Lines, building a multilingual pronunciation corpus for TTS and
phonemics.

## Configs

Two configs derive from the same `Word` objects:

### `pronunciations`

One row per language entry that has at least one IPA transcription or audio
file. This is the training signal for grapheme-to-phoneme and TTS work.

```json
{"word": "water", "lang": "English",
 "ipa": ["/ˈwɔ.tɚ/", "[ˈwɔ.ɾɚ]", "/ˈwɑ.tɚ/"],
 "audio": ["https://en.wiktionary.org/wiki/Special:FilePath/En-us-water.ogg"]}
```

### `entries`

One row per language entry. This is the fuller lexical record.

```json
{"word": "water", "lang": "English",
 "url": "https://en.wiktionary.org/wiki/water#English",
 "ipa": ["/ˈwɔ.tɚ/", ...], "audio": [...],
 "pos": ["Noun", "Verb"],
 "definitions": ["(uncountable) An inorganic compound ...", ...],
 "etymology": "From water, from wæter, ..."}
```

## Writing

```python
from pywiktionary import dataset, get_page

words = [get_page("water"), get_page("fire")]

# one config to a single file
dataset.export_jsonl(words, "pron.jsonl", "pronunciations")

# both configs + a manifest.json under a directory
dataset.export_all(words, "corpus/")
```

`export_*` returns row counts. JSON Lines loads directly with
`datasets.load_dataset("json", data_files="corpus/pronunciations.jsonl")` and
streams without holding the corpus in memory.

## Crawling

`build_corpus` fetches a set of titles and writes both configs in one polite
pass: one shared transport, a delay between pages, missing pages skipped.

A title that fails is named in a warning, and the run goes on. The new files are
written beside the earlier ones and replace them only when there are rows. Each
earlier file stays as `<name>.old`. A run with no rows leaves an existing corpus
as it is. When every title fails, the call raises `RuntimeError` and changes no
file.

```python
from pywiktionary import dataset

titles = ["water", "fire", "agua", "fogo", "вода"]
counts = dataset.build_corpus("corpus/", titles, delay=1.0)
print(counts)   # {'pronunciations': N, 'entries': M}
```

Seed `titles` from `search()` / `random_words()`, or from a frequency list.

## ML tasks this serves

- **Grapheme-to-phoneme (G2P) / TTS front-ends**: `(word, lang) -> ipa[]`,
  the core supervision for predicting pronunciation from spelling.
- **Multilingual phonemics**: IPA inventories and accent variants across many
  languages from one source, suitable for cross-lingual phonemics research.
- **Pronunciation-audio alignment**: pairing IPA with the linked audio files
  for self-supervised speech work.

See [PROVENANCE.md](../PROVENANCE.md) for source, licensing, and limits.

---
[← Transport](transport.md) · [Home](../README.md) · [External IDs →](external_ids.md)
