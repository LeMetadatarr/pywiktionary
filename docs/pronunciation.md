# Pronunciation
<!-- agent-hint
covers: literal IPA, template expansion, audio
source: pywiktionary/_parse.py, pywiktionary/_template_ipa.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

## Literal IPA

```text
{{IPA|en|/ˈwɔ.tɚ/|[ˈwɔ.ɾɚ]|a=non-cot-caught}}
```

Each argument that starts with `/` or `[` is one `Pronunciation`. `a=` or `accent=` is its accent. An accent that another template gives is not read. All `IPA` templates of the language section are read.

## IPA of a language template

Many languages have a template that makes the IPA from the spelling, for example `es-pr`, `ru-IPA` or `fr-IPA`. When a language has no literal IPA, `get_word` and `get_page` send its pronunciation section to the API (`action=expandtemplates`) and read the IPA of the reply. That is one more request for each such language.

- These results have no accent.
- Only the first pronunciation section of the language is sent.
- When the request fails, `ipa` is empty and no error is raised.
- A template whose output is not IPA gives nothing.

## Audio

```text
{{audio|en|En-uk-water.ogg|a=RP}}
```

The file name gives `Audio.url`, a `Special:FilePath` link on `en.wiktionary.org`. The client does not get the file.

---
[← Prev](api.md) · [Home](index.md) · [Next →](transport.md)
