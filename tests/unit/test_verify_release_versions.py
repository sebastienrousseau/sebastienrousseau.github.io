# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Tests for scripts/security/verify-release-versions.sh (P0.2 / WP-R1)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "security" / "verify-release-versions.sh"


def _make_fixture_repo(tmp_path: Path, ver: str, commit_epoch: int, tagged_ver: str | None) -> Path:
    repo = tmp_path / "repo"
    (repo / "scripts" / "security").mkdir(parents=True)
    (repo / "docs" / "releases").mkdir(parents=True)
    shutil.copy2(SCRIPT, repo / "scripts" / "security" / "verify-release-versions.sh")

    (repo / "CHANGELOG.md").write_text(
        f"# Changelog\n\n## [{ver}] - 2026-12-01\n\n- Entry.\n",
        encoding="utf-8",
    )
    (repo / "pyproject.toml").write_text(f'[project]\nversion = "{ver}"\n', encoding="utf-8")
    (repo / "CITATION.cff").write_text(f"cff-version: 1.2.0\nversion: {ver}\n", encoding="utf-8")
    (repo / "docs" / "releases" / f"v{ver}.md").write_text(
        "## Highlights ⭐️\n\n* **Release**: summary.\n",
        encoding="utf-8",
    )

    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
        "GIT_AUTHOR_DATE": f"{commit_epoch} +0000",
        "GIT_COMMITTER_DATE": f"{commit_epoch} +0000",
    }
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, env=env)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, env=env)
    subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "commit", "-q", "-m", "chore: release"],
        cwd=repo,
        check=True,
        env=env,
    )
    if tagged_ver:
        subprocess.run(
            ["git", "-c", "tag.gpgSign=false", "tag", f"v{tagged_ver}"],
            cwd=repo,
            check=True,
            env=env,
        )
    return repo


def test_untagged_release_older_than_24h_fails(tmp_path: Path) -> None:
    """CHANGELOG names 0.0.75 committed 30h ago while latest tag is v0.0.44 -> non-zero."""
    commit_ts = 1_765_000_000
    repo = _make_fixture_repo(tmp_path, "0.0.75", commit_ts, tagged_ver="0.0.44")
    env = {**os.environ, "VERIFY_NOW_EPOCH": str(commit_ts + 30 * 3600)}
    proc = subprocess.run(
        ["bash", "scripts/security/verify-release-versions.sh", "--max-untagged-hours", "24"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode != 0
    assert "v0.0.75" in proc.stderr


def test_untagged_release_within_24h_grace_window_passes(tmp_path: Path) -> None:
    """During PR review (<24h after commit), an untagged version still passes."""
    commit_ts = 1_765_000_000
    repo = _make_fixture_repo(tmp_path, "0.0.75", commit_ts, tagged_ver=None)
    env = {**os.environ, "VERIFY_NOW_EPOCH": str(commit_ts + 2 * 3600)}
    proc = subprocess.run(
        ["bash", "scripts/security/verify-release-versions.sh", "--max-untagged-hours", "24"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0


def test_tagged_release_older_than_24h_passes(tmp_path: Path) -> None:
    """Once v0.0.75 is tagged, it passes regardless of age."""
    commit_ts = 1_765_000_000
    repo = _make_fixture_repo(tmp_path, "0.0.75", commit_ts, tagged_ver="0.0.75")
    env = {**os.environ, "VERIFY_NOW_EPOCH": str(commit_ts + 100 * 3600)}
    proc = subprocess.run(
        ["bash", "scripts/security/verify-release-versions.sh", "--max-untagged-hours", "24"],
        cwd=repo,
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0


def test_ci_workflow_verifies_origin_after_site_worker_and_pins_v0_0_6_theme() -> None:
    """site-worker must deploy sebastienrousseau-site BEFORE verify_deploy.py --attestation runs."""
    import yaml

    ci_doc = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    jobs = ci_doc["jobs"]

    theme_sha = jobs["layouts-theme"]["env"]["THEME_SHA"]
    assert theme_sha == "b025ea3e66b7f2d6fb5828e72c251968a3429698"

    finalise_steps = [s.get("name", "") for s in jobs["finalise"]["steps"]]
    assert "Verify the deployed origin" not in finalise_steps

    sw_steps = [s.get("name", "") for s in jobs["site-worker"]["steps"]]
    assert "Deploy sebastienrousseau-site" in sw_steps
    assert "Verify the deployed origin" in sw_steps
    assert sw_steps.index("Deploy sebastienrousseau-site") < sw_steps.index(
        "Verify the deployed origin"
    )
