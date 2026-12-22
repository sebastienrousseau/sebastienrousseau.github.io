#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Post-build validation gate for public/build-manifest.json (P1.11 / WP-S7.2)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
REQUIRED_KEYS = (
    "schema_version",
    "commit",
    "ssg_version",
    "lock_hash",
    "source_date_epoch",
    "stage_timings_ms",
    "page_counts_per_locale",
    "gate_results",
    "total_files",
    "total_bytes",
)


def validate_manifest(public_dir: Path) -> list[str]:
    path = public_dir / "build-manifest.json"
    if not path.is_file():
        return [f"missing {path}"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid JSON in {path}: {exc}"]
    if not isinstance(data, dict):
        return ["build-manifest.json root must be a JSON object"]
    problems = [f"missing key {k!r}" for k in REQUIRED_KEYS if k not in data]
    if not problems:
        if not isinstance(data["commit"], str) or not data["commit"]:
            problems.append("commit must be a non-empty string")
        if (
            not isinstance(data["page_counts_per_locale"], dict)
            or not data["page_counts_per_locale"]
        ):
            problems.append("page_counts_per_locale must be a non-empty object")
        if not isinstance(data["total_files"], int) or data["total_files"] <= 0:
            problems.append("total_files must be a positive integer")
    return problems


def main(argv: list[str] | None = None) -> int:
    target = Path(argv[0]) if argv else PUBLIC
    problems = validate_manifest(target)
    if problems:
        for p in problems:
            print(f"build-manifest: {p}", file=sys.stderr)
        return 1
    print("ok: public/build-manifest.json matches schema")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
