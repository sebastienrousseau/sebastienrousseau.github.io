# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Split a post into front matter and the parts a translation must keep.

Only what can be compared across languages is extracted: the shape of the
document (headings, list items, table rows, code blocks), its links, its
numbers and its prose. Code blocks and inline code are kept verbatim and
removed from the prose, because they are never translated.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_FRONT_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_FIELD_RE = re.compile(r'^([a-z_]+):\s*"?(.*?)"?\s*$', re.MULTILINE)
_FENCE_RE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_LINK_RE = re.compile(r"\]\((\S+?)(?:\s+\"[^\"]*\")?\)")
_HREF_RE = re.compile(r'href="([^"]+)"')
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_HEADING_RE = re.compile(r"^#{2,6}\s", re.MULTILINE)
_LIST_RE = re.compile(r"^\s*(?:>\s*)?(?:[-*+]|\d+\.)\s", re.MULTILINE)
_TABLE_ROW_RE = re.compile(r"^\|.*\|\s*$", re.MULTILINE)
_IMAGE_RE = re.compile(r"!\[[^\]]*\]\(|<img\b")
# Blocks compared separately or not at all: the generated lead and enrich
# blocks (summary, author card, related posts) and the English sign-off
# that starts at the divider image.
_ENRICH_RE = re.compile(r"<!-- (enrich|lead)-start -->.*?<!-- \1-end -->", re.DOTALL)
_SIGNOFF_RE = re.compile(r"^!\[divider\]\(.*\Z", re.MULTILINE | re.DOTALL)
# The review date: English keeps it after the text, a translation inside its
# enrich block (the build requires that), so it is never compared.
_REVIEWED_RE = re.compile(r'<p class="post-reviewed">.*?</p>', re.DOTALL)
_REF_DEF_RE = re.compile(r"^\[([^\]]+)\]:\s*(\S+)", re.MULTILINE)
_REF_USE_RE = re.compile(r"\]\[([^\]]+)\]")
_REF_DEF_LINE_RE = re.compile(r"^\s*\[[^\]]+\]:.*$", re.MULTILINE)
# Bibliography entries keep the cited source's own title, in its language.
_REFERENCE_ENTRY_RE = re.compile(r"^\s*[-*]\s.*\(\d{4}\)\..*$", re.MULTILINE)
# A references section, in any of the five languages, runs to the next
# heading of the same or higher level or to the end.
_REFERENCES_RE = re.compile(
    r"^##\s+(?:References|Sources|Références|Referencias|Fuentes|Quellen\w*|"
    r"Literatur\w*|参考文献|出典)\s*$.*?(?=^##\s|\Z)",
    re.MULTILINE | re.DOTALL,
)


@dataclass
class Post:
    """The comparable parts of one Markdown post."""

    front: dict[str, str]
    body: str
    code_blocks: list[str] = field(default_factory=list)
    inline_code: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    prose: str = ""
    sentences_text: str = ""

    def count(self, pattern: re.Pattern[str]) -> int:
        """Occurrences of ``pattern`` in the body outside code."""
        return len(pattern.findall(_INLINE_CODE_RE.sub("", _FENCE_RE.sub("", self.body))))

    @property
    def headings(self) -> int:
        return self.count(_HEADING_RE)

    @property
    def list_items(self) -> int:
        return self.count(_LIST_RE)

    @property
    def table_rows(self) -> int:
        return self.count(_TABLE_ROW_RE)

    @property
    def images(self) -> int:
        return self.count(_IMAGE_RE)


def front_matter(text: str) -> tuple[dict[str, str], str]:
    """``({field: value}, body)``; an empty dict when there is none."""
    m = _FRONT_RE.match(text)
    if not m:
        return {}, text
    return dict(_FIELD_RE.findall(m.group(1))), text[m.end() :]


def content(body: str) -> str:
    """The body without build furniture or the English sign-off."""
    return _SIGNOFF_RE.sub("", _ENRICH_RE.sub("", body)).rstrip()


def _links(body: str) -> list[str]:
    """Inline, HTML and used reference-style link targets."""
    defs = dict(_REF_DEF_RE.findall(body))
    used = [defs[label] for label in _REF_USE_RE.findall(body) if label in defs]
    return _LINK_RE.findall(body) + _HREF_RE.findall(body) + used


def _prose(body: str) -> str:
    """Body text with code, links' targets, HTML tags and markup removed."""
    text = _FENCE_RE.sub(" ", body)
    text = _REF_DEF_LINE_RE.sub(" ", text)
    text = _INLINE_CODE_RE.sub(" ", text)
    text = _LINK_RE.sub("]", text)
    text = _REF_USE_RE.sub("]", text)
    text = _HTML_TAG_RE.sub(" ", text)
    text = re.sub(r"[#>*_|\[\]]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse(text: str) -> Post:
    """Parse a post's text into its comparable parts."""
    front, raw = front_matter(text)
    body = _REVIEWED_RE.sub("", content(raw))
    without_code = _FENCE_RE.sub(" ", body)
    return Post(
        front=front,
        body=body,
        code_blocks=_FENCE_RE.findall(body),
        inline_code=_INLINE_CODE_RE.findall(without_code),
        links=_links(without_code),
        prose=_prose(body),
        sentences_text=_prose(_REFERENCE_ENTRY_RE.sub(" ", _REFERENCES_RE.sub(" ", body))),
    )
