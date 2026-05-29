# TODO — pywiktionary

## Gaps

- [ ] No CI workflows — `.github/workflows/` is intentionally absent. Add the
  standard gh-automations reusable workflows (build-tests, coverage,
  license-check, release_workflow, publish_stable), referencing
  `OpenVoiceOS/gh-automations` at `@dev`.
- [ ] No lint/typecheck config — no ruff/mypy despite full type-hint usage.

## Coverage ideas

- [ ] Render per-language IPA-generator templates (`{{es-IPA}}`, `{{ru-IPA}}`,
  `{{fr-IPA}}`, …) by reproducing their grapheme→phoneme rules, so languages
  that don't write explicit `{{IPA}}` still yield transcriptions.
- [ ] Capture rhymes (`{{rhymes}}`), homophones (`{{homophones}}`) and
  hyphenation (`{{hyph}}`) from the Pronunciation section.
- [ ] Expose synonyms / antonyms / derived terms per sense.
- [ ] Resolve the audio `Special:FilePath` redirect to the final media URL when
  a caller wants the direct file (optional, costs an extra request).

## Code TODOs

None found.
