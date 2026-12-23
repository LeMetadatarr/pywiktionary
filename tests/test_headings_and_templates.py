"""Headings and template names of languages other than the common ones. Offline."""
import re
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


LA_IPA = re.compile(r"\{\{(la-IPA[^{}]*)\}\}")


class Numbered:
    """The saved page, and a stand-in expansion: the template name and arguments as IPA."""

    def __init__(self, wikitext):
        self.wikitext, self.sent = wikitext, []

    def get_json(self, **params):
        if params["action"] == "parse":
            return {"parse": {"wikitext": self.wikitext}}
        self.sent.append(params["text"].strip())
        spans = "".join(f'<span class="IPA">/{name}/</span>' for name in LA_IPA.findall(params["text"]))
        return {"expandtemplates": {"wikitext": spans}}


def test_each_numbered_pronunciation_section_is_read():
    site = Numbered(CANE)
    entry = get_word("cane", "Latin", transport=site)
    assert len(site.sent) == 2 and site.sent[0].startswith("* {{la-IPA}}")
    assert site.sent[1].startswith("* {{la-IPA|cānē}}") and "References" not in site.sent[1]
    assert entry.ipa == ["/la-IPA/", "/la-IPA|cānē/"]


def test_a_literal_ipa_in_one_numbered_section_keeps_the_other():
    assert CANE.count("{{la-IPA|cānē}}") == 1 and "Latin" in _split_languages(CANE)
    site = Numbered(CANE.replace("{{la-IPA|cānē}}", "{{IPA|la|/kaːneː/}}"))
    entry = get_word("cane", "Latin", transport=site)
    assert len(site.sent) == 1 and site.sent[0].startswith("* {{la-IPA}}")
    assert entry.ipa == ["/kaːneː/", "/la-IPA/"]


def latin(wikitext):
    site = Numbered(wikitext)
    return site, get_word("cane", "Latin", transport=site).ipa


def test_a_subsection_of_a_numbered_section_belongs_to_it():
    assert CANE.count("* {{la-IPA}}\n") == 1
    page = CANE.replace("* {{la-IPA}}\n", "\n====Classical====\n* {{la-IPA|a}}\n")
    assert latin(page)[1] == ["/la-IPA|a/", "/la-IPA|cānē/"]


def test_a_section_with_a_letter_is_read():
    assert CANE.count("===Pronunciation 2===") == 1
    site, ipa = latin(CANE.replace("===Pronunciation 2===", "===Pronunciation 2a==="))
    assert len(site.sent) == 2 and ipa == ["/la-IPA/", "/la-IPA|cānē/"]


@pytest.mark.parametrize("heading", ["===Pronunciation 1===", "===Pronunciation==="], ids=["numbered", "plain"])
def test_a_template_outside_the_sections_is_read_when_they_have_none(heading):
    page = f"==Latin==\n{heading}\n* {{{{audio|la|x.ogg}}}}\n\n===Noun===\n{{{{la-IPA|b}}}}\n\n# a dog\n"
    assert latin(page)[1] == ["/la-IPA|b/"]
