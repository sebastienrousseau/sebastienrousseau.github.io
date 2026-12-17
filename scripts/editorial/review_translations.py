#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Review every translated article against its English source.

Pairs come from ``_data/i18n/<lang>/slugs.json`` (``articles``: English
slug -> translated slug). Each pair runs the checks in
``translation_review.checks``; an English article without a translation
file is reported too. Writes a JSON report (``--json``) and a Markdown
summary (``--markdown``) and prints one line per language.

Run from the repository root:

    python3 scripts/editorial/review_translations.py --lang fr \\
        --json review.json --markdown review.md

``--strict`` exits 1 when any page fails, for use as a gate once the
review is complete.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from translation_review import checks, markdown

ROOT = Path(__file__).resolve().parents[2]
LANGS = ("fr", "de", "es", "ja")


def pairs(lang: str, root: Path = ROOT) -> list[tuple[str, Path, Path]]:
    """``[(english slug, english file, translated file), ...]`` for ``lang``."""
    slugs = json.loads((root / "_data" / "i18n" / lang / "slugs.json").read_text("utf-8"))
    out = []
    for en_slug, tr_slug in sorted(slugs.get("articles", {}).items()):
        en_file = root / "_posts" / f"{en_slug}.md"
        if en_file.is_file():
            out.append((en_slug, en_file, root / "_posts" / lang / f"{tr_slug}.md"))
    return out


def review_pair(en_file: Path, tr_file: Path, lang: str) -> list[checks.Finding]:
    """Findings for one pair; a missing translation is one failure."""
    if not tr_file.is_file():
        return [checks.Finding("missing", checks.FAIL, f"no file {tr_file.name}")]
    en = markdown.parse(en_file.read_text("utf-8"))
    tr = markdown.parse(tr_file.read_text("utf-8"))
    return checks.review(en, tr, lang)


def review_lang(lang: str, root: Path = ROOT) -> list[dict[str, object]]:
    """One record per article: slug, file, verdict, findings, prose size."""
    records = []
    for en_slug, en_file, tr_file in pairs(lang, root):
        findings = review_pair(en_file, tr_file, lang)
        verdict = "fail" if any(f.severity == checks.FAIL for f in findings) else "pass"
        records.append(
            {
                "lang": lang,
                "slug": en_slug,
                "file": str(tr_file.relative_to(root)),
                "verdict": verdict,
                "en_chars": len(markdown.parse(en_file.read_text("utf-8")).prose),
                "findings": [f.__dict__ for f in findings],
            }
        )
    return records


def summary(records: list[dict[str, object]]) -> str:
    """Markdown: per-language totals, failing checks, then failing pages."""
    lines = [
        "# Translation review",
        "",
        "| Language | Pages | Pass | Fail |",
        "|---|---:|---:|---:|",
    ]
    by_lang = Counter((r["lang"], r["verdict"]) for r in records)
    for lang in sorted({str(r["lang"]) for r in records}):
        ok, bad = by_lang[(lang, "pass")], by_lang[(lang, "fail")]
        lines.append(f"| {lang} | {ok + bad} | {ok} | {bad} |")
    checks_failed = Counter(
        (r["lang"], f["check"])
        for r in records
        for f in r["findings"]  # type: ignore[attr-defined]
        if f["severity"] == checks.FAIL
    )
    lines += ["", "## Failing checks", "", "| Language | Check | Pages |", "|---|---|---:|"]
    lines += [f"| {lang} | {name} | {n} |" for (lang, name), n in sorted(checks_failed.items())]
    return "\n".join(lines) + "\n"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lang", action="append", choices=LANGS, help="default: all four")
    parser.add_argument("--json", type=Path, help="write the full report here")
    parser.add_argument("--markdown", type=Path, help="write the summary here")
    parser.add_argument("--strict", action="store_true", help="exit 1 if any page fails")
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    return parser


def _write(records: list[dict[str, object]], json_path: Path | None, md_path: Path | None) -> None:
    if json_path:
        json_path.write_text(json.dumps(records, ensure_ascii=False, indent=1) + "\n", "utf-8")
    if md_path:
        md_path.write_text(summary(records), "utf-8")


def _print_totals(records: list[dict[str, object]], langs: tuple[str, ...]) -> None:
    for lang in langs:
        mine = [r for r in records if r["lang"] == lang]
        failed = sum(r["verdict"] == "fail" for r in mine)
        print(f"{lang}: {len(mine)} pages, {len(mine) - failed} pass, {failed} fail")


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    langs = tuple(args.lang or LANGS)
    records = [r for lang in langs for r in review_lang(lang, args.root)]
    _write(records, args.json, args.markdown)
    _print_totals(records, langs)
    return 1 if args.strict and any(r["verdict"] == "fail" for r in records) else 0


if __name__ == "__main__":
    raise SystemExit(main())
