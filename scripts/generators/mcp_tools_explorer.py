#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""ISO 20022 MCP Suite Tool Schema Explorer & AAA Terminal Theme generator.

Single source of truth for the nine-server suite inventory, versioned
``/iso20022-mcp/tools.json`` schema contract, progressive-enhancement explorer
markup on ``/iso20022-mcp-reference/``, and the scoped WCAG 2.2 AAA (>= 7.0:1)
terminal product identity stylesheet ``/_csp/mcp-suite.css``.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "_data" / "mcp"
PUBLIC_DIR = ROOT / "public"
JS_SRC_DIR = ROOT / "assets" / "js" / "mcp-explorer"

SUITE_NAME = "ISO 20022 MCP Suite"
SUITE_LICENSE = "Apache-2.0 OR MIT"
MCP_PROTOCOL = "2024-11-05"


_SERVERS_TABLE = """
gateway|tool_schemas.json|iso20022-mcp|0.0.18|Gateway and discovery|multi-family|pain.001,pacs.008,camt.053,acmt.001|SEPA,SWIFT CBPR+,FedNow,CHAPS,TARGET2,HVPS+|uvx --from "iso20022-mcp[all]" iso20022-mcp
pain001|pain001-mcp.tools.json|pain001-mcp|0.0.98|Customer payment initiation|pain.001|pain.001,pain.008,pain.002,sepa|SEPA,SWIFT CBPR+,FedNow,CHAPS,TARGET2|uvx pain001-mcp
pacs008|pacs008-mcp.tools.json|pacs008-mcp|0.0.15|Interbank settlement and returns|pacs.008|pacs.008,pacs.004,pacs.002,cbpr+,fednow,sepa|SWIFT CBPR+,SEPA,FedNow,CHAPS,TARGET2,HVPS+|uvx pacs008-mcp
camt053|camt053-mcp.tools.json|camt053-mcp|0.0.26|Statement reporting and audit|camt.053|camt.053,camt.052,cbpr+,readiness,evidence|SWIFT CBPR+,SEPA,HVPS+|uvx camt053-mcp
reconcile|reconcile-mcp.tools.json|reconcile-mcp|0.0.8|Explainable reconciliation|camt.053|camt.053,pain.001,evidence|Cross-rail ledger matching|uvx reconcile-mcp
camt-exceptions|camt-exceptions.tools.json|camt-exceptions|0.0.22|Exceptions and investigations|camt.056|camt.056,camt.029,cbpr+|SWIFT CBPR+ E&I,SEPA,TARGET2|uvx --from camt-exceptions camt-exceptions-mcp
ap2|ap2-iso20022.tools.json|ap2-iso20022|0.0.8|Agentic mandate bridge|pain.001|pain.001,pacs.008,sepa,cbpr+,fednow|SEPA,SWIFT CBPR+,FedNow|uvx --from ap2-iso20022 ap2-iso20022-mcp
acmt001|acmt001-mcp.tools.json|acmt001-mcp|0.0.15|Account management|acmt.001|acmt.001|ISO 20022 account lifecycle|uvx acmt001-mcp
bankstatementparser|bankstatementparser-mcp.tools.json|bankstatementparser-mcp|0.0.38|Multi-format statement ingestion|camt.053|camt.053,pain.001|All bank statement formats|uvx bankstatementparser-mcp
"""


def _parse_server_row(row: str) -> dict[str, Any]:
    sid, file, pkg, ver, role, dfam, fams, rails, cli = row.split("|")
    return {
        "id": sid,
        "file": file,
        "package": pkg,
        "version": ver,
        "role": role,
        "default_family": dfam,
        "families": fams.split(","),
        "rails": rails.split(","),
        "cli": cli,
        "repository": f"https://github.com/sebastienrousseau/{pkg}",
    }


SUITE_SERVERS: tuple[dict[str, Any], ...] = tuple(
    _parse_server_row(ln) for ln in _SERVERS_TABLE.strip().splitlines()
)

THEME_CONTRAST_PAIRS: dict[str, list[tuple[str, str, str]]] = {
    "light": [
        ("surface ink on surface bg", "#111827", "#ffffff"),
        ("surface muted on surface bg", "#374151", "#ffffff"),
        ("panel ink on panel bg", "#111827", "#f3f6fa"),
        ("panel muted on panel bg", "#374151", "#f3f6fa"),
        ("brand blue accent on surface bg", "#0046a6", "#ffffff"),
        ("brand blue accent on panel bg", "#0046a6", "#f3f6fa"),
        ("primary button ink on brand blue", "#ffffff", "#0046a6"),
        ("status chip ink on chip bg", "#0b2547", "#e6effc"),
        ("terminal code on terminal bg", "#f0f6fc", "#0b1017"),
        ("terminal bar title on bar bg", "#d0d9e4", "#141c26"),
        ("terminal JSON key on terminal bg", "#8cc0ff", "#0b1017"),
        ("terminal JSON string on terminal bg", "#a5d6ff", "#0b1017"),
        ("terminal JSON number on terminal bg", "#e2e8f0", "#0b1017"),
        ("terminal JSON keyword on terminal bg", "#79c0ff", "#0b1017"),
        ("terminal JSON punctuation on terminal bg", "#b1bac4", "#0b1017"),
    ],
    "dark": [
        ("surface ink on surface bg", "#f5f7fa", "#0b1118"),
        ("surface muted on surface bg", "#c4cdd8", "#0b1118"),
        ("panel ink on panel bg", "#f5f7fa", "#141d27"),
        ("panel muted on panel bg", "#c4cdd8", "#141d27"),
        ("brand blue accent on surface bg", "#8cc0ff", "#0b1118"),
        ("brand blue accent on panel bg", "#8cc0ff", "#141d27"),
        ("primary button ink on brand blue", "#0b1118", "#8cc0ff"),
        ("status chip ink on chip bg", "#e6f0ff", "#132946"),
        ("terminal code on terminal bg", "#f0f6fc", "#080c12"),
        ("terminal bar title on bar bg", "#d0d9e4", "#111822"),
        ("terminal JSON key on terminal bg", "#8cc0ff", "#080c12"),
        ("terminal JSON string on terminal bg", "#a5d6ff", "#080c12"),
        ("terminal JSON number on terminal bg", "#e2e8f0", "#080c12"),
        ("terminal JSON keyword on terminal bg", "#79c0ff", "#080c12"),
        ("terminal JSON punctuation on terminal bg", "#b1bac4", "#080c12"),
    ],
}

MCP_SUITE_CSS = """/* SPDX-License-Identifier: Apache-2.0 OR MIT */
/* Scoped WCAG 2.2 AAA (>= 7.0:1) terminal product identity for ISO 20022 MCP Suite */
:root{--mcp-ui-bg:#ffffff;--mcp-ui-panel:#f3f6fa;--mcp-ui-ink:#111827;--mcp-ui-mute:#374151;--mcp-ui-accent:#0046a6;--mcp-ui-accent-ink:#ffffff;--mcp-ui-line:#cbd5e1;--mcp-chip-bg:#e6effc;--mcp-chip-ink:#0b2547;--mcp-term-bg:#0b1017;--mcp-term-bar-bg:#141c26;--mcp-term-bar-ink:#d0d9e4;--mcp-term-ink:#f0f6fc;--mcp-tok-key:#8cc0ff;--mcp-tok-str:#a5d6ff;--mcp-tok-num:#e2e8f0;--mcp-tok-kw:#79c0ff;--mcp-tok-punct:#b1bac4}
[data-theme="dark"]{--mcp-ui-bg:#0b1118;--mcp-ui-panel:#141d27;--mcp-ui-ink:#f5f7fa;--mcp-ui-mute:#c4cdd8;--mcp-ui-accent:#8cc0ff;--mcp-ui-accent-ink:#0b1118;--mcp-ui-line:#334155;--mcp-chip-bg:#132946;--mcp-chip-ink:#e6f0ff;--mcp-term-bg:#080c12;--mcp-term-bar-bg:#111822;--mcp-term-bar-ink:#d0d9e4;--mcp-term-ink:#f0f6fc}
@media (prefers-color-scheme: dark){html:not([data-theme="light"]){--mcp-ui-bg:#0b1118;--mcp-ui-panel:#141d27;--mcp-ui-ink:#f5f7fa;--mcp-ui-mute:#c4cdd8;--mcp-ui-accent:#8cc0ff;--mcp-ui-accent-ink:#0b1118;--mcp-ui-line:#334155;--mcp-chip-bg:#132946;--mcp-chip-ink:#e6f0ff;--mcp-term-bg:#080c12;--mcp-term-bar-bg:#111822;--mcp-term-bar-ink:#d0d9e4;--mcp-term-ink:#f0f6fc}}
.iso20022-mcp-page .spk-num,.iso20022-mcp-page .mcp-table,.ref-index-count,.ref-tool-meta,.mcp-term,.mcp-chip,.mcp-explorer,.mcp-compliance{font-variant-numeric:tabular-nums}
.mcp-term{background:var(--mcp-term-bg);color:var(--mcp-term-ink);border:1px solid var(--mcp-ui-line);border-radius:14px}
.iso20022-mcp-page .mcp-term-bar{background:var(--mcp-term-bar-bg)}
.iso20022-mcp-page .mcp-term-title{color:var(--mcp-term-bar-ink)}
.mcp-chips{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}
.mcp-chip{display:inline-flex;align-items:center;gap:8px;padding:4px 12px;border-radius:999px;border:1px solid var(--mcp-ui-line);background:var(--mcp-chip-bg);color:var(--mcp-chip-ink);font-family:var(--type-mono,ui-monospace,monospace);font-size:var(--fs-micro);font-weight:600;letter-spacing:.02em;text-decoration:none}
.mcp-explorer{margin:28px 0 32px;padding:24px;border-radius:20px;border:1px solid var(--mcp-ui-line);background:var(--mcp-ui-panel);color:var(--mcp-ui-ink)}
.mcp-explorer-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:12px 20px;margin-block-end:16px}
.mcp-explorer-title{margin:0;font-size:var(--fs-h4);font-weight:600;color:var(--mcp-ui-ink)}
.mcp-explorer-controls{display:grid;grid-template-columns:minmax(14rem,2fr) repeat(3,minmax(9rem,1fr)) auto;gap:12px;align-items:end}
@media (max-width:920px){.mcp-explorer-controls{grid-template-columns:1fr 1fr}}
@media (max-width:560px){.mcp-explorer-controls{grid-template-columns:1fr}}
.mcp-explorer-field{display:flex;flex-direction:column;gap:4px}
.mcp-explorer-label{font-family:var(--type-mono,ui-monospace,monospace);font-size:var(--fs-micro);font-weight:600;text-transform:uppercase;letter-spacing:.06em;color:var(--mcp-ui-mute)}
.mcp-explorer-input,.mcp-explorer-select{width:100%;min-height:44px;padding:8px 12px;border-radius:12px;border:1px solid var(--mcp-ui-line);background:var(--mcp-ui-bg);color:var(--mcp-ui-ink);font-family:inherit;font-size:var(--fs-small)}
.mcp-explorer-btn{min-height:44px;padding:8px 16px;border-radius:12px;border:1px solid var(--mcp-ui-accent);background:var(--mcp-ui-accent);color:var(--mcp-ui-accent-ink);font-family:var(--type-mono,ui-monospace,monospace);font-size:var(--fs-micro);font-weight:600;cursor:pointer}
.mcp-explorer-btn-ghost{background:var(--mcp-ui-bg);color:var(--mcp-ui-accent)}
.mcp-explorer-status{margin:12px 0 0;font-family:var(--type-mono,ui-monospace,monospace);font-size:var(--fs-meta);color:var(--mcp-ui-mute)}
.mcp-explorer-meta{margin-block-start:16px;padding-block-start:12px;border-block-start:1px solid var(--mcp-ui-line)}
.mcp-explorer-actions{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-block-end:12px}
.mcp-explorer-deeplink{font-family:var(--type-mono,ui-monospace,monospace);font-size:var(--fs-micro);color:var(--mcp-ui-accent);text-decoration:underline}
.mcp-explorer-schema>summary{cursor:pointer;font-family:var(--type-mono,ui-monospace,monospace);font-size:var(--fs-micro);font-weight:600;color:var(--mcp-ui-accent);padding:8px 0}
.mcp-explorer-code{margin:8px 0 0;padding:12px 16px;overflow-x:auto;font-family:var(--type-mono,ui-monospace,monospace);font-size:var(--fs-micro);line-height:1.55}
.mcp-explorer-code code{background:transparent;color:var(--mcp-term-ink);padding:0;border:0;white-space:pre}
.mcp-tok-key{color:var(--mcp-tok-key);font-weight:600}
.mcp-tok-string{color:var(--mcp-tok-str)}
.mcp-tok-number{color:var(--mcp-tok-num)}
.mcp-tok-boolean,.mcp-tok-null{color:var(--mcp-tok-kw);font-weight:600}
.mcp-tok-punct,.mcp-tok-plain{color:var(--mcp-tok-punct)}
.mcp-compliance{margin-block-start:52px;padding-block-start:32px;border-block-start:1px solid var(--mcp-ui-line)}
.mcp-cp-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;margin:24px 0}
@media (max-width:760px){.mcp-cp-grid{grid-template-columns:1fr}}
.mcp-cp-card{padding:24px;border-radius:20px;border:1px solid var(--mcp-ui-line);background:var(--mcp-ui-panel);color:var(--mcp-ui-ink)}
.mcp-cp-card h3{margin:4px 0 8px;font-size:var(--fs-h4);color:var(--mcp-ui-ink)}
.mcp-cp-card p{margin:0;font-size:var(--fs-small);color:var(--mcp-ui-mute)}
.mcp-cp-form{margin-block-start:32px;padding:24px;border-radius:20px;border:1px solid var(--mcp-ui-line);background:var(--mcp-ui-panel)}
.mcp-cp-label{display:block;margin-block-end:12px;font-size:var(--fs-small);font-weight:600;color:var(--mcp-ui-ink)}
.mcp-cp-form-row{display:flex;flex-wrap:wrap;gap:12px}
.mcp-cp-input{flex:1 1 16rem;min-height:44px;padding:8px 16px;border-radius:12px;border:1px solid var(--mcp-ui-line);background:var(--mcp-ui-bg);color:var(--mcp-ui-ink);font-family:inherit;font-size:var(--fs-small)}
"""

_FAMILY_GROUPS: dict[str, str] = {
    "sepa": "validate_payment_scheme",
    "fednow": "list_schemes get_scheme validate_scheme",
    "cbpr+": "classify_address validate_address repair_address validate_addresses",
    "readiness": "check_cbpr_readiness get_cbpr_cutover_date",
    "evidence": "cite_rulebook list_rulebook_clauses export_journal reconcile explain_match run_sandbox_scenario",
    "camt.053": "parse_camt053 normalize_camt053",
    "pain.001": "normalize_pain001 to_pain001",
    "pacs.008": "to_pacs008",
}
_FAMILY_BY_TOOL = {t: fam for fam, names in _FAMILY_GROUPS.items() for t in names.split()}

_CAP_GROUPS: dict[str, str] = {
    "generate": "generate generate_message generate_message_async generate_message_from_file generate_reversal",
    "audit": "reconcile explain_match run_sandbox_scenario check_cbpr_readiness cite_rulebook list_rulebook_clauses check_mandate",
    "convert": (
        "convert_mt101 convert_mt103 convert_mt940_to_camt053 convert_mt942 migrate_records "
        "repair_address sanitize_to_iso20022_charset normalize_ap2 normalize_x402 "
        "to_pain001 to_pacs008 normalize_pain001 normalize_camt053 export_journal"
    ),
}
_CAPABILITY_BY_TOOL = {t: cap for cap, names in _CAP_GROUPS.items() for t in names.split()}

_PRIMITIVE_SAMPLES: dict[str, Any] = {"boolean": True, "integer": 1, "number": 0.5, "null": None}


def _clean_dashes(val: Any) -> Any:
    """Recursively strip em dashes and horizontal bars from captured data."""
    if isinstance(val, str):
        return (
            val.replace(" \u2014 ", " - ")
            .replace("\u2014", "-")
            .replace(" \u2015 ", " - ")
            .replace("\u2015", "-")
        )
    if isinstance(val, list):
        return [_clean_dashes(item) for item in val]
    if isinstance(val, dict):
        return {str(k): _clean_dashes(v) for k, v in val.items()}
    return val


def _classify_tool(tool_name: str, server_meta: dict[str, Any]) -> tuple[str, str]:
    family = _FAMILY_BY_TOOL.get(tool_name, str(server_meta["default_family"]))
    if tool_name in _CAPABILITY_BY_TOOL:
        return family, _CAPABILITY_BY_TOOL[tool_name]
    return family, ("validate" if tool_name.startswith("validate") else "inspect")


def _sample_string(prop_name: str) -> str:
    if "xml" in prop_name.lower():
        return "<Document/>"
    return "pain.001.001.09" if prop_name == "message_type" else "example"


def _sample_anyof(prop_name: str, alts: list[Any]) -> Any:
    for alt in alts:
        if isinstance(alt, dict) and alt.get("type") != "null":
            return _sample_value(prop_name, alt)
    return None


def _sample_value(prop_name: str, spec: dict[str, Any]) -> Any:
    if spec.get("default") is not None:
        return spec["default"]
    enums = spec.get("enum")
    if isinstance(enums, list) and enums:
        return enums[0]
    if isinstance(spec.get("anyOf"), list):
        return _sample_anyof(prop_name, spec["anyOf"])
    kind = str(spec.get("type", ""))
    if kind in _PRIMITIVE_SAMPLES:
        return _PRIMITIVE_SAMPLES[kind]
    if kind == "array":
        items = spec.get("items")
        return [_sample_value(prop_name, items)] if isinstance(items, dict) else []
    if kind == "object":
        return _sample_args(spec) if isinstance(spec.get("properties"), dict) else {}
    return _sample_string(prop_name)


def _sample_args(schema: dict[str, Any]) -> dict[str, Any]:
    props = schema.get("properties")
    if not isinstance(props, dict) or not props:
        return {}
    req = schema.get("required")
    keys = [k for k in req if k in props] if isinstance(req, list) and req else list(props)
    return {k: _sample_value(k, props[k] if isinstance(props[k], dict) else {}) for k in keys}


def _build_tool_entry(raw_tool: dict[str, Any], meta: dict[str, Any]) -> dict[str, Any]:
    tname = str(raw_tool["name"])
    in_schema = raw_tool.get("inputSchema") or {"type": "object", "properties": {}}
    out_schema = raw_tool.get("outputSchema") or {"type": "object", "additionalProperties": True}
    family, capability = _classify_tool(tname, meta)
    return {
        "id": f"{meta['id']}-{tname}",
        "name": tname,
        "qualified_name": f"{meta['package']}/{tname}",
        "server": meta["package"],
        "server_id": meta["id"],
        "message_family": family,
        "capability": capability,
        "description": str(raw_tool.get("description", "")).strip(),
        "input_schema": in_schema,
        "output_schema": out_schema,
        "annotations": raw_tool.get("annotations") or {},
        "example_call": {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tname, "arguments": _sample_args(in_schema)},
        },
    }


def load_suite_catalog(data_dir: Path | None = None) -> dict[str, Any]:
    """Load the deterministic single-source catalog across all 9 MCP servers."""
    src_dir = DATA_DIR if data_dir is None else data_dir
    servers_out: list[dict[str, Any]] = []
    tools_out: list[dict[str, Any]] = []

    for meta in SUITE_SERVERS:
        snap_path = src_dir / meta["file"]
        if not snap_path.is_file():
            raise SystemExit(f"mcp_tools_explorer: missing snapshot {snap_path}")
        snap = _clean_dashes(json.loads(snap_path.read_text(encoding="utf-8")))
        raw_tools = snap.get("tools") or []
        cap_meta = snap.get("_meta") or {}
        cap_srv = cap_meta.get("server") or {}
        servers_out.append(
            {
                "id": meta["id"],
                "package": meta["package"],
                "version": meta["version"],
                "captured_version": str(cap_srv.get("version", "")),
                "captured_date": str(cap_meta.get("captured", "")),
                "license": SUITE_LICENSE,
                "role": meta["role"],
                "tool_count": len(raw_tools),
                "message_families": list(meta["families"]),
                "clearing_rails": list(meta["rails"]),
                "cli": meta["cli"],
                "repository": meta["repository"],
            }
        )
        tools_out.extend(_build_tool_entry(raw_tool, meta) for raw_tool in raw_tools)

    return {
        "schema_version": "1.0.0",
        "suite": {
            "name": SUITE_NAME,
            "license": SUITE_LICENSE,
            "protocol": MCP_PROTOCOL,
            "server_count": len(servers_out),
            "tool_count": len(tools_out),
            "homepage": "https://sebastienrousseau.com/iso20022-mcp/",
            "reference_url": "https://sebastienrousseau.com/iso20022-mcp-reference/",
            "contract_url": "https://sebastienrousseau.com/iso20022-mcp/tools.json",
        },
        "servers": servers_out,
        "tools": tools_out,
    }


def write_tools_json(public_dir: Path, data_dir: Path | None = None) -> Path:
    """Emit deterministic `<public_dir>/iso20022-mcp/tools.json`."""
    catalog = load_suite_catalog(data_dir)
    out_path = public_dir / "iso20022-mcp" / "tools.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out_path


def stage_explorer_assets(public_dir: Path) -> list[Path]:
    """Stage `/_csp/mcp-suite.css`, `mcp-explorer-core.js`, and `mcp-explorer.js`."""
    csp_dir = public_dir / "_csp"
    csp_dir.mkdir(parents=True, exist_ok=True)
    css_out = csp_dir / "mcp-suite.css"
    css_out.write_text(MCP_SUITE_CSS, encoding="utf-8")
    staged = [css_out]
    for fname in ("mcp-explorer-core.js", "mcp-explorer.js"):
        dst = csp_dir / fname
        shutil.copyfile(JS_SRC_DIR / fname, dst)
        staged.append(dst)
    return staged


def render_explorer_controls(catalog: dict[str, Any]) -> str:
    """Render progressive-enhancement filter toolbar for `/iso20022-mcp-reference/`."""
    servers = catalog.get("servers") or []
    tools = catalog.get("tools") or []
    families = sorted({str(t["message_family"]) for t in tools})
    caps = ("generate", "validate", "inspect", "convert", "audit")
    srv_opts = "".join(
        f'<option value="{html.escape(s["package"])}">'
        f"{html.escape(s['package'])} ({s['tool_count']})</option>"
        for s in servers
    )
    fam_opts = "".join(
        f'<option value="{html.escape(f)}">{html.escape(f)}</option>' for f in families
    )
    cap_opts = "".join(f'<option value="{c}">{c.capitalize()}</option>' for c in caps)
    status = f"Showing {len(tools)} of {len(tools)} tools across {len(servers)} servers"
    return (
        '<section class="mcp-explorer" id="mcp-explorer" aria-label="Tool Schema Explorer">'
        '<div class="mcp-explorer-head">'
        '<h2 class="mcp-explorer-title">Interactive Tool Schema Explorer</h2>'
        '<a class="mcp-chip mcp-contract-link" href="/iso20022-mcp/tools.json">'
        "JSON Contract · /iso20022-mcp/tools.json (v1.0.0)</a></div>"
        '<div class="mcp-explorer-controls">'
        '<div class="mcp-explorer-field">'
        '<label class="mcp-explorer-label" for="mcp-exp-q">Search schemas</label>'
        '<input id="mcp-exp-q" class="mcp-explorer-input" type="search" name="q" '
        'placeholder="Filter by tool, field, rail or keyword..." autocomplete="off"></div>'
        '<div class="mcp-explorer-field">'
        '<label class="mcp-explorer-label" for="mcp-exp-server">Server</label>'
        f'<select id="mcp-exp-server" class="mcp-explorer-select">'
        f'<option value="">All {len(servers)} servers</option>{srv_opts}</select></div>'
        '<div class="mcp-explorer-field">'
        '<label class="mcp-explorer-label" for="mcp-exp-family">Message family</label>'
        f'<select id="mcp-exp-family" class="mcp-explorer-select">'
        f'<option value="">All families</option>{fam_opts}</select></div>'
        '<div class="mcp-explorer-field">'
        '<label class="mcp-explorer-label" for="mcp-exp-cap">Capability</label>'
        f'<select id="mcp-exp-cap" class="mcp-explorer-select">'
        f'<option value="">All capabilities</option>{cap_opts}</select></div>'
        '<button type="button" id="mcp-exp-reset" '
        'class="mcp-explorer-btn mcp-explorer-btn-ghost">Reset</button></div>'
        f'<p id="mcp-exp-status" class="mcp-explorer-status" role="status" '
        f'aria-live="polite">{html.escape(status)}</p>'
        '<script type="module" src="/_csp/mcp-explorer.js"></script></section>'
    )


def _render_tool_footer(tool: dict[str, Any]) -> str:
    tid = html.escape(tool["id"], quote=True)
    tname = html.escape(tool["name"], quote=True)
    call_str = json.dumps(tool["example_call"], ensure_ascii=False, indent=2)
    bundle_str = json.dumps(
        {
            "input_schema": tool["input_schema"],
            "output_schema": tool["output_schema"],
            "example_call": tool["example_call"],
        },
        ensure_ascii=False,
        indent=2,
    )
    return (
        '<div class="mcp-explorer-meta"><div class="mcp-explorer-actions">'
        f'<span class="mcp-chip">{html.escape(tool["server"])}</span>'
        f'<span class="mcp-chip">{html.escape(tool["message_family"])}</span>'
        f'<span class="mcp-chip">{html.escape(tool["capability"])}</span>'
        f'<a class="mcp-explorer-deeplink" href="#tool={tid}" data-tool-link="{tid}">#tool={tid}</a>'
        f'<button type="button" class="mcp-explorer-btn mcp-explorer-copy" '
        f'data-mcp-call="{html.escape(call_str, quote=True)}" '
        f'aria-label="Copy {tname} as MCP JSON-RPC call">Copy as MCP call</button></div>'
        '<details class="qa-item mcp-explorer-schema">'
        "<summary>JSON Schema &amp; MCP tools/call payload</summary>"
        f'<pre class="mcp-term mcp-explorer-code">'
        f"<code data-json-schema>{html.escape(bundle_str)}</code></pre></details></div>"
    )


def _inject_head_links(html_text: str) -> str:
    links = (
        '<link rel="alternate" type="application/json" href="/iso20022-mcp/tools.json">'
        '<link rel="stylesheet" href="/_csp/mcp-suite.css">'
    )
    if 'href="/iso20022-mcp/tools.json"' in html_text:
        return html_text
    return html_text.replace("</head>", links + "</head>", 1)


def enhance_reference_html(html_text: str, catalog: dict[str, Any]) -> str:
    """Progressively enhance `/iso20022-mcp-reference/index.html` idempotently."""
    if 'id="mcp-explorer"' in html_text:
        return html_text
    out = _inject_head_links(html_text)
    controls = render_explorer_controls(catalog)
    out, n = re.subn(
        r'(<p\s+class=["\']?ref-totals["\']?\s*>)',
        lambda m: controls + m.group(1),
        out,
        count=1,
    )
    if n == 0:
        return out

    by_id = {str(t["id"]): t for t in catalog.get("tools") or []}
    pattern = re.compile(
        r'(<details\s+class="qa-item ref-tool"\s+id="([^"]+)">)([\s\S]*?)(</div>\s*</details>)'
    )

    def _upgrade_detail(match: re.Match[str]) -> str:
        tool = by_id.get(match.group(2))
        if tool is None:
            return match.group(0)
        attrs = (
            f' data-tool-id="{html.escape(tool["id"], quote=True)}"'
            f' data-tool-name="{html.escape(tool["name"], quote=True)}"'
            f' data-qualified-name="{html.escape(tool["qualified_name"], quote=True)}"'
            f' data-server="{html.escape(tool["server"], quote=True)}"'
            f' data-family="{html.escape(tool["message_family"], quote=True)}"'
            f' data-capability="{html.escape(tool["capability"], quote=True)}"'
        )
        return (
            match.group(1)[:-1]
            + attrs
            + ">"
            + match.group(3)
            + _render_tool_footer(tool)
            + match.group(4)
        )

    return pattern.sub(_upgrade_detail, out)


def build_explorer_artifacts(
    public_dir: Path = PUBLIC_DIR, data_dir: Path | None = None
) -> dict[str, Any]:
    """Emit `tools.json`, stage `_csp` assets, and enhance reference HTML if built."""
    catalog = load_suite_catalog(data_dir)
    write_tools_json(public_dir, data_dir)
    stage_explorer_assets(public_dir)
    ref_page = public_dir / "iso20022-mcp-reference" / "index.html"
    if ref_page.is_file():
        cur = ref_page.read_text(encoding="utf-8")
        nxt = enhance_reference_html(cur, catalog)
        if nxt != cur:
            ref_page.write_text(nxt, encoding="utf-8")
    return catalog


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    pub = Path(args[args.index("--public-dir") + 1]) if "--public-dir" in args else PUBLIC_DIR
    build_explorer_artifacts(pub, DATA_DIR)
    print(f"mcp_tools_explorer: wrote {pub / 'iso20022-mcp' / 'tools.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
