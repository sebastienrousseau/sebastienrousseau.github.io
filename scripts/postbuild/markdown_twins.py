#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Emit clean Markdown twins (`index.md`) beside built English HTML pages.

For every English source post/page in `_posts/*.md` (excluding `README.md`,
utility pages, redirect stubs, and locale subdirectories `_posts/<lang>/`)
that has a built indexable HTML page in `public/`:
  1. Write `index.md` beside `index.html` with YAML front matter stripped and
     a clean `# <Title>` header (when the body does not already begin with `# `).
  2. Inject `<link rel="alternate" type="text/markdown" href="...">` into `<head>`
     idempotently.
  3. Update `public/llms.txt` (when present) with a deterministic
     `## Markdown Twins` section idempotently.
"""

from __future__ import annotations

import argparse
import html as _html
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POSTS = ROOT / "_posts"
DEFAULT_PUBLIC = ROOT / "public"
BASE_URL = "https://sebastienrousseau.com"

EXCLUDED_STEMS = frozenset({"readme", "404", "offline", "thanks"})

_HEAD_CLOSE_RE = re.compile(r"</head>", re.IGNORECASE)
_HEAD_OPEN_RE = re.compile(r"<head\b[^>]*>", re.IGNORECASE)
_LINK_TAG_RE = re.compile(r"<link\b[^>]*>", re.IGNORECASE)
_META_TAG_RE = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(r'([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))')
_TWINS_SECTION_RE = re.compile(
    r"(?:^|\n)## Markdown Twins\n[\s\S]*?(?=\n## |\Z)",
    re.MULTILINE,
)


def _parse_attrs(tag: str) -> dict[str, str]:
    return {
        m.group(1).lower(): _html.unescape(m.group(2) or m.group(3) or m.group(4) or "")
        for m in _ATTR_RE.finditer(tag)
    }


def _split_frontmatter(source_text: str) -> tuple[dict[str, Any], str]:
    lines = source_text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, source_text.lstrip("\n")
    close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close is None:
        return {}, source_text.lstrip("\n")
    raw_yaml = "".join(lines[1:close])
    try:
        parsed = yaml.safe_load(raw_yaml)
    except yaml.YAMLError:
        parsed = {}
    fm = parsed if isinstance(parsed, dict) else {}
    body = "".join(lines[close + 1 :]).lstrip("\n")
    return fm, body


def _is_source_redirect(stem: str, fm: dict[str, Any]) -> bool:
    if stem == "index":
        return False
    for key in ("permalink", "url"):
        raw = str(fm.get(key) or "").strip()
        if not raw:
            continue
        path_slug = urlparse(raw).path.strip("/").removesuffix("index.html").strip("/")
        if path_slug and path_slug != stem:
            return True
    return False


def _is_eligible_html(html_source: str) -> bool:
    head_slice = html_source[:65536]
    if not _HEAD_OPEN_RE.search(head_slice):
        return False
    for tag in _META_TAG_RE.findall(head_slice):
        attrs = _parse_attrs(tag)
        if attrs.get("http-equiv", "").lower() == "refresh":
            return False
        if (
            attrs.get("name", "").lower() == "robots"
            and "noindex" in attrs.get("content", "").lower()
        ):
            return False
    return True


def render_twin_markdown(source_text: str, fallback_slug: str = "") -> str:
    """Strip YAML front matter and ensure a clean leading `# <Title>` heading."""
    fm, body = _split_frontmatter(source_text)
    title = str(fm.get("title") or fm.get("seo_title") or fallback_slug or "Document").strip()
    trimmed = body.strip()
    if trimmed.startswith("# "):
        content = trimmed
    elif trimmed:
        content = f"# {title}\n\n{trimmed}"
    else:
        content = f"# {title}"
    return content + "\n"


def _is_markdown_alternate_link(tag: str) -> bool:
    attrs = _parse_attrs(tag)
    return (
        attrs.get("rel", "").lower() == "alternate"
        and attrs.get("type", "").lower() == "text/markdown"
    )


def inject_markdown_alternate(html_source: str, twin_url: str) -> str:
    """Idempotently inject `<link rel="alternate" type="text/markdown" ...>` in `<head>`."""
    close_m = _HEAD_CLOSE_RE.search(html_source)
    head_end = close_m.start() if close_m else len(html_source)
    head = html_source[:head_end]
    rest = html_source[head_end:]

    cleaned_head = _LINK_TAG_RE.sub(
        lambda m: "" if _is_markdown_alternate_link(m.group(0)) else m.group(0),
        head,
    )
    esc_url = _html.escape(twin_url, quote=True)
    tag = f'<link rel="alternate" type="text/markdown" href="{esc_url}">'

    if close_m:
        return cleaned_head + tag + rest
    open_m = _HEAD_OPEN_RE.search(cleaned_head)
    if open_m:
        pos = open_m.end()
        return cleaned_head[:pos] + tag + cleaned_head[pos:] + rest
    return html_source


def update_llms_txt(llms_path: Path, twins: list[tuple[str, str]]) -> bool:
    """Idempotently append or update `## Markdown Twins` in `llms.txt`."""
    if not llms_path.is_file() or not twins:
        return False
    current = llms_path.read_text(encoding="utf-8")
    sorted_twins = sorted(twins, key=lambda item: item[1])
    lines = ["## Markdown Twins", ""]
    for title, url in sorted_twins:
        lines.append(f"- [{title}]({url})")
    section = "\n".join(lines)

    stripped = _TWINS_SECTION_RE.sub("", current).rstrip()
    updated = f"{stripped}\n\n{section}\n"
    if updated == current:
        return False
    llms_path.write_text(updated, encoding="utf-8")
    return True


def _target_html_and_url(stem: str, public_dir: Path, base: str) -> tuple[Path, str]:
    if stem == "index":
        return public_dir / "index.html", f"{base}/index.md"
    return public_dir / stem / "index.html", f"{base}/{stem}/index.md"


def _write_if_changed(path: Path, content: str) -> None:
    if not path.is_file() or path.read_text(encoding="utf-8") != content:
        path.write_text(content, encoding="utf-8")


def _emit_single_twin(
    md_path: Path,
    public_dir: Path,
    base: str,
) -> tuple[str, str] | None:
    stem = md_path.stem
    if stem.lower() in EXCLUDED_STEMS:
        return None
    raw_md = md_path.read_text(encoding="utf-8")
    fm, _body = _split_frontmatter(raw_md)
    if _is_source_redirect(stem, fm):
        return None

    html_path, twin_url = _target_html_and_url(stem, public_dir, base)
    if not html_path.is_file():
        return None
    html_source = html_path.read_text(encoding="utf-8", errors="ignore")
    if not _is_eligible_html(html_source):
        return None

    _write_if_changed(html_path.with_name("index.md"), render_twin_markdown(raw_md, stem))
    _write_if_changed(html_path, inject_markdown_alternate(html_source, twin_url))

    title = str(fm.get("title") or fm.get("seo_title") or stem).strip()
    return title, twin_url


def generate_markdown_twins(
    posts_dir: Path = DEFAULT_POSTS,
    public_dir: Path = DEFAULT_PUBLIC,
    base_url: str = BASE_URL,
) -> int:
    """Emit `index.md` twins, `<head>` alternate links, and `llms.txt` index."""
    base = base_url.rstrip("/")
    emitted: list[tuple[str, str]] = []
    for md_path in sorted(posts_dir.glob("*.md")):
        pair = _emit_single_twin(md_path, public_dir, base)
        if pair is not None:
            emitted.append(pair)
    update_llms_txt(public_dir / "llms.txt", emitted)
    return len(emitted)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate English Markdown twins.")
    parser.add_argument("--posts-dir", type=Path, default=DEFAULT_POSTS)
    parser.add_argument("--public", type=Path, default=DEFAULT_PUBLIC)
    parser.add_argument("--base-url", default=BASE_URL)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.posts_dir.is_dir() or not args.public.is_dir():
        print("markdown_twins: posts-dir or public dir not found", file=sys.stderr)
        return 1
    count = generate_markdown_twins(args.posts_dir, args.public, args.base_url)
    print(f"markdown_twins: wrote {count} Markdown twin(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
