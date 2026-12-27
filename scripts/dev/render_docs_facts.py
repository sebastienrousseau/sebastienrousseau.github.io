#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Derive documentation counts into project-docs/facts.json (P1.15 / WP-S5.1).

Computes repository counts from the canonical sources (pyproject.toml,
_data/seo/locale-indexing.json, _posts/, _layouts/, docs/adr/, build.sh, and
public/build-manifest.json when present) and checks documentation files for
known stale literal counts such as '1,850 pages' or '28-lang truth'.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_ACTIVE_LOCALES = ("en", "fr", "de", "es", "ja")
DATED_POST_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+\.md$")
VERSION_RE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)
BUILD_SCRIPT_RE = re.compile(r"python3 scripts/(\S+\.py)")
VALIDATION_RE = re.compile(r"python3 tests/validation/(\S+\.py)")
TOKEN_RE = re.compile(r"\{\{facts\.([a-z0-9_]+)\}\}")
STALE_LITERAL_PATTERNS = (
    re.compile(r"\b1[,.]?850\s+pages\b", re.IGNORECASE),
    re.compile(r"\b61\s+English\b"),
    re.compile(r"\b1[,.]?189\s+translations\b"),
    re.compile(r"\b1[,.]?728\s+translations\b"),
    re.compile(r"\b28-lang\b"),
    re.compile(r"\b28-language\b", re.IGNORECASE),
    re.compile(r"\b28\+\s+languages\b", re.IGNORECASE),
    re.compile(r"\b35\s+languages\b", re.IGNORECASE),
    re.compile(r"\b67%\s+across\s+`?scripts/`?", re.IGNORECASE),
    re.compile(r"\b28\s*×\s*11\s*JSON\b"),
)
GUARDED_DOCS = ("docs/architecture.md", "README.md", "ROADMAP.md")


def _read_version(root: Path) -> str:
    pyproject = root / "pyproject.toml"
    if not pyproject.is_file():
        return "0.0.0"
    found = VERSION_RE.search(pyproject.read_text(encoding="utf-8"))
    return found.group(1) if found else "0.0.0"


def _read_indexed_locales(root: Path) -> list[str]:
    cfg = root / "_data" / "seo" / "locale-indexing.json"
    if not cfg.is_file():
        return ["en"]
    data = json.loads(cfg.read_text(encoding="utf-8"))
    indexed = data.get("indexed", ["en"])
    return [str(x) for x in indexed] if isinstance(indexed, list) else ["en"]


def _count_dated_md(directory: Path) -> int:
    if not directory.is_dir():
        return 0
    return sum(1 for p in directory.iterdir() if p.is_file() and DATED_POST_RE.match(p.name))


def _count_posts(root: Path, active_locales: tuple[str, ...]) -> tuple[int, int]:
    posts_dir = root / "_posts"
    en_count = _count_dated_md(posts_dir)
    tr_count = sum(_count_dated_md(posts_dir / code) for code in active_locales if code != "en")
    return en_count, tr_count


def _read_built_pages(root: Path) -> int:
    manifest = root / "public" / "build-manifest.json"
    if not manifest.is_file():
        return 0
    data = json.loads(manifest.read_text(encoding="utf-8"))
    per_locale = data.get("page_counts_per_locale", {})
    if isinstance(per_locale, dict):
        return sum(int(v) for v in per_locale.values())
    return 0


def collect_facts(
    root: Path, active_locales: tuple[str, ...] = DEFAULT_ACTIVE_LOCALES
) -> dict[str, object]:
    en_posts, tr_posts = _count_posts(root, active_locales)
    indexed = _read_indexed_locales(root)
    layouts_dir = root / "_layouts"
    layouts = len(list(layouts_dir.glob("*.html"))) if layouts_dir.is_dir() else 0
    adr_dir = root / "docs" / "adr"
    adrs = len(list(adr_dir.glob("[0-9][0-9][0-9][0-9]-*.md"))) if adr_dir.is_dir() else 0
    build_sh = (
        (root / "build.sh").read_text(encoding="utf-8") if (root / "build.sh").is_file() else ""
    )
    scripts = len(set(BUILD_SCRIPT_RE.findall(build_sh)))
    gates = len(set(VALIDATION_RE.findall(build_sh)))
    return {
        "active_locale_codes": list(active_locales),
        "active_locales": len(active_locales),
        "adrs": adrs,
        "build_scripts": scripts,
        "built_pages": _read_built_pages(root),
        "english_posts": en_posts,
        "indexed_locale_codes": indexed,
        "indexed_locales": len(indexed),
        "layouts": layouts,
        "translated_posts": tr_posts,
        "validation_gates": gates,
        "version": _read_version(root),
    }


def render_tokens(template: str, facts: dict[str, object]) -> str:
    """Replace {{facts.<key>}} tokens in template with values from facts."""

    def _sub(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in facts:
            raise KeyError(f"unknown facts token: {key}")
        return str(facts[key])

    return TOKEN_RE.sub(_sub, template)


def check_doc_literals(root: Path) -> list[str]:
    """Return errors for stale literal counts in key repository docs."""
    problems: list[str] = []
    for rel in GUARDED_DOCS:
        doc = root / rel
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8")
        problems.extend(
            f"{rel} contains stale literal matching {pat.pattern!r}"
            for pat in STALE_LITERAL_PATTERNS
            if pat.search(text)
        )
    return problems


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--active-locales", default=",".join(DEFAULT_ACTIVE_LOCALES))
    ap.add_argument("--check", action="store_true", help="verify facts.json and docs match")
    return ap


def _check_facts(root: Path, out: Path, facts: dict[str, object]) -> int:
    problems = check_doc_literals(root)
    if not out.is_file():
        problems.append(f"missing {out}")
    else:
        existing = json.loads(out.read_text(encoding="utf-8"))
        comparable = {k: v for k, v in facts.items() if k != "built_pages"}
        existing_cmp = {k: v for k, v in existing.items() if k != "built_pages"}
        if comparable != existing_cmp:
            problems.append(f"{out} is out of date; re-run render_docs_facts.py")
    for p in problems:
        print(f"render_docs_facts: {p}", file=sys.stderr)
    return 1 if problems else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    out = args.out or (args.root / "project-docs" / "facts.json")
    locales = tuple(c.strip() for c in args.active_locales.split(",") if c.strip())
    facts = collect_facts(args.root, locales)
    if args.check:
        return _check_facts(args.root, out, facts)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(facts, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
