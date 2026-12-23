#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Generate WP-G3 plain-English ISO 20022 message reference pages with copyright gate.

Inputs:
    _data/references/*.yml (11 original engineering message references)
    public/articles/index.html (shell template)

Outputs:
    public/iso20022-references/index.html
    public/iso20022-references/<slug>/index.html
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
REFS_DIR = ROOT / "_data" / "references"
PUBLIC = ROOT / "public"
SHELL_SRC = PUBLIC / "articles" / "index.html"
BASE_URL = "https://sebastienrousseau.com"

# Known verbatim ISO 20022 Repository catalogue boilerplate signatures.
_ISO_BOILERPLATE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "ISO Scope heading boilerplate",
        re.compile(r"(?im)^\s*Scope\s*\n\s*The\s+[A-Za-z0-9]+\s+message\s+is\s+sent\s+by\b"),
    ),
    (
        "ISO Usage heading boilerplate",
        re.compile(
            r"(?im)^\s*Usage\s*\n\s*The\s+(?:[A-Za-z0-9]+\s+)?message\s+(?:can|is)\s+(?:be\s+)?used\s+in\s+a\s+direct\s+or\s+a\s+relay\s+scenario\b"
        ),
    ),
    (
        "Verbatim CustomerCreditTransferInitiation definition",
        re.compile(
            r"The\s+CustomerCreditTransferInitiation\s+message\s+is\s+sent\s+by\s+the\s+initiating\s+party",
            re.IGNORECASE,
        ),
    ),
    (
        "Verbatim FIToFICustomerCreditTransfer definition",
        re.compile(
            r"The\s+FIToFICustomerCreditTransfer\s+message\s+is\s+sent\s+by\s+the\s+debtor\s+agent\s+to\s+the\s+creditor\s+agent",
            re.IGNORECASE,
        ),
    ),
    (
        "Verbatim FinancialInstitutionCreditTransfer definition",
        re.compile(
            r"The\s+FinancialInstitutionCreditTransfer\s+message\s+is\s+sent\s+by\s+a\s+debtor\s+financial\s+institution",
            re.IGNORECASE,
        ),
    ),
    (
        "Verbatim BankToCustomerStatement definition",
        re.compile(
            r"The\s+BankToCustomerStatement\s+message\s+is\s+sent\s+by\s+the\s+account\s+servicer\s+to\s+an\s+account\s+owner",
            re.IGNORECASE,
        ),
    ),
    (
        "Verbatim BankToCustomerAccountReport definition",
        re.compile(
            r"The\s+BankToCustomerAccountReport\s+message\s+is\s+sent\s+by\s+the\s+account\s+servicer\s+to\s+an\s+account\s+owner",
            re.IGNORECASE,
        ),
    ),
    (
        "Verbatim BankToCustomerDebitCreditNotification definition",
        re.compile(
            r"The\s+BankToCustomerDebitCreditNotification\s+message\s+is\s+sent\s+by\s+the\s+account\s+servicer",
            re.IGNORECASE,
        ),
    ),
    (
        "Verbatim AccountOpeningInstruction definition",
        re.compile(
            r"The\s+AccountOpeningInstruction\s+message\s+is\s+sent\s+by\s+an\s+account\s+owner",
            re.IGNORECASE,
        ),
    ),
    (
        "Verbatim ISO 20022 Repository registration notice",
        re.compile(
            r"This\s+message\s+definition\s+is\s+registered\s+in\s+the\s+ISO\s+20022\s+Repository",
            re.IGNORECASE,
        ),
    ),
)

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


def _esc(val: str) -> str:
    return html.escape(val, quote=True)


def check_no_verbatim_iso_boilerplate(text: str) -> list[str]:
    """Return matched boilerplate rule names if ``text`` copies ISO catalogue prose."""
    return [label for label, pat in _ISO_BOILERPLATE_PATTERNS if pat.search(text)]


def _collect_strings(node: Any) -> list[str]:
    if isinstance(node, str):
        return [node]
    if isinstance(node, list):
        return [s for item in node for s in _collect_strings(item)]
    if isinstance(node, dict):
        return [s for val in node.values() for s in _collect_strings(val)]
    return []


def load_references(refs_dir: Path | None = None) -> list[dict[str, Any]]:
    """Load and validate all reference YAML files, enforcing the copyright gate."""
    refs_dir = REFS_DIR if refs_dir is None else refs_dir
    if not refs_dir.is_dir():
        raise FileNotFoundError(f"missing references directory {refs_dir}")
    required = {
        "slug",
        "code",
        "identifier",
        "business_area",
        "plain_name",
        "summary",
        "flow_role",
        "fields",
        "constraints",
        "sample_xml",
    }
    loaded: list[dict[str, Any]] = []
    for path in sorted(refs_dir.glob("*.yml")):
        raw = path.read_text(encoding="utf-8")
        data = yaml.safe_load(raw) or {}
        missing = sorted(required - set(data.keys()))
        if missing:
            raise ValueError(f"{path.name}: missing required keys {missing}")
        combined = "\n".join([raw, *_collect_strings(data)])
        hits = check_no_verbatim_iso_boilerplate(combined)
        if hits:
            raise ValueError(f"{path.name}: failed copyright gate ({', '.join(hits)})")
        loaded.append(data)
    return loaded


def _apply_shell(
    shell: str,
    title: str,
    description: str,
    canonical_url: str,
    body_html: str,
    jsonld_tag: str,
) -> str:
    out = shell
    for block in _LDJSON_RE.findall(out):
        if '"ItemList"' in block or '"itemListElement"' in block:
            out = out.replace(block, "", 1)
    out = _AP_HERO_RE.sub("", out, count=1)
    out = _HREFLANG_RE.sub("", out)
    out = _KEYWORDS_RE.sub("", out)
    out = _MAIN_WRAP_RE.sub(
        lambda m: f'{m.group(1)}<div class="wrap report-wrap">{body_html}</div>{m.group(2)}',
        out,
        count=1,
    )
    e_title, e_desc, e_url = _esc(title), _esc(description), _esc(canonical_url)
    out = _TITLE_RE.sub(lambda _: f"<title>{e_title}</title>", out, count=1)
    out = _DESC_RE.sub(lambda _: f'<meta name="description" content="{e_desc}"', out, count=1)
    out = _CANON_RE.sub(lambda m: f"{m.group(1)}{e_url}{m.group(2)}", out, count=1)
    out = _OG_TITLE_RE.sub(lambda m: f"{m.group(1)}{e_title}{m.group(2)}", out, count=1)
    out = _OG_DESC_RE.sub(lambda m: f"{m.group(1)}{e_desc}{m.group(2)}", out, count=1)
    out = _OG_URL_RE.sub(lambda m: f"{m.group(1)}{e_url}{m.group(2)}", out, count=1)
    out = _TW_TITLE_RE.sub(lambda m: f"{m.group(1)}{e_title}{m.group(2)}", out, count=1)
    return (
        out.replace("</body>", f"{jsonld_tag}</body>", 1) if "</body>" in out else out + jsonld_tag
    )


def _fit_desc(text: str) -> str:
    clean = " ".join(text.split())
    if len(clean) < 70:
        clean = f"{clean} Plain-English ISO 20022 XML field reference and sample payload."
    return clean if len(clean) <= 160 else clean[:156].rsplit(" ", 1)[0] + "..."


def _reference_jsonld(code: str, ident: str, plain_name: str, summary: str, url: str) -> str:
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "DefinedTerm",
                "@id": f"{url}#term",
                "name": f"{code} ({ident}) - {plain_name}",
                "termCode": ident,
                "description": summary,
                "url": url,
                "inDefinedTermSet": f"{BASE_URL}/iso20022-references/",
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE_URL}/"},
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": "ISO 20022 References",
                        "item": f"{BASE_URL}/iso20022-references/",
                    },
                    {"@type": "ListItem", "position": 3, "name": code, "item": url},
                ],
            },
        ],
    }
    return (
        '<script type="application/ld+json">'
        + json.dumps(graph, separators=(",", ":"), ensure_ascii=False)
        + "</script>"
    )


def _render_reference_page(ref: dict[str, Any], shell: str) -> str:
    slug = str(ref["slug"])
    code = str(ref["code"])
    ident = str(ref["identifier"])
    plain_name = str(ref["plain_name"])
    url = f"{BASE_URL}/iso20022-references/{slug}/"
    field_rows = "".join(
        "<tr>"
        f"<td><code>{_esc(str(f['xpath']))}</code></td>"
        f"<td><code>{_esc(str(f['type']))}</code></td>"
        f"<td>{'Required' if f.get('required') else 'Optional'}</td>"
        f"<td>{_esc(str(f['meaning']))}</td>"
        "</tr>"
        for f in ref["fields"]
    )
    rules = "".join(f"<li>{_esc(str(c))}</li>" for c in ref["constraints"])
    tools = "".join(
        f'<li><a href="{_esc(str(t["url"]))}">{_esc(str(t["label"]))}</a></li>'
        for t in ref.get("related_tools", [])
    )
    tools_html = f"<h2>Open-source tooling</h2><ul>{tools}</ul>" if tools else ""
    body = (
        '<article class="iso-ref-page">'
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb"><a href="/">Home</a> &middot; '
        '<a href="/iso20022-references/">ISO 20022 References</a> &middot; '
        f"<span>{_esc(code)}</span></nav>"
        f'<p class="eyebrow">{_esc(str(ref["business_area"]))} &middot; <code>{_esc(ident)}</code></p>'
        f"<h1>{_esc(code)}: {_esc(plain_name)}</h1>"
        f'<p class="deck">{_esc(str(ref["summary"]))}</p>'
        f"<h2>Role in the payment lifecycle</h2><p>{_esc(str(ref['flow_role']))}</p>"
        "<h2>Key XML paths and fields</h2>"
        '<div class="table-wrap"><table class="iso-ref-fields"><thead><tr>'
        '<th scope="col">XML Path</th><th scope="col">Type</th>'
        '<th scope="col">Cardinality</th><th scope="col">Engineering meaning</th>'
        f"</tr></thead><tbody>{field_rows}</tbody></table></div>"
        f"<h2>Validation and scheme constraints</h2><ul>{rules}</ul>"
        "<h2>Synthetic sample XML payload</h2>"
        "<p><small>Synthetic test fixture using placeholder BICs and entities; not for production clearing submission.</small></p>"
        f'<pre><code class="language-xml">{html.escape(str(ref["sample_xml"]).strip())}</code></pre>'
        + tools_html
        + "</article>"
    )
    raw_title = f"{code}: {plain_name}"
    title = raw_title if len(raw_title) > 52 else f"{raw_title} | ISO 20022"
    if len(title) > 70:
        title = title[:67].rsplit(" ", 1)[0]
    desc = _fit_desc(f"{code} ({ident}) engineering reference: {ref['summary']}")
    jsonld = _reference_jsonld(code, ident, plain_name, str(ref["summary"]), url)
    return _apply_shell(shell, title, desc, url, body, jsonld)


def _render_hub(refs: list[dict[str, Any]], shell: str) -> str:
    cards = "".join(
        '<article class="tag-landing-card">'
        f'<p class="card-date"><code>{_esc(str(r["identifier"]))}</code> &middot; '
        f"{_esc(str(r['business_area']))}</p>"
        f'<h2><a href="/iso20022-references/{_esc(str(r["slug"]))}/">'
        f"{_esc(str(r['code']))}: {_esc(str(r['plain_name']))}</a></h2>"
        f'<p class="card-excerpt">{_esc(str(r["summary"]))}</p>'
        "</article>"
        for r in refs
    )
    items = [
        {
            "@type": "ListItem",
            "position": idx,
            "name": f"{r['code']}: {r['plain_name']}",
            "url": f"{BASE_URL}/iso20022-references/{r['slug']}/",
        }
        for idx, r in enumerate(refs, start=1)
    ]
    jsonld = (
        '<script type="application/ld+json">'
        + json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "DefinedTermSet",
                "@id": f"{BASE_URL}/iso20022-references/#set",
                "url": f"{BASE_URL}/iso20022-references/",
                "name": "ISO 20022 Plain-English Message References",
                "inLanguage": "en-GB",
                "hasDefinedTerm": [f"{i['url']}#term" for i in items],
            },
            separators=(",", ":"),
        )
        + "</script>"
    )
    body = (
        '<section class="iso-ref-hub">'
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <span>ISO 20022 References</span></nav>'
        '<header class="tag-landing-hero">'
        '<p class="eyebrow">PLAIN-ENGLISH ENGINEERING GUIDES</p>'
        "<h1>ISO 20022 Message References</h1>"
        '<p class="deck">Original, developer-first field guides, validation constraints, '
        "and synthetic XML payloads across pain, pacs, camt, and acmt payment flows.</p>"
        "</header>"
        f'<div class="tag-landing-list">{cards}</div>'
        "</section>"
    )
    return _apply_shell(
        shell,
        "ISO 20022 Message References (pain, pacs, camt) | Sebastien Rousseau",
        (
            "Plain-English engineering references for 11 core ISO 20022 messages "
            "(pain.001, pacs.008, pacs.009, camt.053, acmt.001) with XML fields and samples."
        ),
        f"{BASE_URL}/iso20022-references/",
        body,
        jsonld,
    )


def build_all(
    refs_dir: Path | None = None,
    public_dir: Path | None = None,
    shell_path: Path | None = None,
) -> int:
    """Validate all ISO 20022 reference YAMLs and render the hub and detail pages."""
    refs_dir = REFS_DIR if refs_dir is None else refs_dir
    public_dir = PUBLIC if public_dir is None else public_dir
    shell_path = SHELL_SRC if shell_path is None else shell_path
    if not shell_path.is_file():
        print(f"build_message_references: missing shell {shell_path}", file=sys.stderr)
        return 1
    refs = load_references(refs_dir)
    shell = shell_path.read_text(encoding="utf-8")
    out_root = public_dir / "iso20022-references"
    out_root.mkdir(parents=True, exist_ok=True)
    for ref in refs:
        page_dir = out_root / str(ref["slug"])
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(_render_reference_page(ref, shell), encoding="utf-8")
    (out_root / "index.html").write_text(_render_hub(refs, shell), encoding="utf-8")
    print(f"build_message_references: wrote {len(refs)} message references + 1 hub")
    return 0


def main() -> int:
    return build_all()


if __name__ == "__main__":
    raise SystemExit(main())
