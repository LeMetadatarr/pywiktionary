# AGENTS.md — pywiktionary

Typed Python client for the English Wiktionary MediaWiki API
(`https://en.wiktionary.org/w/api.php`, no key). It fetches page wikitext via
`action=parse&prop=wikitext` and parses it into dataclasses — a multilingual
IPA / pronunciation corpus for TTS and phonemics.

## Setup

```bash
pip install -e .
pip install -e ".[stealth]"   # adds curl-cffi TLS impersonation
pip install -e ".[test]"      # adds pytest
```

Pure-Python, requires Python >= 3.9. Runtime deps: `requests`,
`beautifulsoup4`, `unblock_requests`. `curl-cffi` is the optional stealth
backend.

## Test

```bash
pytest -m "not live"     # offline: fixture-driven, no network
pytest -m live           # live smoke test (hits the real API)
```

Offline tests parse the bundled `tests/fixtures/water.wikitext` fixture — no
network call. The single `live` test in `tests/test_live.py` is the only one
that touches the API; it is excluded by `-m "not live"`.

## Layout

- `pywiktionary/__init__.py` — public API surface.
- `pywiktionary/transport.py` — `Transport` wrapping a single
  `unblock_requests.CloudflareSession`; `get_json(**params)` adds
  `format=json&formatversion=2`. Modes: `curl_cffi` (default) / `requests` /
  `wayback` / `flaresolverr`. Env prefix `PYWIKTIONARY_`.
- `pywiktionary/models.py` — `Word`, `LanguageEntry`, `Pronunciation`, `Audio`,
  `Sense` dataclasses, each with `to_dict()`.
- `pywiktionary/_clean.py` — internal wikitext→plaintext cleaner (wikilinks,
  `{{lb}}`/`{{gloss}}`/etymology templates, markup) and `split_template_args`.
- `pywiktionary/_parse.py` — offline wikitext parser: splits language sections,
  scans `{{IPA}}` / `{{audio}}`, reads POS blocks and definitions, etymology.
- `pywiktionary/entry.py` — `get_word`, `get_page`, `search`, `random_words`,
  and the `Wiktionary` client.
- `pywiktionary/ids.py` — `entry_id` / `id_from_url` / `entry_to_extra`: build
  a flat ``wiktionary_``-namespaced dict from an entry (anchor
  `wiktionary_id = "<title>#<language>"`) for cross-referencing with other systems.
- `pywiktionary/dataset.py` — HF dataset export: configs `pronunciations` and
  `entries`; `export_jsonl` / `export_all` / `build_corpus`.
- `examples/` — runnable numbered scripts; `docs/` — usage docs.

## Conventions (org hard rules)

- Branches: work on `dev`, stable on `master`; `dev` is the GitHub default.
  Never use `main`.
- Never edit `pywiktionary/version.py`; gh-automations bumps semver from
  conventional-commit prefixes.
- New repos are private by default.
- Commit identity: JarbasAi <jarbasai@mailfence.com>.
- Reference `OpenVoiceOS/gh-automations` reusable workflows at `@dev`.
- No Neon / `neon-*` references.
- No meta-commentary in code/docs/commits/PRs.

## Gotchas

- The `lang` argument to `get_word` is the **full English language name** as
  Wiktionary spells its level-2 headings (`"English"`, `"Spanish"`), not an ISO
  code; matched case-insensitively.
- A section's body extends to the next heading of the *same or shallower* level
  (`_sections`), which is what makes nested POS/etymology blocks parse.
- Languages that render IPA from spelling via a per-language template
  (`{{es-IPA}}`, `{{ru-IPA}}`, …) yield no transcription string — this client
  reports only IPA actually present in the wikitext.
- A pytest plugin in some shared envs can fail to import; run with
  `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` if collection errors on an unrelated
  package.
