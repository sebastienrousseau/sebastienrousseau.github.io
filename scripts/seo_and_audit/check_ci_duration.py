#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Check default-branch build-audit CI duration against the 25-minute budget.

Implements the ``alarm:ci-duration`` probe documented in
``docs/operations/README.md``: inspects the last N completed ``ci.yml`` push
runs on ``main`` and fails when consecutive runs exceed the configured budget.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_LIMIT = 10
DEFAULT_MAX_MINUTES = 25.0
DEFAULT_CONSECUTIVE = 2
DEFAULT_WORKFLOW = "ci.yml"


def parse_duration_minutes(run: dict[str, object]) -> float | None:
    """Compute elapsed wall time in minutes from run_started_at and updated_at."""
    start_raw = run.get("run_started_at") or run.get("created_at")
    end_raw = run.get("updated_at")
    if not isinstance(start_raw, str) or not isinstance(end_raw, str):
        return None
    try:
        start = datetime.fromisoformat(start_raw.replace("Z", "+00:00"))
        end = datetime.fromisoformat(end_raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    elapsed = (end - start).total_seconds() / 60.0
    return round(max(0.0, elapsed), 2)


def evaluate_runs(
    runs: list[dict[str, object]],
    max_minutes: float = DEFAULT_MAX_MINUTES,
    consecutive: int = DEFAULT_CONSECUTIVE,
) -> tuple[list[float], list[str]]:
    """Return elapsed durations and any budget-breach messages."""
    durations = [d for r in runs if (d := parse_duration_minutes(r)) is not None]
    if not durations:
        return [], []
    streak = 0
    for mins in durations:
        if mins > max_minutes:
            streak += 1
        else:
            break
    problems: list[str] = []
    if streak >= consecutive:
        recent = ", ".join(f"{m:.1f}m" for m in durations[:streak])
        problems.append(
            f"{streak} consecutive main CI run(s) exceeded {max_minutes:.0f}m budget ({recent})"
        )
    return durations, problems


def fetch_runs(repo: str, workflow: str, branch: str, limit: int) -> list[dict[str, object]]:
    """Read completed push runs via GitHub CLI."""
    endpoint = (
        f"repos/{repo}/actions/workflows/{workflow}/runs"
        f"?branch={branch}&event=push&status=completed&per_page={limit}"
    )
    proc = subprocess.run(
        ["gh", "api", endpoint],
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(proc.stdout)
    raw = data.get("workflow_runs", []) if isinstance(data, dict) else []
    return [r for r in raw if isinstance(r, dict)]


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default="sebastienrousseau/sebastienrousseau.github.io")
    ap.add_argument("--workflow", default=DEFAULT_WORKFLOW)
    ap.add_argument("--branch", default="main")
    ap.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    ap.add_argument("--max-minutes", type=float, default=DEFAULT_MAX_MINUTES)
    ap.add_argument("--consecutive", type=int, default=DEFAULT_CONSECUTIVE)
    ap.add_argument("--input-json", type=Path, default=None)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.input_json is not None:
        raw = json.loads(args.input_json.read_text(encoding="utf-8"))
        runs = raw.get("workflow_runs", raw) if isinstance(raw, dict) else raw
        run_list = [r for r in runs if isinstance(r, dict)]
    else:
        run_list = fetch_runs(args.repo, args.workflow, args.branch, args.limit)
    durations, problems = evaluate_runs(run_list, args.max_minutes, args.consecutive)
    if problems:
        for p in problems:
            print(f"check_ci_duration: {p}", file=sys.stderr)
        return 1
    if durations:
        print(
            f"check_ci_duration: OK, latest {durations[0]:.1f}m "
            f"(max {max(durations):.1f}m across {len(durations)} run(s), "
            f"budget {args.max_minutes:.0f}m)"
        )
    else:
        print("check_ci_duration: no completed push runs found")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
