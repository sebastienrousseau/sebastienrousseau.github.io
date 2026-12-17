# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Cut a Markdown body into translatable units and put it back together.

DeepL translates prose; it must never touch code, URLs, link targets or
Markdown syntax. Each unit of text is therefore sent as a small XML string
in which everything that must survive is a tag:

* inline code and inline HTML tags  -> ``<x i="n"/>`` (DeepL ignores ``x``)
* ``[text](url "title")``           -> ``<a i="n">text</a>``
* ``![alt](url "title")``           -> ``<m i="n">alt</m>``
* ``[text][label]``                 -> ``<r i="n">text</r>``
* ``**strong**`` and ``*em*``       -> ``<b>`` and ``<e>``

so the text inside links, alt text and emphasis is translated while the
targets stay as they were. ``restore`` reverses the mapping and raises
``SegmentError`` if DeepL dropped or invented a placeholder, so a damaged
unit is never written.

Fenced code blocks, reference definitions and blank lines pass through
untouched. Raw HTML blocks are sent with DeepL's HTML handling. Table cells
are translated one by one; the separator row is kept.
"""

from __future__ import annotations

import html
import re
from collections.abc import Callable
from dataclasses import dataclass, field

_FENCE_SPLIT_RE = re.compile(r"(^```[^\n]*\n.*?^```[^\n]*$)", re.MULTILINE | re.DOTALL)
_BLOCK_SPLIT_RE = re.compile(r"(\n{2,})")
_PREFIX_RE = re.compile(r"^(\s*(?:>\s?)*(?:#{1,6}\s+|[-*+](?:\s+|\Z)|\d+\.(?:\s+|\Z))?)(.*)$")
_STARTS_UNIT_RE = re.compile(r"^\s*(?:>|#{1,6}\s|[-*+](?:\s|$)|\d+\.(?:\s|$)|\|)")
_REF_DEF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*\S+")
_TABLE_SEP_RE = re.compile(r"^\|?\s*:?-{3,}")

_CODE_RE = re.compile(r"`[^`\n]+`")
_HTML_INLINE_RE = re.compile(r"</?[a-zA-Z][^>]*>")
_IMAGE_RE = re.compile(r"!\[([^\[\]]*)\]\(([^)\s]+)((?:\s+\"[^\"]*\")?)\)")
_LINK_RE = re.compile(r"(?<!!)\[([^\[\]]+)\]\(([^)\s]+)((?:\s+\"[^\"]*\")?)\)")
_REF_LINK_RE = re.compile(r"\[([^\[\]]+)\]\[([^\]]+)\]")
_AUTOLINK_RE = re.compile(r"<https?://[^>]+>|https?://[^\s\ue000-\ue003\])]+")
_STRONG_RE = re.compile(r"\*\*(.+?)\*\*")
_EM_RE = re.compile(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])")

_OPEN, _MID, _CLOSE, _ATOM = "", "", "", ""


_GENERIC_CLOSE = "</_>"


class SegmentError(ValueError):
    """DeepL's output lost or invented a protected placeholder."""


@dataclass
class Unit:
    """One translatable string: its XML form and what restores it."""

    prefix: str
    xml: str
    kind: str = "xml"  # or "html"
    keep: dict[str, tuple[str, ...]] = field(default_factory=dict)


@dataclass
class Document:
    """A body as a sequence of literal strings and units, in order."""

    parts: list[str | Unit] = field(default_factory=list)

    @property
    def units(self) -> list[Unit]:
        return [p for p in self.parts if isinstance(p, Unit)]


# -- Protecting one line of Markdown -------------------------------------------


class _Protector:
    def __init__(self) -> None:
        self.keep: dict[str, tuple[str, ...]] = {}

    def _store(self, kind: str, *values: str) -> str:
        key = str(len(self.keep))
        self.keep[key] = (kind, *values)
        return key

    def atom(self, m: re.Match[str]) -> str:
        return f"{_ATOM}{self._store('x', m.group(0))}{_ATOM}"

    def wrap(self, kind: str) -> Callable[[re.Match[str]], str]:
        def repl(m: re.Match[str]) -> str:
            key = self._store(kind, *m.groups()[1:])
            return f"{_OPEN}{kind}{_MID}{key}{_MID}{m.group(1)}{_CLOSE}"

        return repl


def protect(text: str) -> Unit:
    """The XML form of one line of Markdown prose."""
    p = _Protector()
    text = _CODE_RE.sub(p.atom, text)
    text = _IMAGE_RE.sub(p.wrap("m"), text)
    text = _LINK_RE.sub(p.wrap("a"), text)
    text = _REF_LINK_RE.sub(p.wrap("r"), text)
    text = _AUTOLINK_RE.sub(p.atom, text)
    text = _HTML_INLINE_RE.sub(p.atom, text)
    text = html.escape(text, quote=False)
    text = _STRONG_RE.sub(r"<b>\1</b>", text)
    text = _EM_RE.sub(r"<e>\1</e>", text)
    text = re.sub(f"{_ATOM}(\\d+){_ATOM}", r'<x i="\1"/>', text)
    text = re.sub(f"{_OPEN}([amr]){_MID}(\\d+){_MID}", r'<\1 i="\2">', text)
    text = re.sub(f"{_CLOSE}", "</_>", text)
    return Unit(prefix="", xml=_close_tags(text), keep=p.keep)


def _close_tags(text: str) -> str:
    """Name each generic close ``</_>`` after the tag it closes."""
    out, stack = [], []
    for piece in re.split(r"(<[amr] i=\"\d+\">|</_>)", text):
        if re.fullmatch(r"<[amr] i=\"\d+\">", piece):
            stack.append(piece[1])
        elif piece == _GENERIC_CLOSE:
            piece = f"</{stack.pop()}>"
        out.append(piece)
    return "".join(out)


# -- Restoring ------------------------------------------------------------------

_TAG_RE = re.compile(r'<([amr]) i="(\d+)">(.*?)</\1>', re.DOTALL)
_ATOM_TAG_RE = re.compile(r'<x i="(\d+)"\s*/>')


_SENTINEL = "\ue004"
_SENTINEL_RE = re.compile(f"{_SENTINEL}(\\d+){_SENTINEL}")


def _ref(key: str) -> str:
    return f"{_SENTINEL}{key}{_SENTINEL}"


def _render(kind: str, key: str, inner: str, keep: dict[str, tuple[str, ...]]) -> str:
    stored = keep.get(key)
    if not stored or stored[0] != kind:
        raise SegmentError(f"unknown placeholder {kind}{key}")
    if kind == "a":
        return f"[{inner}]({_ref(key)})"
    if kind == "m":
        return f"![{inner}]({_ref(key)})"
    return f"[{inner}][{_ref(key)}]"


def _original(key: str, keep: dict[str, tuple[str, ...]]) -> str:
    """What a sentinel stands for: the code or HTML, the URL and title, or the label."""
    stored = keep[key]
    return stored[1] + (stored[2] if stored[0] in "am" else "")


def dedupe(xml: str) -> str:
    """Keep the first of each placeholder DeepL repeated; unwrap the copies.

    DeepL sometimes splits a linked phrase in two and repeats its tag. The
    copy keeps its text but loses the link, so nothing is invented."""
    seen: set[str] = set()

    def pair(m: re.Match[str]) -> str:
        if m[2] in seen:
            return m[3]
        seen.add(m[2])
        return m[0]

    def atom(m: re.Match[str]) -> str:
        if m[1] in seen:
            return ""
        seen.add(m[1])
        return m[0]

    return _ATOM_TAG_RE.sub(atom, _TAG_RE.sub(pair, xml))


def restore(xml: str, unit: Unit) -> str:
    """Markdown from DeepL's XML for ``unit``; checks every placeholder.

    Protected originals go back in last, after the translated text is
    unescaped, so code such as ``&lt;h1&gt;`` keeps its entities."""
    wanted = sorted(unit.keep)
    xml = dedupe(xml)
    found = sorted(re.findall(r'i="(\d+)"', xml))
    if found != wanted:
        raise SegmentError(f"placeholders {found} != {wanted}")
    text = xml
    while _TAG_RE.search(text):
        text = _TAG_RE.sub(lambda m: _render(m[1], m[2], m[3], unit.keep), text)
    text = _ATOM_TAG_RE.sub(lambda m: _ref(m[1]), text)
    text = re.sub(r"<b>(.*?)</b>", r"**\1**", text, flags=re.DOTALL)
    text = re.sub(r"<e>(.*?)</e>", r"*\1*", text, flags=re.DOTALL)
    if re.search(r"</?[abemrx]\b", text):
        raise SegmentError(f"stray tag in {text[:80]!r}")
    text = html.unescape(text)
    return unit.prefix + _SENTINEL_RE.sub(lambda m: _original(m[1], unit.keep), text)


# -- Cutting a body into units ------------------------------------------------------


def _line_unit(line: str) -> str | Unit:
    prefix, rest = _PREFIX_RE.findall(line)[0]  # the pattern matches any line
    if not rest.strip():
        return line
    unit = protect(rest)
    unit.prefix = prefix
    return unit


def _table(block: str) -> list[str | Unit]:
    parts: list[str | Unit] = []
    for i, line in enumerate(block.split("\n")):
        if i:
            parts.append("\n")
        if _TABLE_SEP_RE.match(line):
            parts.append(line)
            continue
        for j, cell in enumerate(line.split("|")):
            if j:
                parts.append("|")
            parts.extend(_cell(cell))
    return parts


def _cell(cell: str) -> list[str | Unit]:
    if not cell.strip():
        return [cell]
    unit = protect(cell.strip())
    unit.prefix = cell[: len(cell) - len(cell.lstrip())]
    trail = cell[len(cell.rstrip()) :]
    return [unit, trail] if trail else [unit]


def _lines(block: str) -> list[str]:
    """Join soft-wrapped continuation lines onto the line they continue."""
    lines: list[str] = []
    for line in block.split("\n"):
        if lines and line.strip() and not _STARTS_UNIT_RE.match(line):
            lines[-1] = f"{lines[-1].rstrip()} {line.strip()}"
        else:
            lines.append(line)
    return lines


def _block(block: str) -> list[str | Unit]:
    if not block.strip() or all(_REF_DEF_RE.match(x) for x in block.split("\n") if x):
        return [block]
    if block.lstrip().startswith("<"):
        return [Unit(prefix="", xml=block, kind="html")]
    if block.lstrip().startswith("|"):
        return _table(block)
    parts: list[str | Unit] = []
    for i, line in enumerate(_lines(block)):
        if i:
            parts.append("\n")
        parts.append(_line_unit(line))
    return parts


def split(body: str) -> Document:
    """Cut ``body`` into literal parts and translatable units."""
    doc = Document()
    for chunk in _FENCE_SPLIT_RE.split(body):
        if chunk.startswith("```"):
            doc.parts.append(chunk)
            continue
        for block in _BLOCK_SPLIT_RE.split(chunk):
            doc.parts.extend([block] if not block.strip() else _block(block))
    return doc


def source(unit: Unit) -> str:
    """The unit's original Markdown, for when no translation can be restored."""
    return restore(unit.xml, unit) if unit.kind == "xml" else unit.prefix + unit.xml


def join(
    doc: Document,
    translated: list[str],
    retry: Callable[[Unit], str] | None = None,
    failed: list[Unit] | None = None,
) -> str:
    """The body with each unit replaced by its translation, in order.

    A unit whose translation cannot be restored is sent once more through
    ``retry``; if that fails too it keeps its English and is appended to
    ``failed``, so one bad sentence never costs the whole page."""
    it = iter(translated)
    out = []
    for part in doc.parts:
        if not isinstance(part, Unit):
            out.append(part)
            continue
        out.append(_settle(part, next(it), retry, failed))
    return "".join(out)


def _settle(
    unit: Unit,
    text: str,
    retry: Callable[[Unit], str] | None,
    failed: list[Unit] | None,
) -> str:
    if unit.kind == "html":
        return unit.prefix + text
    try:
        return restore(text, unit)
    except SegmentError:
        pass
    if retry:
        try:
            return restore(retry(unit), unit)
        except SegmentError:
            pass
    if failed is None:
        raise SegmentError(f"cannot restore {unit.xml[:80]!r}")
    failed.append(unit)
    return source(unit)
