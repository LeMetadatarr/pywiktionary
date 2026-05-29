import json

from pywiktionary import dataset
from pywiktionary._parse import parse_word


def _word(water_wikitext):
    return parse_word("water", water_wikitext)


def test_pronunciation_rows_only_with_signal(water_wikitext):
    rows = dataset.pronunciation_rows(_word(water_wikitext))
    assert rows
    en = next(r for r in rows if r["lang"] == "English")
    assert en["word"] == "water"
    assert en["ipa"]
    assert en["audio"]
    # every emitted row has at least one pronunciation cue
    assert all(r["ipa"] or r["audio"] for r in rows)


def test_entry_rows_cover_all_languages(water_wikitext):
    word = _word(water_wikitext)
    rows = dataset.entry_rows(word)
    assert len(rows) == len(word.entries)
    en = next(r for r in rows if r["lang"] == "English")
    assert "Noun" in en["pos"]
    assert en["definitions"]
    assert en["etymology"]


def test_export_jsonl_pronunciations(tmp_path, water_wikitext):
    path = tmp_path / "pron.jsonl"
    n = dataset.export_jsonl([_word(water_wikitext)], str(path), "pronunciations")
    assert n > 0
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == n
    row = json.loads(lines[0])
    assert set(row) == {"word", "lang", "ipa", "audio"}


def test_export_all_writes_both_configs(tmp_path, water_wikitext):
    counts = dataset.export_all([_word(water_wikitext)], str(tmp_path))
    assert set(counts) == {"pronunciations", "entries"}
    assert (tmp_path / "pronunciations.jsonl").exists()
    assert (tmp_path / "entries.jsonl").exists()
    manifest = json.loads((tmp_path / "manifest.json").read_text())
    assert manifest["configs"] == counts


def test_export_jsonl_rejects_unknown_config(tmp_path, water_wikitext):
    import pytest

    with pytest.raises(ValueError):
        dataset.export_jsonl([_word(water_wikitext)], str(tmp_path / "x"), "bogus")
