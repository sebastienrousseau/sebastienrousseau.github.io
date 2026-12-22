# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""100%-coverage unit tests for postbuild_lib.corrections_and_trust (WP-S8.4)."""

from __future__ import annotations

from pathlib import Path

import pytest
from postbuild_lib import corrections_and_trust as ct


def test_committed_corrections_yml_loads_and_validates() -> None:
    root = Path(__file__).resolve().parents[2]
    entries = ct.load_corrections(root / "_data" / "corrections.yml")
    assert len(entries) >= 3
    assert any("aa9df79969d2" in e["summary"] for e in entries)


def test_validate_corrections_rejects_empty_or_malformed_entries(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="zero entries"):
        ct.validate_corrections([])

    with pytest.raises(ValueError, match="missing required"):
        ct.validate_corrections([{"date": "2026-12-12", "scope": "x", "summary": ""}])

    with pytest.raises(ValueError, match="ISO date"):
        ct.validate_corrections([{"date": "12-12-2026", "scope": "x", "summary": "Fixed."}])

    empty_yml = tmp_path / "empty.yml"
    empty_yml.write_text("entries: []\n", encoding="utf-8")
    with pytest.raises(ValueError, match="zero entries"):
        ct.load_corrections(empty_yml)

    missing_yml = tmp_path / "missing.yml"
    with pytest.raises(FileNotFoundError):
        ct.load_corrections(missing_yml)


def test_inject_editorial_corrections_replaces_existing_anchor_idempotently() -> None:
    entries = [
        {
            "date": "2026-12-12",
            "scope": "Medium canonical record",
            "summary": "Re-attached story aa9df79969d2 to 2026-06-03 article.",
            "url": "/2026-06-03-agentic-ai-index-banks-autonomy-governance-auditability-2026/",
        },
        {
            "date": "2026-12-10",
            "scope": "Banner metadata",
            "summary": "Corrected pixel dimensions across 1,990 pages.",
        },
    ]
    sample_editorial = (
        "<html><body><main><div class='wrap'>"
        "<h2>Sourcing</h2><p>Primary sources.</p>"
        '<h2 id="corrections">Corrections policy</h2><p>Old text.</p>'
        '<h3 id="corrections-log">Corrections log</h3><ul><li>Old</li></ul>'
        '<h2 id="ai-use">AI assistance disclosure</h2><p>AI text.</p>'
        "</div></main></body></html>"
    )
    injected = ct.inject_editorial_corrections(sample_editorial, entries)
    assert '<section id="corrections"' in injected
    assert injected.count('id="corrections"') == 1
    assert "aa9df79969d2" in injected
    assert (
        'href="/2026-06-03-agentic-ai-index-banks-autonomy-governance-auditability-2026/"'
        in injected
    )
    # Idempotent on second pass
    assert ct.inject_editorial_corrections(injected, entries) == injected


def test_inject_editorial_corrections_fallback_before_main_close_and_noop() -> None:
    entries = [{"date": "2026-12-12", "scope": "Scope", "summary": "Summary."}]
    minimal = "<html><body><main><p>Intro</p></main></body></html>"
    out = ct.inject_editorial_corrections(minimal, entries)
    assert '<section id="corrections"' in out
    assert out.index('<section id="corrections"') < out.index("</main>")

    no_main = "<html><body><p>No main landmark</p></body></html>"
    assert ct.inject_editorial_corrections(no_main, entries) == no_main


def test_inject_trust_footer_inserts_before_footer_close_and_is_idempotent() -> None:
    html_page = (
        "<html><body><main><p>Body</p></main>"
        '<footer class="ap-foot"><div class="wrap"><p>Legal</p></div></footer>'
        "</body></html>"
    )
    out = ct.inject_trust_footer(html_page)
    assert 'class="ap-trust-footer"' in out
    assert 'href="/editorial/#corrections"' in out
    assert 'href="/trust/"' in out
    assert 'href="/build-manifest.json"' in out
    assert "HSBC" in out
    assert out.index('class="ap-trust-footer"') < out.index("</footer>")
    # Idempotent on second call
    assert ct.inject_trust_footer(out) == out

    fr_legal_page = (
        '<html lang="fr-FR"><body><main><p>Corps</p></main>'
        '<footer class="ap-foot"><div class="wrap"><div class="legal">'
        "<p>Mentions</p></div></div></footer></body></html>"
    )
    fr_out = ct.inject_trust_footer(fr_legal_page)
    assert 'href="/fr/normes-editoriales/"' in fr_out
    assert "Journal des rectifications" in fr_out
    assert 'translate="no"' in fr_out

    no_footer = "<html><body><main>No footer</main></body></html>"
    assert ct.inject_trust_footer(no_footer) == no_footer
