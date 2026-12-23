"""Headings and template names of languages other than the common ones. Offline."""
from pathlib import Path

import pytest

from pywiktionary._parse import _split_languages, parse_language_entry
from pywiktionary.entry import get_word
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


# the Latin part of the saved page has "Pronunciation 1" and "Pronunciation 2"
CANE = (Path(__file__).parent / "fixtures" / "cane_it.wikitext").read_text(encoding="utf-8")


class Numbered:
    """The saved page, and a stand-in expansion: the template name and arguments as IPA."""

    def __init__(self, wikitext):
        self.wikitext, self.sent = wikitext, []

    def get_json(self, **params):
        if params["action"] == "parse":
            return {"parse": {"wikitext": self.wikitext}}
        self.sent.append(params["text"].strip())
        template = params["text"].strip()[4:-2]
        return {"expandtemplates": {"wikitext": f'<span class="IPA">/{template}/</span>'}}


def test_each_numbered_pronunciation_section_is_read():
    site = Numbered(CANE)
    entry = get_word("cane", "Latin", transport=site)
    assert site.sent == ["* {{la-IPA}}", "* {{la-IPA|cānē}}"]
    assert entry.ipa == ["/la-IPA/", "/la-IPA|cānē/"]


def test_a_literal_ipa_in_one_numbered_section_keeps_the_other():
    assert CANE.count("{{la-IPA|cānē}}") == 1 and "Latin" in _split_languages(CANE)
    site = Numbered(CANE.replace("{{la-IPA|cānē}}", "{{IPA|la|/kaːneː/}}"))
    entry = get_word("cane", "Latin", transport=site)
    assert site.sent == ["* {{la-IPA}}"]
    assert entry.ipa == ["/kaːneː/", "/la-IPA/"]
