# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""scripts/release/release_checksums.py: the Checksums section of a release."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "release"))
import check_releases as cr
import release_checksums as rc

BODY = "## Highlights ⭐️\n\n* x\n\n## What's Changed\n\n* y\n\n**Full Changelog**: z\n"
FILES = {"site.tar.gz": b"tar", "site.zip": b"zip"}


def _h(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fake_gh(files: dict[str, bytes], body: str, edits: list[str]):
    def gh(*args: str) -> str:
        if args[0] == "api":
            assets = [{"name": n, "digest": f"sha256:{_h(d)}"} for n, d in files.items()]
            return json.dumps({"body": edits[-1] if edits else body, "assets": assets})
        if args[:2] == ("release", "download"):
            Path(args[-1], "SHA256SUMS").write_bytes(files["SHA256SUMS"])
            return ""
        if args[:2] == ("release", "edit"):
            edits.append(Path(args[-1]).read_text())
            return ""
        raise AssertionError(args)

    return gh


def test_section_sits_between_whats_changed_and_full_changelog() -> None:
    out = rc.with_checksums(BODY, rc.section([("b" * 64, "z.zip"), ("a" * 64, "a.tgz")]))
    assert out.index("## What's Changed") < out.index("## Checksums") < out.index("**Full")
    assert f"```text\n{'a' * 64}  a.tgz\n{'b' * 64}  z.zip\n```" in out
    assert rc.INTRO in out


def test_rewriting_replaces_the_section_instead_of_adding_one() -> None:
    once = rc.with_checksums(BODY, rc.section([("a" * 64, "old.zip")]))
    twice = rc.with_checksums(once, rc.section([("c" * 64, "new.zip")]))
    assert twice.count("## Checksums") == 1
    assert "old.zip" not in twice and "new.zip" in twice
    assert rc.with_checksums(twice, rc.section([("c" * 64, "new.zip")])) == twice


def test_notes_without_full_changelog_get_the_section_at_the_end() -> None:
    assert rc.with_checksums("## Highlights ⭐️\n", "## Checksums\n").endswith("## Checksums\n")


def test_sha256sums_must_match_the_downloaded_files() -> None:
    actual = {"a": "1" * 64, "b": "2" * 64}
    assert rc.mismatches(f"{'1' * 64}  a\n{'2' * 64} *b\n\n", actual) == []
    assert rc.mismatches(f"{'0' * 64}  a\n{'2' * 64}  c\n", actual) == ["a", "c"]


def test_update_writes_a_section_the_release_check_accepts() -> None:
    files = dict(FILES)
    files["SHA256SUMS"] = "".join(f"{_h(d)}  {n}\n" for n, d in FILES.items()).encode()
    edits: list[str] = []
    gh = _fake_gh(files, BODY, edits)
    assert rc.update("v0.0.75", gh) == "v0.0.75: Checksums written for 3 assets"
    assert rc.update("v0.0.75", gh) == "v0.0.75: Checksums already current"
    assert len(edits) == 1
    for name, data in files.items():
        assert f"{_h(data)}  {name}" in edits[0]
    release = {"assets": [{"name": n} for n in files]}
    assert cr._checksum_problems("0.0.75", edits[0], release) == []


def test_update_refuses_assets_that_do_not_match_sha256sums() -> None:
    files = dict(FILES, SHA256SUMS=f"{'0' * 64}  site.zip\n".encode())
    with pytest.raises(SystemExit, match=r"does not match site\.zip"):
        rc.update("v0.0.75", _fake_gh(files, BODY, []))


def test_an_asset_without_a_github_digest_stops_the_run() -> None:
    with pytest.raises(SystemExit, match="no SHA-256 digest"):
        rc.digests([{"name": "a.zip", "digest": None}])
    assert rc.digests([{"name": "a.zip", "digest": "sha256:ab"}]) == {"a.zip": "ab"}


def test_a_release_without_assets_is_left_alone() -> None:
    edits: list[str] = []
    assert rc.update("v0.0.5", _fake_gh({}, BODY, edits)) == "v0.0.5: no assets, notes unchanged"
    assert edits == []


def test_main_needs_a_tag(capsys: pytest.CaptureFixture[str]) -> None:
    assert rc.main([]) == 2
    assert "usage" in capsys.readouterr().err
