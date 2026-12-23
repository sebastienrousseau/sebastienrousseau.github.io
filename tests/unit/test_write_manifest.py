# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for scripts/build/write_manifest.py (P1.11 / WP-S7.2)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "build"))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import write_manifest as wm


def _populate_public(pub: Path) -> None:
    (pub / "about").mkdir(parents=True)
    (pub / "fr" / "a-propos").mkdir(parents=True)
    (pub / "de").mkdir(parents=True)
    (pub / "index.html").write_text("<html>en home</html>", encoding="utf-8")
    (pub / "about" / "index.html").write_text("<html>en about</html>", encoding="utf-8")
    (pub / "fr" / "index.html").write_text("<html>fr home</html>", encoding="utf-8")
    (pub / "fr" / "a-propos" / "index.html").write_text("<html>fr about</html>", encoding="utf-8")
    (pub / "de" / "index.html").write_text("<html>de home</html>", encoding="utf-8")
    (pub / "robots.txt").write_text("User-agent: *\n", encoding="utf-8")


def test_build_manifest_records_counts_and_hashes(tmp_path: Path) -> None:
    pub = tmp_path / "public"
    _populate_public(pub)
    lock = tmp_path / "requirements.lock"
    lock.write_text("PyYAML==6.0.4\n", encoding="utf-8")
    timings = tmp_path / "timings.json"
    timings.write_text(json.dumps({"ssg": 1200, "postbuild": 850}), encoding="utf-8")
    gates = tmp_path / "gates.json"
    gates.write_text(json.dumps({"csp_strict": "pass"}), encoding="utf-8")
    summary = tmp_path / "summary.md"

    rc = wm.main(
        [
            "--public-dir",
            str(pub),
            "--lock-file",
            str(lock),
            "--commit",
            "abc1234567",
            "--ssg-version",
            "0.0.77",
            "--source-date-epoch",
            "1750000000",
            "--timings-file",
            str(timings),
            "--gates-file",
            str(gates),
            "--summary-md",
            str(summary),
            "--active-locales",
            "en,fr,de",
        ]
    )
    assert rc == 0
    manifest_path = pub / "build-manifest.json"
    assert manifest_path.is_file()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert data["schema_version"] == "1.0.0"
    assert data["commit"] == "abc1234567"
    assert data["ssg_version"] == "0.0.77"
    assert data["source_date_epoch"] == 1750000000
    assert len(data["lock_hash"]) == 64
    assert data["page_counts_per_locale"] == {"en": 2, "fr": 2, "de": 1}
    assert data["stage_timings_ms"] == {"ssg": 1200, "postbuild": 850}
    assert data["gate_results"] == {"csp_strict": "pass"}
    assert data["total_files"] == 6
    assert data["total_bytes"] > 0
    assert "## Build Manifest" in summary.read_text(encoding="utf-8")


def test_manifest_is_idempotent_on_second_run(tmp_path: Path) -> None:
    """Running write_manifest twice excludes build-manifest.json from total_files/total_bytes."""
    pub = tmp_path / "public"
    _populate_public(pub)
    lock = tmp_path / "requirements.lock"
    lock.write_text("PyYAML==6.0.4\n", encoding="utf-8")

    args = [
        "--public-dir",
        str(pub),
        "--lock-file",
        str(lock),
        "--commit",
        "deadbeef",
        "--ssg-version",
        "0.0.77",
        "--source-date-epoch",
        "1750000000",
        "--active-locales",
        "en,fr,de",
    ]
    assert wm.main(args) == 0
    first = (pub / "build-manifest.json").read_text(encoding="utf-8")
    assert wm.main(args) == 0
    second = (pub / "build-manifest.json").read_text(encoding="utf-8")
    assert first == second


def test_defaults_and_missing_public_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert wm.main(["--public-dir", str(tmp_path / "missing")]) == 1

    pub = tmp_path / "pub"
    pub.mkdir()
    (pub / "index.html").write_text("<html></html>", encoding="utf-8")
    monkeypatch.setenv("GITHUB_SHA", "fedcba9876")
    monkeypatch.setenv("SOURCE_DATE_EPOCH", "invalid-int")
    monkeypatch.setattr(wm, "_git_head", lambda: "fallbacksha")
    monkeypatch.setattr(wm, "_detect_ssg_version", lambda: "0.0.77")
    monkeypatch.setattr(wm, "_default_locales", lambda: ("en", "fr"))
    assert wm.main(["--public-dir", str(pub), "--lock-file", str(tmp_path / "no.lock")]) == 0
    data = json.loads((pub / "build-manifest.json").read_text(encoding="utf-8"))
    assert data["commit"] == "fedcba9876"
    assert data["lock_hash"] == ""
    assert data["source_date_epoch"] == 0


def test_git_and_ssg_fallbacks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GITHUB_SHA", raising=False)
    monkeypatch.setattr(wm.subprocess, "check_output", lambda *a, **k: "1234abcd\n")
    assert wm._resolve_commit(None) == "1234abcd"
    assert wm._detect_ssg_version() == "1234abcd"

    def _boom(*_a: object, **_k: object) -> str:
        raise OSError("missing binary")

    monkeypatch.setattr(wm.subprocess, "check_output", _boom)
    assert wm._git_head() == "unknown"
    assert wm._detect_ssg_version() == "unknown"
    assert "en" in wm._default_locales()
