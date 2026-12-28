#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""English content audit for consolidation, refresh, and noindex triage.

Supports corpus-only baseline generation (`--corpus-only`, impressions set to
null) and Google Search Console Pages CSV comparison (`--before-csv` +
`--recent-csv`) classifying dated English posts into `keep`, `refresh`,
`merge`, `review`, or `noindex`.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POSTS = ROOT / "_posts"
DEFAULT_TAXONOMY = ROOT / "_data" / "taxonomy.yml"
DEFAULT_OUT = ROOT / "_data" / "editorial" / "audit-2026-12.yml"
BASE_URL = "https://sebastienrousseau.com"

DATED_SLUG_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+$")
WORD_RE = re.compile(r"[a-z0-9]{3,}")
YEAR_RE = re.compile(r"^20\d{2}$")

CORE_PILLARS = frozenset({"ai", "payments", "infra", "policy", "open-source", "leadership"})
STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "from",
        "into",
        "that",
        "this",
        "what",
        "when",
        "why",
        "how",
        "are",
        "not",
        "over",
        "under",
        "than",
        "before",
        "after",
        "your",
        "you",
        "its",
        "can",
        "does",
        "still",
    }
)


@dataclass(frozen=True)
class PostRecord:
    slug: str
    title: str
    features: frozenset[str]
    pillars: frozenset[str]


def _load_taxonomy_maps(taxonomy_path: Path | None) -> tuple[dict[str, str], dict[str, str]]:
    """Return `(alias_lower -> canonical_slug, canonical_slug -> category)`."""
    if taxonomy_path is None or not taxonomy_path.is_file():
        return {}, {}
    raw = yaml.safe_load(taxonomy_path.read_text(encoding="utf-8")) or {}
    alias_to_canon: dict[str, str] = {}
    canon_to_cat: dict[str, str] = {}
    for canon, meta in raw.items():
        if not isinstance(meta, dict):
            continue
        alias_to_canon[str(canon).lower()] = str(canon)
        cat = str(meta.get("category", "")).strip().lower()
        if cat:
            canon_to_cat[str(canon)] = cat
        for alias in meta.get("aliases", []) or []:
            alias_to_canon[str(alias).strip().lower()] = str(canon)
    return alias_to_canon, canon_to_cat


def _parse_yaml_frontmatter(text: str) -> dict[str, Any]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close is None:
        return {}
    parsed = yaml.safe_load("\n".join(lines[1:close]))
    return parsed if isinstance(parsed, dict) else {}


def _parse_tag_tokens(raw_tags: Any) -> list[str]:
    if isinstance(raw_tags, list):
        return [str(t).strip() for t in raw_tags if str(t).strip()]
    return [t.strip() for t in str(raw_tags).split(",") if t.strip()]


def _title_features(title: str) -> list[str]:
    words = [
        w for w in WORD_RE.findall(title.lower()) if w not in STOPWORDS and not YEAR_RE.match(w)
    ]
    bigrams = [f"bg:{words[i]}_{words[i + 1]}" for i in range(len(words) - 1)]
    return [*words, *bigrams]


def _build_post_record(
    path: Path,
    alias_to_canon: dict[str, str],
    canon_to_cat: dict[str, str],
) -> PostRecord:
    fm = _parse_yaml_frontmatter(path.read_text(encoding="utf-8"))
    title = str(fm.get("title") or path.stem)
    tag_feats: set[str] = set()
    pillars: set[str] = set()
    for token in _parse_tag_tokens(fm.get("tags") or ""):
        canon = alias_to_canon.get(token.lower(), token.lower())
        tag_feats.add(f"tag:{canon}")
        cat = canon_to_cat.get(canon)
        if cat:
            pillars.add(cat)

    features = frozenset([*_title_features(title), *tag_feats])
    return PostRecord(
        slug=path.stem,
        title=title,
        features=features,
        pillars=frozenset(pillars),
    )


def _jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    union = len(a | b)
    return 0.0 if union == 0 else len(a & b) / union


def _slug_from_url(raw_url: str) -> str:
    cleaned = unquote(raw_url.strip())
    parsed = urlparse(cleaned)
    path = parsed.path if parsed.scheme else cleaned
    path = path.removesuffix("/index.html").strip("/")
    return path


_URL_COLS = ("Top pages", "URL", "Page", "url")
_IMP_COLS = ("Impressions", "impressions")


def _first_nonempty(row: dict[str, Any], keys: tuple[str, ...], default: str = "") -> str:
    for key in keys:
        val = row.get(key)
        if val:
            return str(val)
    return default


def _extract_csv_row(row: dict[str, Any]) -> tuple[str, str]:
    scope = str(row.get("scope") or "").strip().lower()
    if scope:
        if scope != "page":
            return "", "0"
        return str(row.get("key") or ""), _first_nonempty(
            row, ("impressions_28d", "impressions"), "0"
        )
    return _first_nonempty(row, _URL_COLS), _first_nonempty(row, _IMP_COLS, "0")


def load_gsc_csv(path: Path) -> dict[str, int]:
    """Load a Google Search Console Pages CSV or ``search-weekly.csv`` into ``{slug: impressions}``."""
    impressions: dict[str, int] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            url_val, imp_raw = _extract_csv_row(row)
            slug = _slug_from_url(url_val)
            if not slug:
                continue
            digits = imp_raw.replace(",", "").strip()
            try:
                count = int(float(digits))
            except ValueError:
                count = 0
            impressions[slug] = impressions.get(slug, 0) + count
    return impressions


def _best_overlap(
    post: PostRecord,
    candidates: list[PostRecord],
) -> tuple[float, str | None]:
    best_score = 0.0
    best_slug: str | None = None
    for other in candidates:
        score = _jaccard(post.features, other.features)
        if score > best_score or (score == best_score and best_slug and other.slug > best_slug):
            best_score = score
            best_slug = other.slug
    return round(best_score, 4), best_slug


def _classify_corpus_only(
    post: PostRecord,
    records: list[PostRecord],
    overlap_threshold: float,
) -> dict[str, Any]:
    newer = [other for other in records if other.slug > post.slug]
    score, best_slug = _best_overlap(post, newer)
    if score >= overlap_threshold and best_slug is not None:
        rec = "review"
        survivor: str | None = best_slug
    else:
        rec = "keep"
        survivor = None
    return {
        "url": f"{BASE_URL}/{post.slug}/",
        "slug": post.slug,
        "impressions_before": None,
        "impressions_now": None,
        "overlap_score": score,
        "recommendation": rec,
        "decision": rec,
        "survivor": survivor,
    }


def _is_stronger_candidate(
    post: PostRecord,
    other: PostRecord,
    before_map: dict[str, int],
    recent_map: dict[str, int],
) -> bool:
    if other.slug == post.slug:
        return False
    other_now = recent_map.get(other.slug, 0)
    other_before = before_map.get(other.slug, 0)
    if other_now <= 0 and other_before <= 0:
        return False
    my_rank = (recent_map.get(post.slug, 0), before_map.get(post.slug, 0), post.slug)
    return (other_now, other_before, other.slug) > my_rank


def _classify_with_csv(
    post: PostRecord,
    records: list[PostRecord],
    before_map: dict[str, int],
    recent_map: dict[str, int],
    overlap_threshold: float,
    refresh_min_before: int,
) -> dict[str, Any]:
    imp_before = before_map.get(post.slug, 0)
    imp_now = recent_map.get(post.slug, 0)
    stronger = [
        other for other in records if _is_stronger_candidate(post, other, before_map, recent_map)
    ]
    score, best_slug = _best_overlap(post, stronger)
    off_pillar = not bool(post.pillars & CORE_PILLARS)

    survivor: str | None = None
    if imp_before == 0 and imp_now == 0 and off_pillar:
        rec = "noindex"
    elif score >= overlap_threshold and best_slug is not None:
        rec = "merge"
        survivor = best_slug
    elif imp_before >= refresh_min_before and imp_now <= imp_before * 0.5:
        rec = "refresh"
    else:
        rec = "keep"

    return {
        "url": f"{BASE_URL}/{post.slug}/",
        "slug": post.slug,
        "impressions_before": imp_before,
        "impressions_now": imp_now,
        "overlap_score": score,
        "recommendation": rec,
        "decision": rec,
        "survivor": survivor,
    }


def audit_corpus(
    posts_dir: Path = DEFAULT_POSTS,
    taxonomy_path: Path | None = DEFAULT_TAXONOMY,
    before_csv: Path | None = None,
    recent_csv: Path | None = None,
    overlap_threshold: float = 0.45,
    refresh_min_before: int = 100,
) -> list[dict[str, Any]]:
    """Audit all dated English articles in `posts_dir`."""
    alias_to_canon, canon_to_cat = _load_taxonomy_maps(taxonomy_path)
    paths = sorted(p for p in posts_dir.glob("*.md") if DATED_SLUG_RE.match(p.stem))
    records = [_build_post_record(p, alias_to_canon, canon_to_cat) for p in paths]
    if before_csv is None or recent_csv is None:
        return [_classify_corpus_only(r, records, overlap_threshold) for r in records]
    before_map = load_gsc_csv(before_csv)
    recent_map = load_gsc_csv(recent_csv)
    return [
        _classify_with_csv(
            r, records, before_map, recent_map, overlap_threshold, refresh_min_before
        )
        for r in records
    ]


def write_audit_yaml(entries: list[dict[str, Any]], out_path: Path) -> None:
    """Write deterministic audit YAML with SPDX license header."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    header = (
        "# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau\n"
        "# SPDX-License-Identifier: Apache-2.0 OR MIT\n"
    )
    body = yaml.safe_dump({"entries": entries}, sort_keys=False, allow_unicode=True)
    out_path.write_text(header + body, encoding="utf-8")


def load_audit_entries(audit_path: Path) -> list[dict[str, Any]]:
    """Read audit entries from `audit_path`."""
    raw = yaml.safe_load(audit_path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        return [e for e in raw if isinstance(e, dict)]
    if isinstance(raw, dict) and isinstance(raw.get("entries"), list):
        return [e for e in raw["entries"] if isinstance(e, dict)]
    return []


def _apply_weekly_impressions(
    entries: list[dict[str, Any]],
    weekly_csv: Path,
    existing_decisions: dict[str, str],
) -> list[dict[str, Any]]:
    recent_map = load_gsc_csv(weekly_csv)
    for entry in entries:
        slug = str(entry["slug"])
        entry["impressions_now"] = recent_map.get(slug, 0)
        if slug in existing_decisions:
            entry["decision"] = existing_decisions[slug]
    return entries


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Audit dated English articles.")
    parser.add_argument("--posts-dir", type=Path, default=DEFAULT_POSTS)
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--before-csv", type=Path, default=None)
    parser.add_argument("--recent-csv", type=Path, default=None)
    parser.add_argument("--weekly-csv", type=Path, default=None)
    parser.add_argument("--corpus-only", action="store_true")
    parser.add_argument("--overlap-threshold", type=float, default=0.45)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    return parser


def _load_existing_decisions(weekly_csv: Path | None, out_path: Path) -> dict[str, str]:
    if weekly_csv is None or not out_path.is_file():
        return {}
    return {str(e["slug"]): str(e["decision"]) for e in load_audit_entries(out_path) if "slug" in e}


def _summarize_decisions(entries: list[dict[str, Any]]) -> str:
    counts: dict[str, int] = {}
    for entry in entries:
        dec = str(entry["decision"])
        counts[dec] = counts.get(dec, 0) + 1
    return ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if not args.posts_dir.is_dir():
        print(f"content_audit: posts dir not found: {args.posts_dir}", file=sys.stderr)
        return 1
    if not args.corpus_only and bool(args.before_csv) != bool(args.recent_csv):
        print(
            "content_audit: provide both --before-csv and --recent-csv, or use --corpus-only",
            file=sys.stderr,
        )
        return 1
    before = None if args.corpus_only else args.before_csv
    recent = None if args.corpus_only else args.recent_csv
    existing_decisions = _load_existing_decisions(args.weekly_csv, args.out)
    entries = audit_corpus(
        posts_dir=args.posts_dir,
        taxonomy_path=args.taxonomy,
        before_csv=before,
        recent_csv=recent,
        overlap_threshold=args.overlap_threshold,
    )
    if args.weekly_csv is not None:
        entries = _apply_weekly_impressions(entries, args.weekly_csv, existing_decisions)
    write_audit_yaml(entries, args.out)
    print(
        f"content_audit: wrote {len(entries)} entries to {args.out} "
        f"({_summarize_decisions(entries)})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
