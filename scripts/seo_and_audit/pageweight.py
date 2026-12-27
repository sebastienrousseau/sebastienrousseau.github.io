#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Measure gzipped article + stylesheet weight and JSON-LD block count (P1.24 / WP-S2.5)."""

from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path
from typing import NamedTuple

DATED_DIR_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
STYLESHEET_RE = re.compile(
    r'<link\b[^>]*rel=["\']?stylesheet["\']?[^>]*href=["\']([^"\']+)["\']'
    r'|<link\b[^>]*href=["\']([^"\']+)["\'][^>]*rel=["\']?stylesheet["\']?',
    re.IGNORECASE,
)
JSONLD_BLOCK_RE = re.compile(
    r'<script\b[^>]*type=["\']?application/ld\+json["\']?[^>]*>', re.IGNORECASE
)
_REFRESH_RE = re.compile(r'http-equiv=["\']?refresh["\']?', re.IGNORECASE)


class ArticleWeight(NamedTuple):
    article: str
    html_gzip_kb: float
    css_gzip_kb: float
    total_gzip_kb: float
    jsonld_blocks: int


def _gzip_len(data: bytes, cache: dict[Path, int] | None = None, key: Path | None = None) -> int:
    if cache is not None and key is not None and key in cache:
        return cache[key]
    size = len(gzip.compress(data, compresslevel=9))
    if cache is not None and key is not None:
        cache[key] = size
    return size


def _is_redirect_stub(page: Path) -> bool:
    head = page.read_bytes()[:2048].decode("utf-8", errors="ignore")
    return bool(_REFRESH_RE.search(head))


def _article_paths(public_dir: Path, sample_limit: int) -> list[Path]:
    found = [
        d / "index.html"
        for d in sorted(public_dir.iterdir())
        if d.is_dir()
        and DATED_DIR_RE.match(d.name)
        and (d / "index.html").is_file()
        and not _is_redirect_stub(d / "index.html")
    ]
    return found[:sample_limit] if sample_limit > 0 else found


def measure_article(page: Path, public_dir: Path, css_cache: dict[Path, int]) -> ArticleWeight:
    raw_bytes = page.read_bytes()
    html_gz = _gzip_len(raw_bytes)
    text = raw_bytes.decode("utf-8", errors="ignore")
    css_gz = 0
    seen_css: set[str] = set()
    for m in STYLESHEET_RE.finditer(text):
        href = (m.group(1) or m.group(2) or "").strip()
        if not href.startswith("/") or href in seen_css:
            continue
        seen_css.add(href)
        css_file = public_dir / href.lstrip("/")
        if css_file.is_file():
            css_gz += _gzip_len(css_file.read_bytes(), css_cache, css_file)
    return ArticleWeight(
        article=page.relative_to(public_dir).as_posix(),
        html_gzip_kb=round(html_gz / 1024.0, 2),
        css_gzip_kb=round(css_gz / 1024.0, 2),
        total_gzip_kb=round((html_gz + css_gz) / 1024.0, 2),
        jsonld_blocks=len(JSONLD_BLOCK_RE.findall(text)),
    )


def _p95_kb(rows: list[ArticleWeight]) -> float:
    if not rows:
        return 0.0
    ordered = sorted(r.total_gzip_kb for r in rows)
    idx = min(len(ordered) - 1, int(len(ordered) * 0.95))
    return ordered[idx]


def _budget_problems(
    max_kb: float,
    p95_kb: float,
    max_jl: int,
    budget_kb: float | None,
    budget_p95_kb: float | None,
    budget_jl: int | None,
) -> list[str]:
    problems: list[str] = []
    if budget_kb is not None and max_kb > budget_kb:
        problems.append(f"max article weight {max_kb:.2f} KiB > budget {budget_kb:.2f} KiB")
    if budget_p95_kb is not None and p95_kb > budget_p95_kb:
        problems.append(f"p95 article weight {p95_kb:.2f} KiB > budget {budget_p95_kb:.2f} KiB")
    if budget_jl is not None and max_jl > budget_jl:
        problems.append(f"max JSON-LD blocks {max_jl} > budget {budget_jl}")
    return problems


def _emit_report(rows: list[ArticleWeight], as_json: bool) -> tuple[float, float, int]:
    max_kb = max((r.total_gzip_kb for r in rows), default=0.0)
    p95_kb = _p95_kb(rows)
    max_jl = max((r.jsonld_blocks for r in rows), default=0)
    if as_json:
        report = {
            "articles_checked": len(rows),
            "p95_total_gzip_kb": p95_kb,
            "max_total_gzip_kb": max_kb,
            "max_jsonld_blocks": max_jl,
            "samples": [r._asdict() for r in rows],
        }
        print(json.dumps(report, indent=2))
    else:
        print(
            f"pageweight: {len(rows)} article(s), p95 {p95_kb:.2f} KiB, "
            f"max {max_kb:.2f} KiB gzipped, max {max_jl} JSON-LD block(s)"
        )
    return max_kb, p95_kb, max_jl


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--public-dir", type=Path, default=Path("public"))
    ap.add_argument("--sample", type=int, default=20, help="number of dated EN articles to sample")
    ap.add_argument("--max-article-gzip-kb", type=float, default=None)
    ap.add_argument("--p95-article-gzip-kb", type=float, default=None)
    ap.add_argument("--max-jsonld-blocks", type=int, default=None)
    ap.add_argument("--json", action="store_true")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.public_dir.is_dir():
        print(f"pageweight: {args.public_dir} not found", file=sys.stderr)
        return 1
    articles = _article_paths(args.public_dir, args.sample)
    css_cache: dict[Path, int] = {}
    rows = [measure_article(p, args.public_dir, css_cache) for p in articles]
    max_kb, p95_kb, max_jl = _emit_report(rows, bool(args.json))
    problems = _budget_problems(
        max_kb,
        p95_kb,
        max_jl,
        args.max_article_gzip_kb,
        args.p95_article_gzip_kb,
        args.max_jsonld_blocks,
    )
    for p in problems:
        print(f"pageweight: {p}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
