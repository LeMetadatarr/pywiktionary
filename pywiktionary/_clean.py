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
_GLOSS_TEMPLATES = {"gloss", "gl", "sense"}
_LINK_TEMPLATES = {"l", "link", "m", "mention"}  # lang | term | display
_FIRST_ARG_TEMPLATES = {"vern", "taxlink", "w"}
# etymology source templates: {{inh|tgtlang|srclang|term|alt|gloss}} — keep term
_ETYM_TEMPLATES = {
    "inh", "inh+", "der", "der+", "bor", "bor+", "lbor", "slbor",
    "cog", "cognate", "noncog", "ncog", "uder", "calque", "cal", "clq",
}

_COMMENT_END = "-->"
_REF = re.compile(r"<ref\b[^<>]*>|</ref\s*>", re.I)
_ANGLE_LINK = re.compile(r"<<([^<>]*)>>")  # link inside a label argument
_TOKEN = re.compile(r"(\{\{|\}\}|\[\[|\]\]|\||=)")
# no part can run past a bracket, so each "[" is scanned once
_EXTLINK = re.compile(r"\[(?:https?:)?//[^\s\[\]]+\s([^\[\]]*)\]")
_HTML_TAG = re.compile(r"<[^<>]+>")
_BOLD_ITALIC = re.compile(r"'{2,5}")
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


def _drop_comments_and_refs(text: str) -> str:
    """Remove HTML comments and ``<ref>`` elements in one pass each."""
    kept, pos = [], 0
    while (start := text.find("<!--", pos)) >= 0:
        end = text.find(_COMMENT_END, start + 4)
        if end < 0:
            break
        kept.append(text[pos:start])
        pos = end + len(_COMMENT_END)
    text = "".join(kept) + text[pos:]

    kept, pos, opened = [], 0, None
    for tag in _REF.finditer(text):
        if opened is None and tag.group().endswith("/>"):
            kept.append(text[pos:tag.start()])
            pos = tag.end()
        elif opened is None and not tag.group().startswith("</"):
            opened = tag.start()
        elif opened is not None and tag.group().startswith("</"):
            kept.append(text[pos:opened])
            pos, opened = tag.end(), None
    return "".join(kept) + text[pos:]


class _Frame:
    """An open ``{{`` or ``[[``, split at its own ``|`` while it is read."""

    def __init__(self, opener: str) -> None:
        self.opener = opener
        self.args = [[]]
        self.names = [None]  # parameter name of each argument, if it has one
        self.nameable = True  # no markup yet, so a "=" ends a parameter name

    def add(self, text: str) -> None:
        self.args[-1].append(text)
        if "<" in text or "[" in text or "{" in text:
            self.nameable = False

    def pipe(self) -> None:
        self.args.append([])
        self.names.append(None)
        self.nameable = True

    def equals(self) -> None:
        if self.opener == "{{" and self.nameable:
            self.names[-1] = "".join(self.args[-1]).strip()
            self.args[-1] = []
            self.nameable = False
        else:
            self.args[-1].append("=")

    def source(self) -> str:
        """The text of a frame that never closed."""
        args = (
            ("" if name is None else name + "=") + "".join(parts)
            for name, parts in zip(self.names, self.args)
        )
        # a link loses its stray brackets, a template keeps its braces
        return ("{{" if self.opener == "{{" else "") + "|".join(args)

    def render(self) -> str:
        values = ["".join(parts) for parts in self.args]
        if self.opener == "[[":
            if len(values) == 1:  # a bare target loses anchor and namespace
                return _strip_link_target(values[0])
            return "|".join(values[1:])
        return _render_template(values, self.names)


def _render_template(values: list, names: list) -> str:
    name = values[0].strip().lower()
    params, position = {}, 0
    for key, value in zip(names[1:], values[1:]):
        if key is None:
            position += 1
            params[position] = value.strip()
        elif key.isdecimal() and len(key) < 10:  # int() has a limit
            params[int(key)] = value.strip()
    first = params.get(1, "")
    if name in _NON_GLOSS_TEMPLATES or name in _FIRST_ARG_TEMPLATES:
        return first
    if name in _GLOSS_TEMPLATES:
        return f"({first})" if first else ""
    if name in _LABEL_TEMPLATES:  # 1 is the language code
        labels = [
            params[i] for i in sorted(params)
            if i > 1 and params[i] and params[i].lower() not in _LABEL_JOINERS
        ]
        return f"({', '.join(labels)})" if labels else ""
    if name in _LINK_TEMPLATES:
        return params.get(3) or params.get(2, "")
    if name == "romanization of":  # 1 is the language code
        term = params.get(2, "")
        return f"Romanization of {term}" if term else ""
    if name.endswith("-romanization of"):
        return f"Romanization of {first}" if first else ""
    if name in _ETYM_TEMPLATES:
        return params.get(4) or params.get(3, "")
    return ""


def _resolve_markup(text: str) -> str:
    """Render templates and wikilinks, innermost first, in one pass."""
    out: list = []
    stack: list = []
    templates = 0

    def emit(piece: str) -> None:
        if stack:
            stack[-1].add(piece)
        else:
            out.append(piece)

    def close(frame: _Frame) -> None:
        if stack:  # rendered markup: no name can start after it
            stack[-1].args[-1].append(frame.render())
            stack[-1].nameable = False
        else:
            out.append(frame.render())

    for token in _TOKEN.split(text):
        if token in ("{{", "[["):
            stack.append(_Frame(token))
            templates += token == "{{"
        elif token == "}}" and templates:
            strays = []  # links left open in the template
            while stack[-1].opener == "[[":
                strays.append(stack.pop().source())
            if strays:
                emit("".join(reversed(strays)))
            frame = stack.pop()
            templates -= 1
            close(frame)
        elif token == "]]":
            if stack and stack[-1].opener == "[[":
                close(stack.pop())
        elif token == "|" and stack:
            stack[-1].pipe()
        elif token == "=" and stack:
            stack[-1].equals()
        elif token:
            emit(token)
    return "".join(out) + "".join(frame.source() for frame in stack)


def clean_wikitext(text: str) -> str:
    """Reduce a wikitext fragment to readable plain text.

    Strips HTML comments and ``<ref>`` blocks, resolves wikilinks to their
    display form, renders label/gloss templates to parentheticals, drops the
    remaining templates and apostrophe markup, and collapses whitespace. The
    run time grows linearly with the input.
    """
    if not text:
        return ""
    text = _ANGLE_LINK.sub(r"\1", _drop_comments_and_refs(text))
    text = _resolve_markup(text)
    text = _EXTLINK.sub(lambda m: m.group(1).lstrip(), text)
    text = _BOLD_ITALIC.sub("", text)
    text = _HTML_TAG.sub("", text)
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
