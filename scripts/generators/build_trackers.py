#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Generate WP-G2 open-data trackers, CSV/JSON exports, Dataset JSON-LD, and SVG charts."""

from __future__ import annotations

import csv
import html
import json
import re
import shutil
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tracker_prose import render_hub_prose, render_row_prose, render_tracker_prose

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "_data" / "trackers"
PUBLIC = ROOT / "public"
SHELL_SRC = PUBLIC / "articles" / "index.html"
BASE_URL = "https://sebastienrousseau.com"

REQUIRED_COLUMNS: tuple[str, ...] = (
    "id",
    "name",
    "jurisdiction",
    "category",
    "milestone",
    "status",
    "effective_date",
    "last_verified",
    "source_title",
    "source_url",
)


class TrackerMeta(TypedDict):
    title: str
    short_title: str
    description: str
    summary: str


TRACKER_META: dict[str, TrackerMeta] = {
    "iso20022-market-infrastructures": {
        "title": "ISO 20022 Market Infrastructures Tracker",
        "short_title": "ISO 20022 Tracker",
        "description": (
            "Open-data tracker of 20+ RTGS, high-value, and instant payment market "
            "infrastructures migrating to ISO 20022, with primary central-bank sources."
        ),
        "summary": (
            "Dated cutover records, coexistence milestones, and official operator "
            "sources across wholesale RTGS, correspondent, and instant payment rails."
        ),
    },
    "payments-pqc-readiness": {
        "title": "Payments Post-Quantum Readiness Tracker",
        "short_title": "PQC Readiness Tracker",
        "description": (
            "Open-data tracker of 20+ post-quantum cryptography standards and financial "
            "regulatory milestones for banking and payment systems, with primary sources."
        ),
        "summary": (
            "Standards finalisation dates, national migration roadmaps, and central-bank "
            "quantum-safe trials governing financial-sector cryptographic transition."
        ),
    },
}

_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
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


def unescape_text(val: str) -> str:
    return html.unescape(val)


def load_tracker_csv(csv_path: Path) -> list[dict[str, str]]:
    """Read a tracker CSV into a list of row dicts and verify header schema."""
    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if tuple(reader.fieldnames or ()) != REQUIRED_COLUMNS:
            raise ValueError(
                f"{csv_path.name}: columns {reader.fieldnames} != {list(REQUIRED_COLUMNS)}"
            )
        return [{k: (row.get(k) or "").strip() for k in REQUIRED_COLUMNS} for row in reader]


def validate_tracker_rows(slug: str, rows: list[dict[str, str]], min_rows: int = 20) -> None:
    """Validate row count, unique slug IDs, ISO dates, and https:// source URLs."""
    if len(rows) < min_rows:
        raise ValueError(f"{slug}: expected >= {min_rows} rows, found {len(rows)}")
    seen: set[str] = set()
    for idx, row in enumerate(rows, start=2):
        rid = row.get("id", "")
        if not _ID_RE.match(rid) or rid in seen:
            raise ValueError(f"{slug} line {idx}: invalid or duplicate id {rid!r}")
        seen.add(rid)
        for col in REQUIRED_COLUMNS:
            if not row.get(col):
                raise ValueError(f"{slug} line {idx}: empty required column {col!r}")
        for dcol in ("effective_date", "last_verified"):
            try:
                date.fromisoformat(row[dcol])
            except ValueError as exc:
                raise ValueError(
                    f"{slug} line {idx}: invalid ISO date in {dcol}: {row[dcol]!r}"
                ) from exc
        if not row["source_url"].startswith("https://"):
            raise ValueError(
                f"{slug} line {idx}: source_url must start with https:// ({row['source_url']!r})"
            )


def render_status_svg(title: str, rows: list[dict[str, str]]) -> str:
    """Render a CSP-safe SVG horizontal bar summary chart (zero inline style=)."""
    counts = Counter(row["category"] for row in rows)
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    max_count = max((c for _, c in ordered), default=1)
    bar_max_w = 320
    row_h = 34
    svg_h = 28 + len(ordered) * row_h
    bars: list[str] = []
    for idx, (label, count) in enumerate(ordered):
        y = 20 + idx * row_h
        width = max(12, round((count / max_count) * bar_max_w))
        bars.append(
            f'<text x="0" y="{y + 15}" fill="currentColor" font-size="13">{_esc(label)}</text>'
            f'<rect class="tracker-bar" x="230" y="{y}" width="{width}" height="20" '
            f'rx="4" fill="currentColor" opacity="0.82" />'
            f'<text x="{238 + width}" y="{y + 15}" fill="currentColor" font-size="13">'
            f"{count}</text>"
        )
    return (
        f'<figure class="tracker-chart">'
        f'<svg viewBox="0 0 600 {svg_h}" width="600" height="{svg_h}" role="img" '
        f'aria-label="{_esc(title)} breakdown by category">'
        f"<desc>{_esc(title)} category breakdown</desc>" + "".join(bars) + "</svg></figure>"
    )


def _crumbs(*pairs: tuple[str, str]) -> dict[str, object]:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": idx, "name": name, "item": item}
            for idx, (name, item) in enumerate(pairs, start=1)
        ],
    }


def _jsonld_script(payload: dict[str, object]) -> str:
    raw = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
    return f'<script type="application/ld+json">{raw}</script>'


def _dataset_jsonld(slug: str, meta: TrackerMeta, rows: list[dict[str, str]]) -> str:
    latest = max(r["last_verified"] for r in rows)
    t_url = f"{BASE_URL}/trackers/{slug}/"
    dataset = {
        "@type": "Dataset",
        "@id": f"{t_url}#dataset",
        "name": meta["title"],
        "description": meta["description"],
        "url": t_url,
        "dateModified": latest,
        "inLanguage": "en-GB",
        "isAccessibleForFree": True,
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "creator": {"@id": f"{BASE_URL}/#person"},
        "distribution": [
            {
                "@type": "DataDownload",
                "encodingFormat": fmt,
                "contentUrl": f"{BASE_URL}/data/trackers/{slug}.{ext}",
            }
            for fmt, ext in (("text/csv", "csv"), ("application/json", "json"))
        ],
        "variableMeasured": [
            {"@type": "PropertyValue", "name": r["name"], "value": r["status"]} for r in rows
        ],
    }
    crumbs = _crumbs(
        ("Home", f"{BASE_URL}/"),
        ("Trackers", f"{BASE_URL}/trackers/"),
        (meta["short_title"], t_url),
    )
    return _jsonld_script({"@context": "https://schema.org", "@graph": [dataset, crumbs]})


def _apply_shell(
    shell: str, title: str, description: str, canonical_url: str, body_html: str, jsonld_tag: str
) -> str:
    out = shell
    for block in _LDJSON_RE.findall(out):
        if '"ItemList"' in block or '"itemListElement"' in block:
            out = out.replace(block, "", 1)
    out = _KEYWORDS_RE.sub("", _HREFLANG_RE.sub("", _AP_HERO_RE.sub("", out, count=1)))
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


def _clamp_title(raw: str, suffix: str = " | Sebastien Rousseau") -> str:
    full = f"{raw}{suffix}"
    if len(full) <= 70:
        return full
    budget = 70 - len(suffix) - 1
    trimmed = raw[:budget].rsplit(" ", 1)[0]
    return f"{trimmed}{suffix}"


def _clamp_desc(raw: str) -> str:
    text = " ".join(raw.split())
    if len(text) < 70:
        text = f"{text} Verified primary source record from Sebastien Rousseau open trackers."
    if len(text) <= 160:
        return text
    return text[:156].rsplit(" ", 1)[0] + "..."


def _render_tracker_page(
    slug: str, meta: TrackerMeta, rows: list[dict[str, str]], shell: str
) -> str:
    latest = max(r["last_verified"] for r in rows)
    chart = render_status_svg(meta["title"], rows)
    intro_html, method_html = render_tracker_prose(slug, dict(meta), rows)
    t_rows = "".join(
        "<tr>"
        f'<td><a href="/trackers/{_esc(slug)}/{_esc(r["id"])}/">{_esc(r["name"])}</a></td>'
        f"<td>{_esc(r['jurisdiction'])}</td>"
        f"<td>{_esc(r['category'])}</td>"
        f"<td>{_esc(r['status'])}</td>"
        f'<td><time datetime="{_esc(r["effective_date"])}">{_esc(r["effective_date"])}</time></td>'
        f'<td><a href="{_esc(r["source_url"])}" rel="noopener">{_esc(r["source_title"])}</a></td>'
        "</tr>"
        for r in rows
    )
    body = (
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <a href="/trackers/">Trackers</a> &middot; '
        f"<span>{_esc(meta['short_title'])}</span></nav>"
        '<article class="report-article tracker-page" itemprop="articleBody">'
        '<header class="tag-landing-hero">'
        '<p class="eyebrow">OPEN-DATA TRACKER</p>'
        f"<h1>{_esc(meta['title'])}</h1>"
        f'<p class="deck">{_esc(meta["summary"])}</p>'
        f'<p class="tag-landing-meta">By Sebastien Rousseau &middot; {len(rows)} verified rows &middot; '
        f'Last verified <time datetime="{_esc(latest)}">{_esc(latest)}</time> &middot; '
        f'<a href="/data/trackers/{_esc(slug)}.csv">Download CSV</a> &middot; '
        f'<a href="/data/trackers/{_esc(slug)}.json">Download JSON</a></p>'
        "</header>"
        + intro_html
        + "<h2>Category distribution</h2>"
        + chart
        + "<h2>Sourced milestone records</h2>"
        '<div class="table-wrap"><table class="tracker-table">'
        "<thead><tr>"
        '<th scope="col">Name</th><th scope="col">Jurisdiction</th>'
        '<th scope="col">Category</th><th scope="col">Status</th>'
        '<th scope="col">Effective date</th><th scope="col">Primary source</th>'
        f"</tr></thead><tbody>{t_rows}</tbody></table></div>" + method_html + "</article>"
    )
    return _apply_shell(
        shell,
        _clamp_title(meta["title"]),
        _clamp_desc(meta["description"]),
        f"{BASE_URL}/trackers/{slug}/",
        body,
        _dataset_jsonld(slug, meta, rows),
    )


def _render_row_detail(
    slug: str, meta: TrackerMeta, row: dict[str, str], rows: list[dict[str, str]], shell: str
) -> str:
    rid = row["id"]
    url = f"{BASE_URL}/trackers/{slug}/{rid}/"
    t_url = f"{BASE_URL}/trackers/{slug}/"
    webpage = {
        "@type": "WebPage",
        "@id": f"{url}#webpage",
        "url": url,
        "name": f"{row['name']} ({meta['short_title']})",
        "description": row["milestone"],
        "dateModified": row["last_verified"],
        "inLanguage": "en-GB",
        "isPartOf": {"@id": f"{t_url}#dataset"},
    }
    crumbs = _crumbs(
        ("Home", f"{BASE_URL}/"),
        ("Trackers", f"{BASE_URL}/trackers/"),
        (meta["short_title"], t_url),
        (row["name"], url),
    )
    jsonld = _jsonld_script({"@context": "https://schema.org", "@graph": [webpage, crumbs]})
    body = (
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <a href="/trackers/">Trackers</a> &middot; '
        f'<a href="/trackers/{_esc(slug)}/">{_esc(meta["short_title"])}</a> &middot; '
        f"<span>{_esc(row['name'])}</span></nav>"
        '<article class="report-article tracker-detail" itemprop="articleBody">'
        f'<p class="eyebrow">{_esc(meta["short_title"])} RECORD</p>'
        f"<h1>{_esc(row['name'])}</h1>"
        f'<p class="deck">{_esc(row["milestone"])}</p>'
        f'<p class="tag-landing-meta">By Sebastien Rousseau &middot; '
        f'Verified <time datetime="{_esc(row["last_verified"])}">{_esc(row["last_verified"])}</time></p>'
        + render_row_prose(slug, dict(meta), row, rows)
        + "</article>"
        + '<nav class="cluster-links" aria-label="Dataset navigation"><p>'
        f'<a href="/trackers/{_esc(slug)}/">Back to {_esc(meta["title"])}</a> &middot; '
        f'<a href="/data/trackers/{_esc(slug)}.csv">CSV</a> &middot; '
        f'<a href="/data/trackers/{_esc(slug)}.json">JSON</a></p></nav>'
    )
    title = _clamp_title(f"{row['name']} ({row['effective_date']})", " | Tracker")
    desc = _clamp_desc(
        f"{row['name']} ({row['jurisdiction']}): {row['milestone']}. "
        f"Status: {row['status']}, effective {row['effective_date']}."
    )
    return _apply_shell(shell, title, desc, url, body, jsonld)


def _render_hub(loaded: dict[str, list[dict[str, str]]], shell: str) -> str:
    cards = []
    items = []
    for pos, (slug, rows) in enumerate(loaded.items(), start=1):
        meta = TRACKER_META[slug]
        latest = max(r["last_verified"] for r in rows)
        cards.append(
            '<article class="tag-landing-card">'
            f'<h3><a href="/trackers/{_esc(slug)}/">{_esc(meta["title"])}</a></h3>'
            f'<p class="card-date">{len(rows)} sourced milestones &middot; '
            f'Verified <time datetime="{_esc(latest)}">{_esc(latest)}</time></p>'
            f'<p class="card-excerpt">{_esc(meta["summary"])}</p>'
            f'<p><a href="/data/trackers/{_esc(slug)}.csv">CSV</a> &middot; '
            f'<a href="/data/trackers/{_esc(slug)}.json">JSON</a></p>'
            "</article>"
        )
        items.append(
            {
                "@type": "ListItem",
                "position": pos,
                "name": meta["title"],
                "url": f"{BASE_URL}/trackers/{slug}/",
            }
        )
    jsonld = _jsonld_script(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "@id": f"{BASE_URL}/trackers/#collection",
            "url": f"{BASE_URL}/trackers/",
            "name": "Open-Data Banking & Cryptography Trackers",
            "inLanguage": "en-GB",
            "mainEntity": {"@type": "ItemList", "itemListElement": items},
        }
    )
    body = (
        '<nav aria-label="Breadcrumb" class="topic-breadcrumb">'
        '<a href="/">Home</a> &middot; <span>Trackers</span></nav>'
        '<article class="report-article trackers-hub" itemprop="articleBody">'
        '<header class="tag-landing-hero">'
        '<p class="eyebrow">OPEN DATA</p>'
        "<h1>ISO 20022 &amp; Post-Quantum Readiness Trackers</h1>"
        '<p class="deck">Primary-sourced, downloadable CSV and JSON datasets tracking '
        "global payment market infrastructure migrations and post-quantum regulatory timelines.</p>"
        '<p class="tag-landing-meta">By Sebastien Rousseau &middot; Creative Commons CC-BY-4.0</p>'
        "</header>" + render_hub_prose(loaded) + "</article>"
        '<section class="tag-landing-list" aria-label="Published datasets">'
        f"{''.join(cards)}</section>"
    )
    return _apply_shell(
        shell,
        "ISO 20022 & PQC Open-Data Trackers | Sebastien Rousseau",
        (
            "Downloadable CSV and JSON trackers covering 40+ ISO 20022 market "
            "infrastructures and post-quantum banking regulatory milestones with primary sources."
        ),
        f"{BASE_URL}/trackers/",
        body,
        jsonld,
    )


def build_all(
    data_dir: Path | None = None,
    public_dir: Path | None = None,
    shell_path: Path | None = None,
) -> int:
    """Validate tracker CSVs and emit CSV/JSON exports plus HTML pages."""
    data_dir = DATA_DIR if data_dir is None else data_dir
    public_dir = PUBLIC if public_dir is None else public_dir
    shell_path = SHELL_SRC if shell_path is None else shell_path
    if not shell_path.is_file():
        print(f"build_trackers: missing shell {shell_path}", file=sys.stderr)
        return 1
    shell = shell_path.read_text(encoding="utf-8")
    out_data, out_pages = public_dir / "data" / "trackers", public_dir / "trackers"
    out_data.mkdir(parents=True, exist_ok=True)
    out_pages.mkdir(parents=True, exist_ok=True)

    loaded: dict[str, list[dict[str, str]]] = {}
    for slug, meta in TRACKER_META.items():
        csv_src = data_dir / f"{slug}.csv"
        rows = load_tracker_csv(csv_src)
        validate_tracker_rows(slug, rows)
        loaded[slug] = rows
        shutil.copy2(csv_src, out_data / f"{slug}.csv")
        export_obj = {
            "slug": slug,
            "name": meta["title"],
            "description": meta["description"],
            "url": f"{BASE_URL}/trackers/{slug}/",
            "license": "https://creativecommons.org/licenses/by/4.0/",
            "records": rows,
        }
        (out_data / f"{slug}.json").write_text(
            json.dumps(export_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        t_dir = out_pages / slug
        t_dir.mkdir(parents=True, exist_ok=True)
        (t_dir / "index.html").write_text(
            _render_tracker_page(slug, meta, rows, shell), encoding="utf-8"
        )
        for row in rows:
            r_dir = t_dir / row["id"]
            r_dir.mkdir(parents=True, exist_ok=True)
            (r_dir / "index.html").write_text(
                _render_row_detail(slug, meta, row, rows, shell), encoding="utf-8"
            )

    (out_pages / "index.html").write_text(_render_hub(loaded, shell), encoding="utf-8")
    total_rows = sum(len(v) for v in loaded.values())
    print(f"build_trackers: wrote {len(loaded)} trackers ({total_rows} detail pages)")
    return 0


def main() -> int:
    return build_all()


if __name__ == "__main__":
    raise SystemExit(main())
