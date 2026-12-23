"""A run that fails must not replace a good corpus. Offline."""
import json
import logging

import pytest
import requests

from pywiktionary import dataset

NAMES = ("pronunciations.jsonl", "entries.jsonl", "manifest.json")


class Site:
    """``get_json`` of a transport: a page per title, or the error for it."""

    def __init__(self, wikitext, fail=()):
        self.wikitext, self.fail = wikitext, set(fail)

    def get_json(self, **params):
        title = params.get("page")
        if title in self.fail:
            raise requests.ConnectionError("no network")
        if title == "missing":
            return {"error": {"code": "missingtitle"}}
        return {"parse": {"wikitext": self.wikitext}}


def contents(out):
    return {name: (out / name).read_text(encoding="utf-8") for name in NAMES}


def build(out, titles, site):
    return dataset.build_corpus(str(out), titles, delay=0, transport=site)


@pytest.fixture
def good(tmp_path, water_wikitext):
    out = tmp_path / "corpus"
    build(out, ["water", "fire"], Site(water_wikitext))
    return out, contents(out)


def test_every_title_failed_raises_and_leaves_the_files(good, water_wikitext):
    out, before = good
    with pytest.raises(RuntimeError) as error:
        build(out, ["water", "fire"], Site(water_wikitext, fail=["water", "fire"]))
    assert isinstance(error.value.__cause__, requests.ConnectionError)
    assert contents(out) == before
    assert sorted(p.name for p in out.iterdir()) == sorted(NAMES)


def test_every_title_failed_writes_nothing_at_all(tmp_path, water_wikitext):
    with pytest.raises(RuntimeError):
        build(tmp_path / "corpus", ["water"], Site(water_wikitext, fail=["water"]))
    assert not (tmp_path / "corpus").exists()


def test_a_failed_title_is_named_and_the_run_goes_on(good, water_wikitext, caplog):
    out, before = good
    counts = build(out, ["water", "fire", "earth"], Site(water_wikitext, fail=["fire"]))
    words = {json.loads(line)["word"] for line in (out / "entries.jsonl").read_text("utf-8").splitlines()}
    assert words == {"water", "earth"} and counts["entries"] > 0
    assert [r for r in caplog.records if r.levelno == logging.WARNING and "'fire'" in r.getMessage()]
    for name in NAMES:
        assert (out / f"{name}.old").read_text(encoding="utf-8") == before[name]


@pytest.mark.parametrize("titles", [["missing"], [], ["missing", "water"]])
def test_no_rows_leave_a_corpus_as_it_is(good, water_wikitext, titles):
    out, before = good
    counts = build(out, titles, Site(water_wikitext, fail=["water"]))
    assert counts == {"pronunciations": 0, "entries": 0}
    assert contents(out) == before


def test_no_rows_and_no_corpus_still_writes_the_files(tmp_path, water_wikitext):
    out = tmp_path / "corpus"
    assert build(out, ["missing"], Site(water_wikitext)) == {"pronunciations": 0, "entries": 0}
    assert sorted(p.name for p in out.iterdir()) == sorted(NAMES)
