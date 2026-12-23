# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/editorial/medium_canonicals.py."""

from __future__ import annotations

import json
from pathlib import Path

import medium_canonicals as mc
import pytest


def _write_fixture(tmp_path: Path, stories: dict) -> tuple[Path, Path]:
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / "2026-12-09-agentic-payments.md").write_text("---\ntitle: A\n---\n", encoding="utf-8")

    pub_json = tmp_path / "publications.json"
    payload = {
        "publications": {
            "ai": {
                "slug": "banking-on-ai",
                "name": "Banking On AI",
                "url": "https://news.bankingonai.co/",
                "medium": "https://medium.com/banking-on-ai",
            }
        },
        "stories": stories,
    }
    pub_json.write_text(json.dumps(payload), encoding="utf-8")
    return pub_json, posts


def test_valid_publications_json_outputs_deterministic_json_and_table(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pub_json, posts = _write_fixture(
        tmp_path,
        {
            "2026-12-09-agentic-payments": {
                "publication": "ai",
                "id": "d26a8918e322",
                "live_from": "2026-12-10",
            }
        },
    )
    rc = mc.main(["--publications", str(pub_json), "--posts-dir", str(posts), "--format", "json"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out == [
        {
            "slug": "2026-12-09-agentic-payments",
            "story_id": "d26a8918e322",
            "publication": "ai",
            "story_url": "https://medium.com/p/d26a8918e322",
            "expected_canonical": "https://sebastienrousseau.com/2026-12-09-agentic-payments/",
            "live_from": "2026-12-10",
        }
    ]

    rc_tbl = mc.main(
        ["--publications", str(pub_json), "--posts-dir", str(posts), "--format", "table"]
    )
    assert rc_tbl == 0
    table_out = capsys.readouterr().out
    assert "d26a8918e322" in table_out
    assert "https://sebastienrousseau.com/2026-12-09-agentic-payments/" in table_out


def test_missing_slug_or_malformed_story_id_exits_nonzero(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    pub_json, posts = _write_fixture(
        tmp_path,
        {
            "2026-12-99-missing-article": {"publication": "ai", "id": "d26a8918e322"},
            "2026-12-09-agentic-payments": {"publication": "ai", "id": "not a valid url/id!!"},
        },
    )
    rc = mc.main(["--publications", str(pub_json), "--posts-dir", str(posts)])
    assert rc == 1
    err = capsys.readouterr().err
    assert "2026-12-99-missing-article" in err
    assert "2026-12-09-agentic-payments" in err


def test_real_repository_publications_json_passes_audit() -> None:
    real_root = Path(__file__).resolve().parents[2]
    records, errors = mc.audit_medium_canonicals(
        real_root / "_data" / "medium" / "publications.json",
        real_root / "_posts",
    )
    assert errors == []
    assert len(records) >= 80


def test_malformed_publications_json_shapes_are_reported(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir()
    (posts / "2026-12-09-ok.md").write_text("---\ntitle: Ok\n---\n", encoding="utf-8")

    # Missing file and invalid JSON
    assert mc.audit_medium_canonicals(tmp_path / "missing.json", posts)[1] != []
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not-json", encoding="utf-8")
    assert mc.audit_medium_canonicals(bad_json, posts)[1] != []

    # Non-dict publications and non-dict stories
    non_dict = tmp_path / "non_dict.json"
    non_dict.write_text(json.dumps({"publications": [], "stories": []}), encoding="utf-8")
    assert len(mc.audit_medium_canonicals(non_dict, posts)[1]) == 2

    # Bad publication entry/URL, bad slug, non-dict story, unknown pub, bad live_from, bad custom URL
    detailed = tmp_path / "detailed.json"
    detailed.write_text(
        json.dumps(
            {
                "publications": {
                    "bad_obj": "not-a-dict",
                    "bad_url": {"url": "http://insecure.example", "medium": "not-a-url"},
                },
                "stories": {
                    "Bad Slug!": "not-a-dict",
                    "2026-12-09-ok": {
                        "id": "d26a8918e322",
                        "publication": "unknown-pub",
                        "live_from": "not-iso-date",
                        "url": "http://not-https.example/story",
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    _recs, errs = mc.audit_medium_canonicals(detailed, posts)
    assert len(errs) >= 6
