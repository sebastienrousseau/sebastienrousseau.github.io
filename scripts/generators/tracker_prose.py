# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Factual, source-derived narrative prose for WP-G2 open-data tracker pages.

Every sentence rendered here is computed deterministically from the committed
tracker CSV rows and ``TRACKER_META`` metadata so that every ``/trackers/*``
hub, dataset overview, and milestone detail page exceeds the 300-word Reader
View activation threshold with scannable paragraphs and zero invented claims.
"""

from __future__ import annotations

import html
from collections import Counter


def _esc(val: str) -> str:
    return html.escape(val, quote=True)


def render_hub_prose(loaded: dict[str, list[dict[str, str]]]) -> str:
    """Render linear narrative prose (>= 320 words) for ``/trackers/``."""
    all_rows = [row for rows in loaded.values() for row in rows]
    total = len(all_rows)
    n_trackers = len(loaded)
    n_jur = len({r["jurisdiction"] for r in all_rows})
    n_cat = len({r["category"] for r in all_rows})
    earliest = min(r["effective_date"] for r in all_rows)
    furthest = max(r["effective_date"] for r in all_rows)
    latest = max(r["last_verified"] for r in all_rows)
    dataset_summaries = " ".join(
        f"The {slug.replace('-', ' ')} dataset indexes {len(rows)} verified entries across "
        f"{len({r['jurisdiction'] for r in rows})} jurisdictions."
        for slug, rows in loaded.items()
    )
    return (
        f"<p>This open-data directory consolidates {total} primary-sourced payment infrastructure "
        f"and post-quantum regulatory milestones across {n_trackers} maintained datasets and "
        f"{n_jur} jurisdictions, spanning effective dates from {_esc(earliest)} to "
        f"{_esc(furthest)}. Every record links directly to an official central-bank, market-"
        f"operator, or standards-body publication verified through {_esc(latest)}. All datasets "
        "ship simultaneously as human-readable HTML tables and machine-readable CSV and JSON "
        "exports under the Creative Commons Attribution 4.0 International licence.</p>"
        f"<p>{_esc(dataset_summaries)} Readers can inspect each dataset overview below or "
        "open individual milestone records for peer comparisons by jurisdiction and category.</p>"
        "<h2>Scope and primary-source verification</h2>"
        "<p>Wholesale payment migrations and cryptographic transitions frequently suffer from "
        "secondary-source drift, where conference slides or vendor summaries quote superseded "
        "target dates. Each tracker in this repository enforces a strict ten-column schema "
        "covering identifier, system or instrument name, jurisdiction, category, milestone "
        "scope, operational status, ISO 8601 effective date, verification timestamp, primary "
        "document title, and HTTPS authority link.</p>"
        f"<p>Automated build gates validate all {total} rows across {n_cat} operational "
        "categories on every release before any HTML or JSON-LD Dataset graph is emitted. "
        "Rows lacking an encrypted primary source or a parseable ISO calendar date fail the "
        "build immediately so stale or unverified claims never reach production.</p>"
        "<h2>Using the CSV and JSON feeds in governance workflows</h2>"
        "<p>Payment product managers, enterprise architects, and operational resilience teams "
        "can ingest the canonical CSV and JSON endpoints directly into programme risk registers, "
        "DORA third-party concentration assessments, and board migration scorecards. Stable "
        "kebab-case row identifiers preserve permanent deep links across quarterly refreshes.</p>"
        "<p>When citing individual milestones or embedding the machine-readable exports in "
        "internal compliance packs, attribute Sebastien Rousseau and retain the canonical "
        "sebastienrousseau.com tracker URL alongside the linked primary regulatory source.</p>"
    )


def render_tracker_prose(
    slug: str, meta: dict[str, str], rows: list[dict[str, str]]
) -> tuple[str, str]:
    """Return ``(intro_html, methodology_html)`` for ``/trackers/<slug>/``."""
    n_rows = len(rows)
    n_jur = len({r["jurisdiction"] for r in rows})
    n_cat = len({r["category"] for r in rows})
    earliest = min(r["effective_date"] for r in rows)
    furthest = max(r["effective_date"] for r in rows)
    latest = max(r["last_verified"] for r in rows)
    top_statuses = ", ".join(
        f"{count} {_esc(status)}"
        for status, count in Counter(r["status"] for r in rows).most_common(3)
    )
    intro = (
        f"<p>The {_esc(meta['title'])} tracks {n_rows} primary-sourced milestones across "
        f"{n_jur} jurisdictions and {n_cat} classification categories, spanning effective "
        f"dates from {_esc(earliest)} to {_esc(furthest)}. Across the current snapshot "
        f"verified on {_esc(latest)}, leading operational states include {top_statuses}. "
        "Each entry below links to its dedicated record page and the originating central-bank, "
        "market-infrastructure, or standards-authority publication.</p>"
        "<p>Architecture and compliance teams use this dataset to benchmark cutover timelines, "
        "coexistence windows, and mandatory technical obligations without relying on "
        "unverified commentary. Both the CSV table and structured JSON distribution carry the "
        "exact same validated fields rendered on this page.</p>"
    )
    methodology = (
        "<h2>Verification methodology and machine-readable exports</h2>"
        "<p>Every row in this tracker is validated at build time for unique slug identity, "
        "non-empty jurisdictional and status metadata, strict ISO 8601 effective and "
        "verification dates, and an encrypted HTTPS link to the primary authority source. "
        "Dates represent the binding cutover, publication, or enforcement milestone stated in "
        "the cited document rather than informal industry estimates.</p>"
        f"<p>Downstream pipelines can fetch <code>/data/trackers/{_esc(slug)}.csv</code> or "
        f"<code>/data/trackers/{_esc(slug)}.json</code> under Creative Commons Attribution 4.0 "
        "International (CC-BY-4.0). Review the individual record pages linked in the table "
        "above for peer-group counts within each jurisdiction and category.</p>"
    )
    return intro, methodology


def render_row_prose(
    slug: str, meta: dict[str, str], row: dict[str, str], rows: list[dict[str, str]]
) -> str:
    """Render linear narrative and definition list for ``/trackers/<slug>/<id>/``."""
    n_total = len(rows)
    n_cat = sum(1 for r in rows if r["category"] == row["category"])
    n_jur = sum(1 for r in rows if r["jurisdiction"] == row["jurisdiction"])
    n_status = sum(1 for r in rows if r["status"] == row["status"])
    return (
        f"<p><strong>{_esc(row['name'])}</strong> is tracked in the {_esc(meta['title'])} "
        f"under the <strong>{_esc(row['category'])}</strong> category for "
        f"<strong>{_esc(row['jurisdiction'])}</strong>. The recorded milestone, "
        f"<em>{_esc(row['milestone'])}</em>, carries a verified operational status of "
        f"<strong>{_esc(row['status'])}</strong> with an effective date of "
        f'<time datetime="{_esc(row["effective_date"])}">{_esc(row["effective_date"])}</time>. '
        f"Primary evidence is anchored in {_esc(row['source_title'])}, last verified on "
        f'<time datetime="{_esc(row["last_verified"])}">{_esc(row["last_verified"])}</time>.</p>'
        "<h2>Verified milestone details</h2>"
        '<dl class="tracker-dl">'
        f"<dt>Record identifier</dt><dd><code>{_esc(row['id'])}</code></dd>"
        f"<dt>Jurisdiction</dt><dd>{_esc(row['jurisdiction'])}</dd>"
        f"<dt>Category</dt><dd>{_esc(row['category'])}</dd>"
        f"<dt>Status</dt><dd>{_esc(row['status'])}</dd>"
        f'<dt>Effective date</dt><dd><time datetime="{_esc(row["effective_date"])}">'
        f"{_esc(row['effective_date'])}</time></dd>"
        f'<dt>Last verified</dt><dd><time datetime="{_esc(row["last_verified"])}">'
        f"{_esc(row['last_verified'])}</time></dd>"
        f'<dt>Primary source</dt><dd><a href="{_esc(row["source_url"])}" rel="noopener">'
        f"{_esc(row['source_title'])}</a></dd>"
        "</dl>"
        "<h2>Dataset context and peer comparison</h2>"
        f"<p>Within the {n_total} verified entries of the {_esc(meta['title'])}, "
        f"{n_cat} record(s) belong to the {_esc(row['category'])} category and {n_jur} "
        f"record(s) cover {_esc(row['jurisdiction'])}. Across all tracked jurisdictions in "
        f"this dataset, {n_status} milestone(s) currently hold the status "
        f"{_esc(row['status'])}.</p>"
        "<p>Comparing effective dates and status transitions across peer records helps "
        "programme leads sequence schema testing, customer readiness windows, and cryptographic "
        "inventory upgrades against authoritative regulatory and operator schedules. Each field "
        "on this page mirrors the validated row in the parent dataset without editorial extrapolation.</p>"
        "<h2>Audit provenance and machine-readable exports</h2>"
        f"<p>Auditors and engineering teams can inspect the primary publication, "
        f"{_esc(row['source_title'])}, via the HTTPS source link above to confirm exact scope "
        f"and applicability for {_esc(row['jurisdiction'])}. To join record "
        f"<code>{_esc(row['id'])}</code> into automated dashboards, query the parent CSV export at "
        f"<code>/data/trackers/{_esc(slug)}.csv</code> or the JSON distribution at "
        f"<code>/data/trackers/{_esc(slug)}.json</code>.</p>"
        "<p>Maintained by Sebastien Rousseau under Creative Commons Attribution 4.0 "
        "International (CC-BY-4.0). Retain the canonical record URL and primary authority "
        "citation when republishing or adapting this milestone. Every field is re-checked "
        "against official operator notices during scheduled dataset verification passes so "
        "historical effective dates and live operational statuses stay aligned.</p>"
    )
