#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Replace every em dash (U+2014) with the punctuation the house style uses.

The horizontal bar (U+2015), the dash Japanese writes, is treated the same.

The writing standard forbids the em dash; it asks for commas, colons or
parentheses. Which one depends on the dash's role, so each dash is read in
context:

* a pair around an aside ("A \u2014 B \u2014 C") becomes commas, or parentheses
  when the aside already holds a comma;
* a single dash introducing what follows becomes a colon (`` :`` in French),
  or a comma when its sentence already has a colon;
* a title suffix ("\u2014 Sebastien Rousseau") becomes the site's `` \u00b7 ``;
* Chinese and Japanese text gets full-width colons and parentheses;
* a number range becomes an en dash, an empty table cell a hyphen, a dash
  before a parenthesis a space, and a leading or dangling dash is dropped.

In source code a dash that is a whole string literal or sits in a regex
character class is code matching the character: it is left for a person.
A YAML file or front matter that a colon would break gets commas instead.

    python3 scripts/editorial/strip_em_dashes.py [--check] PATH...

``--check`` changes nothing and exits 1 if any file still holds an em dash.
Its HTML entity forms (named, decimal and hex) count as em dashes.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# U+2015 (horizontal bar) is the dash Japanese writes, usually doubled.
DASH_RE = re.compile(
    r"[ \t]*(?:[\u2014\u2015]{1,2}|&(?:mdash|horbar|#8212|#8213|#x2014|#x2015);)[ \t]*"
)
_BRAND_END_RE = re.compile(r"Sebastien Rousseau[ \t]*$")
_LEADER_RE = re.compile(r"[ \t]*(?://+|\*+|--|;+)?[ \t]*")
_OPEN_TAG_RE = re.compile(r"<[A-Za-z][^<>]*>$")
_CJK_RE = re.compile(r"[\u3000-\u30ff\u3400-\u9fff\uf900-\ufaff\uff00-\uffef]")
_BRAND_RE = re.compile(r"(?:Sebastien Rousseau|sebastienrousseau\\?\.com)")
_TERMINATORS = ".!?;\u3002\uff01\uff1f\n"
_CLOSERS = "\"'\u201d\u00bb)]}"
_PUNCT = ",.;:!?\u3001\u3002\uff0c"
_OPENERS = "([\"'\u201c\u00ab"
_MARKERS_RE = re.compile(r"(?:^|\n)[ \t]*(?:(?:[>#*+-]+|\d+\.)[ \t]*)*$")
_ARABIC_COMMA = {"ar", "fa", "ur"}
# A line that starts something new: a blank line, a list, quote, heading or
# table row, a data key or a quoted string.
_BREAK_RE = re.compile(r"[ \t]*(?:$|[-*+>#|\"']|\d+\.|[\w.-]+[ \t]*:(?:\s|$))")
_COMMENT_RE = re.compile(r"[ \t]*(?://|#|\*(?!/)|--)[ \t]*\w")
_JSON_ESCAPE_RE = re.compile(r"\\u201[45]", re.IGNORECASE)
_FENCE_RE = re.compile(r"^([ \t]*)(`{3,}|~{3,}).*?^\1\2[ \t]*$", re.M | re.S)
_STRING_EDGE_RE = re.compile(r'"\s*[,:]\s*"')
_KEY_RE = re.compile(
    r"""^[ \t]*(?:-[ \t]+)?["']?[a-z_][\w.-]*["']?[ \t]*:[ \t]|"[\w.-]+"[ \t]*:[ \t]*""", re.M
)
_PLAIN_YAML_RE = re.compile(r"[ \t]*(?:-[ \t]+)?[a-z_][\w.-]*:[ \t]+[^\s\"'|>\[{]")
_CODE_SUFFIXES = {".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".rs", ".css", ".styl"}
_YAML_SUFFIXES = {".yml", ".yaml"}
_LANG_RE = re.compile(r"(?:^|/)(?:_posts|i18n)/([a-z]{2}(?:-[a-z]+)?)/")
_LINE_MARKS = {",", ":", "\u060c", ")", "\u00b7", "\uff1a", "\uff09", "\uff0c"}
_CJK_LANGS = {"ja", "zh-hans", "zh-hant"}
_WORD_RE = re.compile(r"[^\W\d_]+")
# Words that join a clause on, after which a dash reads as a comma.
_LINKS = {
    "": {
        "which",
        "who",
        "whose",
        "where",
        "when",
        "while",
        "and",
        "but",
        "or",
        "nor",
        "so",
        "yet",
        "not",
        "with",
        "without",
        "including",
        "plus",
        "then",
        "though",
        "although",
        "because",
        "unless",
        "until",
        "as",
        "if",
    },
    "fr": {
        "qui",
        "que",
        "dont",
        "o\u00f9",
        "et",
        "mais",
        "ou",
        "donc",
        "car",
        "ni",
        "sans",
        "avec",
        "notamment",
        "puis",
        "pas",
        "si",
        "comme",
        "lorsque",
        "quand",
        "tandis",
    },
    "de": {
        "und",
        "aber",
        "oder",
        "denn",
        "doch",
        "sondern",
        "die",
        "der",
        "das",
        "welche",
        "welcher",
        "ohne",
        "mit",
        "nicht",
        "wenn",
        "weil",
        "als",
        "sowie",
    },
    "es": {
        "y",
        "e",
        "pero",
        "o",
        "u",
        "que",
        "cual",
        "donde",
        "cuando",
        "sin",
        "con",
        "no",
        "ni",
        "si",
        "como",
        "aunque",
        "porque",
        "mientras",
        "incluido",
        "incluida",
    },
}


@dataclass
class Doc:
    """The text being rewritten and how: its locale, whether it is source
    code, and whether a single dash may become a colon."""

    text: str
    lang: str = ""
    code: bool = False
    colons: bool = True
    fences: list[tuple[int, int]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.fences = [m.span() for m in _FENCE_RE.finditer(self.text)]

    def fenced(self, pos: int) -> bool:
        """True inside a fenced code block (a diagram, a shell session)."""
        return any(a <= pos < b for a, b in self.fences)


@dataclass
class Role:
    """A dash's part in its sentence: an aside's opening or closing, or alone."""

    kind: str  # "open", "close" or "single"
    paren: bool = False


def lang_of(path: str) -> str:
    """The locale a repository path belongs to, or '' for English and code."""
    m = _LANG_RE.search(path.replace("\\", "/"))
    return m.group(1) if m else ""


def is_code(path: str) -> bool:
    """True for a source file, whose dash-only literals are left for a person."""
    return Path(path).suffix in _CODE_SUFFIXES


def _neighbours(text: str, m: re.Match[str]) -> tuple[str, str]:
    before = text[: m.start()].rstrip(" \t")
    after = text[m.end() :].lstrip(" \t")
    return before[-1:] if before else "", after[:1]


def _pairs(doc: Doc, matches: list[re.Match[str]]) -> list[Role]:
    roles = [Role("single") for _ in matches]
    i = 0
    while i + 1 < len(matches):
        between = doc.text[matches[i].end() : matches[i + 1].start()]
        fenced = doc.fenced(matches[i].start())
        if _is_aside(between, doc.code) and not (fenced and "\n" in between):
            # A bracket in a fenced block could change a diagram's syntax.
            paren = not fenced and ("," in between or "\uff0c" in between)
            roles[i], roles[i + 1] = Role("open", paren), Role("close", paren)
            i += 2
        else:
            i += 1
    return roles


def _is_aside(between: str, code: bool = False) -> bool:
    """True when the text between two dashes can be one aside: short, in
    one sentence, and across no break. A wrapped line continues the
    sentence; in code only a comment's next line does."""
    if not between.strip() or len(between) > 200:
        return False
    if any(c in between for c in _TERMINATORS.replace("\n", "") + "|"):
        return False
    for line in between.split("\n")[1:]:
        if not _COMMENT_RE.match(line) if code else _BREAK_RE.match(line):
            return False
    return not _STRING_EDGE_RE.search(between)


def _sentence_has_colon(text: str, start: int) -> bool:
    head = text[:start]
    cut = max(head.rfind(c) for c in _TERMINATORS)
    clause = _KEY_RE.sub("", head[cut + 1 :].replace("://", ""))
    return ":" in clause or "\uff1a" in clause


def _plain_yaml(text: str, start: int) -> bool:
    """True inside an unquoted YAML value, where ``: `` would start a key."""
    return bool(_PLAIN_YAML_RE.match(text, text.rfind("\n", 0, start) + 1))


def _comma(lang: str) -> str:
    return "\u060c" if lang in _ARABIC_COMMA else ","


def _special(doc: Doc, m: re.Match[str]) -> str | None:
    """The replacement for a dash whose job its neighbours make plain."""
    text = doc.text
    prev, nxt = _neighbours(text, m)
    token = m.group(0)
    if prev.isdigit() and nxt.isdigit() and token.strip() == token:
        return "\u2013"
    if (prev, nxt) in {("|", "|"), (">", "<")}:
        return DASH_RE.sub(lambda t: t.group(0).replace(t.group(0).strip(), "-"), token)
    if _BRAND_RE.match(text, m.end()) or _BRAND_END_RE.search(text, 0, m.start()):
        return " \u00b7 "
    if nxt == "(" and not doc.code:
        return " "
    if _dangles(text, m, nxt):
        return ""
    return None


def _dangles(text: str, m: re.Match[str], nxt: str) -> bool:
    """True for a dash with nothing after it in its phrase: at the end of
    the text, before a bracket, or hard against a closing quote or tag."""
    if nxt == "" or nxt in ")]}\u00bb\u201d":
        return True
    tight = not m.group(0)[-1].isspace()
    return tight and (nxt in _CLOSERS or text.startswith("</", m.end()))


def _cjk(role: Role) -> str:
    return {"open": "\uff08", "close": "\uff09"}.get(role.kind, "\uff1a")


def _links(doc: Doc, m: re.Match[str]) -> bool:
    """True when the next word joins on (``which``, ``and``, ``plus``):
    a colon there would read wrong, a comma reads right."""
    word = _WORD_RE.match(doc.text, m.end())
    return word is not None and word.group(0).lower() in _LINKS.get(doc.lang, set())


def _single(doc: Doc, m: re.Match[str], space: str) -> str:
    text = doc.text
    if not doc.colons or _links(doc, m) or _plain_yaml(text, m.start()):
        return _comma(doc.lang) + space
    if _sentence_has_colon(text, m.start()):
        return _comma(doc.lang) + space
    return (" :" if doc.lang == "fr" else ":") + space


def _prose(doc: Doc, m: re.Match[str], role: Role) -> str:
    _, nxt = _neighbours(doc.text, m)
    space = "" if not nxt or nxt in _PUNCT + "\n" else " "
    if role.kind == "open":
        return " (" if role.paren else _comma(doc.lang) + " "
    if role.kind == "close":
        mark = ")" if role.paren else ("" if nxt in _PUNCT else _comma(doc.lang))
        return mark + space
    if nxt in _PUNCT:
        return ""
    return _single(doc, m, space)


def _replacement(doc: Doc, m: re.Match[str], role: Role) -> str:
    special = _special(doc, m)
    if special is not None:
        return special
    prev, nxt = _neighbours(doc.text, m)
    if doc.lang in _CJK_LANGS or _CJK_RE.match(prev) or _CJK_RE.match(nxt):
        return _cjk(role)
    tight = not m.group(0)[0].isspace()
    if _leads(doc.text, m, prev, tight):
        return _lead(doc.text, m)
    return _prose(doc, m, role)


def _leads(text: str, m: re.Match[str], prev: str, tight: bool) -> bool:
    """True for a dash that opens its phrase: after nothing, an opening
    quote, bracket or tag, a comma-like mark, or at a line's start."""
    if not prev or prev in ",;:(" or (tight and prev in _OPENERS):
        return True
    return (tight and bool(_OPEN_TAG_RE.search(text, 0, m.start()))) or _opens_line(text, m)


def _opens_line(text: str, m: re.Match[str]) -> bool:
    """True for a dash after only list, quote or heading markers, or one
    opening a paragraph (a dash continuing a wrapped line is prose)."""
    head = text[: m.start()]
    line = head[head.rfind("\n") + 1 :]
    if line.strip():
        return bool(_MARKERS_RE.search(line))
    before = head[: head.rfind("\n")].rstrip(" \t")
    return not before.strip() or before.endswith("\n")


def _lead(text: str, m: re.Match[str]) -> str:
    """A dash after an opener or at a paragraph's start: drop it."""
    prev, _ = _neighbours(text, m)
    if prev and prev in ",;:":
        return " "
    return _indent(m) if prev else ""


def _indent(m: re.Match[str]) -> str:
    token = m.group(0)
    return token[: len(token) - len(token.lstrip(" \t"))]


def code_literal(text: str, m: re.Match[str]) -> bool:
    """True for a dash that is the whole of a string literal or sits in a
    regex character class: code that matches the character."""
    start, end = m.start(), m.end()
    if start > 0 and end < len(text) and text[start - 1] in "\"'`" and text[end] == text[start - 1]:
        return True
    line = text[text.rfind("\n", 0, start) + 1 : start]
    return m.group(0).strip() == m.group(0) and line.rfind("[") > line.rfind("]")


def rewrite(doc: Doc) -> str:
    """``doc.text`` with every em dash replaced (see the module docstring)."""
    text = doc.text
    matches = [m for m in DASH_RE.finditer(text) if not (doc.code and code_literal(text, m))]
    roles = _pairs(doc, matches)
    out, pos = [], 0
    for m, role in zip(matches, roles, strict=True):
        out.append(text[pos : m.start()])
        out.append(_place(out, text, m, _replacement(doc, m, role)))
        pos = m.end()
    out.append(text[pos:])
    return "".join(out)


def replace_dashes(text: str, lang: str = "", code: bool = False) -> str:
    """``text`` with every em dash replaced; see :func:`rewrite`."""
    return rewrite(Doc(text, lang, code))


def _place(out: list[str], text: str, m: re.Match[str], rep: str) -> str:
    """Punctuation that would open a line, after nothing but indentation or a
    comment marker, goes to the end of the line before it instead."""
    mark = rep.strip()
    line = text[text.rfind("\n", 0, m.start()) + 1 : m.start()]
    cut = out[-1].rfind("\n")
    if mark not in _LINE_MARKS or cut < 0 or not _LEADER_RE.fullmatch(line):
        return rep
    before = out[-1][:cut].rstrip(" \t")
    if not before.strip():
        return _indent(m)  # the line before ends in a mark already
    sep = " " if mark == "\u00b7" else ""
    out[-1] = before + sep + mark + out[-1][cut:]
    return " " if line.strip() else _indent(m)


def count(text: str) -> int:
    """How many em dashes ``text`` holds, entities included."""
    return len(DASH_RE.findall(text))


def count_in(path: Path, text: str) -> int:
    """How many em dashes a file holds; in JSON a ``\\u2014`` escape is data
    and counts too (in code it is how code matches the character)."""
    escaped = len(_JSON_ESCAPE_RE.findall(text)) if path.suffix == ".json" else 0
    return count(text) + escaped


def structured(path: Path, text: str) -> object:
    """The data a YAML or JSON file, or a page's front matter, parses to;
    None for other text. Raises when it does not parse."""
    if path.suffix == ".json":
        return json.loads(text)
    if path.suffix in _YAML_SUFFIXES:
        return list(yaml.safe_load_all(text))
    if text.startswith("---\n"):
        return yaml.safe_load(text[4 : text.find("\n---", 4)])
    return None


def _parses(path: Path, text: str) -> bool:
    try:
        structured(path, text)
    except (ValueError, yaml.YAMLError):
        return False
    return True


def _patch_pair(pair: list[str], lang: str) -> list[str]:
    pattern, *rest = pair
    return [rewrite(Doc(pattern)), *(rewrite(Doc(v, lang)) for v in rest)]


def _dump(data: object, like: str) -> str:
    """``data`` as JSON in the layout of ``like``: its indent, its line end,
    and escapes if it is pure ASCII."""
    indent = len(like[2:]) - len(like[2:].lstrip(" "))
    end = "\n" if like.endswith("\n") else ""
    return json.dumps(data, indent=indent or None, ensure_ascii=like.isascii()) + end


def _walk(value: object, lang: str) -> object:
    if isinstance(value, str):
        return rewrite(Doc(value, lang))
    if isinstance(value, list):
        return [_walk(v, lang) for v in value]
    if isinstance(value, dict):
        return {k: _walk(v, lang) for k, v in value.items()}
    return value


def fix_json(text: str, lang: str) -> str | None:
    """A JSON file whose dashes may be ``\\u2014`` escapes: its strings are
    rewritten through the parser. Only a file that round-trips byte for
    byte is touched, so no other formatting changes; None otherwise."""
    data = json.loads(text)
    if _dump(data, text) != text:
        return None
    return _dump(_walk(data, lang), text)


def fix_patches(text: str, lang: str) -> str:
    """A locale's ``*_patches.json``: each pair's pattern matches English
    output, so it is rewritten as English; its replacement as ``lang``."""
    data = json.loads(text)
    data["patches"] = [_patch_pair(pair, lang) for pair in data.get("patches", [])]
    data = {k: rewrite(Doc(v)) if isinstance(v, str) else v for k, v in data.items()}
    return _dump(data, text)


def fix_file(path: Path, text: str) -> str | None:
    """The rewritten text, or None when no rewrite keeps a parsing file
    parsing (the file is then left for a person)."""
    if path.name.endswith("_patches.json"):
        return fix_patches(text, lang_of(str(path)))
    if path.suffix == ".json" and _JSON_ESCAPE_RE.search(text):
        return fix_json(text, lang_of(str(path)))
    doc = Doc(text, lang_of(str(path)), is_code(str(path)))
    new = rewrite(doc)
    if _parses(path, new) or not _parses(path, text):
        return new
    doc.colons = False
    new = rewrite(doc)
    return new if _parses(path, new) else None


def _files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for path in paths:
        out.extend(sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path])
    return out


def _read(path: Path) -> str | None:
    try:
        return path.read_text("utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def _apply(path: Path, text: str) -> bool:
    new = fix_file(path, text)
    if new is None:
        print(f"{path}: left as is, a rewrite would not parse")
        return False
    path.write_text(new, "utf-8")
    return True


def _one(path: Path, check: bool) -> tuple[int, bool]:
    """(em dashes found, whether the file could not be fixed) for one file."""
    text = _read(path)
    found = 0 if text is None else count_in(path, text)
    if not found or text is None:
        return 0, False
    if check:
        print(f"{path}: {found} em dash(es)")
        return found, False
    return found, not _apply(path, text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true", help="report only; exit 1 if any")
    args = parser.parse_args(argv)
    results = [_one(path, args.check) for path in _files(args.paths)]
    found = sum(n for n, _ in results)
    failed = any(bad for _, bad in results)
    print(f"strip_em_dashes: {found} em dash(es) {'found' if args.check else 'replaced'}")
    return 1 if (args.check and found) or failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
