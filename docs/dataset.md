# Dataset
<!-- agent-hint
covers: row configs, export, build_corpus
source: pywiktionary/dataset.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

`pywiktionary.dataset` writes `Word` objects as JSON Lines.

| Config | Rows | Fields |
| :--- | :--- | :--- |
| `pronunciations` | languages with IPA or audio | `word`, `lang`, `ipa`, `audio` |
| `entries` | all languages | `word`, `lang`, `url`, `ipa`, `audio`, `pos`, `definitions`, `etymology` |

```py
from pywiktionary import dataset, get_page

words = [w for w in (get_page("water"), get_page("fire")) if w]
dataset.export_jsonl(words, "pron.jsonl", "pronunciations")
dataset.export_all(words, "corpus")

dataset.build_corpus("corpus2", ["water", "fire"], delay=1.0)
```

`export_jsonl` returns the number of rows. `export_all` writes both configs and `manifest.json`, and returns `{config: rows}`. `build_corpus` gets each title with a wait of `delay` seconds between titles, and returns `{config: rows}` too.

## What to check

- All three calls overwrite their files. They do not add to them.
- `build_corpus` names a title that raises an error in a warning, and goes on. When every title fails, it raises `RuntimeError` and changes no file.
- `build_corpus` replaces the files of a folder only when there are rows. Each earlier file stays as `<name>.old`. When a title failed and there is a `.old`, the earlier files go to the next free `<name>.kept-N`, and the warning names them.
- A folder holds two copies, the files and `<name>.old`. Only a run with a failed title can add a `<name>.kept-N` set.
- A file of the folder that is a symlink stays a symlink, and its target gets the new rows. When the target cannot be used (a missing folder, no write access, a device, a loop, a disk that goes away), the link becomes a regular file, and a warning names it. A link to a folder raises `IsADirectoryError` before the first request.
- A run that is killed can leave a `.build-*` folder: in the output folder, in a folder above it, or beside the target of a symlink. Delete it when no run uses that place.
- `build_corpus` raises `PermissionError` before the first request when the folder cannot be written.
- The text has the licence of Wiktionary, see [PROVENANCE.md](../PROVENANCE.md). Only the `entries` rows have the page address.

---
[← Prev](transport.md) · [Home](index.md) · [Next →](external_ids.md)
