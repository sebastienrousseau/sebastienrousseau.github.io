# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for WP-S8.2 verified numbers, WP-S8.5 snapshots, and WP-G8 AI panel."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import build_trust as btr
import pytest
import test_verified_numbers as gate

SHELL = (
    '<!DOCTYPE html><html lang="en-GB"><head>'
    "<title>Articles | Sebastien Rousseau</title>"
    '<meta name="description" content="Placeholder description">'
    '<meta property="og:title" content="Articles">'
    '<meta property="og:description" content="Placeholder description">'
    '<meta property="og:url" content="https://sebastienrousseau.com/articles/">'
    '<link rel="canonical" href="https://sebastienrousseau.com/articles/">'
    '</head><body><main id="main" class="content"><div class="wrap report-wrap">OLD</div></main></body></html>'
)


def test_speaking_validator_rejects_delivered_talk_without_programme_url() -> None:
    bad = [{"title": "Board Keynote", "status": "delivered"}]
    assert gate.check_speaking_programme_urls(bad) != []
    good = [
        {
            "title": "Board Keynote",
            "status": "delivered",
            "programme_url": "https://example.org/programme",
        }
    ]
    assert gate.check_speaking_programme_urls(good) == []


def test_ai_panel_age_gate_detects_stale_panel() -> None:
    root = Path(__file__).resolve().parents[2]
    csv_path = root / "_data" / "proof" / "ai-panel.csv"
    assert gate.check_ai_panel(csv_path, ref_date=date(2026, 12, 21)) == []
    stale = gate.check_ai_panel(csv_path, ref_date=date(2027, 6, 1))
    assert any("days old" in d for d in stale)


def test_dataset_snapshots_cover_every_index_article() -> None:
    root = Path(__file__).resolve().parents[2]
    data_dir = root / "_data"
    assert (
        gate.check_dataset_snapshots(data_dir / "datasets.json", data_dir / "proof" / "snapshots")
        == []
    )


def test_build_trust_renders_verified_numbers_vitals_and_ai_panel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True)
    shell_path.write_text(SHELL, encoding="utf-8")

    monkeypatch.setattr(btr, "PUBLIC", tmp_path)
    monkeypatch.setattr(btr, "SHELL_SRC", shell_path)
    monkeypatch.setattr(btr, "RECOGNITION_YML", root / "_data" / "proof" / "recognition.yml")
    monkeypatch.setattr(
        btr, "METRICS_SOURCES_JSON", root / "_data" / "proof" / "metrics-sources.json"
    )
    monkeypatch.setattr(btr, "VITALS_JSON", root / "_data" / "proof" / "vitals.json")
    monkeypatch.setattr(btr, "AI_PANEL_CSV", root / "_data" / "proof" / "ai-panel.csv")

    assert btr.main() == 0
    assert (tmp_path / "data" / "metrics-sources.json").is_file()
    trust_html = (tmp_path / "trust" / "index.html").read_text(encoding="utf-8")
    assert 'href="/data/metrics-sources.json"' in trust_html
    assert "Awaiting 28-day field sample" in trust_html
    assert "Who is Sebastien Rousseau?" in trust_html
    assert gate.main(public=tmp_path, data_dir=root / "_data") == 0


def test_build_trust_optional_fallbacks_and_measured_panel_rate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True, exist_ok=True)
    shell_path.write_text(SHELL, encoding="utf-8")

    monkeypatch.setattr(btr, "PUBLIC", tmp_path)
    monkeypatch.setattr(btr, "SHELL_SRC", shell_path)
    monkeypatch.setattr(btr, "RECOGNITION_YML", tmp_path / "missing-rec.yml")
    monkeypatch.setattr(btr, "METRICS_SOURCES_JSON", tmp_path / "missing-sources.json")
    monkeypatch.setattr(btr, "VITALS_JSON", tmp_path / "missing-vitals.json")
    monkeypatch.setattr(btr, "AI_PANEL_CSV", tmp_path / "missing-panel.csv")
    assert btr.main() == 0
    assert (
        btr._panel_rate_label([{"mentioned": "yes"}, {"mentioned": "no"}]) == "1 / 2 measured runs"
    )
