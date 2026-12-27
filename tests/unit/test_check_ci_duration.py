# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/seo_and_audit/check_ci_duration.py."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "seo_and_audit"))

import check_ci_duration as ccd


def _run(minutes: int) -> dict[str, object]:
    hh = minutes // 60
    mm = minutes % 60
    return {
        "run_started_at": "2026-12-27T10:00:00Z",
        "updated_at": f"2026-12-27T{10 + hh:02d}:{mm:02d}:00Z",
    }


def test_parse_duration_handles_valid_and_invalid_inputs() -> None:
    assert ccd.parse_duration_minutes(_run(19)) == 19.0
    assert ccd.parse_duration_minutes({"run_started_at": 123, "updated_at": "x"}) is None
    assert ccd.parse_duration_minutes({"run_started_at": "bad", "updated_at": "bad"}) is None


def test_evaluate_runs_flags_consecutive_breaches_only() -> None:
    durations, problems = ccd.evaluate_runs([_run(28), _run(26), _run(19)])
    assert durations == [28.0, 26.0, 19.0]
    assert len(problems) == 1

    durations_ok, problems_ok = ccd.evaluate_runs([_run(28), _run(20), _run(30)])
    assert durations_ok == [28.0, 20.0, 30.0]
    assert problems_ok == []

    assert ccd.evaluate_runs([]) == ([], [])


def test_main_reads_json_and_fetches_via_gh(monkeypatch, tmp_path: Path) -> None:
    payload = tmp_path / "runs.json"
    payload.write_text(json.dumps({"workflow_runs": [_run(18), _run(21)]}), encoding="utf-8")
    assert ccd.main(["--input-json", str(payload)]) == 0

    payload.write_text(json.dumps({"workflow_runs": [_run(27), _run(29)]}), encoding="utf-8")
    assert ccd.main(["--input-json", str(payload)]) == 1

    payload.write_text(json.dumps({"workflow_runs": []}), encoding="utf-8")
    assert ccd.main(["--input-json", str(payload)]) == 0

    def fake_run(cmd, capture_output, text, check):
        assert cmd[:2] == ["gh", "api"]
        return subprocess.CompletedProcess(
            cmd, 0, stdout=json.dumps({"workflow_runs": [_run(15)]}), stderr=""
        )

    monkeypatch.setattr(ccd.subprocess, "run", fake_run)
    assert ccd.main(["--repo", "o/r", "--limit", "5"]) == 0
