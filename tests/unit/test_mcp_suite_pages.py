# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for Wave C ISO 20022 MCP Suite Product Pages (P2.1, P2.2, P2.6)."""

from __future__ import annotations

import gzip
import json
import re
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    import _path_bootstrap

    _path_bootstrap.ensure()

import build_compliance_pack as cpack
import build_iso20022_mcp as hub
import mcp_tools_explorer as exp
import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "_data" / "mcp"


def _fake_articles_shell() -> str:
    return """<!DOCTYPE html>
<html lang="en-GB">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
    <title>Articles</title>
    <meta name="description" content="Articles listing description.">
    <meta property="og:title" content="Articles">
    <meta property="og:description" content="Articles listing description.">
    <meta property="og:type" content="website">
    <meta property="og:url" content="https://sebastienrousseau.com/articles/">
    <meta property="og:image" content="https://cloudcdn.pro/clients/common/images/buttons/x-black.svg">
    <meta property="og:image:width" content="1200">
    <meta property="og:image:height" content="630">
    <meta name="twitter:card" content="summary">
    <meta name="twitter:title" content="Articles">
    <meta name="twitter:description" content="Articles listing description.">
    <meta name="twitter:image" content="https://cloudcdn.pro/clients/common/images/buttons/x-black.svg">
    <link rel="canonical" href="https://sebastienrousseau.com/articles/">
    <meta name="theme-color" content="#fbfbfd" media="(prefers-color-scheme: light)" />
    <meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)" />
  </head>
  <body>
    <nav><ul class="ap-menu"><li><a href="/articles/index.html">Articles</a></li></ul></nav>
    <div class="ap-lang-menu" role="menu">
      <a class="ap-lang-item" href="/articles/" data-lang="en" role="menuitem">English</a>
      <a class="ap-lang-item" href="/fr/articles/" data-lang="fr" role="menuitem">Francais</a>
    </div>
    <main id="main" class="content ap-section">
      <div class="wrap articles-wrap"><p>OLD LISTING BODY</p></div>
    </main>
    <footer>footer chrome</footer>
    <script type="application/ld+json">
{"@context":"https://schema.org","@graph":[{"@type":"CollectionPage","name":"Articles","url":"https://sebastienrousseau.com/articles"}]}
    </script>
  </body>
</html>
"""


def _render_fake_tool(t: dict[str, Any]) -> str:
    return (
        f'<details class="qa-item ref-tool" id="{t["id"]}">'
        f'<summary class="qa-q"><span class="ref-tool-name"><code>{t["name"]}</code></span>'
        f'<span class="ref-tool-brief">{t["description"]}</span>'
        f'<span class="ref-tool-meta">1 parameter</span></summary>'
        f'<div class="qa-a ref-tool-body"><p class="ref-noparams">Static body.</p></div>'
        "</details>"
    )


def _fake_reference_page(catalog: dict[str, Any]) -> str:
    sections = []
    for srv in catalog["servers"]:
        srv_tools = [t for t in catalog["tools"] if t["server"] == srv["package"]]
        details = "".join(_render_fake_tool(t) for t in srv_tools)
        sections.append(
            f'<section class="newsroom ref-server" id="{srv["id"]}">'
            f"<h2>{srv['package']}</h2>"
            f'<div class="qa-list ref-tools">{details}</div></section>'
        )
    return (
        '<!DOCTYPE html><html lang="en-GB"><head><meta charset="UTF-8"><title>Reference</title></head>'
        '<body><main id="main" class="content ap-section"><div class="wrap">'
        f'<p class="ref-totals">{len(catalog["servers"])} servers · {len(catalog["tools"])} tools.</p>'
        + "".join(sections)
        + "</div></main></body></html>"
    )


def _srgb_relative_luminance(hex_color: str) -> float:
    h = hex_color.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    assert len(h) == 6
    channels = []
    for idx in (0, 2, 4):
        c = int(h[idx : idx + 2], 16) / 255.0
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def _contrast_ratio(fg: str, bg: str) -> float:
    l1 = _srgb_relative_luminance(fg)
    l2 = _srgb_relative_luminance(bg)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def test_tools_json_determinism_and_suite_counts(tmp_path: Path) -> None:
    p1 = exp.write_tools_json(tmp_path, DATA_DIR)
    bytes_1 = p1.read_bytes()
    bytes_2 = exp.write_tools_json(tmp_path, DATA_DIR).read_bytes()
    assert bytes_1 == bytes_2
    raw_text = bytes_1.decode("utf-8")
    assert "\u2014" not in raw_text and "\u2015" not in raw_text

    doc = json.loads(raw_text)
    assert doc["schema_version"] == "1.0.0"
    assert doc["suite"]["server_count"] == 9
    assert doc["suite"]["tool_count"] == 87
    assert doc["suite"]["license"] == "Apache-2.0 OR MIT"
    assert len(doc["servers"]) == 9
    assert len(doc["tools"]) == 87


def test_tools_json_tool_entries_and_taxonomies() -> None:
    doc = exp.load_suite_catalog(DATA_DIR)
    valid_caps = {"generate", "validate", "inspect", "convert", "audit"}
    families_seen = {t["message_family"] for t in doc["tools"]}
    caps_seen = {t["capability"] for t in doc["tools"]}
    assert caps_seen == valid_caps
    expected_families = {
        "pain.001",
        "pacs.008",
        "camt.053",
        "acmt.001",
        "fednow",
        "sepa",
        "cbpr+",
        "readiness",
        "evidence",
    }
    assert expected_families <= families_seen

    first = doc["tools"][0]
    assert first["example_call"]["jsonrpc"] == "2.0"
    assert first["example_call"]["method"] == "tools/call"
    assert first["example_call"]["params"]["name"] == first["name"]
    assert isinstance(first["input_schema"], dict)
    assert isinstance(first["output_schema"], dict)


def test_explorer_cli_and_edge_helpers(tmp_path: Path) -> None:
    assert exp._clean_dashes({"k": ["a \u2014 b", "c\u2015d", 3]}) == {"k": ["a - b", "c-d", 3]}
    assert exp._sample_anyof("opt", [{"type": "null"}]) is None
    assert exp._sample_value("flag", {"type": "boolean"}) is True
    with pytest.raises(SystemExit):
        exp.load_suite_catalog(tmp_path / "missing")
    assert exp.main(["--public-dir", str(tmp_path)]) == 0
    assert (tmp_path / "iso20022-mcp" / "tools.json").is_file()


def test_explorer_html_and_pdf_pagination_fallbacks() -> None:
    catalog = exp.load_suite_catalog(DATA_DIR)
    pre_linked = '<head><link href="/iso20022-mcp/tools.json"></head>'
    assert exp._inject_head_links(pre_linked) == pre_linked

    no_totals = "<html><head></head><body><p>Plain body</p></body></html>"
    assert 'id="mcp-explorer"' not in exp.enhance_reference_html(no_totals, catalog)

    stray_detail = (
        '<head></head><p class="ref-totals">totals</p>'
        '<details class="qa-item ref-tool" id="unknown-tool"><summary>s</summary>'
        "<div>body</div></details>"
    )
    upgraded = exp.enhance_reference_html(stray_detail, catalog)
    assert 'id="unknown-tool">' in upgraded and "data-tool-id=" not in upgraded

    streams = cpack._paginate_pdf_streams([("F1", 9, 16, f"Line {i}") for i in range(70)])
    assert len(streams) == 2 and b"Page 1 of 2" in streams[0] and b"Page 2 of 2" in streams[1]


def test_reference_page_progressive_enhancement_and_bundle_budget(tmp_path: Path) -> None:
    catalog = exp.load_suite_catalog(DATA_DIR)
    ref_dir = tmp_path / "iso20022-mcp-reference"
    ref_dir.mkdir(parents=True)
    ref_html_path = ref_dir / "index.html"
    ref_html_path.write_text(_fake_reference_page(catalog), encoding="utf-8")

    exp.build_explorer_artifacts(tmp_path, DATA_DIR)
    js_bytes = (tmp_path / "_csp" / "mcp-explorer.js").read_bytes() + (
        tmp_path / "_csp" / "mcp-explorer-core.js"
    ).read_bytes()
    assert len(gzip.compress(js_bytes)) < 25 * 1024

    enhanced = ref_html_path.read_text(encoding="utf-8")
    assert exp.enhance_reference_html(enhanced, catalog) == enhanced
    assert "style=" not in enhanced
    assert "\u2014" not in enhanced and "\u2015" not in enhanced
    assert (
        '<link rel="alternate" type="application/json" href="/iso20022-mcp/tools.json">' in enhanced
    )
    assert '<link rel="stylesheet" href="/_csp/mcp-suite.css">' in enhanced
    assert '<script type="module" src="/_csp/mcp-explorer.js"></script>' in enhanced


def test_reference_page_controls_and_static_fallback_intact(tmp_path: Path) -> None:
    catalog = exp.load_suite_catalog(DATA_DIR)
    enhanced = exp.enhance_reference_html(_fake_reference_page(catalog), catalog)
    for token in (
        'type="search"',
        'id="mcp-exp-server"',
        'id="mcp-exp-family"',
        'id="mcp-exp-cap"',
        'aria-live="polite"',
        'href="/iso20022-mcp/tools.json"',
        'href="#tool=pain001-generate_message"',
    ):
        assert token in enhanced
    assert enhanced.count("qa-item ref-tool") == 87
    assert enhanced.count("Static body.") == 87
    assert enhanced.count("Copy as MCP call") == 87


def test_compliance_pack_json_single_source(tmp_path: Path) -> None:
    catalog = exp.load_suite_catalog(DATA_DIR)
    assert cpack.main(["--public-dir", str(tmp_path)]) == 0
    json_bytes_1 = (tmp_path / "iso20022-mcp" / "compliance-pack.json").read_bytes()
    json_path_2, _ = cpack.build_compliance_artifacts(tmp_path / "run2", DATA_DIR)
    assert json_bytes_1 == json_path_2.read_bytes()

    pack = json.loads(json_bytes_1.decode("utf-8"))
    inv = pack["suite_inventory"]
    assert inv["server_count"] == catalog["suite"]["server_count"] == 9
    assert inv["tool_count"] == catalog["suite"]["tool_count"] == 87
    assert inv["license"] == catalog["suite"]["license"] == "Apache-2.0 OR MIT"


def test_compliance_pack_standards_pqc_and_security() -> None:
    pack = cpack.build_compliance_data(data_dir=DATA_DIR)
    raw = json.dumps(pack, ensure_ascii=False)
    assert "\u2014" not in raw and "\u2015" not in raw
    assert pack["standards_coverage"]["swift_cbpr_plus"]["effective_date"] == "2026-11-14"
    assert "DORA" in pack["standards_coverage"]["eu_dora_mapping"]["regulation"]
    assert pack["supply_chain_and_security"]["sbom"]["path"] == "/sbom.cdx.json"
    assert pack["supply_chain_and_security"]["runtime_telemetry"] is False
    authorities = {row["authority"] for row in pack["pqc_migration_key_dates"]}
    assert {"NIST", "FINMA", "G7 Cyber Expert Group"} <= authorities


def test_compliance_pack_pdf_determinism_and_contents(tmp_path: Path) -> None:
    _, pdf_path_1 = cpack.build_compliance_artifacts(tmp_path / "p1", DATA_DIR)
    _, pdf_path_2 = cpack.build_compliance_artifacts(tmp_path / "p2", DATA_DIR)
    pdf_bytes = pdf_path_1.read_bytes()
    assert pdf_bytes == pdf_path_2.read_bytes()
    assert pdf_bytes.startswith(b"%PDF-1.4\n") and pdf_bytes.endswith(b"%%EOF\n")

    pdf_latin1 = pdf_bytes.decode("latin-1")
    assert "\u2014" not in pdf_latin1 and "\u2015" not in pdf_latin1
    for expected in (
        "/BaseFont /Helvetica",
        "/BaseFont /Helvetica-Bold",
        "/BaseFont /Courier",
        "2026-11-14",
        "FIPS 203",
        "FINMA",
        "G7 Cyber Expert Group",
        "/sbom.cdx.json",
        "Apache-2.0 OR MIT",
    ):
        assert expected in pdf_latin1


def test_compliance_pack_pdf_exact_xref_offsets(tmp_path: Path) -> None:
    _, pdf_path = cpack.build_compliance_artifacts(tmp_path, DATA_DIR)
    pdf_bytes = pdf_path.read_bytes()
    pdf_latin1 = pdf_bytes.decode("latin-1")
    startxref_match = re.search(r"startxref\n(\d+)\n%%EOF\n$", pdf_latin1)
    assert startxref_match is not None
    xref_pos = int(startxref_match.group(1))
    assert pdf_bytes[xref_pos : xref_pos + 5] == b"xref\n"
    xref_lines = [
        ln for ln in pdf_latin1[xref_pos:].split("trailer", 1)[0].splitlines()[2:] if ln.strip()
    ]
    assert xref_lines[0] == "0000000000 65535 f "
    for obj_idx, entry in enumerate(xref_lines[1:], start=1):
        prefix = f"{obj_idx} 0 obj\n".encode("ascii")
        offset = int(entry.split()[0])
        assert len(entry) == 19 and pdf_bytes[offset : offset + len(prefix)] == prefix


def test_hub_build_emits_artifacts_and_formspree_section(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    shell_path = tmp_path / "articles" / "index.html"
    shell_path.parent.mkdir(parents=True)
    shell_path.write_text(_fake_articles_shell(), encoding="utf-8")
    out_path = tmp_path / "iso20022-mcp" / "index.html"
    monkeypatch.setattr(hub, "SHELL_SRC", shell_path)
    monkeypatch.setattr(hub, "OUT", out_path)

    assert hub.main() == 0
    for artifact in ("tools.json", "compliance-pack.json", "compliance-pack.pdf"):
        assert (tmp_path / "iso20022-mcp" / artifact).is_file()

    body = out_path.read_text(encoding="utf-8").split("<body", 1)[1]
    assert "style=" not in body and body.index('id="mcp-safety"') < body.index(
        'id="mcp-compliance-pack"'
    )
    cp_block = body.split('id="mcp-compliance-pack"', 1)[1].split("</section>", 1)[0]
    assert "<img" not in cp_block
    for expected in (
        'href="/iso20022-mcp/compliance-pack.pdf"',
        'href="/iso20022-mcp/compliance-pack.json"',
        'action="https://formspree.io/f/xkgwopbd"',
        'name="_resource" value="compliance-pack"',
    ):
        assert expected in cp_block


def _assert_mode_contrast_pairs(css: str, mode: str) -> None:
    pairs = exp.THEME_CONTRAST_PAIRS[mode]
    assert len(pairs) >= 10
    for label, fg, bg in pairs:
        assert fg.lower() in css.lower(), f"{mode} ({label}): {fg} missing from CSS"
        assert bg.lower() in css.lower(), f"{mode} ({label}): {bg} missing from CSS"
        ratio = _contrast_ratio(fg, bg)
        assert ratio >= 7.0, f"{mode} ({label}) {fg}/{bg} = {ratio:.2f}:1 (< 7.0:1)"


def test_scoped_aaa_terminal_css_contrast_and_rules() -> None:
    css = exp.MCP_SUITE_CSS
    assert "\u2014" not in css and "\u2015" not in css
    assert "tabular-nums" in css
    for sel in (".mcp-term", ".mcp-chip", ".mcp-explorer", '[data-theme="dark"]'):
        assert sel in css
    assert "prefers-color-scheme: dark" in css
    assert _contrast_ratio("#fff", "#000") == pytest.approx(21.0)
    _assert_mode_contrast_pairs(css, "light")
    _assert_mode_contrast_pairs(css, "dark")
