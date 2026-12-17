# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""House style: no em dash (U+2014), in the repository or on the site,
and no horizontal bar (U+2015), the dash Japanese writes.

The one exception is a Sigstore bundle: its Rekor checkpoint is a signed
note, whose format puts the character before each signature line, and
editing it would break the signature. Code that must match the character
writes it as an escape. ``scripts/editorial/strip_em_dashes.py`` replaces
the ones that slip in."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "public"
sys.path.insert(0, str(ROOT / "scripts" / "editorial"))

from strip_em_dashes import count_in

_SIGNED = ("sigstore-bundles/", "sigstore/")
_FIX = "run python3 scripts/editorial/strip_em_dashes.py on them"


def _offenders(paths: list[Path], root: Path) -> list[str]:
    found = []
    for path in paths:
        rel = path.relative_to(root).as_posix()
        if rel.startswith(_SIGNED):
            continue
        try:
            text = path.read_text("utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if count_in(path, text):
            found.append(f"{rel}: {count_in(path, text)}")
    return found


def test_no_tracked_file_holds_an_em_dash() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    paths = [ROOT / rel for rel in listed.split("\0") if rel and (ROOT / rel).is_file()]
    offenders = _offenders(paths, ROOT)
    assert not offenders, f"em dashes in {len(offenders)} file(s), {_FIX}:\n" + "\n".join(
        offenders[:20]
    )


@pytest.mark.skipif(not (PUBLIC / "index.html").is_file(), reason="public/ not built")
def test_no_built_page_holds_an_em_dash() -> None:
    pages = [
        p
        for p in PUBLIC.rglob("*")
        if p.is_file() and p.suffix in {".html", ".xml", ".json", ".txt", ".md", ".jsonl"}
    ]
    offenders = _offenders(pages, PUBLIC)
    assert not offenders, f"em dashes in {len(offenders)} built file(s):\n" + "\n".join(
        offenders[:20]
    )


def test_the_signed_bundles_are_the_only_exception(tmp_path: Path) -> None:
    (tmp_path / "sigstore-bundles").mkdir()
    bundle = tmp_path / "sigstore-bundles" / "a.bundle"
    bundle.write_text("\u2014 rekor.sigstore.dev\n", encoding="utf-8")
    page = tmp_path / "page.md"
    page.write_text("a \u2014 b\n", encoding="utf-8")
    data = tmp_path / "data.json"
    data.write_text('{"a": "x \\u2014 y"}\n', encoding="utf-8")
    blob = tmp_path / "blob.bin"
    blob.write_bytes(b"\xff\xfe")
    assert _offenders([bundle, page, data, blob], tmp_path) == ["page.md: 1", "data.json: 1"]
