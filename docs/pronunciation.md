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

Many languages have a template that makes the IPA from the spelling, for example `es-pr`, `ru-IPA` or `fr-IPA`. When a pronunciation section has no literal IPA and has a template with a name of the form `<code>-IPA`, `<code>-pr`, `<code>-pron`, `<code>-p` or `<code>-pronunciation` (for example `pl-p` and `fi-pronunciation`), `get_word` and `get_page` send that section to the API (`action=expandtemplates`) and read the IPA of the reply. A template with another name is not sent, and `ipa` is empty.

- These results have no accent.
- Each section with the heading `Pronunciation`, with or without a number (`Pronunciation 1`, `Pronunciation 2a`), that has such a template and no literal IPA is sent, with one request each. A numbered section includes its subsections. When the entry has no literal IPA and no such section has a template, the whole language section is sent.
- The values of the templates come after the literal ones.
- A section whose request fails gives no values. No error is raised, and the package logs a warning.
- Text that the template marks as IPA without `/` or `[` can also come out, with `phonemic=False`.

## Audio

```text
{{audio|en|En-uk-water.ogg|a=RP}}
```

The file name gives `Audio.url`, a `Special:FilePath` link on `en.wiktionary.org`. The client does not get the file.

---
[← Prev](api.md) · [Home](index.md) · [Next →](transport.md)
