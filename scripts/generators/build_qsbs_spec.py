#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Build and validate the Quantum-Safe Banking Scorecard Specification v1.0 (WP-S8.3).

Copies ``spec/qsbs-1.0.schema.json`` to ``public/spec/qsbs-1.0.schema.json``,
renders ``spec/qsbs-1.0.md`` into ``public/spec/qsbs-1.0/index.html``, and
exposes a pure-Python self-assessment validator whose composite score matches
``assets/js/index-scorecard/scoring.js`` identically.
"""

from __future__ import annotations

import html
import json
import math
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
SPEC_DIR = ROOT / "spec"
PUBLIC = ROOT / "public"
SHELL_SRC = PUBLIC / "articles" / "index.html"
BASE_URL = "https://sebastienrousseau.com"

QSBS_SCORECARD_SPEC: dict[str, Any] = {
    "slug": "qsbs-1.0",
    "version": 1,
    "scale": {"min": 0, "max": 100, "step": 1, "round": 0},
    "dimensions": [
        {"id": "icp", "label": "Inventory Completeness Percentage", "weight": 0.30, "default": 0},
        {
            "id": "hndl_protection",
            "label": "HNDL Protection (100 - HER)",
            "weight": 0.30,
            "default": 0,
        },
        {"id": "mpr", "label": "NIST Migration Progress Rate", "weight": 0.20, "default": 0},
        {"id": "cari", "label": "Crypto-Agility Readiness Index", "weight": 0.20, "default": 0},
    ],
    "bands": [
        {"id": "exposed", "min": 0, "max": 49},
        {"id": "transitional", "min": 50, "max": 74},
        {"id": "operational", "min": 75, "max": 88},
        {"id": "governed", "min": 89, "max": 100},
    ],
}

_JS_EPSILON = 2.220446049250313e-16
_TITLE_RE = re.compile(r"<title>[^<]*</title>", re.IGNORECASE)
_DESC_RE = re.compile(r'<meta\s+name="description"\s+content="[^"]*"', re.IGNORECASE)
_CANON_RE = re.compile(r'(<link\s+rel="canonical"\s+href=")[^"]*(")', re.IGNORECASE)
_OG_TITLE_RE = re.compile(r'(<meta\s+property="og:title"\s+content=")[^"]*(")', re.IGNORECASE)
_OG_DESC_RE = re.compile(r'(<meta\s+property="og:description"\s+content=")[^"]*(")', re.IGNORECASE)
_OG_URL_RE = re.compile(r'(<meta\s+property="og:url"\s+content=")[^"]*(")', re.IGNORECASE)
_TW_TITLE_RE = re.compile(r'(<meta\s+name="twitter:title"\s+content=")[^"]*(")', re.IGNORECASE)
_HREFLANG_RE = re.compile(
    r'[ \t]*<link\s+rel="alternate"\s+hreflang="[^"]*"\s+href="[^"]*"\s*/?>\n?',
    re.IGNORECASE,
)
_KEYWORDS_RE = re.compile(
    r'[ \t]*<meta\s+name="keywords"\s+content="[^"]*"\s*/?>\n?', re.IGNORECASE
)
_LDJSON_RE = re.compile(r'<script type="application/ld\+json">[\s\S]*?</script>', re.IGNORECASE)
_AP_HERO_RE = re.compile(r'<section class="ap-hero">[\s\S]*?</section>\s*', re.IGNORECASE)
_MAIN_WRAP_RE = re.compile(
    r'(<main\b[^>]*>\s*)<div class="wrap[^"]*">[\s\S]*?</div>(\s*</main>)',
    re.IGNORECASE,
)


def _is_bounded_num(val: object) -> bool:
    if not isinstance(val, (int, float)) or isinstance(val, bool):
        return False
    fval = float(val)
    return math.isfinite(fval) and 0.0 <= fval <= 100.0


def clamp_score(value: float, lo: float = 0.0, hi: float = 100.0) -> float:
    """Mirror ``scoring.js`` ``clampScore``."""
    if not math.isfinite(value):
        return lo
    return min(hi, max(lo, value))


def round_half_up_js(value: float, places: int = 0) -> float:
    """Mirror ``scoring.js`` ``Math.round((value + Number.EPSILON) * factor) / factor``."""
    factor = 10**places
    rounded = math.floor((value + _JS_EPSILON) * factor + 0.5)
    return int(rounded) if places == 0 else rounded / factor


def compute_composite_score(scores: list[float]) -> int:
    """Mirror ``scoring.js`` ``compositeScore(QSBS_SCORECARD_SPEC, scores)`` identically."""
    dims = QSBS_SCORECARD_SPEC["dimensions"]
    weighted = 0.0
    weight_sum = 0.0
    for idx, dim in enumerate(dims):
        weight = float(dim["weight"])
        raw = float(scores[idx]) if idx < len(scores) else 0.0
        weighted += clamp_score(raw) * weight
        weight_sum += weight
    composite = weighted / weight_sum if weight_sum > 0 else 0.0
    return int(round_half_up_js(composite, 0))


def resolve_band(composite: int) -> str:
    """Resolve inclusive maturity band ID matching ``scoring.js`` ``bandFor``."""
    for band in QSBS_SCORECARD_SPEC["bands"]:
        if int(band["min"]) <= composite <= int(band["max"]):
            return str(band["id"])
    return "exposed"


def _validate_iso_date(raw_date: object) -> bool:
    if not isinstance(raw_date, str):
        return False
    try:
        date.fromisoformat(raw_date)
        return True
    except ValueError:
        return False


def _validate_top_level(payload: dict[str, Any]) -> list[str]:
    required = {
        "spec_version",
        "organisation",
        "assessed_at",
        "metrics",
        "dimension_scores",
        "composite_score",
        "band",
    }
    allowed = required | {"scope", "cbom_reference"}
    errors = [f"missing required key {k!r}" for k in sorted(required - set(payload.keys()))]
    errors.extend(f"unexpected property {k!r}" for k in sorted(set(payload.keys()) - allowed))
    if errors:
        return errors
    if payload.get("spec_version") != "1.0":
        errors.append("spec_version must equal '1.0'")
    org = payload.get("organisation")
    if not isinstance(org, str) or not (1 <= len(org.strip()) <= 200):
        errors.append("organisation must be a non-empty string (1..200 chars)")
    if not _validate_iso_date(payload.get("assessed_at")):
        errors.append("assessed_at must be a valid ISO YYYY-MM-DD string")
    return errors


def _extract_metrics(metrics: object) -> tuple[list[float] | None, list[str]]:
    keys = ("icp", "her", "mpr", "cari")
    if not isinstance(metrics, dict) or set(metrics.keys()) != set(keys):
        return None, ["metrics must be an object with exact keys icp, her, mpr, cari"]
    bad = [f"metrics.{k} must be in [0, 100]" for k in keys if not _is_bounded_num(metrics[k])]
    if bad:
        return None, bad
    return [
        float(metrics["icp"]),
        100.0 - float(metrics["her"]),
        float(metrics["mpr"]),
        float(metrics["cari"]),
    ], []


def _parse_dimension_scores(dims: object) -> list[float] | None:
    if not isinstance(dims, list) or len(dims) != 4:
        return None
    if not all(_is_bounded_num(x) for x in dims):
        return None
    return [float(x) for x in dims]


def _validate_scores(payload: dict[str, Any], expected_dims: list[float]) -> list[str]:
    float_dims = _parse_dimension_scores(payload.get("dimension_scores"))
    if float_dims is None:
        return ["dimension_scores must be a 4-number array in [0, 100]"]
    errors: list[str] = []
    if any(abs(a - b) > 1e-6 for a, b in zip(float_dims, expected_dims, strict=True)):
        errors.append("dimension_scores must equal [icp, 100 - her, mpr, cari]")
    comp = payload.get("composite_score")
    if type(comp) is not int or not (0 <= comp <= 100):
        return [*errors, "composite_score must be an integer in [0, 100]"]
    expected_comp = compute_composite_score(float_dims)
    if comp != expected_comp:
        errors.append(f"composite_score {comp} != scoring.js expected {expected_comp}")
    if payload.get("band") != resolve_band(expected_comp):
        errors.append(f"band {payload.get('band')!r} != expected {resolve_band(expected_comp)!r}")
    return errors


def validate_self_assessment(payload: dict[str, Any]) -> list[str]:
    """Validate a QSBS-1.0 self-assessment payload against schema and ``scoring.js``."""
    if not isinstance(payload, dict):
        return ["payload must be a JSON object"]
    top_errors = _validate_top_level(payload)
    if top_errors:
        return top_errors
    expected_dims, metric_errors = _extract_metrics(payload.get("metrics"))
    if expected_dims is None:
        return metric_errors
    return _validate_scores(payload, expected_dims)


def _inline_md(text: str) -> str:
    esc = html.escape(text, quote=False)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", esc)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", esc)


def _render_heading_or_para(lines: list[str]) -> str:
    first = lines[0]
    for prefix, tag in (("### ", "h3"), ("## ", "h2"), ("# ", "h1")):
        if first.startswith(prefix):
            return f"<{tag}>{_inline_md(first[len(prefix) :])}</{tag}>"
    return f"<p>{_inline_md(' '.join(lines))}</p>"


def _render_md_block(block: str) -> str:
    if block.startswith("```"):
        inner = [ln for ln in block.splitlines()[1:] if not ln.startswith("```")]
        return f"<pre><code>{html.escape(chr(10).join(inner))}</code></pre>"
    lines = [ln.strip() for ln in block.splitlines() if ln.strip() and not ln.startswith("<!--")]
    if not lines:
        return ""
    if lines[0].startswith("- "):
        items = "".join(f"<li>{_inline_md(ln.removeprefix('- '))}</li>" for ln in lines)
        return f"<ul>{items}</ul>"
    return _render_heading_or_para(lines)


def _markdown_to_html(md_text: str) -> str:
    blocks = re.split(r"\n\s*\n", md_text.strip())
    return "\n".join(rendered for b in blocks if (rendered := _render_md_block(b)))


def _resolve_spec_dir(spec_dir: Path) -> Path:
    if spec_dir.is_dir():
        return spec_dir
    fallback = Path(__file__).resolve().parents[2] / "spec"
    return fallback if fallback.is_dir() else spec_dir


def _swap_shell(shell: str, title: str, desc: str, url: str, body: str, jsonld: str) -> str:
    out = shell
    for block in _LDJSON_RE.findall(out):
        if '"ItemList"' in block or '"itemListElement"' in block:
            out = out.replace(block, "", 1)
    out = _AP_HERO_RE.sub("", out, count=1)
    out = _HREFLANG_RE.sub("", out)
    out = _KEYWORDS_RE.sub("", out)
    out = _MAIN_WRAP_RE.sub(
        lambda m: f'{m.group(1)}<div class="wrap report-wrap">{body}</div>{m.group(2)}',
        out,
        count=1,
    )
    e_title, e_desc, e_url = (
        html.escape(title, True),
        html.escape(desc, True),
        html.escape(url, True),
    )
    out = _TITLE_RE.sub(lambda _: f"<title>{e_title}</title>", out, count=1)
    out = _DESC_RE.sub(lambda _: f'<meta name="description" content="{e_desc}"', out, count=1)
    out = _CANON_RE.sub(lambda m: f"{m.group(1)}{e_url}{m.group(2)}", out, count=1)
    out = _OG_TITLE_RE.sub(lambda m: f"{m.group(1)}{e_title}{m.group(2)}", out, count=1)
    out = _OG_DESC_RE.sub(lambda m: f"{m.group(1)}{e_desc}{m.group(2)}", out, count=1)
    out = _OG_URL_RE.sub(lambda m: f"{m.group(1)}{e_url}{m.group(2)}", out, count=1)
    out = _TW_TITLE_RE.sub(lambda m: f"{m.group(1)}{e_title}{m.group(2)}", out, count=1)
    return out.replace("</body>", f"{jsonld}</body>", 1) if "</body>" in out else out + jsonld


def build_all(
    spec_dir: Path | None = None,
    public_dir: Path | None = None,
    shell_path: Path | None = None,
) -> int:
    """Copy ``qsbs-1.0.schema.json`` and render ``/spec/qsbs-1.0/index.html``."""
    spec_dir = SPEC_DIR if spec_dir is None else spec_dir
    public_dir = PUBLIC if public_dir is None else public_dir
    shell_path = SHELL_SRC if shell_path is None else shell_path
    resolved_spec = _resolve_spec_dir(spec_dir)
    md_src = resolved_spec / "qsbs-1.0.md"
    schema_src = resolved_spec / "qsbs-1.0.schema.json"
    if not md_src.is_file() or not schema_src.is_file() or not shell_path.is_file():
        print("build_qsbs_spec: missing spec inputs or shell", file=sys.stderr)
        return 1
    out_spec_root, out_page_dir = public_dir / "spec", public_dir / "spec" / "qsbs-1.0"
    out_page_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(schema_src, out_spec_root / "qsbs-1.0.schema.json")
    rendered_md = _markdown_to_html(md_src.read_text(encoding="utf-8"))
    body = (
        '<article class="qsbs-spec-page">'
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <a href="/research/">Research</a> &middot; '
        "<span>QSBS v1.0</span></nav>"
        '<p class="eyebrow">OPEN SPECIFICATION &middot; FINOS SUBMISSION READY</p>'
        + rendered_md
        + '<p><a href="/spec/qsbs-1.0.schema.json">Download qsbs-1.0.schema.json (Draft 2020-12)</a></p>'
        "</article>"
    )
    url = f"{BASE_URL}/spec/qsbs-1.0/"
    title = "Quantum-Safe Banking Scorecard Spec v1.0 | Sebastien Rousseau"
    desc = (
        "Operational definitions, scoring.js composite formula, and Draft 2020-12 "
        "JSON Schema for the Quantum-Safe Banking Scorecard Specification v1.0 (QSBS-1.0)."
    )
    jsonld = (
        '<script type="application/ld+json">'
        + json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "TechArticle",
                "@id": f"{url}#spec",
                "headline": "Quantum-Safe Banking Scorecard Specification v1.0",
                "description": desc,
                "url": url,
                "datePublished": "2026-12-21",
                "dateModified": "2026-12-21",
                "inLanguage": "en-GB",
                "image": f"{BASE_URL}/_og/spec/qsbs-1.0.png",
                "author": {"@id": f"{BASE_URL}/#person"},
                "publisher": {"@id": f"{BASE_URL}/#organization"},
                "license": "https://creativecommons.org/licenses/by/4.0/",
            },
            separators=(",", ":"),
        )
        + "</script>"
    )
    out = _swap_shell(shell_path.read_text(encoding="utf-8"), title, desc, url, body, jsonld)
    (out_page_dir / "index.html").write_text(out, encoding="utf-8")
    print("build_qsbs_spec: wrote spec/qsbs-1.0/index.html + spec/qsbs-1.0.schema.json")
    return 0


def main() -> int:
    return build_all()


if __name__ == "__main__":
    raise SystemExit(main())
