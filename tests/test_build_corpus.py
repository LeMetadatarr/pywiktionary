"""A run that fails must not replace a good corpus. Offline."""
import errno
import json
import logging
import os
import shutil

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


def every_file(out, name):
    return [p.read_text(encoding="utf-8") for p in out.glob(f"{name}*")]


def test_partly_failed_runs_lose_no_row_of_a_good_corpus(tmp_path, water_wikitext, caplog):
    out = tmp_path / "corpus"
    titles = ["water", "fire", "earth"]
    build(out, titles, Site(water_wikitext))
    good = set((out / "entries.jsonl").read_text("utf-8").splitlines())
    for failed in (["fire", "earth"], ["water", "earth"], ["water", "fire"]):
        caplog.clear()
        build(out, titles, Site(water_wikitext, fail=failed))
        kept = {line for text in every_file(out, "entries.jsonl") for line in text.splitlines()}
        assert good <= kept
    assert "entries.jsonl.kept-2" in caplog.text


def with_old(out, water_wikitext):
    build(out, ["water"], Site(water_wikitext))
    build(out, ["fire"], Site(water_wikitext))
    return {p.name: p.read_bytes() for p in out.iterdir()}


@pytest.mark.parametrize("failed", [[], ["earth"]], ids=["all read", "one failed"])
def test_a_full_disk_during_a_copy_loses_nothing(tmp_path, water_wikitext, monkeypatch, failed):
    out = tmp_path / "corpus"
    before = with_old(out, water_wikitext)
    real, calls = shutil.copy2, []

    def full(source, target):
        calls.append(target)
        if len(calls) == 2:
            open(target, "wb").close()  # a part of the copy is on the disk
            raise OSError(errno.ENOSPC, "No space left on device")
        return real(source, target)

    monkeypatch.setattr(shutil, "copy2", full)
    with pytest.raises(OSError):
        build(out, ["agua", "earth"], Site(water_wikitext, fail=failed))
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before


@pytest.mark.parametrize("stop", range(6))
def test_a_stop_between_the_replacements_loses_nothing(tmp_path, water_wikitext, monkeypatch, stop):
    out = tmp_path / "corpus"
    before = with_old(out, water_wikitext)
    real, calls = os.replace, []

    def stopping(source, target):
        if len(calls) == stop:
            raise KeyboardInterrupt
        calls.append(target)
        real(source, target)

    monkeypatch.setattr(os, "replace", stopping)
    with pytest.raises(KeyboardInterrupt):
        build(out, ["agua", "earth"], Site(water_wikitext, fail=["earth"]))
    after = [p.read_bytes() for p in out.iterdir() if p.is_file()]
    assert all(content in after for content in before.values())


@pytest.mark.parametrize("folder", ["corpus", "corpus/new"])
def test_a_folder_that_cannot_be_written_fails_before_the_crawl(tmp_path, water_wikitext, folder):
    locked = tmp_path / "corpus"
    locked.mkdir()
    locked.chmod(0o500)

    class Forbidden:
        def get_json(self, **params):
            raise AssertionError("a page was requested")

    try:
        with pytest.raises(PermissionError):
            build(tmp_path / folder, ["water"], Forbidden())
    finally:
        locked.chmod(0o700)


def test_an_output_that_is_a_symlink_is_written_through_it(tmp_path, water_wikitext):
    out, store = tmp_path / "corpus", tmp_path / "store"
    out.mkdir(), store.mkdir()
    for name in NAMES:
        (store / name).write_text("", encoding="utf-8")
        (store / name).chmod(0o640)
        (out / name).symlink_to(store / name)
    build(out, ["water"], Site(water_wikitext))
    for name in NAMES:
        assert (out / name).is_symlink() and (store / name).read_text("utf-8")
        assert (store / name).stat().st_mode & 0o777 == 0o640
    assert sorted(p.name for p in store.iterdir()) == sorted(NAMES)


def unusable(tmp_path, kind, link):
    """Make *link* a symlink whose target cannot be used."""
    if kind == "missing folder":
        link.symlink_to(tmp_path / "unmounted" / link.name)
    elif kind == "locked folder":
        (tmp_path / "locked").mkdir(exist_ok=True)
        (tmp_path / "locked").chmod(0o700)
        (tmp_path / "locked" / link.name).write_text("", encoding="utf-8")
        (tmp_path / "locked").chmod(0o500)
        link.symlink_to(tmp_path / "locked" / link.name)
    elif kind == "device":
        link.symlink_to("/dev/null")
    else:
        link.symlink_to(link)


def link_warnings(caplog):
    return [r.getMessage() for r in caplog.records if "becomes a regular file" in r.getMessage()]


@pytest.mark.parametrize("names", [["entries.jsonl"], list(NAMES)], ids=["one", "all"])
@pytest.mark.parametrize("kind", ["missing folder", "locked folder", "device", "loop"])
def test_a_link_that_cannot_be_used_becomes_a_regular_file(tmp_path, water_wikitext, caplog, kind, names):
    out = tmp_path / "corpus"
    out.mkdir()
    for name in names:
        unusable(tmp_path, kind, out / name)
    first_request = []

    class Watching(Site):
        def get_json(self, **params):
            first_request.append(len(link_warnings(caplog)))
            return super().get_json(**params)

    try:
        build(out, ["water"], Watching(water_wikitext))
    finally:
        if (tmp_path / "locked").exists():
            (tmp_path / "locked").chmod(0o700)
    assert first_request[0] == len(names)  # decided before the crawl
    for name in NAMES:
        assert not (out / name).is_symlink() and (out / name).read_text("utf-8")
    messages = link_warnings(caplog)
    assert len(messages) == len(names)
    assert all(any(str(out / name) in message for message in messages) for name in names)


@pytest.mark.parametrize("name", NAMES)
def test_a_disk_that_goes_away_during_the_crawl_loses_no_row(tmp_path, water_wikitext, caplog, name):
    out, store = tmp_path / "corpus", tmp_path / "store"
    out.mkdir(), store.mkdir()
    (out / name).symlink_to(store / name)

    class Unmounting(Site):
        def get_json(self, **params):
            shutil.rmtree(store, ignore_errors=True)
            return super().get_json(**params)

    build(out, ["water"], Unmounting(water_wikitext))
    assert not (out / name).is_symlink() and all((out / n).read_text("utf-8") for n in NAMES)
    assert len(link_warnings(caplog)) == 1


def test_a_full_target_disk_loses_no_row(tmp_path, water_wikitext, monkeypatch, caplog):
    out, store = tmp_path / "corpus", tmp_path / "store"
    out.mkdir(), store.mkdir()
    (out / "entries.jsonl").symlink_to(store / "entries.jsonl")

    def full(source, target):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(shutil, "copyfile", full)
    build(out, ["water"], Site(water_wikitext))
    assert not (out / "entries.jsonl").is_symlink() and (out / "entries.jsonl").read_text("utf-8")
    assert list(store.iterdir()) == [] and len(link_warnings(caplog)) == 1


def test_a_link_to_a_folder_raises_before_the_first_request(tmp_path, water_wikitext):
    out = tmp_path / "corpus"
    out.mkdir(), (tmp_path / "store").mkdir()
    (out / "entries.jsonl").symlink_to(tmp_path / "store")

    class Forbidden:
        def get_json(self, **params):
            raise AssertionError("a page was requested")

    with pytest.raises(IsADirectoryError):
        build(out, ["water"], Forbidden())


def test_successful_runs_keep_two_copies(tmp_path, water_wikitext, caplog):
    out = tmp_path / "corpus"
    for title in ("water", "fire", "earth", "agua"):
        build(out, [title], Site(water_wikitext))
    assert sorted(p.name for p in out.iterdir()) == sorted([*NAMES, *(f"{n}.old" for n in NAMES)])
    assert not caplog.records
