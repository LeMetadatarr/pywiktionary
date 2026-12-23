"""HF-publishable dataset export for the Wiktionary pronunciation corpus.

Two streaming configs derive from the same :class:`~pywiktionary.models.Word`
objects:

``pronunciations``
    One row per language entry that has at least one IPA or audio:
    ``word, lang, ipa[], audio[]`` — the TTS / phonemics training signal.

``entries``
    One row per language entry: ``word, lang, url, ipa[], audio[], pos[],
    definitions[], etymology`` — the fuller lexical record.

Rows are written as JSON Lines (one object per line), loadable directly with
``datasets.load_dataset("json", ...)`` and streamable without holding the corpus
in memory. :func:`export_jsonl` writes a single config from an iterable of
:class:`Word`; :func:`export_all` writes both configs plus a manifest. A
:func:`build_corpus` crawler fetches a set of titles and exports them in one go.

See ``docs/dataset.md`` for the dataset / ML rationale.
"""
from __future__ import annotations

import json
import logging
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from pywiktionary.entry import get_page
from pywiktionary.models import LanguageEntry, Word
from pywiktionary.transport import Transport, default_transport

CONFIGS = ("pronunciations", "entries")
_FILES = (*(f"{config}.jsonl" for config in CONFIGS), "manifest.json")

log = logging.getLogger(__name__)


def pronunciation_rows(word: Word) -> List[dict]:
    """Rows for the ``pronunciations`` config (one per language entry with IPA
    or audio)."""
    rows: List[dict] = []
    for e in word.entries:
        if not e.pronunciations and not e.audio:
            continue
        rows.append({
            "word": e.title,
            "lang": e.language,
            "ipa": list(e.ipa),
            "audio": [a.url for a in e.audio],
        })
    return rows


def entry_rows(word: Word) -> List[dict]:
    """Rows for the ``entries`` config (one per language entry)."""
    rows: List[dict] = []
    for e in word.entries:
        rows.append(_entry_row(e))
    return rows


def _entry_row(e: LanguageEntry) -> dict:
    return {
        "word": e.title,
        "lang": e.language,
        "url": e.url,
        "ipa": list(e.ipa),
        "audio": [a.url for a in e.audio],
        "pos": list(e.pos),
        "definitions": list(e.definitions),
        "etymology": e.etymology,
    }


def export_jsonl(words: Iterable[Word], path: str,
                 config: str = "pronunciations") -> int:
    """Write one config to a JSONL file. Returns the number of rows written.

    Args:
        words:  Iterable of populated :class:`Word` objects.
        path:   Output ``.jsonl`` path.
        config: ``"pronunciations"`` or ``"entries"``.
    """
    if config not in CONFIGS:
        raise ValueError(f"unknown config {config!r}; expected one of {CONFIGS}")
    row_fn = pronunciation_rows if config == "pronunciations" else entry_rows
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(out, "w", encoding="utf-8") as fh:
        for word in words:
            for row in row_fn(word):
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                n += 1
    return n


def export_all(words: Iterable[Word], out_dir: str) -> Dict[str, int]:
    """Write both configs under *out_dir* as ``<config>.jsonl`` plus a manifest.

    The input is materialised once (configs derive from the same objects), so
    pass a list for large corpora rather than a single-use generator.

    Returns a ``{config: row_count}`` summary.
    """
    words = list(words)
    counts: Dict[str, int] = {}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for config in CONFIGS:
        counts[config] = export_jsonl(words, str(out / f"{config}.jsonl"), config)
    (out / "manifest.json").write_text(
        json.dumps({"configs": counts}, indent=2), encoding="utf-8")
    return counts


def build_corpus(out_dir: str, titles: Iterable[str], *,
                 delay: float = 1.0,
                 transport: Optional[Transport] = None) -> Dict[str, int]:
    """Crawl Wiktionary for *titles* and export both dataset configs.

    Polite: one shared :class:`Transport`, a configurable delay between pages.
    Missing pages are skipped. A title that fails is named in a warning and the
    run goes on. Returns the :func:`export_all` summary.

    The new files replace the earlier ones only when there are rows. Each
    earlier file stays as ``<name>.old``; when a title failed and there is a
    ``.old``, as the next free ``<name>.kept-N``. A file that is a symlink stays
    one: its target gets the new rows. When the target cannot be used, the link
    becomes a regular file, with a warning; a link to a folder raises
    :class:`IsADirectoryError` before the first request. A run with no rows
    leaves an existing corpus as it is. Raises :class:`RuntimeError`, and changes no file,
    when every title failed, and :class:`PermissionError` before the first
    request when *out_dir* cannot be written.

    Example::

        from pywiktionary import dataset
        dataset.build_corpus("corpus", ["water", "fire", "agua"], delay=1.0)
    """
    t = transport or default_transport()
    titles = list(titles)
    out = Path(out_dir)
    _check_writable(out)
    warned = _check_links(out)
    words: List[Word] = []
    failed, error = 0, None
    for i, title in enumerate(titles):
        try:
            w = get_page(title, transport=t)
        except Exception as exc:
            log.warning("build_corpus: %r failed and is left out: %s", title, exc)
            failed, error, w = failed + 1, exc, None
        if w is not None and w.entries:
            words.append(w)
        if delay and i < len(titles) - 1:
            time.sleep(delay)
    if failed and failed == len(titles):
        raise RuntimeError(f"all {failed} titles failed; {out_dir} is not changed") from error
    return _replace_corpus(words, out, failed, warned)


def _check_writable(out: Path) -> None:
    """Raise when no file can be written at *out*; leave nothing there."""
    folder = out
    while not folder.exists():
        folder = folder.parent
    with tempfile.TemporaryDirectory(dir=folder, prefix=".build-"):
        pass


def _target_of(link: Path) -> Optional[Path]:
    """The file that *link* leads to, or ``None`` when it cannot be replaced."""
    target = Path(os.path.realpath(link))
    # os.path, not Path: no error for a target that cannot be read
    usable = (not os.path.islink(target)  # a loop
              and (os.path.isfile(target) or not os.path.exists(target))
              and os.path.isdir(target.parent)
              and os.access(target.parent, os.W_OK | os.X_OK))
    return target if usable else None


def _warn_link(link: Path) -> None:
    log.warning("build_corpus: the target %s of the link %s cannot be used, so the link "
                "becomes a regular file", os.readlink(link), link)


def _check_links(out: Path) -> set:
    """Before the first request: raise for a link to a folder, and name each
    link whose target cannot be used. Returns the links that were named."""
    warned = set()
    for link in (out / name for name in _FILES):
        if not os.path.islink(link):
            continue
        if os.path.isdir(link):
            raise IsADirectoryError(f"{link} is a link to a folder")
        if _target_of(link) is None:
            _warn_link(link)
            warned.add(link)
    return warned


def _move_over(new: Path, path: Path, warned: set) -> None:
    """Put *new* at *path* in one step. A symlink stays and its target changes;
    when the target cannot be used, *new* replaces the link."""
    if os.path.islink(path):
        target = _target_of(path)
        if target is not None:
            try:
                # the target can be on another file system, so the last step starts beside it
                with tempfile.TemporaryDirectory(dir=target.parent, prefix=".build-") as near:
                    staged = Path(near) / target.name
                    shutil.copyfile(new, staged)
                    if os.path.exists(target):
                        shutil.copymode(target, staged)
                    os.replace(staged, target)
                return
            except OSError as error:  # the disk went away or is full: keep the rows
                log.debug("build_corpus: %s: %s", target, error)
        if path not in warned:
            _warn_link(path)
    os.replace(new, path)


def _replace_corpus(words: List[Word], out: Path, failed: int, warned: set) -> Dict[str, int]:
    """:func:`export_all` into *out*, without loss of a corpus that is there."""
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out, prefix=".build-") as beside:
        counts = export_all(words, beside)
        if not counts["entries"] and any(os.path.exists(out / name) for name in _FILES):
            log.warning("build_corpus: no rows, so %s is left as it is", out)
            return counts
        present = [name for name in _FILES if os.path.isfile(out / name)]
        suffix, number = ".old", 0
        # after a partly failed run, an earlier backup can be the only full one
        while failed and any((out / f"{name}{suffix}").exists() for name in _FILES):
            number += 1
            suffix = f".kept-{number}"
        # each copy is complete before a backup is replaced, so a full disk loses none
        for name in present:
            shutil.copy2(out / name, Path(beside) / f"{name}{suffix}")
        for name in present:
            os.replace(Path(beside) / f"{name}{suffix}", out / f"{name}{suffix}")
        for name in _FILES:
            _move_over(Path(beside) / name, out / name, warned)
    if failed and present:
        log.warning("build_corpus: %d titles failed; the earlier files are kept as %s",
                    failed, ", ".join(f"{name}{suffix}" for name in present))
    return counts
