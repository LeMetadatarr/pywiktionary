# Provenance

## Source

All data comes from the **English Wiktionary** at `en.wiktionary.org`, fetched
through its public **MediaWiki API** (`/w/api.php`):

- `action=parse&prop=wikitext` — raw page wikitext, parsed locally into the
  typed models (IPA, audio, parts of speech, definitions, etymology);
- `action=query&list=search` — page search;
- `action=query&list=random` — random main-namespace titles;
- `action=expandtemplates` — the pronunciation templates of a language.

No private endpoint, no API key, no scraping of rendered HTML — the client reads
the same wikitext the wiki serves to any editor.

## Licensing

Wiktionary text is dual-licensed under **CC BY-SA 4.0** and the **GFDL**. Any
dataset exported with `pywiktionary.dataset` is a derivative of that text and
inherits those terms: attribute Wiktionary and share alike. Each row of the
`entries` config carries the source page `url` (with its `#Language` anchor).

Audio recordings linked from `{{audio}}` live on Wikimedia Commons under their
own per-file licenses (commonly CC BY-SA or public domain); check the file page
before redistributing the media itself. This client stores only the
`Special:FilePath` link, not the audio bytes.

## Coverage and limits

- IPA comes from literal `{{IPA}}` templates. When a language has none, the
  client expands the section through `action=expandtemplates`, when a template
  name has the form `<code>-IPA`, `<code>-pr` or `<code>-pron`.
- Definitions are cleaned from wikitext to plain text: wikilinks become their
  display form, `{{lb}}` labels become parentheticals, `{{gloss}}` becomes a
  parenthetical, etymology source templates (`{{inh}}`, `{{der}}`, `{{bor}}`, …)
  resolve to their term. Link templates, `{{w}}`, `{{vern}}`, `{{taxlink}}` and
  `{{non-gloss}}` keep their text. Other templates are dropped. Sub-senses (`##`),
  usage examples (`#:`) and quotations (`#*`) are not included as definitions.
- Etymology is captured as the prose of the `Etymology` section (list/quote
  lines dropped). Multiple `Etymology N` sections share one page; the first with prose is
  used for the entry-level `etymology` field.

## Reproducing

The offline test fixture `tests/fixtures/water.wikitext` is a verbatim capture
of the `water` page wikitext from the API, used to exercise the parser without
network access. Refresh it by re-fetching with
`pywiktionary.entry._fetch_wikitext("water", default_transport())`.

## Politeness

The MediaWiki API is shared infrastructure. The client sets a descriptive
`User-Agent`, reuses one session per `Transport`, and `dataset.build_corpus`
sleeps between pages. Keep bulk crawls modest.
