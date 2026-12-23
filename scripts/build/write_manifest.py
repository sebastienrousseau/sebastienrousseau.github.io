#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Write deterministic public/build-manifest.json after a build (P1.11 / WP-S7.2).

Records commit SHA, ssg compiler version, SHA-256 of requirements.lock,
SOURCE_DATE_EPOCH, optional per-stage wall timings, page counts per active
locale, gate results, and total file and byte counts across public/ (excluding
build-manifest.json itself so repeated runs are idempotent).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

MANIFEST_NAME = "build-manifest.json"
DEFAULT_LOCALES = ("en", "fr", "de", "es", "ja")


def _git_head() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, timeout=10)
        return out.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _resolve_commit(explicit: str | None) -> str:
    if explicit:
        return explicit
    env_sha = os.environ.get("GITHUB_SHA", "").strip()
    return env_sha if env_sha else _git_head()


def _detect_ssg_version() -> str:
    try:
        out = subprocess.check_output(["ssg", "--version"], text=True, timeout=10)
        parts = out.strip().split()
        return parts[-1] if parts else "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _default_locales() -> tuple[str, ...]:
    return DEFAULT_LOCALES


def _sha256_file(path: Path) -> str:
    if not path.is_file():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json_dict(path: Path | None) -> dict[str, object]:
    if path is None or not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    return dict(data) if isinstance(data, dict) else {}


def _page_locale(item: Path, public_dir: Path, non_en: set[str]) -> str:
    rel = item.relative_to(public_dir).parts
    first = rel[0] if len(rel) > 1 else ""
    return first if first in non_en else "en"


def _scan_public(public_dir: Path, locales: tuple[str, ...]) -> tuple[dict[str, int], int, int]:
    non_en = {c for c in locales if c != "en"}
    counts = {c: 0 for c in locales}
    total_files = 0
    total_bytes = 0
    for item in sorted(public_dir.rglob("*")):
        if not item.is_file() or item.name == MANIFEST_NAME:
            continue
        total_files += 1
        total_bytes += item.stat().st_size
        if item.name == "index.html":
            lang = _page_locale(item, public_dir, non_en)
            if lang in counts:
                counts[lang] += 1
    return counts, total_files, total_bytes


def _parse_epoch(explicit: int | None) -> int:
    if explicit is not None:
        return explicit
    raw = os.environ.get("SOURCE_DATE_EPOCH", "0")
    try:
        return int(raw)
    except ValueError:
        return 0


def render_summary_markdown(manifest: dict[str, object]) -> str:
    counts = manifest.get("page_counts_per_locale", {})
    locale_str = (
        ", ".join(f"{k}: {v}" for k, v in counts.items()) if isinstance(counts, dict) else ""
    )
    lines = [
        "## Build Manifest",
        "",
        "| Field | Value |",
        "| --- | --- |",
        f"| Commit | `{manifest['commit']}` |",
        f"| ssg version | `{manifest['ssg_version']}` |",
        f"| SOURCE_DATE_EPOCH | `{manifest['source_date_epoch']}` |",
        f"| Total files | `{manifest['total_files']}` |",
        f"| Total bytes | `{manifest['total_bytes']}` |",
        f"| Pages by locale | {locale_str} |",
        "",
    ]
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--public-dir", type=Path, default=Path("public"))
    ap.add_argument("--lock-file", type=Path, default=Path("requirements.lock"))
    ap.add_argument("--commit", default=None)
    ap.add_argument("--ssg-version", default=None)
    ap.add_argument("--source-date-epoch", type=int, default=None)
    ap.add_argument("--timings-file", type=Path, default=None)
    ap.add_argument("--gates-file", type=Path, default=None)
    ap.add_argument("--summary-md", type=Path, default=None)
    ap.add_argument("--active-locales", default=None)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.public_dir.is_dir():
        print(f"write_manifest: {args.public_dir} does not exist", file=sys.stderr)
        return 1
    locales = (
        tuple(c.strip() for c in args.active_locales.split(",") if c.strip())
        if args.active_locales
        else _default_locales()
    )
    counts, total_files, total_bytes = _scan_public(args.public_dir, locales)
    manifest: dict[str, object] = {
        "schema_version": "1.0.0",
        "commit": _resolve_commit(args.commit),
        "ssg_version": args.ssg_version or _detect_ssg_version(),
        "lock_hash": _sha256_file(args.lock_file),
        "source_date_epoch": _parse_epoch(args.source_date_epoch),
        "stage_timings_ms": _read_json_dict(args.timings_file),
        "page_counts_per_locale": counts,
        "gate_results": _read_json_dict(args.gates_file),
        "total_files": total_files,
        "total_bytes": total_bytes,
    }
    out_path = args.public_dir / MANIFEST_NAME
    out_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    if args.summary_md is not None:
        args.summary_md.write_text(render_summary_markdown(manifest), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
