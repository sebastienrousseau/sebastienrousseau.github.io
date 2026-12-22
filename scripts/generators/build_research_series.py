#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Generate WP-G5 quarterly research series hubs (``/series/``) and ``/media-kit/``.

Consolidates the repository's index and scorecard articles into three quarterly
flagship series hubs without changing any published article URL (ADR-0015), and
renders ``/media-kit/index.html`` from ``_data/profile.yml``.
"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from typing import Any, TypedDict

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from _core import read_frontmatter

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "_data"
POSTS_DIR = ROOT / "_posts"
PUBLIC = ROOT / "public"
SHELL_SRC = PUBLIC / "articles" / "index.html"
BASE_URL = "https://sebastienrousseau.com"

MEDIA_KIT_LOCAL_ASSETS: tuple[str, ...] = (
    "/_csp/hero-portrait-288.webp",
    "/_csp/hero-portrait-192.webp",
    "/apple-touch-icon.png",
    "/favicon.ico",
)


class SeriesSpec(TypedDict):
    title: str
    short_title: str
    cadence: str
    description: str
    summary: str
    related_links: list[tuple[str, str]]
    slugs: list[str]


SERIES_SPECS: dict[str, SeriesSpec] = {
    "quantum-safe-banking": {
        "title": "Quantum-Safe Banking Quarterly Series",
        "short_title": "Quantum-Safe Banking",
        "cadence": "Quarterly benchmark + January annual flagship edition",
        "description": (
            "Quarterly research series consolidating the Quantum-Safe Banking Index, "
            "Post-Quantum Resilience Index, and QSBS v1.0 board scorecard."
        ),
        "summary": (
            "Tracks NIST FIPS 203, 204, and 205 deployment, Cryptographic Bill of "
            "Materials coverage, and harvest-now-decrypt-later risk across Tier-1 banks."
        ),
        "related_links": [
            ("Quantum-Safe Banking Scorecard Spec v1.0", "/spec/qsbs-1.0/"),
            ("Payments Post-Quantum Readiness Tracker", "/trackers/payments-pqc-readiness/"),
            ("Post-Quantum Cryptography Pillar Hub", "/topics/post-quantum-cryptography/"),
        ],
        "slugs": [
            "2026-06-29-post-quantum-security-scorecard-board-level-fiduciary-agility-2026",
            "2026-06-26-post-quantum-banking-resilience-index-eo-14409-fiduciary-crypto-agility-2026",
            "2026-06-04-quantum-safe-banking-index-pqc-qkd-crypto-agility-2026",
        ],
    },
    "wholesale-payments-and-iso-20022": {
        "title": "Wholesale Payments & ISO 20022 Quarterly Series",
        "short_title": "Wholesale Payments & ISO 20022",
        "cadence": "Quarterly benchmark + January annual flagship edition",
        "description": (
            "Quarterly research series consolidating the Wholesale Payments Index, "
            "Autonomous Treasury Index, and Banking Infrastructure Index."
        ),
        "summary": (
            "Measures structured ISO 20022 data quality, multi-rail RTGS and instant "
            "settlement economics, tokenised deposits, and programmable corporate liquidity."
        ),
        "related_links": [
            (
                "ISO 20022 Market Infrastructures Tracker",
                "/trackers/iso20022-market-infrastructures/",
            ),
            ("ISO 20022 Message References", "/iso20022-references/"),
            ("ISO 20022 & Payments Pillar Hub", "/topics/iso-20022-payments/"),
        ],
        "slugs": [
            "2026-06-07-autonomous-treasury-index-programmable-liquidity-tokenised-deposits-2026",
            "2026-06-06-wholesale-payments-index-iso20022-tokenised-deposits-cross-border-2026",
            "2026-06-02-banking-infrastructure-index-agentic-ai-quantum-cloud-wholesale-payments-2026",
        ],
    },
    "agentic-and-cloud-native-banking": {
        "title": "Agentic & Cloud-Native Banking Quarterly Series",
        "short_title": "Agentic & Cloud-Native Banking",
        "cadence": "Quarterly benchmark + January annual flagship edition",
        "description": (
            "Quarterly research series consolidating the Agentic AI Index for Banks, "
            "Cloud Native Banking Index, and Banking Resilience Index."
        ),
        "summary": (
            "Evaluates agent control planes, SR 11-7 and EU AI Act evidence, DORA "
            "Article 8 concentration registers, and tested cloud exit resilience."
        ),
        "related_links": [
            ("AI Governance & Regulation Pillar Hub", "/topics/ai-governance-regulation/"),
            ("Open Source & Developer Tools Pillar Hub", "/topics/rust-open-source/"),
            ("Trust & Provenance Centre", "/trust/"),
        ],
        "slugs": [
            "2026-07-01-agentic-ai-index-banks-measuring-autonomy-2026",
            "2026-06-08-banking-resilience-index-ai-cloud-quantum-payments-third-party-risk-2026",
            "2026-06-05-cloud-native-banking-index-dora-resilience-platform-engineering-2026",
            "2026-06-03-agentic-ai-index-banks-autonomy-governance-auditability-2026",
        ],
    },
}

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


def _render_series_cards(slugs: list[str], posts_dir: Path) -> tuple[str, list[str], str]:
    cards: list[str] = []
    part_urls: list[str] = []
    editions_prose: list[str] = []
    for post_slug in slugs:
        fm = read_frontmatter(posts_dir / f"{post_slug}.md")
        title = fm.get("title") or post_slug
        desc = fm.get("description") or ""
        cards.append(
            '<article class="tag-landing-card">'
            f'<p class="card-date"><time datetime="{_esc(post_slug[:10])}">{_esc(post_slug[:10])}</time></p>'
            f'<h3><a href="/{_esc(post_slug)}/">{_esc(title)}</a></h3>'
            f'<p class="card-excerpt">{_esc(desc)}</p>'
            f'<p><a href="/data/{_esc(post_slug)}.csv">Dataset CSV</a> &middot; '
            f'<a href="/data/{_esc(post_slug)}.json">Dataset JSON</a></p>'
            "</article>"
        )
        part_urls.append(f"{BASE_URL}/{post_slug}/")
        editions_prose.append(
            f"<li><strong>{_esc(title)}</strong> ({_esc(post_slug[:10])}): {_esc(desc)}</li>"
        )
    return "".join(cards), part_urls, "".join(editions_prose)


def _render_series_page(slug: str, spec: SeriesSpec, posts_dir: Path, shell: str) -> str:
    cards_html, part_urls, editions_prose = _render_series_cards(spec["slugs"], posts_dir)
    rel_links = "".join(
        f'<li><a href="{_esc(u)}">{_esc(lbl)}</a></li>' for lbl, u in spec["related_links"]
    )
    url = f"{BASE_URL}/series/{slug}/"
    jsonld = (
        '<script type="application/ld+json">'
        + json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "CreativeWorkSeries",
                "@id": f"{url}#series",
                "name": spec["title"],
                "description": spec["description"],
                "url": url,
                "inLanguage": "en-GB",
                "author": {"@id": f"{BASE_URL}/#person"},
                "hasPart": part_urls,
            },
            separators=(",", ":"),
        )
        + "</script>"
    )
    body = (
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <a href="/series/">Research Series</a> &middot; '
        f"<span>{_esc(spec['short_title'])}</span></nav>"
        '<article class="report-article research-series-page" itemprop="articleBody">'
        '<header class="tag-landing-hero">'
        f'<p class="eyebrow">QUARTERLY FLAGSHIP SERIES &middot; {_esc(spec["cadence"])}</p>'
        f"<h1>{_esc(spec['title'])}</h1>"
        f'<p class="deck">{_esc(spec["summary"])}</p>'
        f'<p class="tag-landing-meta">By Sebastien Rousseau &middot; {len(spec["slugs"])} '
        "published benchmark editions &middot; CC-BY-4.0</p></header>"
        f"<p>The {_esc(spec['title'])} consolidates {len(spec['slugs'])} published benchmark "
        f"and index editions on {_esc(spec['short_title'])} under a single permanent reference "
        f"hub. Operating on a {_esc(spec['cadence']).lower()} schedule, each edition pairs "
        "board-level narrative analysis with reproducible scoring criteria and primary "
        "regulatory citations. Every constituent article retains its original dated URL so "
        "external citations, academic references, and Sigstore bundles remain permanent.</p>"
        "<h2>Scope of consolidated editions</h2>"
        "<p>Each edition indexed in this series addresses a distinct operational layer while "
        "sharing consistent entity identifiers and machine-readable export conventions:</p>"
        f"<ul>{editions_prose}</ul>"
        "<h2>Measurement framework and primary-source discipline</h2>"
        "<p>Across every edition in this series, quantitative indicators are anchored in "
        "verifiable public artefacts: enacted supervisory standards, central-bank migration "
        "timetables, published technical specifications, and auditable open-source code. "
        "No vendor survey responses or unverified marketing claims enter the scoring model.</p>"
        "<p>Enterprise architecture, risk, and treasury teams can join the downloadable "
        "CSV and JSON files under <code>/data/</code> with the companion live trackers and "
        "normative specifications linked below. Attribute Sebastien Rousseau and the canonical "
        "series URL when reusing tables or figures under Creative Commons Attribution 4.0.</p>"
        "</article>"
        '<section class="tag-landing-list" aria-label="Published editions">'
        f"{cards_html}</section>"
        '<aside class="related-posts" aria-label="Companion specifications and trackers">'
        f"<h2>Companion specifications and trackers</h2><ul>{rel_links}</ul></aside>"
    )
    page_title = f"{spec['short_title']} Series | Sebastien Rousseau"
    return _apply_shell(shell, page_title, spec["description"], url, body, jsonld)


def _render_series_hub(shell: str) -> str:
    cards = "".join(
        '<article class="tag-landing-card">'
        f'<p class="card-date">{_esc(spec["cadence"])} &middot; {len(spec["slugs"])} editions</p>'
        f'<h3><a href="/series/{_esc(slug)}/">{_esc(spec["title"])}</a></h3>'
        f'<p class="card-excerpt">{_esc(spec["summary"])}</p>'
        "</article>"
        for slug, spec in SERIES_SPECS.items()
    )
    url = f"{BASE_URL}/series/"
    desc = (
        "Three quarterly flagship research series consolidating 10 banking benchmarks "
        "on post-quantum security, wholesale ISO 20022 payments, and agentic AI governance."
    )
    jsonld = (
        '<script type="application/ld+json">'
        + json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "CollectionPage",
                "@id": f"{url}#collection",
                "url": url,
                "name": "Quarterly Flagship Research Series",
                "description": desc,
                "inLanguage": "en-GB",
            },
            separators=(",", ":"),
        )
        + "</script>"
    )
    total_editions = sum(len(spec["slugs"]) for spec in SERIES_SPECS.values())
    series_summaries = "".join(
        f"<li><strong>{_esc(spec['title'])}</strong> ({len(spec['slugs'])} editions): "
        f"{_esc(spec['summary'])}</li>"
        for spec in SERIES_SPECS.values()
    )
    body = (
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <span>Research Series</span></nav>'
        '<article class="report-article research-series-hub" itemprop="articleBody">'
        '<header class="tag-landing-hero">'
        '<p class="eyebrow">BENCHMARK INDICES &amp; JANUARY FLAGSHIPS</p>'
        "<h1>Quarterly Research Series</h1>"
        '<p class="deck">Consolidated quarterly measurement frameworks and open CSV/JSON '
        "datasets across post-quantum banking, wholesale ISO 20022 rails, and agentic AI.</p>"
        f'<p class="tag-landing-meta">By Sebastien Rousseau &middot; {len(SERIES_SPECS)} '
        f"flagship series &middot; {total_editions} benchmark editions</p>"
        "</header>"
        f"<p>This catalogue organises {total_editions} published banking benchmark and scorecard "
        f"editions into {len(SERIES_SPECS)} recurring quarterly research series. Rather than "
        "scattering annual indices across isolated posts, each series provides a stable home "
        "for longitudinal comparison while preserving every constituent article at its permanent "
        "dated URL. Readers and automated pipelines can move directly between executive prose, "
        "normative specifications, and downloadable CSV or JSON datasets.</p>"
        "<h2>Flagship series overview</h2>"
        "<p>Each flagship track below groups related annual indices and board scorecards by "
        "domain so architecture, risk, and payment teams can follow one coherent measurement "
        "lineage across quarters while downloading verified underlying tables:</p>"
        f"<ul>{series_summaries}</ul>"
        "<h2>Methodology, reproducibility, and annual cadence</h2>"
        "<p>Every edition indexed in these three series follows a shared evidence standard: "
        "explicit scoring rubrics, primary regulatory and standards-body citations, and "
        "machine-readable data tables published under <code>/data/</code>. Each dated article "
        "is cryptographically signed with Sigstore so downstream risk committees can verify "
        "byte-level provenance against the public transparency log.</p>"
        "<p>Quarterly updates track mid-year supervisory milestones, production RTGS cutovers, "
        "and NIST or DORA implementation deadlines, culminating in a flagship January synthesis "
        "edition for board planning cycles. All prose and datasets are available under Creative "
        "Commons Attribution 4.0 International.</p>"
        "</article>"
        '<section class="tag-landing-list" aria-label="Flagship series catalogue">'
        f"{cards}</section>"
    )
    return _apply_shell(
        shell, "Quarterly Research Series | Sebastien Rousseau", desc, url, body, jsonld
    )


def _media_kit_lists(profile: dict[str, Any]) -> tuple[str, str, str, str, str]:
    bios = profile.get("bios") or {}
    focus_items = "".join(f"<li>{_esc(str(f))}</li>" for f in profile.get("focus", []))
    agenda_items = "".join(f"<li>{_esc(str(a))}</li>" for a in profile.get("executive_agenda", []))
    talk_items = "".join(
        f"<li><strong>{_esc(str(t['title']))}</strong> (<span>Available to book</span>)</li>"
        for t in profile.get("talks", [])
    )
    asset_items = "".join(
        f'<li><a href="{_esc(a)}"><code>{_esc(a)}</code></a></li>' for a in MEDIA_KIT_LOCAL_ASSETS
    )
    bio_blocks = "".join(
        f"<h3>{_esc(label)}</h3><p>{_esc(str(bios.get(key, '')).strip())}</p>"
        for key, label in (
            ("one_line", "One-line attribution"),
            ("short", "Short biography"),
            ("medium", "Medium biography"),
            ("long", "Full biography"),
        )
    )
    return focus_items, agenda_items, talk_items, asset_items, bio_blocks


def _render_media_kit(profile: dict[str, Any], shell: str) -> str:
    name = str(profile["name"])
    title_formal = str(profile["job_title_formal"])
    employer = str(profile["employer"])
    location = str(profile["location"])
    orcid = str(profile["orcid"])
    linkedin = str(profile["linkedin"])
    focus_items, agenda_items, talk_items, asset_items, bio_blocks = _media_kit_lists(profile)
    body = (
        '<article class="media-kit-page">'
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <a href="/speaking/">Speaking</a> &middot; '
        "<span>Media Kit</span></nav>"
        '<header class="tag-landing-hero">'
        '<p class="eyebrow">PRESS, CONFERENCE &amp; EXPERT SOURCE KIT</p>'
        f"<h1>{_esc(name)}: Media Kit &amp; Expert Block</h1>"
        f'<p class="deck">{_esc(title_formal)} at {_esc(employer)} &middot; {_esc(location)}.</p>'
        '<p><a class="pill" href="/contact/">Book expert comment or keynote</a></p></header>'
        "<h2>Expert commentary &amp; availability</h2>"
        "<p>Available for journalist background briefings, broadcast commentary on deadline "
        "(UK / GMT, English and French), executive board briefings, and conference keynotes. "
        f'ORCID: <a href="{_esc(orcid)}" rel="noopener">{_esc(orcid)}</a> &middot; '
        f'LinkedIn: <a href="{_esc(linkedin)}" rel="noopener">{_esc(linkedin)}</a>.</p>'
        f"<h3>Core commentary topics</h3><ul>{focus_items}</ul>"
        f"<h3>Board &amp; executive agenda</h3><ul>{agenda_items}</ul>"
        f"<h2>Approved biographies</h2>{bio_blocks}<h2>Keynote topics</h2><ul>{talk_items}</ul>"
        "<h2>Press citation &amp; disclosure format</h2>"
        "<p>Cite as: <code>Sebastien Rousseau, Senior Product Manager, Wholesale Payments "
        "&amp; API, HSBC (speaking in a personal capacity); sebastienrousseau.com</code>. "
        "All commentary and published research reflect personal views and do not represent HSBC.</p>"
        f"<h2>Verified portraits &amp; brand assets</h2><ul>{asset_items}</ul>"
        '<p><a href="/contact/">Contact directly via /contact/</a></p></article>'
    )
    url = f"{BASE_URL}/media-kit/"
    desc = (
        "Press media kit and expert commentary block for Sebastien Rousseau: approved "
        "biographies, ISO 20022 and post-quantum topics, verified portraits, and contact."
    )
    jsonld = (
        '<script type="application/ld+json">'
        + json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "ProfilePage",
                "@id": f"{url}#mediakit",
                "url": url,
                "name": f"{name} Media Kit",
                "description": desc,
                "inLanguage": "en-GB",
                "mainEntity": {"@id": f"{BASE_URL}/#person"},
            },
            separators=(",", ":"),
        )
        + "</script>"
    )
    return _apply_shell(shell, f"{name} Media Kit & Expert Bio", desc, url, body, jsonld)


def build_all(
    data_dir: Path | None = None,
    posts_dir: Path | None = None,
    public_dir: Path | None = None,
    shell_path: Path | None = None,
) -> int:
    """Render ``/series/`` hubs and ``/media-kit/index.html``."""
    data_dir = DATA_DIR if data_dir is None else data_dir
    posts_dir = POSTS_DIR if posts_dir is None else posts_dir
    public_dir = PUBLIC if public_dir is None else public_dir
    shell_path = SHELL_SRC if shell_path is None else shell_path
    if not shell_path.is_file():
        print(f"build_research_series: missing shell {shell_path}", file=sys.stderr)
        return 1
    shell = shell_path.read_text(encoding="utf-8")
    profile = yaml.safe_load((data_dir / "profile.yml").read_text(encoding="utf-8")) or {}

    series_root = public_dir / "series"
    series_root.mkdir(parents=True, exist_ok=True)
    for slug, spec in SERIES_SPECS.items():
        s_dir = series_root / slug
        s_dir.mkdir(parents=True, exist_ok=True)
        (s_dir / "index.html").write_text(
            _render_series_page(slug, spec, posts_dir, shell), encoding="utf-8"
        )
    (series_root / "index.html").write_text(_render_series_hub(shell), encoding="utf-8")

    mk_dir = public_dir / "media-kit"
    mk_dir.mkdir(parents=True, exist_ok=True)
    (mk_dir / "index.html").write_text(_render_media_kit(profile, shell), encoding="utf-8")
    print(f"build_research_series: wrote {len(SERIES_SPECS)} series + hub + media-kit")
    return 0


def main() -> int:
    return build_all()


if __name__ == "__main__":
    raise SystemExit(main())
