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
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional

from pywiktionary.entry import get_page
from pywiktionary.models import LanguageEntry, Word
from pywiktionary.transport import Transport, default_transport

CONFIGS = ("pronunciations", "entries")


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
    Missing pages are skipped. Returns the :func:`export_all` summary.

    Example::

        from pywiktionary import dataset
        dataset.build_corpus("corpus", ["water", "fire", "agua"], delay=1.0)
    """
    t = transport or default_transport()
    titles = list(titles)
    words: List[Word] = []
    for i, title in enumerate(titles):
        try:
            w = get_page(title, transport=t)
        except Exception:
            w = None
        if w is not None and w.entries:
            words.append(w)
        if delay and i < len(titles) - 1:
            time.sleep(delay)
    return export_all(words, out_dir)
