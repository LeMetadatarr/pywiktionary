import time
from pathlib import Path

import pytest

from pywiktionary._clean import (
    clean_wikitext,
    normalize,
    split_template_args,
)


def test_wikilink_display_form():
    assert clean_wikitext("an [[open#Adjective|open]] area") == "an open area"
    assert clean_wikitext("a [[river]] bank") == "a river bank"


def test_label_template_parenthetical():
    out = clean_wikitext("{{lb|en|transitive|dated|finance}} To overvalue.")
    assert out == "(transitive, dated, finance) To overvalue."


def test_label_joiners_dropped():
    out = clean_wikitext("{{lb|en|uncountable|or|in the plural}} Water.")
    assert out == "(uncountable, in the plural) Water."


def test_etymology_template_keeps_term():
    out = clean_wikitext("From {{inh|en|enm|water}}, from {{inh|en|ang|wæter}}.")
    assert out == "From water, from wæter."


def test_bold_italic_and_comments_stripped():
    assert clean_wikitext("'''bold''' and ''italic'' <!-- hi -->") == "bold and italic"


def test_unknown_templates_dropped():
    assert clean_wikitext("formula {{chemf|H2O}} found") == "formula found"


def test_normalize_collapses_whitespace():
    assert normalize("  a\t b   c ") == "a b c"


def test_split_template_args_respects_nesting():
    args = split_template_args("IPA|en|/a/|{{x|p|q}}|a=US")
    assert args == ["IPA", "en", "/a/", "{{x|p|q}}", "a=US"]


def test_mention_template_with_piped_wikilink_in_named_arg():
    # Regression: a nested [[target|display]] wikilink inside a named
    # argument (t=...) must not be split on its internal pipe — that used
    # to corrupt the positional-arg count and return the wrong text.
    out = clean_wikitext("{{m|en|word|t=a [[cat|type]] of animal}}")
    assert out == "word"


def test_etymology_template_alt_with_piped_wikilink():
    # Regression: the alt-form arg of {{inh|...}} can itself be a
    # [[target|display]] wikilink; the pipe inside it must not be treated
    # as a template-argument separator.
    out = clean_wikitext("{{inh|en|enm|water|[[wæter|alt form]]}}")
    assert out == "alt form"


def test_label_template_with_piped_wikilink_label():
    # Regression: same nesting hazard inside a {{lb}} label list.
    out = clean_wikitext("{{lb|en|[[Wikipedia:foo|obsolete]]}} Old sense.")
    assert out == "(obsolete) Old sense."


def test_non_gloss_content_kept():
    # https://en.wiktionary.org/wiki/Template:non-gloss and its redirects
    text = (Path(__file__).parent / "fixtures" / "al_non_gloss.wikitext").read_text(encoding="utf-8")
    lines = [clean_wikitext(line[1:]) for line in text.splitlines() if line.startswith("#")]
    assert lines == [
        "Of or pertaining to. Adjectival suffix appended to various words, often nouns, "
        "to produce an adjective form. Often added to words of Latin origin, but used "
        "with other words also.",
        "A suffix used to form the plurals of inanimate words.",
        "in adjectives, indicating relation",
        "indicates relation",
        "(rarely productive) forms synonyms of adjectives containing the suffix -ico",
    ]


@pytest.mark.parametrize("wikitext, plain", [
    # <<x>> links inside labels: https://en.wiktionary.org/wiki/Template:label
    ("{{lb|en|<<Ireland>> (especially <<Northern Ireland>>)}} To go.",
     "(Ireland (especially Northern Ireland)) To go."),
    ('<ref name="x"/> text <ref>source</ref>', "text"),
    # numbered parameters are positional: https://www.mediawiki.org/wiki/Help:Templates
    ("{{gloss|1=river edge}}", "(river edge)"),
    ("{{m|1=en|2=wet}}", "wet"),
    ("{{lb|en|2=dated}} Old.", "(dated) Old."),
    ("[[a|{{m|en|wet}}]] {{unclosed| [[open", "wet {{unclosed| open"),
    ("{{m|fro|egua||water}}", "egua"),  # empty display: the term shows
    ("[https://example.org the site] and [[w:Sea#Name]]", "the site and Sea"),
])
def test_clean_wikitext_markup(wikitext, plain):
    assert clean_wikitext(wikitext) == plain


N = 100_000


@pytest.mark.parametrize("wikitext", [
    "[[" * (N // 2),
    "{{" * (N // 2),
    "{{a|" * (N // 4) + "}}" * (N // 4),
    "{{ng|a " * (N // 7) + "}}" * (N // 7),
    "[[a|" * (N // 4) + "]]" * (N // 4),
    "{{" + "[[a " * (N // 4) + "}}",
    "{{lb|" + "a|" * (N // 2) + "}}",
    "<" * N,
    "<ref>" * (N // 5),
    "<ref " * (N // 5),
    "<!--" * (N // 4),
    "[//a" * (N // 4),
    "[//a" + " " * N,
], ids=lambda t: t[:8])
def test_clean_wikitext_is_linear(wikitext):
    start = time.process_time()
    clean_wikitext(wikitext)
    # linear code needs well under a second here; quadratic code needs many
    assert time.process_time() - start < 3


def test_clean_wikitext_very_long_parameter_number():
    # int() refuses more than 4300 digits
    assert clean_wikitext("{{gloss|%s=x|edge}}" % ("1" * 5000)) == "(edge)"
