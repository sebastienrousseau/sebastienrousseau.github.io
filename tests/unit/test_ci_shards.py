# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Splitting Lighthouse and the visual checks must not drop a check.

Two things can go wrong silently: a page or script that no shard runs, and a
required check that is skipped (which branch protection counts as passed)
instead of failing when a shard fails.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from scripts.seo_and_audit import lighthouse_shard

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / "lighthouserc.json").read_text(encoding="utf-8"))
JOBS = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))["jobs"]
VISUAL_TOOLS = ROOT / ".github/ci-tools/visual"
# sitemap-paths.mjs is imported by the others. design-system-preflight.mjs is an
# older copy of design-system.mjs that ci.yml did not run before the split.
NOT_IN_CI = {"sitemap-paths.mjs", "design-system-preflight.mjs"}


def _step(job: str, name: str) -> dict[str, Any]:
    return next(s for s in JOBS[job]["steps"] if s.get("name") == name)


def _passes(job: str, name: str, **env: str) -> bool:
    script = _step(job, name)["run"]
    return subprocess.run(["bash", "-e", "-c", script], env=env, check=False).returncode == 0


def test_lighthouse_shards_audit_every_page_once() -> None:
    shards = JOBS["lighthouse"]["strategy"]["matrix"]["shard"]
    assert shards == list(range(1, len(shards) + 1))
    configs = [lighthouse_shard.shard_config(CONFIG, n, len(shards)) for n in shards]
    urls = [u for c in configs for u in c["ci"]["collect"]["url"]]
    assert sorted(urls) == sorted(CONFIG["ci"]["collect"]["url"])
    for config in configs:
        assert config["ci"]["assert"] == CONFIG["ci"]["assert"]
        assert config["ci"]["collect"]["numberOfRuns"] == 3


@pytest.mark.parametrize(("shard", "total"), [(0, 3), (4, 3), (11, 11)])
def test_a_shard_with_nothing_to_audit_is_an_error(shard: int, total: int) -> None:
    with pytest.raises(ValueError, match="shard"):
        lighthouse_shard.shard_config(CONFIG, shard, total)


def test_main_writes_the_shard_config(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "rc.json"
    config = str(ROOT / "lighthouserc.json")
    args = ["--config", config, "--shard", "2", "--total", "3", "--out", str(out)]
    assert lighthouse_shard.main(args) == 0
    urls = json.loads(out.read_text(encoding="utf-8"))["ci"]["collect"]["url"]
    assert urls == CONFIG["ci"]["collect"]["url"][1::3]
    assert capsys.readouterr().out.split() == urls


def test_every_visual_tool_runs_in_a_part() -> None:
    parts = JOBS["visual-part"]["strategy"]["matrix"]["part"]
    full = [
        s
        for s in JOBS["visual-part"]["steps"]
        if "matrix.part" in s.get("if", "") and "content-only == 'true'" not in s["if"]
    ]
    used = {re.search(r"matrix\.part == '(\w+)'", s["if"])[1] for s in full}  # type: ignore[index]
    assert used == set(parts)
    ran = set(re.findall(r"visual/([\w-]+\.mjs)", "\n".join(s.get("run", "") for s in full)))
    assert ran == {p.name for p in VISUAL_TOOLS.glob("*.mjs")} - NOT_IN_CI


@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped"])
def test_required_visual_check_fails_unless_every_part_passes(result: str) -> None:
    assert JOBS["visual"]["name"] == "Visual regression (6 pages, 1440 light)"
    assert JOBS["visual"]["if"] == "always()"
    assert JOBS["visual"]["needs"] == "visual-part"
    assert _passes("visual", "Require every visual part", RESULT="success")
    assert not _passes("visual", "Require every visual part", RESULT=result)


@pytest.mark.parametrize(
    ("result", "content_only", "passes"),
    [
        ("success", "", True),
        ("skipped", "true", True),
        ("skipped", "", False),
        ("skipped", "false", False),
        ("failure", "true", False),
        ("failure", "", False),
        ("cancelled", "", False),
    ],
)
def test_deploy_requires_every_lighthouse_shard(
    result: str, content_only: str, passes: bool
) -> None:
    job = JOBS["finalise"]
    assert job["name"] == "Merge pa11y, Lighthouse, deploy"
    assert "lighthouse" in job["needs"]
    assert "lighthouse" not in job["if"], "a condition would skip the check, not fail it"
    name = "Require every Lighthouse shard"
    assert _passes("finalise", name, RESULT=result, CONTENT_ONLY=content_only) is passes
    names = [s.get("name") for s in job["steps"]]
    assert names.index(name) < names.index("Deploy to GitHub Pages")
