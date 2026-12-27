#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Validation gate for WP-S8.2, WP-S8.5, and WP-G8 verified numbers & claim artefacts."""

from __future__ import annotations

import csv
import json
import re
import sys
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
DATA_DIR = ROOT / "_data"
_EXPECTED_PANEL_COLS = [
    "date",
    "pillar",
    "prompt",
    "engine",
    "mentioned",
    "cited_with_link",
    "accurate",
    "notes",
]


def _check_single_metric_source(key: str, src: dict[str, Any] | None) -> list[str]:
    if not src:
        return [f"missing source entry for metric {key!r}"]
    defects: list[str] = []
    if not str(src.get("registry_url", "")).startswith("https://"):
        defects.append(f"{key}: registry_url must start with https://")
    queries = src.get("query_urls", [])
    if not queries or not all(str(u).startswith("https://") for u in queries):
        defects.append(f"{key}: query_urls must be non-empty https:// URLs")
    return defects


_DATED_EN_POST_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-.+\.md$")


def check_metrics_sources(
    metrics_path: Path,
    sources_path: Path,
    posts_dir: Path | None = None,
) -> list[str]:
    if not metrics_path.is_file() or not sources_path.is_file():
        return ["missing metrics.json or metrics-sources.json"]
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    sources = json.loads(sources_path.read_text(encoding="utf-8"))
    defects: list[str] = []
    if sources.get("$generated_at") != metrics.get("$generated_at"):
        defects.append("metrics-sources.json $generated_at differs from metrics.json")
    by_key = {entry.get("key"): entry for entry in sources.get("metrics", [])}
    for stat in metrics.get("stats", []):
        defects.extend(_check_single_metric_source(stat["key"], by_key.get(stat["key"])))
    if posts_dir is not None and posts_dir.is_dir():
        expected = sum(
            1 for p in posts_dir.iterdir() if p.is_file() and _DATED_EN_POST_RE.match(p.name)
        )
        stat_val = next(
            (s.get("value") for s in metrics.get("stats", []) if s.get("key") == "articles_signed"),
            None,
        )
        src_val = (by_key.get("articles_signed") or {}).get("value")
        if stat_val != expected or src_val != expected:
            defects.append(
                f"articles_signed drift: metrics={stat_val}, sources={src_val}, _posts={expected}"
            )
    return defects


def check_trust_page(trust_html: str, public_dir: Path) -> list[str]:
    defects: list[str] = []
    if not (public_dir / "data" / "metrics-sources.json").is_file():
        defects.append("missing public/data/metrics-sources.json")
    for token, msg in (
        ('id="trust-verified-numbers"', "trust page missing #trust-verified-numbers section"),
        (
            'href="/data/metrics-sources.json"',
            "trust page figures do not link to /data/metrics-sources.json",
        ),
        ('id="trust-field-vitals"', "trust page missing #trust-field-vitals section"),
        ('id="trust-ai-panel"', "trust page missing #trust-ai-panel section"),
    ):
        if token not in trust_html:
            defects.append(msg)
    return defects


def _check_panel_dates(rows: list[dict[str, str]], ref_date: date | None) -> list[str]:
    defects: list[str] = []
    parsed: list[date] = []
    for idx, row in enumerate(rows, start=2):
        raw_d = (row.get("date") or "").strip()
        try:
            parsed.append(date.fromisoformat(raw_d))
        except ValueError:
            defects.append(f"ai-panel.csv line {idx}: invalid ISO date {raw_d!r}")
    if parsed and ref_date is not None and (ref_date - max(parsed)).days > 40:
        age = (ref_date - max(parsed)).days
        defects.append(f"ai-panel.csv latest entry is {age} days old (max 40)")
    return defects


def check_ai_panel(csv_path: Path, ref_date: date | None = None) -> list[str]:
    if not csv_path.is_file():
        return ["missing _data/proof/ai-panel.csv"]
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != _EXPECTED_PANEL_COLS:
            return [f"ai-panel.csv columns {reader.fieldnames} != {_EXPECTED_PANEL_COLS}"]
        rows = list(reader)
    if len(rows) < 20:
        return [f"ai-panel.csv has {len(rows)} rows (expected >= 20)"]
    prompts = {r["prompt"].strip() for r in rows if r.get("prompt")}
    defects: list[str] = []
    if len(prompts) < 20:
        defects.append(f"ai-panel.csv has {len(prompts)} distinct prompts (expected >= 20)")
    if "Who is Sebastien Rousseau?" not in prompts:
        defects.append("ai-panel.csv missing 'Who is Sebastien Rousseau?' prompt")
    return defects + _check_panel_dates(rows, ref_date)


def check_speaking_programme_urls(talks: Sequence[Mapping[str, object]]) -> list[str]:
    defects: list[str] = []
    for talk in talks:
        title = str(talk.get("title", "untitled"))
        status = str(talk.get("status", "")).lower()
        prog_url = str(talk.get("programme_url", "") or "")
        if status == "delivered" and not prog_url.startswith("https://"):
            defects.append(f"delivered talk {title!r} missing https:// programme_url")
        elif prog_url and not prog_url.startswith("https://"):
            defects.append(f"talk {title!r} programme_url must use https://")
    return defects


def _check_one_snapshot(slug: str, entries: dict[str, Any], snapshots_dir: Path) -> list[str]:
    snap_file = snapshots_dir / f"{slug}.json"
    if slug not in entries or not snap_file.is_file():
        return [f"missing snapshot record for index dataset {slug}"]
    snap = json.loads(snap_file.read_text(encoding="utf-8"))
    urls = snap.get("source_urls", [])
    defects: list[str] = []
    if not urls or not all(isinstance(u, str) and re.match(r"^https://\S+$", u) for u in urls):
        defects.append(f"{slug}: snapshot must list valid https:// source_urls")
    if snap.get("dataset_csv") != f"/data/{slug}.csv":
        defects.append(f"{slug}: dataset_csv must equal /data/{slug}.csv")
    return defects


def check_dataset_snapshots(datasets_path: Path, snapshots_dir: Path) -> list[str]:
    manifest_path = snapshots_dir / "manifest.json"
    if not datasets_path.is_file() or not manifest_path.is_file():
        return ["missing _data/datasets.json or _data/proof/snapshots/manifest.json"]
    datasets = json.loads(datasets_path.read_text(encoding="utf-8")).get("datasets", [])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = {e.get("slug"): e for e in manifest.get("snapshots", [])}
    return [d for ds in datasets for d in _check_one_snapshot(ds["slug"], entries, snapshots_dir)]


def main(public: Path = PUBLIC, data_dir: Path = DATA_DIR) -> int:
    proof = data_dir / "proof"
    posts_dir = data_dir.parent / "_posts"
    defects = check_metrics_sources(
        proof / "metrics.json",
        proof / "metrics-sources.json",
        posts_dir=posts_dir if posts_dir.is_dir() else None,
    )
    defects += check_ai_panel(proof / "ai-panel.csv", ref_date=date.today())
    profile = yaml.safe_load((data_dir / "profile.yml").read_text(encoding="utf-8")) or {}
    defects += check_speaking_programme_urls(profile.get("talks", []))
    defects += check_dataset_snapshots(data_dir / "datasets.json", proof / "snapshots")

    vitals_path = proof / "vitals.json"
    if not vitals_path.is_file():
        defects.append("missing _data/proof/vitals.json")
    elif "metrics" not in json.loads(vitals_path.read_text(encoding="utf-8")):
        defects.append("vitals.json missing required metrics key")

    trust_page = public / "trust" / "index.html"
    if not trust_page.is_file():
        defects.append("missing public/trust/index.html")
    else:
        defects += check_trust_page(trust_page.read_text(encoding="utf-8"), public)

    if defects:
        print(f"test_verified_numbers: {len(defects)} defect(s):", file=sys.stderr)
        for item in defects:
            print(f"  {item}", file=sys.stderr)
        return 1
    print("ok: verified numbers, AI panel, field vitals, and dataset snapshots valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
