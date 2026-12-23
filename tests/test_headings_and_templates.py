"""Headings and template names of languages other than the common ones. Offline."""
import pytest

from pywiktionary._parse import parse_language_entry
from pywiktionary._template_ipa import has_lang_pron_templates


@pytest.mark.parametrize("template", ["{{pl-p}}", "{{fi-p|x}}", "{{fi-pronunciation}}",
                                      "{{pl-pr}}", "{{ru-IPA}}", "{{zh-pron|m=x}}"])
def test_a_pronunciation_template(template):
    assert has_lang_pron_templates(template)


@pytest.mark.parametrize("template", ["{{audio|pl|x.ogg}}", "{{rhymes|pl|a}}", "{{pl-proverb}}",
                                      "{{xx-p-noun|a}}", "{{xx-pronunciation-section}}"])
def test_no_pronunciation_template(template):
    assert not has_lang_pron_templates(template)


@pytest.mark.parametrize("heading", ["Proverb", "Romanization", "Definitions", "Han character",
                                     "Syllable", "Punctuation mark", "Circumfix", "Ideophone"])
def test_the_definitions_of_a_heading(heading):
    entry = parse_language_entry("x", "L", f"==={heading}===\n# a meaning\n")
    assert (entry.pos, entry.definitions) == ([heading], ["a meaning"])


def test_new_headings_come_after_the_others():
    body = "===Proverb===\n# saying\n===Noun===\n# thing\n===Verb===\n# act\n"
    entry = parse_language_entry("x", "L", body)
    assert entry.pos == ["Noun", "Verb", "Proverb"]
    assert entry.definitions == ["thing", "act", "saying"]


@pytest.mark.parametrize("line, text", [
    ("{{romanization of|ja|あ}}", "Romanization of あ"),
    ("{{ja-romanization of|あ}}", "Romanization of あ"),
])
def test_a_romanization_template_is_a_definition(line, text):
    entry = parse_language_entry("a", "Japanese", f"===Romanization===\n# {line}\n")
    assert entry.definitions == [text]
