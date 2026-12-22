# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for WP-G3 ISO 20022 plain-English message references and copyright gate."""

from __future__ import annotations

import re
from pathlib import Path

import build_message_references as bmr
import pytest

EXPECTED_SLUGS = (
    "pain-001",
    "pain-002",
    "pain-008",
    "pacs-008",
    "pacs-009",
    "pacs-002",
    "pacs-004",
    "camt-052",
    "camt-053",
    "camt-054",
    "acmt-001",
)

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


def test_copyright_gate_catches_verbatim_iso_repository_boilerplate() -> None:
    verbatim_scope = (
        "Scope\n"
        "The CustomerCreditTransferInitiation message is sent by the initiating party "
        "to the forwarding agent or debtor agent."
    )
    verbatim_usage = "Usage\nThe message can be used in a direct or a relay scenario."
    verbatim_pacs = (
        "The FIToFICustomerCreditTransfer message is sent by the debtor agent "
        "to the creditor agent, directly or through other agents."
    )
    assert bmr.check_no_verbatim_iso_boilerplate(verbatim_scope)
    assert bmr.check_no_verbatim_iso_boilerplate(verbatim_usage)
    assert bmr.check_no_verbatim_iso_boilerplate(verbatim_pacs)

    original = (
        "Corporate treasury systems emit pain.001 XML batches to instruct an account-servicing "
        "bank to debit a working-capital account and pay one or more suppliers."
    )
    assert bmr.check_no_verbatim_iso_boilerplate(original) == []


def test_builder_rejects_fixture_with_verbatim_iso_text(tmp_path: Path) -> None:
    refs_dir = tmp_path / "refs"
    refs_dir.mkdir()
    (refs_dir / "pain-001.yml").write_text(
        'slug: "pain-001"\n'
        'code: "pain.001"\n'
        'identifier: "pain.001.001.09"\n'
        'business_area: "Payments Initiation (pain)"\n'
        'plain_name: "Corporate Credit Transfer"\n'
        'summary: "Scope\\nThe CustomerCreditTransferInitiation message is sent by the initiating party."\n'
        'flow_role: "Corporate to bank"\n'
        "fields:\n"
        '  - {xpath: "GrpHdr/MsgId", type: "Max35Text", required: true, meaning: "Unique batch ID"}\n'
        "constraints:\n"
        '  - "MsgId must be unique"\n'
        'sample_xml: "<Document/>"\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="copyright gate"):
        bmr.load_references(refs_dir)


def test_eleven_committed_references_pass_copyright_gate_and_render(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    refs_dir = root / "_data" / "references"
    refs = bmr.load_references(refs_dir)
    assert tuple(r["slug"] for r in refs) == tuple(sorted(EXPECTED_SLUGS))
    assert len(refs) == 11

    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True)
    shell_path.write_text(SHELL, encoding="utf-8")

    assert bmr.build_all(refs_dir=refs_dir, public_dir=tmp_path, shell_path=shell_path) == 0
    hub = tmp_path / "iso20022-references" / "index.html"
    assert hub.is_file()

    for slug in EXPECTED_SLUGS:
        page = tmp_path / "iso20022-references" / slug / "index.html"
        assert page.is_file()
        txt = page.read_text(encoding="utf-8")
        assert "&lt;Document" in txt
        t_m = re.search(r"<title>([^<]+)</title>", txt)
        d_m = re.search(r'<meta name="description" content="([^"]+)"', txt)
        assert t_m and len(t_m.group(1)) <= 70
        assert d_m and 70 <= len(d_m.group(1)) <= 160


def test_message_references_error_branches_and_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(FileNotFoundError):
        bmr.load_references(tmp_path / "no-such-dir")

    bad_dir = tmp_path / "bad_refs"
    bad_dir.mkdir()
    (bad_dir / "incomplete.yml").write_text('slug: "pain-001"\n', encoding="utf-8")
    with pytest.raises(ValueError, match="missing required keys"):
        bmr.load_references(bad_dir)

    assert len(bmr._fit_desc("Short text.")) >= 70
    long_ref = {
        "slug": "x-001",
        "code": "pain.999",
        "identifier": "pain.999.001.01",
        "business_area": "Payments",
        "plain_name": "Extraordinarily Verbose Wholesale Settlement Instruction Reference Name",
        "summary": "Short summary.",
        "flow_role": "Debtor to creditor.",
        "fields": [],
        "constraints": [],
        "sample_xml": "<Document/>",
    }
    rendered = bmr._render_reference_page(long_ref, SHELL)
    assert "Extraordinarily" in rendered

    assert bmr.build_all(public_dir=tmp_path, shell_path=tmp_path / "missing.html") == 1

    root = Path(__file__).resolve().parents[2]
    shell_path = tmp_path / "shell.html"
    shell_path.write_text(SHELL, encoding="utf-8")
    monkeypatch.setattr(bmr, "REFS_DIR", root / "_data" / "references")
    monkeypatch.setattr(bmr, "PUBLIC", tmp_path)
    monkeypatch.setattr(bmr, "SHELL_SRC", shell_path)
    assert bmr.main() == 0
