# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""scripts/release/check_releases.py: every merged version is a full release."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "release"))
import check_releases as cr

CHANGELOG = """## [0.0.36] - Unreleased
## [0.0.35] - 2026-11-09
## [0.0.34] - 2026-11-08
"""
GOOD_BODY = "## Highlights ⭐️\n* x\n\n## What's Changed\n* y\n\n**Full Changelog**: z\n"


def _sums(names: list[str]) -> str:
    lines = "\n".join(f"{'a' * 64}  {n}" for n in names)
    return f"## Checksums\n\nSHA-256 of every asset attached to this release:\n\n```text\n{lines}\n```\n\n"


def _release(version: str, body: str | None = None, assets: list[str] | None = None) -> dict:
    names = assets if assets is not None else [a.format(n=cr.NAME, v=version) for a in cr.ASSETS]
    if body is None:
        body = GOOD_BODY.replace("**Full", _sums(names) + "**Full") if names else GOOD_BODY
    return {"name": f"{cr.NAME} {version}", "body": body, "assets": [{"name": n} for n in names]}


def test_only_dated_sections_are_released() -> None:
    assert cr.released_versions(CHANGELOG) == ["0.0.35", "0.0.34"]


def test_a_complete_release_passes() -> None:
    assert cr.release_problems("0.0.35", _release("0.0.35")) == []


def test_missing_release_wrong_title_sections_and_assets_are_reported() -> None:
    assert cr.release_problems("0.0.35", None) == ["v0.0.35: no release"]
    bad = _release("0.0.35", body="## Highlights ⭐️\n", assets=[])
    bad["name"] = "v0.0.35"
    problems = cr.release_problems("0.0.35", bad)
    assert any("title 'v0.0.35'" in p for p in problems)
    assert any("What's Changed" in p for p in problems)
    assert sum("asset" in p for p in problems) == len(cr.ASSETS)


def test_a_release_with_assets_lists_each_in_its_checksums() -> None:
    assert cr.release_problems("0.0.35", _release("0.0.35", body=GOOD_BODY)) == [
        "v0.0.35: notes lack '## Checksums'"
    ]
    names = [a.format(n=cr.NAME, v="0.0.35") for a in cr.ASSETS]
    short = GOOD_BODY.replace("**Full", _sums(names[1:]) + "**Full")
    assert cr.release_problems("0.0.35", _release("0.0.35", body=short)) == [
        f"v0.0.35: Checksums lack {names[0]}"
    ]


def test_tags_must_be_annotated_and_signed() -> None:
    assert cr.tag_problems("0.0.35", "", "") == ["v0.0.35: no tag"]
    assert "lightweight" in cr.tag_problems("0.0.35", "commit", "")[0]
    assert "not signed" in cr.tag_problems("0.0.35", "tag", "object abc\n")[0]
    assert cr.tag_problems("0.0.35", "tag", "-----BEGIN SSH SIGNATURE-----") == []


def test_check_walks_every_released_version() -> None:
    def run(*cmd: str) -> str:
        return "tag\n" if cmd[:3] == ("git", "cat-file", "-t") else "-----BEGIN SSH SIGNATURE-----"

    releases = {"0.0.35": _release("0.0.35"), "0.0.34": None}
    problems = cr.check(CHANGELOG, gh_release=releases.get, run=run)
    assert problems == ["v0.0.34: no release"]


def test_releases_older_than_the_pipeline_need_no_artefacts_but_the_rest_do() -> None:
    assert cr.release_problems("0.0.19", _release("0.0.19", assets=[])) == []
    assert cr.release_problems("0.0.20", _release("0.0.20", assets=[]))
    assert max(cr.KNOWN_WITHOUT_ARTEFACTS, key=lambda v: tuple(map(int, v.split(".")))) == "0.0.19"


def test_merged_labels_without_a_section_fail() -> None:
    titles = [
        "feat: 2 Dec article on spot-checking cloud AI (v0.0.73)",
        "feat: link the 2 Dec article to Medium (v0.0.74)",
        "feat: older work (v0.0.41)",
        "chore: no label here",
    ]
    problems = cr.label_problems(titles, ["0.0.73", "0.0.44"])
    assert problems == [
        "v0.0.74: merged as a pull request label but has no dated CHANGELOG section"
    ]


def test_labels_before_the_rule_are_ignored() -> None:
    assert cr.label_problems(["feat: x (v0.0.41)", "feat: y (v0.0.42)"], []) == []


def test_check_reports_missing_labels() -> None:
    problems = cr.check(
        CHANGELOG,
        gh_release=_release,
        run=lambda *a: "tag" if a[2] == "-t" else "-----BEGIN SSH SIGNATURE-----",
        pr_titles=lambda: ["feat: x (v0.0.45)"],
    )
    assert problems == [
        "v0.0.45: merged as a pull request label but has no dated CHANGELOG section"
    ]
