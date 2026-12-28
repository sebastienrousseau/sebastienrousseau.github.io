# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/editorial/content_audit.py and sitemap audit gate."""

from __future__ import annotations

from pathlib import Path

import content_audit as ca
import yaml

from tests.validation import test_editorial_audit_sitemap as gate


def _write_post(posts_dir: Path, slug: str, title: str, tags: str) -> Path:
    path = posts_dir / f"{slug}.md"
    path.write_text(
        f'---\ntitle: "{title}"\ntags: "{tags}"\ndate: "2026-06-01"\n---\n\n# {title}\n\nBody.\n',
        encoding="utf-8",
    )
    return path


def _write_taxonomy(path: Path) -> Path:
    data = {
        "ai": {"name": "AI", "aliases": ["AI", "agentic AI"], "category": "ai"},
        "iso-20022": {
            "name": "ISO 20022",
            "aliases": ["ISO 20022", "payments"],
            "category": "payments",
        },
        "music": {"name": "Music", "aliases": ["music", "acid jazz"], "category": "culture"},
    }
    path.write_text(yaml.safe_dump(data, sort_keys=True), encoding="utf-8")
    return path


def test_corpus_only_sets_null_impressions_and_flags_high_overlap_review(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir()
    tax = _write_taxonomy(tmp_path / "taxonomy.yml")
    _write_post(
        posts,
        "2026-05-01-iso-20022-wholesale-payment-migration-guide",
        "ISO 20022 Wholesale Payment Migration Architecture Guide",
        "ISO 20022, payments",
    )
    _write_post(
        posts,
        "2026-06-10-iso-20022-wholesale-payment-migration-architecture",
        "ISO 20022 Wholesale Payment Migration Architecture Playbook",
        "ISO 20022, payments",
    )
    _write_post(
        posts,
        "2026-06-15-agentic-ai-governance-controls",
        "Agentic AI Governance Controls for Regulated Banks",
        "AI, agentic AI",
    )

    by_slug = {e["slug"]: e for e in ca.audit_corpus(posts, taxonomy_path=tax)}
    older = by_slug["2026-05-01-iso-20022-wholesale-payment-migration-guide"]
    assert (older["impressions_before"], older["impressions_now"]) == (None, None)
    assert older["overlap_score"] >= 0.45
    assert (older["recommendation"], older["decision"]) == ("review", "review")
    assert older["survivor"] == "2026-06-10-iso-20022-wholesale-payment-migration-architecture"

    distinct = by_slug["2026-06-15-agentic-ai-governance-controls"]
    assert (distinct["decision"], distinct["survivor"]) == ("keep", None)


def _seed_csv_audit_fixture(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    posts = tmp_path / "_posts"
    posts.mkdir()
    tax = _write_taxonomy(tmp_path / "taxonomy.yml")
    _write_post(
        posts,
        "2026-06-01-agentic-ai-banking-controls",
        "Agentic AI Banking Controls for Model Risk",
        "AI, agentic AI",
    )
    _write_post(
        posts,
        "2026-06-02-iso-20022-settlement-finality-rules",
        "ISO 20022 Settlement Finality Rules in RTGS",
        "ISO 20022",
    )
    _write_post(
        posts,
        "2026-05-10-wholesale-payments-iso-20022-routing",
        "Wholesale Payments ISO 20022 Routing Architecture",
        "ISO 20022, payments",
    )
    _write_post(
        posts,
        "2026-06-12-wholesale-payments-iso-20022-routing-guide",
        "Wholesale Payments ISO 20022 Routing Architecture Guide",
        "ISO 20022, payments",
    )
    _write_post(
        posts,
        "2026-05-22-london-acid-jazz-concerts",
        "London Acid Jazz Concerts and Vinyl Releases",
        "music, acid jazz",
    )
    before_csv = tmp_path / "before.csv"
    before_csv.write_text(
        "Top pages,Clicks,Impressions,CTR,Position\n"
        'https://sebastienrousseau.com/2026-06-01-agentic-ai-banking-controls/,20,"1,000",2.0%,8.1\n'
        "https://sebastienrousseau.com/2026-06-02-iso-20022-settlement-finality-rules/,10,400,2.5%,9.4\n"
        "https://sebastienrousseau.com/2026-05-10-wholesale-payments-iso-20022-routing/,1,50,2.0%,15.0\n"
        "https://sebastienrousseau.com/2026-06-12-wholesale-payments-iso-20022-routing-guide/,12,600,2.0%,6.2\n",
        encoding="utf-8",
    )
    recent_csv = tmp_path / "recent.csv"
    recent_csv.write_text(
        "Top pages,Clicks,Impressions,CTR,Position\n"
        "https://sebastienrousseau.com/2026-06-01-agentic-ai-banking-controls/,18,920,1.9%,8.3\n"
        "https://sebastienrousseau.com/2026-06-02-iso-20022-settlement-finality-rules/,2,120,1.6%,14.0\n"
        "https://sebastienrousseau.com/2026-05-10-wholesale-payments-iso-20022-routing/,0,10,0%,22.0\n"
        "https://sebastienrousseau.com/2026-06-12-wholesale-payments-iso-20022-routing-guide/,15,750,2.0%,5.8\n",
        encoding="utf-8",
    )
    return posts, tax, before_csv, recent_csv


def test_csv_classification_keep_refresh_merge_and_noindex(tmp_path: Path) -> None:
    posts, tax, before_csv, recent_csv = _seed_csv_audit_fixture(tmp_path)
    out_yml = tmp_path / "audit.yml"
    rc = ca.main(
        [
            "--posts-dir",
            str(posts),
            "--taxonomy",
            str(tax),
            "--before-csv",
            str(before_csv),
            "--recent-csv",
            str(recent_csv),
            "--out",
            str(out_yml),
        ]
    )
    assert rc == 0
    entries = ca.load_audit_entries(out_yml)
    required_keys = {
        "url",
        "slug",
        "impressions_before",
        "impressions_now",
        "overlap_score",
        "recommendation",
        "decision",
        "survivor",
    }
    assert all(set(entry.keys()) == required_keys for entry in entries)

    by_slug = {e["slug"]: e for e in entries}
    assert by_slug["2026-06-01-agentic-ai-banking-controls"]["decision"] == "keep"
    assert by_slug["2026-06-02-iso-20022-settlement-finality-rules"]["decision"] == "refresh"
    merged = by_slug["2026-05-10-wholesale-payments-iso-20022-routing"]
    assert (merged["decision"], merged["survivor"]) == (
        "merge",
        "2026-06-12-wholesale-payments-iso-20022-routing-guide",
    )
    assert by_slug["2026-05-22-london-acid-jazz-concerts"]["decision"] == "noindex"


def test_editorial_audit_sitemap_gate_flags_noindex_in_root_or_child_sitemaps(
    tmp_path: Path,
) -> None:
    audit_yml = tmp_path / "audit.yml"
    ca.write_audit_yaml(
        [
            {
                "url": "https://sebastienrousseau.com/2026-05-22-off-pillar/",
                "slug": "2026-05-22-off-pillar",
                "impressions_before": 0,
                "impressions_now": 0,
                "overlap_score": 0.0,
                "recommendation": "noindex",
                "decision": "noindex",
                "survivor": None,
            },
            {
                "url": "https://sebastienrousseau.com/2026-06-01-kept/",
                "slug": "2026-06-01-kept",
                "impressions_before": 500,
                "impressions_now": 480,
                "overlap_score": 0.0,
                "recommendation": "keep",
                "decision": "keep",
                "survivor": None,
            },
        ],
        audit_yml,
    )

    public = tmp_path / "public"
    (public / "sitemaps").mkdir(parents=True)
    (public / "sitemap.xml").write_text(
        "<sitemapindex><sitemap><loc>https://sebastienrousseau.com/sitemaps/en.xml</loc></sitemap></sitemapindex>",
        encoding="utf-8",
    )
    child = public / "sitemaps" / "en.xml"
    child.write_text(
        "<urlset>"
        "<url><loc>https://sebastienrousseau.com/2026-06-01-kept/</loc></url>"
        "<url><loc>https://sebastienrousseau.com/2026-05-22-off-pillar/</loc></url>"
        "</urlset>",
        encoding="utf-8",
    )
    assert gate.main(["--audit", str(audit_yml), "--public", str(public)]) == 1

    child.write_text(
        "<urlset><url><loc>https://sebastienrousseau.com/2026-06-01-kept/</loc></url></urlset>",
        encoding="utf-8",
    )
    assert gate.main(["--audit", str(audit_yml), "--public", str(public)]) == 0


def test_content_audit_edge_cases_and_cli_validation(tmp_path: Path) -> None:
    posts = tmp_path / "_posts"
    posts.mkdir()

    # Post without frontmatter, unclosed frontmatter, and YAML list tags
    (posts / "2026-06-01-bare.md").write_text("# Bare post\n", encoding="utf-8")
    (posts / "2026-06-02-unclosed.md").write_text("---\ntitle: x\n", encoding="utf-8")
    (posts / "2026-06-03-list-tags.md").write_text(
        '---\ntitle: "List Tags"\ntags:\n  - AI\n---\n', encoding="utf-8"
    )

    # Taxonomy with a non-dict top-level note
    tax = tmp_path / "tax.yml"
    tax.write_text("note: ignored\nai:\n  category: ai\n", encoding="utf-8")
    assert len(ca.audit_corpus(posts, taxonomy_path=None)) == 3
    assert len(ca.audit_corpus(posts, taxonomy_path=tax)) == 3

    # CSV with blank URL row and non-numeric Impressions
    csv_file = tmp_path / "edge.csv"
    csv_file.write_text(
        "URL,Impressions\n,10\nhttps://sebastienrousseau.com/2026-06-03-list-tags/,N/A\n",
        encoding="utf-8",
    )
    assert ca.load_gsc_csv(csv_file) == {"2026-06-03-list-tags": 0}

    # load_audit_entries supports top-level list and empty/scalar YAML
    list_yml = tmp_path / "list.yml"
    list_yml.write_text("- slug: a\n", encoding="utf-8")
    empty_yml = tmp_path / "empty.yml"
    empty_yml.write_text("scalar_only\n", encoding="utf-8")
    assert ca.load_audit_entries(list_yml) == [{"slug": "a"}]
    assert ca.load_audit_entries(empty_yml) == []

    # CLI error branches: missing posts-dir and single CSV without its pair
    assert ca.main(["--posts-dir", str(tmp_path / "missing")]) == 1
    assert ca.main(["--posts-dir", str(posts), "--before-csv", str(csv_file)]) == 1

    # search-weekly.csv support: ignores locale rows, ingests page impressions_28d,
    # and preserves existing non-default decisions in --out
    weekly = tmp_path / "search-weekly.csv"
    weekly.write_text(
        "scope,key,locale,kept,impressions,impressions_28d\n"
        "locale,en,en,yes,82,327\n"
        "page,/2026-06-03-list-tags/,en,yes,5,19\n",
        encoding="utf-8",
    )
    assert ca.load_gsc_csv(weekly) == {"2026-06-03-list-tags": 19}
    out_yml = tmp_path / "weekly_audit.yml"
    ca.write_audit_yaml([{"slug": "2026-06-03-list-tags", "decision": "noindex"}], out_yml)
    assert (
        ca.main(
            [
                "--posts-dir",
                str(posts),
                "--taxonomy",
                str(tax),
                "--corpus-only",
                "--weekly-csv",
                str(weekly),
                "--out",
                str(out_yml),
            ]
        )
        == 0
    )
    loaded = {e["slug"]: e for e in ca.load_audit_entries(out_yml)}
    assert loaded["2026-06-03-list-tags"]["impressions_now"] == 19
    assert loaded["2026-06-03-list-tags"]["decision"] == "noindex"
