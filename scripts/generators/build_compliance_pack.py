#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Deterministic Compliance Pack generator for the ISO 20022 MCP Suite.

Produces `<public_dir>/iso20022-mcp/compliance-pack.json` and a byte-identical,
100% pure-Python stdlib PDF-1.4 `<public_dir>/iso20022-mcp/compliance-pack.pdf`
from the same single-source suite catalog as `mcp_tools_explorer.py` and
`build_iso20022_mcp.py`, plus the on-page Compliance Pack & PQC Key-Dates HTML
section (F44: replaces the dropped CBPR+ countdown).
"""

from __future__ import annotations

import html
import json
import sys
import textwrap
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "generators"))

from mcp_tools_explorer import DATA_DIR, PUBLIC_DIR, load_suite_catalog

FORMSPREE_ACTION = "https://formspree.io/f/xkgwopbd"
PdfRow = tuple[str, int, int, str]

PQC_KEY_DATES: tuple[dict[str, str], ...] = (
    {
        "window": "2024-08",
        "display_window": "Aug 2024",
        "authority": "NIST",
        "milestone": (
            "FIPS 203 (ML-KEM), FIPS 204 (ML-DSA) and FIPS 205 (SLH-DSA) "
            "post-quantum cryptographic standards finalised."
        ),
    },
    {
        "window": "2027-Q2",
        "display_window": "Mid-2027",
        "authority": "FINMA",
        "milestone": (
            "Expectation for supervised financial institutions to hold a "
            "board-approved PQC migration strategy and cryptographic inventory."
        ),
    },
    {
        "window": "2027-2028",
        "display_window": "2027-2028",
        "authority": "G7 Cyber Expert Group",
        "milestone": (
            "Financial-sector cryptographic inventory, payment-rail dependency "
            "discovery and high-value settlement prioritisation window."
        ),
    },
)


def _standards_coverage(families: list[str]) -> dict[str, Any]:
    return {
        "iso20022_families": families,
        "legacy_and_mandate_bridges": ["MT101", "MT103", "MT940", "MT942", "AP2", "x402"],
        "swift_cbpr_plus": {
            "effective_date": "2026-11-14",
            "cutover_window": "2026-11-14 to 2026-11-16",
            "status": "Structured and hybrid postal addresses active in production",
            "next_enforcement": (
                "2027-11 point-of-entry rejection of unstructured-only "
                "postal addresses and structured E&I camt.056 / camt.029 transition."
            ),
            "verification_tools": [
                "classify_address",
                "validate_address",
                "repair_address",
                "validate_addresses",
                "check_cbpr_readiness",
                "get_cbpr_cutover_date",
            ],
        },
        "eu_dora_mapping": {
            "regulation": "EU DORA (Regulation (EU) 2022/2554)",
            "disclaimer": (
                "Control-mapping raw material only; no DORA product certification "
                "exists and institutional compliance remains the entity's assessment."
            ),
            "controls": [
                "ICT third-party risk: local stdio execution with zero external runtime calls.",
                "Digital operational resilience testing: deterministic offline XSD validation.",
                "Auditability: 100% open-source dual-licensed code with captured schemas.",
            ],
        },
    }


def _supply_chain_posture(license_id: str) -> dict[str, Any]:
    return {
        "sbom": {
            "format": "CycloneDX JSON",
            "path": "/sbom.cdx.json",
            "url": "https://sebastienrousseau.com/sbom.cdx.json",
        },
        "provenance": (
            "SLSA Build Level 3 provenance attestations emitted via GitHub Actions "
            "OIDC (actions/attest-build-provenance)."
        ),
        "signing": (
            "Sigstore keyless content signing (Fulcio + Rekor cosign bundles and "
            "PEP 740 PyPI Trusted Publishing attestations)."
        ),
        "scorecard": "OpenSSF Scorecard continuous repository security assessment.",
        "runtime_telemetry": False,
        "outbound_network_calls": 0,
        "human_approval_boundary": (
            "All gateway tools are read-only and idempotent; message generation "
            "stays strictly separate from payment dispatch."
        ),
        "license": license_id,
    }


def build_compliance_data(
    catalog: dict[str, Any] | None = None, data_dir: Path | None = None
) -> dict[str, Any]:
    """Build the canonical Compliance Pack dictionary from the single-source catalog."""
    cat = load_suite_catalog(data_dir) if catalog is None else catalog
    servers = cat["servers"]
    suite = cat["suite"]
    families = sorted({fam for srv in servers for fam in srv["message_families"] if "." in fam})
    return {
        "schema_version": "1.0.0",
        "document_title": "ISO 20022 MCP Suite Compliance & Assurance Pack",
        "suite_inventory": {
            "name": suite["name"],
            "license": suite["license"],
            "protocol": suite["protocol"],
            "server_count": suite["server_count"],
            "tool_count": suite["tool_count"],
            "servers": servers,
        },
        "standards_coverage": _standards_coverage(families),
        "pqc_migration_key_dates": [dict(row) for row in PQC_KEY_DATES],
        "supply_chain_and_security": _supply_chain_posture(str(suite["license"])),
    }


def _pdf_escape(text: str) -> str:
    safe = (
        text.replace("\u2014", "-")
        .replace("\u2015", "-")
        .replace("\u00b7", "-")
        .encode("latin-1", "replace")
        .decode("latin-1")
    )
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _wrap_rows(text: str, width: int = 86, lead: int = 13) -> list[PdfRow]:
    return [("F1", 9, lead, line) for line in textwrap.wrap(text, width=width)]


def _build_pdf_lines(pack: dict[str, Any]) -> list[PdfRow]:
    """Return `(font_ref, size_pt, leading_pt, text)` tuples for PDF layout."""
    inv = pack["suite_inventory"]
    std = pack["standards_coverage"]
    sc = pack["supply_chain_and_security"]
    cbpr = std["swift_cbpr_plus"]
    dora = std["eu_dora_mapping"]

    rows: list[PdfRow] = [
        ("F2", 16, 24, pack["document_title"]),
        (
            "F3",
            9,
            16,
            f"Schema v{pack['schema_version']} | {inv['server_count']} servers | "
            f"{inv['tool_count']} tools | Licence: {inv['license']}",
        ),
        ("F2", 12, 20, "1. Suite Inventory & Server Versions"),
    ]
    rows.extend(
        (
            "F3",
            8,
            13,
            f"{s['package']:<25} v{s['version']:<7} ({s['tool_count']:>2} tools) - {s['role']}",
        )
        for s in inv["servers"]
    )
    rows.append(("F2", 12, 20, "2. Standards Coverage (ISO 20022, Swift CBPR+, EU DORA)"))
    rows.extend(_wrap_rows(f"ISO 20022 families: {', '.join(std['iso20022_families'])}.", lead=14))
    rows.extend(
        _wrap_rows(
            f"Swift CBPR+ structured addresses: effective since {cbpr['effective_date']} "
            f"({cbpr['cutover_window']}). {cbpr['next_enforcement']}",
            lead=14,
        )
    )
    rows.extend(_wrap_rows(f"{dora['regulation']}: {dora['disclaimer']}", lead=14))
    for ctl in dora["controls"]:
        rows.extend(_wrap_rows(f"- {ctl}"))

    rows.append(("F2", 12, 20, "3. Post-Quantum Cryptography (PQC) Migration Key Dates"))
    for item in pack["pqc_migration_key_dates"]:
        rows.append(("F3", 9, 14, f"[{item['display_window']}] {item['authority']}"))
        rows.extend(_wrap_rows(f"  {item['milestone']}", width=84))

    rows.append(("F2", 12, 20, "4. Supply-Chain & Security Posture"))
    posture_lines = (
        f"CycloneDX SBOM: {sc['sbom']['path']} ({sc['sbom']['url']})",
        f"Provenance: {sc['provenance']}",
        f"Signing: {sc['signing']}",
        f"Assessment: {sc['scorecard']}",
        "Runtime telemetry: disabled (0 outbound network calls in base servers).",
        f"Operational boundary: {sc['human_approval_boundary']}",
        f"Open-source licence: {sc['license']}",
    )
    for pline in posture_lines:
        rows.extend(_wrap_rows(f"- {pline}"))
    return rows


def _paginate_pdf_streams(lines: list[PdfRow]) -> list[bytes]:
    pages: list[list[PdfRow]] = []
    cur: list[PdfRow] = []
    y = 790
    for font, size, lead, text in lines:
        if y - lead < 62 and cur:
            pages.append(cur)
            cur = []
            y = 790
        cur.append((font, size, lead, text))
        y -= lead
    if cur:
        pages.append(cur)

    streams: list[bytes] = []
    total = len(pages)
    for idx, page_rows in enumerate(pages, start=1):
        cmds = ["BT"]
        y_pos = 790
        for font, size, lead, text in page_rows:
            y_pos -= lead
            cmds.append(f"/{font} {size} Tf")
            cmds.append(f"1 0 0 1 50 {y_pos} Tm ({_pdf_escape(text)}) Tj")
        footer = f"sebastienrousseau.com/iso20022-mcp - Page {idx} of {total}"
        cmds.extend(["/F3 8 Tf", f"1 0 0 1 50 36 Tm ({_pdf_escape(footer)}) Tj", "ET"])
        streams.append(("\n".join(cmds) + "\n").encode("latin-1"))
    return streams


def render_compliance_pdf(pack: dict[str, Any]) -> bytes:
    """Render a deterministic, stdlib-only PDF-1.4 document with exact xref offsets."""
    streams = _paginate_pdf_streams(_build_pdf_lines(pack))
    page_obj_ids = [7 + 2 * i for i in range(len(streams))]
    kids = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects: list[bytes] = [
        b"<< /Type /Catalog /Pages 3 0 R >>",
        (
            b"<< /Title (ISO 20022 MCP Suite Compliance Pack) "
            b"/Author (Sebastien Rousseau) "
            b"/Producer (sebastienrousseau.com deterministic stdlib PDF-1.4) >>"
        ),
        f"<< /Type /Pages /Kids [{kids}] /Count {len(streams)} >>".encode("ascii"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
    ]
    font_res = "/Font << /F1 4 0 R /F2 5 0 R /F3 6 0 R >>"
    for idx, stream in enumerate(streams):
        content_id = page_obj_ids[idx] + 1
        page_dict = (
            f"<< /Type /Page /Parent 3 0 R /MediaBox [0 0 595 842] "
            f"/Resources << {font_res} >> /Contents {content_id} 0 R >>"
        ).encode("ascii")
        content_obj = (
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"endstream"
        )
        objects.extend([page_dict, content_obj])

    buf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = []
    for obj_num, body in enumerate(objects, start=1):
        offsets.append(len(buf))
        buf.extend(f"{obj_num} 0 obj\n".encode("ascii") + body + b"\nendobj\n")

    xref_pos = len(buf)
    size = len(objects) + 1
    buf.extend(f"xref\n0 {size}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets:
        buf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.extend(
        f"trailer\n<< /Size {size} /Root 1 0 R /Info 2 0 R >>\n"
        f"startxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(buf)


def _render_compliance_cards(inv: dict[str, Any]) -> str:
    cards = (
        (
            "INVENTORY",
            f"{inv['server_count']} servers, {inv['tool_count']} captured tools.",
            "Derived from one single-source catalog across the hub, tool reference, "
            "compliance JSON and deterministic PDF.",
        ),
        (
            "STANDARDS & DORA",
            "ISO 20022, Swift CBPR+ and EU DORA mapping.",
            "Covers pain, pacs, camt and acmt families, CBPR+ structured addresses "
            "effective since 2026-11-14, and DORA ICT risk control-mapping material.",
        ),
        (
            "SUPPLY CHAIN",
            "SBOM, SLSA provenance and Sigstore signing.",
            "Published with CycloneDX /sbom.cdx.json, SLSA Build Level 3 provenance, "
            "Sigstore keyless signatures and OpenSSF Scorecard checks.",
        ),
        (
            "LICENCE & PRIVACY",
            "Dual Apache-2.0 OR MIT, zero telemetry.",
            "Runs locally over stdio with zero outbound network calls in base "
            "packages and strict human approval separation.",
        ),
    )
    return "".join(
        '<div class="mcp-cp-card">'
        f'<span class="spk-eyebrow">{html.escape(ey)}</span>'
        f"<h3>{html.escape(ti)}</h3><p>{html.escape(bo)}</p></div>"
        for ey, ti, bo in cards
    )


def _render_pqc_and_form(pack: dict[str, Any], formspree_action: str) -> str:
    pqc_rows = "".join(
        "<tr>"
        f'<th scope="row"><code>{html.escape(r["display_window"])}</code></th>'
        f"<td>{html.escape(r['authority'])}</td>"
        f"<td>{html.escape(r['milestone'])}</td></tr>"
        for r in pack["pqc_migration_key_dates"]
    )
    return (
        '<div class="mcp-table-wrap" role="region" '
        'aria-label="Post-Quantum Cryptography migration key dates" tabindex="0">'
        '<table class="mcp-table mcp-pqc-table">'
        '<caption class="visually-hidden">'
        "Post-Quantum Cryptography migration key dates for financial institutions"
        "</caption><thead><tr>"
        '<th scope="col">Window</th><th scope="col">Authority</th>'
        '<th scope="col">Milestone &amp; payment-system impact</th>'
        f"</tr></thead><tbody>{pqc_rows}</tbody></table></div>"
        f'<form class="mcp-cp-form" method="post" action="{html.escape(formspree_action)}" '
        'aria-label="Compliance Pack updates">'
        '<label class="mcp-cp-label" for="mcp-cp-email">'
        "Receive Compliance Pack and PQC readiness release notifications</label>"
        '<div class="mcp-cp-form-row">'
        '<input id="mcp-cp-email" class="mcp-cp-input" type="email" name="email" '
        'required autocomplete="email" placeholder="compliance@institution.example">'
        '<input type="hidden" name="_subject" value="ISO 20022 MCP Compliance Pack updates">'
        '<input type="hidden" name="_resource" value="compliance-pack">'
        '<button type="submit" class="spk-btn spk-btn-primary">Notify me</button>'
        "</div></form>"
    )


def render_compliance_section(
    pack: dict[str, Any], formspree_action: str = FORMSPREE_ACTION
) -> str:
    """Render the Compliance Pack HTML block for `/iso20022-mcp/` (zero external fetches)."""
    inv = pack["suite_inventory"]
    cbpr = pack["standards_coverage"]["swift_cbpr_plus"]
    chips = (
        f"{inv['server_count']} servers · {inv['tool_count']} tools",
        f"CBPR+ structured addresses · since {cbpr['effective_date']}",
        "CycloneDX SBOM · /sbom.cdx.json",
        "SLSA L3 + Sigstore",
        "OpenSSF Scorecard",
        "0 runtime telemetry",
        str(inv["license"]),
    )
    chips_html = "".join(f'<span class="mcp-chip">{html.escape(c)}</span>' for c in chips)
    return (
        '<div class="mcp-compliance" id="mcp-compliance-pack"><div class="spk-head">'
        '<span class="spk-eyebrow">COMPLIANCE &amp; ASSURANCE PACK</span>'
        "<h2>Audit-ready evidence, built from source.</h2>"
        '<p class="spk-lede">Download the deterministic PDF-1.4 brief or the '
        "machine-readable JSON contract generated from the exact tool captures "
        "in this repository.</p></div>"
        f'<div class="mcp-chips" aria-label="Build-time compliance posture">{chips_html}</div>'
        '<div class="spk-cta-row">'
        '<a href="/iso20022-mcp/compliance-pack.pdf" class="spk-btn spk-btn-primary">'
        "Download Compliance Pack (PDF)</a>"
        '<a href="/iso20022-mcp/compliance-pack.json" class="spk-btn spk-btn-ghost">'
        "compliance-pack.json</a>"
        '<a href="/iso20022-mcp-reference/index.html#mcp-explorer" class="spk-btn spk-btn-ghost">'
        "Tool Schema Explorer</a>"
        '<a href="/iso20022-mcp/tools.json" class="spk-btn spk-btn-ghost">'
        "tools.json</a></div>"
        f'<div class="mcp-cp-grid">{_render_compliance_cards(inv)}</div>'
        + _render_pqc_and_form(pack, formspree_action)
        + "</div>"
    )


def build_compliance_artifacts(
    public_dir: Path = PUBLIC_DIR, data_dir: Path | None = None
) -> tuple[Path, Path]:
    """Write deterministic `compliance-pack.json` and `compliance-pack.pdf`."""
    pack = build_compliance_data(data_dir=data_dir)
    out_dir = public_dir / "iso20022-mcp"
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "compliance-pack.json"
    pdf_path = out_dir / "compliance-pack.pdf"
    json_path.write_text(json.dumps(pack, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    pdf_path.write_bytes(render_compliance_pdf(pack))
    return json_path, pdf_path


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    pub = Path(args[args.index("--public-dir") + 1]) if "--public-dir" in args else PUBLIC_DIR
    json_path, pdf_path = build_compliance_artifacts(pub, DATA_DIR)
    print(f"build_compliance_pack: wrote {json_path} and {pdf_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
