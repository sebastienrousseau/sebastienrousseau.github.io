# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for WP-G2 open-data trackers (CSV schema, Dataset JSON-LD, SVG charts)."""

from __future__ import annotations

import json
import re
from pathlib import Path

import build_trackers as trk
import pytest

SHELL = (
    '<!DOCTYPE html><html lang="en-GB"><head>'
    "<title>Articles | Sebastien Rousseau</title>"
    '<meta name="description" content="Placeholder description">'
    '<meta property="og:title" content="Articles">'
    '<meta property="og:description" content="Placeholder description">'
    '<meta property="og:url" content="https://sebastienrousseau.com/articles/">'
    '<link rel="canonical" href="https://sebastienrousseau.com/articles/">'
    '</head><body><main id="main" class="content"><div class="wrap report-wrap">OLD</div></main>'
    '<script type="application/ld+json">{"@type":"ItemList"}</script></body></html>'
)

_LDJSON_RE = re.compile(
    r'<script\b[^>]*type="application/ld\+json"[^>]*>([\s\S]*?)</script>',
    re.IGNORECASE,
)


def test_committed_trackers_have_at_least_twenty_sourced_rows_each() -> None:
    root = Path(__file__).resolve().parents[2]
    data_dir = root / "_data" / "trackers"
    for slug in ("iso20022-market-infrastructures", "payments-pqc-readiness"):
        csv_path = data_dir / f"{slug}.csv"
        assert csv_path.is_file(), f"missing {csv_path}"
        rows = trk.load_tracker_csv(csv_path)
        assert len(rows) >= 20
        trk.validate_tracker_rows(slug, rows)


def test_validator_rejects_missing_source_url_or_bad_iso_date() -> None:
    bad_url = [
        {
            "id": "row-1",
            "name": "Example Rail",
            "jurisdiction": "UK",
            "category": "RTGS",
            "milestone": "Cutover",
            "status": "Live",
            "effective_date": "2025-07-14",
            "last_verified": "2026-12-15",
            "source_title": "Central Bank",
            "source_url": "http://insecure.example.com",
        }
    ]
    with pytest.raises(ValueError, match="https://"):
        trk.validate_tracker_rows("test", bad_url, min_rows=1)

    bad_date = [{**bad_url[0], "source_url": "https://example.com", "effective_date": "14/07/2025"}]
    with pytest.raises(ValueError, match="ISO date"):
        trk.validate_tracker_rows("test", bad_date, min_rows=1)


def _build_fixture_site(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True)
    shell_path.write_text(SHELL, encoding="utf-8")
    assert trk.build_all(root / "_data" / "trackers", tmp_path, shell_path) == 0


def test_build_trackers_emits_data_pages_jsonld_and_csp_safe_svg(tmp_path: Path) -> None:
    _build_fixture_site(tmp_path)
    assert (tmp_path / "trackers" / "index.html").is_file()
    for slug in ("iso20022-market-infrastructures", "payments-pqc-readiness"):
        json_out = tmp_path / "data" / "trackers" / f"{slug}.json"
        page_out = tmp_path / "trackers" / slug / "index.html"
        assert (tmp_path / "data" / "trackers" / f"{slug}.csv").is_file()
        payload = json.loads(json_out.read_text(encoding="utf-8"))
        assert len(payload["records"]) >= 20

        html_text = page_out.read_text(encoding="utf-8")
        assert "<svg" in html_text and "style=" not in html_text.lower()
        blocks = [json.loads(b) for b in _LDJSON_RE.findall(html_text)]
        assert '"Dataset"' in json.dumps(blocks)

        first = payload["records"][0]
        detail_html = (tmp_path / "trackers" / slug / first["id"] / "index.html").read_text("utf-8")
        assert first["source_url"] in detail_html


def test_build_trackers_titles_and_descriptions_are_unique_and_bounded(tmp_path: Path) -> None:
    _build_fixture_site(tmp_path)
    titles: set[str] = set()
    descs: set[str] = set()
    for page in tmp_path.glob("trackers/**/index.html"):
        txt = page.read_text(encoding="utf-8")
        assert "style=" not in txt.lower()
        t_m = re.search(r"<title>([^<]+)</title>", txt)
        d_m = re.search(r'<meta name="description" content="([^"]+)"', txt)
        assert t_m is not None and d_m is not None
        t_val = trk.unescape_text(t_m.group(1))
        d_val = trk.unescape_text(d_m.group(1))
        assert len(t_val) <= 70 and 70 <= len(d_val) <= 160
        assert t_val not in titles and d_val not in descs
        titles.add(t_val)
        descs.add(d_val)
        article_m = re.search(
            r'<article class="report-article[^"]*"[^>]*>([\s\S]*?)</article>', txt
        )
        assert article_m is not None, f"{page}: missing report-article wrapper"
        plain = re.sub(r"<[^>]+>", " ", article_m.group(1))
        assert len(re.findall(r"[\w'-]+", plain)) >= 300, f"{page}: below 300 words"


def test_build_trackers_error_branches_and_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("wrong,header\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        trk.load_tracker_csv(bad_csv)

    with pytest.raises(ValueError, match="expected >= 20"):
        trk.validate_tracker_rows("test", [])

    row = {
        "id": "dup-id",
        "name": "Example",
        "jurisdiction": "UK",
        "category": "RTGS",
        "milestone": "Live",
        "status": "Live",
        "effective_date": "2025-07-14",
        "last_verified": "2026-12-15",
        "source_title": "Source",
        "source_url": "https://example.com",
    }
    with pytest.raises(ValueError, match="invalid or duplicate id"):
        trk.validate_tracker_rows("test", [row, row], min_rows=1)

    with pytest.raises(ValueError, match="empty required column"):
        trk.validate_tracker_rows("test", [{**row, "status": ""}], min_rows=1)

    assert len(trk._clamp_title("A " * 40)) <= 70
    assert len(trk._clamp_desc("Short.")) >= 70
    assert trk.build_all(public_dir=tmp_path, shell_path=tmp_path / "missing.html") == 1

    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "shell.html"
    shell_path.write_text(SHELL, encoding="utf-8")
    monkeypatch.setattr(trk, "DATA_DIR", root / "_data" / "trackers")
    monkeypatch.setattr(trk, "PUBLIC", tmp_path)
    monkeypatch.setattr(trk, "SHELL_SRC", shell_path)
    assert trk.main() == 0
