# AGENTS.md

pywiktionary reads the English Wiktionary through its MediaWiki API.

| Path | Content |
| :--- | :--- |
| `pywiktionary/entry.py` | Lookup calls and the client |
| `pywiktionary/_parse.py`, `_clean.py` | Wikitext parser |
| `pywiktionary/_template_ipa.py` | IPA of language templates |
| `pywiktionary/transport.py` | HTTP session |
| `pywiktionary/dataset.py` | JSONL export |
| `tests/fixtures/` | Saved replies of the API |

Setup and tests:

```bash
uv venv
uv pip install --prerelease=allow -e ".[test]"
.venv/bin/pytest
```

The default run leaves out the tests with the marker `live`, which call the API.

Rules:

- Never edit `pywiktionary/version.py`.
- Keep the request and the parser apart.
