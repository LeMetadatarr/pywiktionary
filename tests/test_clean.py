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
