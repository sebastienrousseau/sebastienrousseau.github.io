# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for scripts/dev/check_alarms.py (P1.16 / WP-S7.5)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "dev"))

import check_alarms as ca


def test_verify_docs_passes_when_all_alarms_documented(tmp_path: Path) -> None:
    doc = tmp_path / "README.md"
    rows = "\n".join(
        f"| `{spec.label}` | {spec.workflow} | {spec.trigger} | @{spec.owner} |"
        for spec in ca.ALARMS.values()
    )
    doc.write_text(
        f"# Operations\n\n| Label | Workflow | Trigger | Owner |\n|---|---|---|---|\n{rows}\n",
        encoding="utf-8",
    )
    assert ca.verify_docs(doc) == []
    assert ca.main(["--verify-docs", "--docs", str(doc)]) == 0


def test_verify_docs_fails_on_missing_file_or_missing_alarm(tmp_path: Path) -> None:
    assert ca.main(["--verify-docs", "--docs", str(tmp_path / "missing.md")]) == 1
    partial = tmp_path / "partial.md"
    partial.write_text("# Operations\nOnly alarm:deploy-drift here.\n", encoding="utf-8")
    assert ca.main(["--verify-docs", "--docs", str(partial)]) == 1


def test_dry_run_all_and_single_alarm(capsys: pytest.CaptureFixture[str]) -> None:
    assert ca.main(["--dry-run", "--alarm", "all"]) == 0
    out = capsys.readouterr().out
    payload = json.loads(out)
    assert len(payload["simulated"]) == len(ca.ALARMS)

    assert (
        ca.main(["--dry-run", "--alarm", "worker-error-rate", "--detail", "0.3% 5xx over 10m"]) == 0
    )
    single = json.loads(capsys.readouterr().out)
    assert single["simulated"][0]["label"] == "alarm:worker-error-rate"
    assert "0.3% 5xx" in single["simulated"][0]["body"]


def test_unknown_alarm_returns_error() -> None:
    assert ca.main(["--dry-run", "--alarm", "no-such-alarm"]) == 1


def test_emit_issue_creates_and_updates_via_gh(monkeypatch: pytest.MonkeyPatch) -> None:
    import subprocess

    calls: list[list[str]] = []

    def fake_create(cmd, capture_output=False, text=False, check=False):
        calls.append(list(cmd))
        if cmd[:3] == ["gh", "issue", "list"]:
            return subprocess.CompletedProcess(cmd, 0, stdout="[]", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(ca.subprocess, "run", fake_create)
    assert (
        ca.main(
            [
                "--emit-issue",
                "--alarm",
                "deploy-drift",
                "--repo",
                "o/r",
                "--detail",
                "drift",
            ]
        )
        == 0
    )
    assert any(c[:3] == ["gh", "issue", "create"] for c in calls)

    calls.clear()

    def fake_update(cmd, capture_output=False, text=False, check=False):
        calls.append(list(cmd))
        if cmd[:3] == ["gh", "issue", "list"]:
            return subprocess.CompletedProcess(cmd, 0, stdout='[{"number": 42}]', stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(ca.subprocess, "run", fake_update)
    assert ca.main(["--emit-issue", "--alarm", "cert-expiry", "--detail", "12d left"]) == 0
    assert any(c[:4] == ["gh", "issue", "comment", "42"] for c in calls)
