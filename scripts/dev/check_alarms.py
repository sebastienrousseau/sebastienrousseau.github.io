#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Operational alarm registry, documentation check, and dry-run simulator (P1.16 / WP-S7.5)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple


class AlarmSpec(NamedTuple):
    key: str
    label: str
    workflow: str
    trigger: str
    owner: str


ALARMS: dict[str, AlarmSpec] = {
    spec.key: spec
    for spec in (
        AlarmSpec(
            "deploy-drift",
            "alarm:deploy-drift",
            ".github/workflows/deploy-drift.yml",
            "Hourly live probe detects header, redirect, or content drift from main",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "release-drift",
            "alarm:release-drift",
            ".github/workflows/release-drift.yml",
            "Daily check finds an untagged version >24h old or missing release artefacts",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "cert-expiry",
            "alarm:cert-expiry",
            ".github/workflows/cert-expiry.yml",
            "Served TLS certificate on apex or www expires within 21 days",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "worker-error-rate",
            "alarm:worker-error-rate",
            "workers/wrangler.toml (Workers Logs alert)",
            "Edge Worker 5xx error rate exceeds 0.1% over a 10-minute window",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "ci-duration",
            "alarm:ci-duration",
            ".github/workflows/deploy-drift.yml",
            "Default-branch ci.yml run exceeds 25 minutes on consecutive pushes",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "lighthouse-regression",
            "alarm:lighthouse-regression",
            ".github/workflows/lighthouse.yml",
            "Desktop (<0.94) or mobile (<0.90) Lighthouse CI assertion fails",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "crux-breach",
            "alarm:crux-breach",
            "scripts/seo_and_audit/verify_deploy.py --crux",
            "CrUX p75 LCP >2500 ms or INP >200 ms on two consecutive days",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "search-drop",
            "alarm:search-drop",
            ".github/workflows/search-weekly.yml",
            "Weekly Search Console impressions drop >=30% from >=20 prior impressions",
            "sebastienrousseau",
        ),
        AlarmSpec(
            "link-audit",
            "alarm:link-audit",
            ".github/workflows/link-audit.yml",
            "Scheduled external link audit detects broken outbound references",
            "sebastienrousseau",
        ),
    )
}


def verify_docs(docs_path: Path) -> list[str]:
    if not docs_path.is_file():
        return [f"missing {docs_path}"]
    text = docs_path.read_text(encoding="utf-8")
    return [
        f"{docs_path} is missing alarm label {spec.label!r}"
        for spec in ALARMS.values()
        if spec.label not in text
    ]


def simulate_alarm(spec: AlarmSpec, detail: str) -> dict[str, str]:
    extra = f"\n\nObserved detail: {detail}" if detail else ""
    return {
        "action": "open-or-update-issue",
        "label": spec.label,
        "owner": spec.owner,
        "title": f"[{spec.label}] {spec.trigger}",
        "body": f"Workflow/source: `{spec.workflow}`\nOwner: @{spec.owner}\nTrigger: {spec.trigger}{extra}",
    }


def emit_alarm_issue(spec: AlarmSpec, detail: str, repo: str | None = None) -> int:
    """Open or update one labelled ``alarm:<name>`` GitHub issue via ``gh``."""
    payload = simulate_alarm(spec, detail)
    repo_flags = ["--repo", repo] if repo else []
    ensure_cmd = [
        "gh",
        "label",
        "create",
        spec.label,
        "--color",
        "d93f0b",
        "--description",
        f"Operational alarm: {spec.key}",
        "--force",
        *repo_flags,
    ]
    subprocess.run(ensure_cmd, capture_output=True, text=True, check=False)
    list_cmd = [
        "gh",
        "issue",
        "list",
        "--state",
        "open",
        "--label",
        spec.label,
        "--json",
        "number",
        *repo_flags,
    ]
    listed = subprocess.run(list_cmd, capture_output=True, text=True, check=True)
    open_issues = json.loads(listed.stdout or "[]")
    if open_issues:
        num = str(open_issues[0]["number"])
        subprocess.run(
            ["gh", "issue", "comment", num, "--body", payload["body"], *repo_flags],
            check=True,
        )
        print(f"check_alarms: updated open issue #{num} ({spec.label})")
        return 0
    subprocess.run(
        [
            "gh",
            "issue",
            "create",
            "--title",
            payload["title"],
            "--body",
            payload["body"],
            "--label",
            spec.label,
            *repo_flags,
        ],
        check=True,
    )
    print(f"check_alarms: opened new issue ({spec.label})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--verify-docs", action="store_true", help="check docs/operations/README.md")
    ap.add_argument("--docs", type=Path, default=Path("docs/operations/README.md"))
    ap.add_argument(
        "--dry-run", action="store_true", help="simulate opening or updating alarm issue"
    )
    ap.add_argument(
        "--emit-issue",
        action="store_true",
        help="open or comment on the GitHub issue for --alarm",
    )
    ap.add_argument("--repo", default=None, help="optional OWNER/REPO override for gh")
    ap.add_argument("--alarm", default="all", help="alarm key or 'all'")
    ap.add_argument("--detail", default="", help="optional diagnostic detail")
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.verify_docs:
        problems = verify_docs(args.docs)
        for p in problems:
            print(f"check_alarms: {p}", file=sys.stderr)
        return 1 if problems else 0
    targets = (
        list(ALARMS.values())
        if args.alarm == "all"
        else [ALARMS[args.alarm]]
        if args.alarm in ALARMS
        else []
    )
    if not targets:
        print(f"check_alarms: unknown alarm {args.alarm!r}", file=sys.stderr)
        return 1
    if args.emit_issue:
        for spec in targets:
            emit_alarm_issue(spec, args.detail, repo=args.repo)
        return 0
    payload = {
        "dry_run": bool(args.dry_run),
        "simulated": [simulate_alarm(s, args.detail) for s in targets],
    }
    print(json.dumps(payload, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
