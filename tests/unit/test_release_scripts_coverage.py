# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""scripts/release/: subprocess wrappers and entry points, with git and gh mocked."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "release"))
import check_releases as cr
import release_checksums as rc
import release_notes as rn


def _fake_run(returncode: int, stdout: str, calls: list | None = None):
    def run(cmd, **kwargs):
        if calls is not None:
            calls.append((list(cmd), kwargs))
        if kwargs.get("check") and returncode:
            raise subprocess.CalledProcessError(returncode, cmd)
        return SimpleNamespace(returncode=returncode, stdout=stdout)

    return run


# --- check_releases ---------------------------------------------------------


def test_check_releases_run_returns_stdout_on_success(monkeypatch) -> None:
    calls: list = []
    monkeypatch.setattr(cr.subprocess, "run", _fake_run(0, "tag\n", calls))
    assert cr._run("git", "cat-file", "-t", "v1") == "tag\n"
    assert calls[0][0] == ["git", "cat-file", "-t", "v1"]
    assert calls[0][1]["cwd"] == cr.ROOT


def test_check_releases_run_returns_empty_on_failure(monkeypatch) -> None:
    monkeypatch.setattr(cr.subprocess, "run", _fake_run(1, "ignored"))
    assert cr._run("git", "x") == ""


def test_gh_release_parses_json_or_returns_none(monkeypatch) -> None:
    monkeypatch.setattr(cr, "_run", lambda *a: json.dumps({"name": "n"}))
    assert cr._gh_release("0.0.1") == {"name": "n"}
    monkeypatch.setattr(cr, "_run", lambda *a: "")
    assert cr._gh_release("0.0.1") is None


def test_merged_pr_titles_splits_lines(monkeypatch) -> None:
    seen: list = []

    def fake(*args):
        seen.append(args)
        return "a (v0.0.1)\nb\n"

    monkeypatch.setattr(cr, "_run", fake)
    assert cr._merged_pr_titles() == ["a (v0.0.1)", "b"]
    assert seen[0][:3] == ("gh", "pr", "list")
    assert "merged" in seen[0]


def test_check_releases_main_reports_problems(monkeypatch, tmp_path, capsys) -> None:
    (tmp_path / "CHANGELOG.md").write_text("## [0.0.2] - 2026-01-01\n", encoding="utf-8")
    monkeypatch.setattr(cr, "ROOT", tmp_path)
    monkeypatch.setattr(cr, "check", lambda changelog, pr_titles: ["v0.0.2: no tag", "x"])
    assert cr.main() == 1
    out = capsys.readouterr().out
    assert "release drift: 2 problem(s) across 1 released versions" in out
    assert "  v0.0.2: no tag" in out


def test_check_releases_main_ok(monkeypatch, tmp_path, capsys) -> None:
    (tmp_path / "CHANGELOG.md").write_text(
        "## [0.0.2] - 2026-01-01\n## [0.0.1] - 2025-01-01\n", encoding="utf-8"
    )
    monkeypatch.setattr(cr, "ROOT", tmp_path)
    monkeypatch.setattr(cr, "check", lambda changelog, pr_titles: [])
    assert cr.main() == 0
    assert capsys.readouterr().out.startswith("ok: 2 released versions")


# --- release_checksums ------------------------------------------------------


def test_release_checksums_gh_wraps_subprocess(monkeypatch) -> None:
    calls: list = []
    monkeypatch.setattr(rc.subprocess, "run", _fake_run(0, "{}", calls))
    assert rc._gh("api", "x") == "{}"
    assert calls[0][0] == ["gh", "api", "x"]
    assert calls[0][1]["check"] is True


def test_release_checksums_main_usage_without_tags(capsys) -> None:
    assert rc.main([]) == 2
    assert "usage:" in capsys.readouterr().err


def test_release_checksums_main_updates_each_tag(monkeypatch, capsys) -> None:
    monkeypatch.setattr(rc, "update", lambda tag: f"{tag}: done")
    assert rc.main(["v1", "v2"]) == 0
    assert capsys.readouterr().out == "v1: done\nv2: done\n"


def test_release_checksums_main_reads_argv(monkeypatch, capsys) -> None:
    monkeypatch.setattr(sys, "argv", ["release_checksums.py"])
    assert rc.main() == 2


# --- release_notes ----------------------------------------------------------


def test_highlight_with_only_a_path_note_has_no_tail() -> None:
    section = "### Added\n- **Lead** (`scripts/x.py`)\n"
    assert rn.highlights(section) == ["* **Lead**"]


def test_release_notes_git_wraps_subprocess(monkeypatch) -> None:
    calls: list = []
    monkeypatch.setattr(rn.subprocess, "run", _fake_run(0, "out", calls))
    assert rn._git("tag") == "out"
    assert calls[0][0] == ["git", "tag"]
    assert calls[0][1]["cwd"] == rn.ROOT


def test_gh_author_reads_login(monkeypatch) -> None:
    calls: list = []
    payload = json.dumps({"author": {"login": "octo"}})
    monkeypatch.setattr(rn.subprocess, "run", _fake_run(0, payload, calls))
    assert rn._gh_author(42) == "octo"
    assert calls[0][0][:4] == ["gh", "pr", "view", "42"]


def test_gh_author_propagates_failure(monkeypatch) -> None:
    monkeypatch.setattr(rn.subprocess, "run", _fake_run(1, ""))
    with pytest.raises(subprocess.CalledProcessError):
        rn._gh_author(1)


def test_release_notes_main_title(capsys) -> None:
    assert rn.main(["v0.0.3", "--title"]) == 0
    assert capsys.readouterr().out == f"{rn.NAME} 0.0.3\n"


def test_release_notes_main_builds_with_refs(monkeypatch, capsys) -> None:
    seen: list = []

    def fake_build(tag, ref, changelog_ref=None):
        seen.append((tag, ref, changelog_ref))
        return "BODY\n"

    monkeypatch.setattr(rn, "build", fake_build)
    assert rn.main(["v0.0.3"]) == 0
    assert rn.main(["v0.0.3", "--ref", "HEAD", "--changelog-ref", "origin/main"]) == 0
    assert seen == [("v0.0.3", "v0.0.3", None), ("v0.0.3", "HEAD", "origin/main")]
    assert capsys.readouterr().out == "BODY\nBODY\n"
