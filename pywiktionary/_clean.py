"""Internal cleaning helpers for Wiktionary wikitext.

Wiktionary definition lines and glosses are written in MediaWiki wikitext:
``[[link]]`` / ``[[target|display]]`` wikilinks, ``{{template|...}}`` calls,
``'''bold'''`` / ``''italic''`` markup, HTML comments and reference tags. These
helpers strip the markup down to readable plain text while preserving the
linguistic content (the display side of a link, the label text of a ``{{lb}}``).

They are pure-string utilities, independent of how the wikitext was fetched
(see :mod:`pywiktionary.transport`).
"""
from __future__ import annotations

import re
import unicodedata
from typing import List, Optional

# templates whose comma-separated args are human-readable labels worth keeping,
# rendered as a parenthetical (e.g. {{lb|en|transitive|dated}} -> "(transitive, dated)")
_LABEL_TEMPLATES = {"lb", "label", "lbl", "tlb", "term-label"}
# joiner words MediaWiki's {{lb}} swallows between labels
_LABEL_JOINERS = {"and", "or", "_", "also", "by", "with", "in", "of", "the"}
# free text used as the definition; the names are {{non-gloss}} and its redirects
# (https://en.wiktionary.org/wiki/Template:non-gloss)
_NON_GLOSS_TEMPLATES = {"non-gloss", "non-gloss definition", "n-g", "ng", "ngd"}
# etymology source templates: {{inh|tgtlang|srclang|term|alt|gloss}} — keep term
_ETYM_TEMPLATES = {
    "inh", "inh+", "der", "der+", "bor", "bor+", "lbor", "slbor",
    "cog", "cognate", "noncog", "ncog", "uder", "calque", "cal", "clq",
}

_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_REF_TAG = re.compile(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", re.S | re.I)
_HTML_TAG = re.compile(r"<[^>]+>")
_WIKILINK = re.compile(r"\[\[([^\]|]+)\|([^\]]+)\]\]|\[\[([^\]]+)\]\]")
_EXTLINK = re.compile(r"\[(?:https?:)?//\S+\s+([^\]]+)\]")
_BOLD_ITALIC = re.compile(r"'{2,5}")
_TEMPLATE = re.compile(r"\{\{([^{}]*)\}\}")
_WS = re.compile(r"[ \t]+")


def normalize(text: str) -> str:
    """Unicode-normalise (NFC) and collapse runs of spaces/tabs."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    return _WS.sub(" ", text).strip()


def _strip_link_target(target: str) -> str:
    """Drop a wikilink section anchor / namespace decoration from a target."""
    target = target.split("#", 1)[0]
    if ":" in target:  # e.g. w:Foo, Appendix:Bar -> keep the readable tail
        target = target.split(":", 1)[1]
    return target


def _replace_labels(arg_blob: str) -> str:
    """Render a label template body (``lb|en|transitive|dated``) to text.

    The body carries the template name (``lb``) and the language code as its
    first two positional args; both are dropped.
    """
    args = [a.strip() for a in split_template_args(arg_blob)]
    labels = [a for a in args[2:] if a and "=" not in a
              and a.lower() not in _LABEL_JOINERS]
    return f"({', '.join(labels)})" if labels else ""


def _strip_templates(text: str) -> str:
    """Resolve / drop ``{{...}}`` templates, innermost first."""
    prev = None
    while prev != text:
        prev = text

        def _sub(m: "re.Match[str]") -> str:
            blob = m.group(1)
            parts = split_template_args(blob)
            name = parts[0].strip().lower()
            if name in _LABEL_TEMPLATES:
                return _replace_labels(blob)
            if name in _NON_GLOSS_TEMPLATES:
                args = [a.removeprefix("1=") for a in parts[1:]]
                return args[0].strip() if args else ""
            if name in ("gloss", "gl", "sense"):
                args = parts[1:]
                return f"({args[0].strip()})" if args else ""
            if name in ("l", "link", "m", "mention"):
                # {{l|lang|target|display}} -> display or target
                args = [a for a in parts[1:] if "=" not in a]
                if len(args) >= 3:
                    return args[2].strip()
                if len(args) == 2:
                    return args[1].strip()
            if name in _ETYM_TEMPLATES:
                # {{inh|tgtlang|srclang|term|alt|gloss}} -> alt or term
                args = [a for a in parts[1:] if "=" not in a]
                if len(args) >= 4 and args[3].strip():
                    return args[3].strip()
                if len(args) >= 3:
                    return args[2].strip()
                return ""
            if name in ("vern", "taxlink", "w"):
                args = [a for a in parts[1:] if "=" not in a]
                return args[0].strip() if args else ""
            return ""  # drop everything else (chemf, sid, qualifier, ...)

        text = _TEMPLATE.sub(_sub, text)
    return text


def clean_wikitext(text: str) -> str:
    """Reduce a wikitext fragment to readable plain text.

    Strips HTML comments and ``<ref>`` blocks, resolves wikilinks to their
    display form, renders label/gloss templates to parentheticals, drops the
    remaining templates and apostrophe markup, and collapses whitespace.
    """
    if not text:
        return ""
    text = _HTML_COMMENT.sub("", text)
    text = _REF_TAG.sub("", text)
    text = _strip_templates(text)
    text = _WIKILINK.sub(
        lambda m: (m.group(2) or _strip_link_target(m.group(3) or "")), text)
    text = _EXTLINK.sub(lambda m: m.group(1), text)
    text = _BOLD_ITALIC.sub("", text)
    text = _HTML_TAG.sub("", text)
    text = text.replace("[[", "").replace("]]", "")
    return normalize(text)


def clean_or_none(text: str) -> Optional[str]:
    """Like :func:`clean_wikitext` but returns ``None`` for empty results."""
    val = clean_wikitext(text)
    return val or None


def split_template_args(blob: str) -> List[str]:
    """Split a template body (already without the ``{{ }}``) on top-level ``|``.

    Respects nested ``{{ }}`` and ``[[ ]]`` so embedded templates/links don't
    break the split.
    """
    args: List[str] = []
    depth_t = depth_l = 0
    cur: List[str] = []
    i = 0
    while i < len(blob):
        two = blob[i:i + 2]
        if two == "{{":
            depth_t += 1
            cur.append(two)
            i += 2
            continue
        if two == "}}":
            depth_t -= 1
            cur.append(two)
            i += 2
            continue
        if two == "[[":
            depth_l += 1
            cur.append(two)
            i += 2
            continue
        if two == "]]":
            depth_l -= 1
            cur.append(two)
            i += 2
            continue
        ch = blob[i]
        if ch == "|" and depth_t == 0 and depth_l == 0:
            args.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    args.append("".join(cur))
    return args
