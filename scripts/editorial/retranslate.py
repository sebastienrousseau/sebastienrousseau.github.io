#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Retranslate the body of chosen articles from English with DeepL.

The translated file keeps its own front matter and its summary block
(``lead``), which are reviewed separately; only the body is replaced.
Code, URLs, link targets and Markdown syntax never reach DeepL as text
(see ``deepl/segments.py``). The locale's glossary
(``_data/i18n/<lang>/glossary.tsv``) is applied to every request.

    python3 scripts/editorial/retranslate.py --lang fr --slug <en-slug> --dry-run
    python3 scripts/editorial/retranslate.py --lang fr --slug <en-slug>

``--dry-run`` only counts the characters DeepL would bill. A real run
stops before sending anything if the pages would exceed ``--max-chars``
or the characters left on the account.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

import _lang_registry
import review_translations as rt
from deepl import client as dc
from deepl import segments
from translation_review import markdown

ROOT = rt.ROOT
_FRONT_RE = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.DOTALL)
_LEAD_RE = re.compile(r"<!-- lead-start(?::[^>]*)? -->.*?<!-- lead-end -->", re.DOTALL)
_ENRICH_RE = re.compile(r"<!-- enrich-start -->.*?<!-- enrich-end -->", re.DOTALL)
# House typography per locale, applied to DeepL's text (never to code,
# which is restored afterwards): the French corpus uses straight quotes.
TYPOGRAPHY = {"fr": str.maketrans({"\u2019": "'"})}
# A hand-written English lead is part of the body, so it is translated and
# replaces the translation's own lead (see ``post_enrich.LEAD_MANUAL_MARKER``).
MANUAL_LEAD = "<!-- lead-start: manual -->"
# Article furniture whose accessible name DeepL cannot see (an attribute):
# set from the locale's labels.json, as tests/validation/test_i18n_labels.py
# requires.
_FURNITURE_RE = re.compile(
    r'(<(?:aside|section) class="(?:post-lead|author-card)" aria-label=")(Article summary|About the author)"'
)


@dataclass
class Job:
    slug: str
    target: Path
    doc: segments.Document
    head: str
    tail: str = ""

    @property
    def chars(self) -> int:
        return sum(len(u.xml) for u in self.doc.units)


def plan(lang: str, slugs: list[str], root: Path = ROOT) -> list[Job]:
    """One job per English slug that has a translated file to replace."""
    by_slug = {en: (en_file, tr_file) for en, en_file, tr_file in rt.pairs(lang, root)}
    jobs = []
    for slug in slugs:
        if slug not in by_slug or not by_slug[slug][1].is_file():
            raise SystemExit(f"no {lang} translation file for {slug}")
        en_file, tr_file = by_slug[slug]
        _, body = markdown.front_matter(en_file.read_text("utf-8"))
        body = markdown.content(body)
        head = _head(tr_file, keep_lead=MANUAL_LEAD not in body)
        jobs.append(Job(slug, tr_file, segments.split(body), head, _tail(tr_file)))
    return jobs


def _head(tr_file: Path, *, keep_lead: bool = True) -> str:
    """The translated file's front matter, and its summary block unless the
    English body brings its own."""
    text = tr_file.read_text("utf-8")
    front = _FRONT_RE.match(text)
    head = front.group(0) if front else ""
    lead = _LEAD_RE.search(text) if keep_lead else None
    return head + ("\n" + lead.group(0) + "\n" if lead else "")


def _tail(tr_file: Path) -> str:
    """The translation's own closing furniture (author card, review date)."""
    enrich = _ENRICH_RE.search(tr_file.read_text("utf-8"))
    return "\n" + enrich.group(0) + "\n" if enrich else ""


def localise_furniture(text: str, lang: str) -> str:
    """Give the summary and author asides their locale's accessible names."""
    labels = _lang_registry.load_labels(lang)
    return _FURNITURE_RE.sub(lambda m: f'{m[1]}{labels.get(m[2], m[2])}"', text)


def translate(job: Job, api: dc.Client, lang: str, glossary: str) -> tuple[str, int]:
    """The new file text for ``job`` and how many units kept their English."""
    units = job.doc.units
    texts: list[str] = [""] * len(units)
    table = TYPOGRAPHY.get(lang, {})
    for html in (False, True):
        idx = [i for i, u in enumerate(units) if (u.kind == "html") == html]
        done = api.translate([units[i].xml for i in idx], lang, html=html, glossary=glossary)
        for i, text in zip(idx, done, strict=True):
            texts[i] = text.translate(table)

    def retry(unit: segments.Unit) -> str:
        return api.translate([unit.xml], lang, html=False, glossary=glossary)[0].translate(table)

    failed: list[segments.Unit] = []
    body = localise_furniture(segments.join(job.doc, texts, retry, failed), lang)
    return job.head + "\n" + body.strip() + "\n" + job.tail, len(failed)


def _budget(jobs: list[Job], api: dc.Client, cap: int) -> None:
    need = sum(j.chars for j in jobs)
    used, limit = api.usage()
    if need > cap or need > limit - used:
        raise SystemExit(f"needs {need} chars; cap {cap}, left {limit - used}: nothing sent")
    print(f"sending {need} chars ({limit - used - need} left after)")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--lang", required=True, choices=rt.LANGS)
    parser.add_argument("--slug", action="append", required=True, help="English slug")
    parser.add_argument("--dry-run", action="store_true", help="count characters only")
    parser.add_argument("--max-chars", type=int, default=200_000)
    parser.add_argument("--root", type=Path, default=ROOT, help="repository root")
    return parser


def _run(job: Job, api: dc.Client, lang: str, glossary: str, root: Path) -> str:
    """Write ``job``'s new translation and report how it reviews."""
    text, kept = translate(job, api, lang, glossary)
    job.target.write_text(text, "utf-8")
    findings = rt.review_pair(root / "_posts" / f"{job.slug}.md", job.target, lang)
    failed = "; ".join(f"{f.check}: {f.detail}" for f in findings if f.severity == "fail")
    note = f", {kept} unit(s) left in English" if kept else ""
    return f"wrote {job.target.relative_to(root)}{note}: {failed or 'review passes'}"


def main(argv: list[str] | None = None, api: dc.Client | None = None) -> int:
    args = _parser().parse_args(argv)
    jobs = plan(args.lang, args.slug, args.root)
    for job in jobs:
        print(f"{job.slug}: {len(job.doc.units)} units, {job.chars} chars")
    if args.dry_run:
        print(f"total {sum(j.chars for j in jobs)} chars")
        return 0
    api = api or dc.Client(dc.auth_key())
    _budget(jobs, api, args.max_chars)
    tsv = args.root / "_data" / "i18n" / args.lang / "glossary.tsv"
    glossary = api.glossary(f"site-en-{args.lang}", args.lang, tsv) if tsv.is_file() else ""
    for job in jobs:
        print(_run(job, api, args.lang, glossary, args.root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
