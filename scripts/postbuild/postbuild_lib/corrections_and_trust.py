# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Corrections log (``/editorial/#corrections``) and site-wide trust footer (WP-S8.4).

Reads dated repository-evidenced entries from ``_data/corrections.yml``,
validates that at least one dated entry is recorded, renders the canonical
``<section id="corrections">`` block into ``/editorial/index.html``, and
injects an idempotent ``.ap-trust-footer`` disclosure bar before ``</footer>``.
"""

from __future__ import annotations

import html
import re
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
CORRECTIONS_YML = ROOT / "_data" / "corrections.yml"

_EXISTING_CORRECTIONS_RE = re.compile(
    r'<h2\s+id="corrections"[^>]*>[\s\S]*?(?=<h2\b)',
    re.IGNORECASE,
)
_HTML_LANG_RE = re.compile(r'<html\b[^>]*\blang=["\']?([A-Za-z0-9-]+)', re.IGNORECASE)
_LEGAL_BLOCK_RE = re.compile(r'(<div\s+class="legal"[^>]*>[\s\S]*?)(</div>)', re.IGNORECASE)

_TRUST_FOOTER_COPY: dict[str, tuple[str, str, str, str, str]] = {
    "en": (
        "Trust and editorial disclosures",
        "Personal views; not those of HSBC.",
        "/editorial/#corrections",
        "Corrections log",
        "Build manifest",
    ),
    "fr": (
        "Informations éditoriales et de confiance",
        "Opinions personnelles ; n'engagent pas HSBC.",
        "/fr/normes-editoriales/",
        "Journal des rectifications",
        "Manifeste de compilation",
    ),
    "de": (
        "Redaktionelle Hinweise und Nachweise",
        "Persönliche Ansichten; nicht die von HSBC.",
        "/editorial/#corrections",
        "Korrekturprotokoll",
        "Build-Manifest",
    ),
    "es": (
        "Avisos editoriales y de confianza",
        "Opiniones personales; no representan a HSBC.",
        "/editorial/#corrections",
        "Registro de correcciones",
        "Manifiesto de compilación",
    ),
    "ja": (
        "編集方針と信頼性に関する開示",
        "個人の見解であり、HSBCを代表するものではありません。",
        "/editorial/#corrections",
        "訂正履歴",
        "ビルドマニフェスト",
    ),
}


def _esc(val: str) -> str:
    return html.escape(val, quote=True)


def validate_corrections(entries: list[dict[str, str]]) -> None:
    """Ensure ``entries`` is non-empty and each entry has ISO date, scope, and summary."""
    if not entries:
        raise ValueError("corrections log has zero entries")
    for idx, entry in enumerate(entries, start=1):
        raw_date = (entry.get("date") or "").strip()
        scope = (entry.get("scope") or "").strip()
        summary = (entry.get("summary") or "").strip()
        if not raw_date or not scope or not summary:
            raise ValueError(f"correction entry {idx}: missing required date, scope, or summary")
        try:
            date.fromisoformat(raw_date)
        except ValueError as exc:
            raise ValueError(f"correction entry {idx}: invalid ISO date {raw_date!r}") from exc


def load_corrections(path: Path = CORRECTIONS_YML) -> list[dict[str, str]]:
    """Load and validate ``_data/corrections.yml``."""
    if not path.is_file():
        raise FileNotFoundError(f"missing corrections file: {path}")
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    raw_entries = payload.get("entries") or []
    entries: list[dict[str, str]] = [
        {k: str(v) for k, v in item.items() if v is not None} for item in raw_entries
    ]
    validate_corrections(entries)
    return entries


def render_corrections_section(entries: list[dict[str, str]]) -> str:
    """Render the ``<section id="corrections">`` block from validated entries."""
    validate_corrections(entries)
    items: list[str] = []
    for entry in entries:
        d_str = _esc(entry["date"].strip())
        scope = _esc(entry["scope"].strip())
        summary = _esc(entry["summary"].strip())
        url = (entry.get("url") or "").strip()
        link = f' (<a href="{_esc(url)}">reference</a>)' if url else ""
        items.append(
            f'<li><time datetime="{d_str}"><strong>{d_str}</strong></time>: '
            f"<strong>{scope}.</strong> {summary}{link}</li>"
        )
    return (
        '<section id="corrections" class="editorial-corrections" '
        'aria-labelledby="corrections-heading">'
        '<h2 id="corrections-heading">Corrections policy &amp; log</h2>'
        "<p>Material errors are corrected within <strong>48 hours</strong> of "
        "independent confirmation, in line with the IFCN "
        '<a href="https://ifcncodeofprinciples.poynter.org/">Code of Principles</a>. '
        "Substantive corrections are logged below (newest first) and noted on the "
        "affected page. Report factual errors to "
        '<a href="mailto:contact@sebastienrousseau.com">contact@sebastienrousseau.com</a>.</p>'
        '<h3 id="corrections-log">Corrections log</h3>'
        f'<ol class="corrections-list">{"".join(items)}</ol>'
        "</section>"
    )


def inject_editorial_corrections(html_text: str, entries: list[dict[str, str]]) -> str:
    """Inject ``<section id="corrections">`` into ``/editorial/index.html`` idempotently."""
    if '<section id="corrections"' in html_text:
        return html_text
    section_html = render_corrections_section(entries)
    replaced, count = _EXISTING_CORRECTIONS_RE.subn(
        lambda _: f"{section_html} ",
        html_text,
        count=1,
    )
    if count:
        return replaced
    if "</main>" in html_text:
        return html_text.replace("</main>", f"{section_html}</main>", 1)
    return html_text


def _page_base_lang(html_text: str) -> str:
    match = _HTML_LANG_RE.search(html_text[:4096])
    base = match.group(1).strip().lower().split("-", 1)[0] if match else "en"
    return base if base in _TRUST_FOOTER_COPY else "en"


def inject_trust_footer(html_text: str) -> str:
    """Inject an idempotent ``.ap-trust-footer`` disclosure bar inside the footer."""
    if 'class="ap-trust-footer"' in html_text or "</footer>" not in html_text:
        return html_text
    aria_label, views, corr_href, corr_label, manifest_label = _TRUST_FOOTER_COPY[
        _page_base_lang(html_text)
    ]
    bar = (
        f'<p class="ap-trust-footer" role="note" aria-label="{aria_label}">'
        f"<span>{views}</span> &middot; "
        f'<a href="{corr_href}">{corr_label}</a> &middot; '
        '<a href="/trust/" translate="no">Sigstore &amp; OpenSSF Scorecard</a> &middot; '
        f'<a href="/build-manifest.json">{manifest_label}</a>'
        "</p>"
    )
    replaced, count = _LEGAL_BLOCK_RE.subn(
        lambda m: f"{m.group(1)}{bar}{m.group(2)}",
        html_text,
        count=1,
    )
    if count:
        return replaced
    return html_text.replace("</footer>", f"{bar}</footer>", 1)
