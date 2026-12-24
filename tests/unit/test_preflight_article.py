# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/editorial/preflight_article.py."""

from __future__ import annotations

import json
from pathlib import Path

import build_topics as bt
import preflight_article as pa

_MERMAID_EN = '```mermaid\nflowchart LR\n    A["Payment Input"] --> B["PQC Signer"]\n    B --> C["RTGS Ledger"]\n```\n'
_MERMAID_LOC = '```mermaid\nflowchart LR\n    A["Flux entrant"] --> B["Signature PQC"]\n    B --> C["Grand livre"]\n```\n'


def _prose_words(word: str, count: int = 85) -> str:
    sentence = f"{word} architecture strengthens regulated banking settlement resilience across modern clearing corridors."
    return " ".join([sentence] * (count // 10 + 1))


def _fr_prose(count: int = 85) -> str:
    sentence = "Cette architecture renforce la compensation interbancaire sous supervision prudentielle europeenne."
    return " ".join([sentence] * (count // 9 + 1))


def _build_en_md(
    *,
    title: str = "Post-Quantum ISO 20022 Treasury Controls for 2027",
    seo_title: str = "Post-Quantum ISO 20022 Treasury Controls (2027)",
    description: str = "Practical post-quantum cryptography and ISO 20022 treasury controls for wholesale banks preparing for 2027 regulatory inventory milestones.",
    tags: str = "payments, iso-20022, post-quantum-cryptography",
    topic_clusters: str = "iso-20022-payments, post-quantum-cryptography",
    banner: str = "https://cloudcdn.pro/stocks/images/circuit_board_cityscape.webp",
    canonical_line: str = "canonical: true",
    extra_body: str = "",
    include_diagram: bool = True,
    words: int = 320,
) -> str:
    diagram = _MERMAID_EN if include_diagram else ""
    filler = _prose_words("Deterministic", words)
    return f"""---
author: "Sebastien Rousseau"
banner: "{banner}"
banner_alt: "Circuit board skyline illustrating banking cryptography infrastructure"
{canonical_line}
date: "December 24, 2026"
description: "{description}"
excerpt: "{description}"
hreflang: "en"
keywords: "ISO 20022, PQC, wholesale payments"
language: "en-GB"
locale: "en_GB"
permalink: "/2026-12-24-pqc-iso20022-treasury-controls/"
seo_title: "{seo_title}"
subtitle: "Board-grade cryptographic agility across high-value payment rails"
tags: "{tags}"
topic_clusters: "{topic_clusters}"
title: "{title}"
twitter_creator: "@wwdseb"
twitter_description: "{description}"
twitter_image: "{banner}"
twitter_site: "@wwdseb"
twitter_title: "{seo_title}"
url: "https://sebastienrousseau.com/2026-12-24-pqc-iso20022-treasury-controls/"
---

# {title}

<!-- lead-start -->
<section class="post-lead">
<p>Wholesale banks aligning ISO 20022 migration artefacts with NIST FIPS 203 and FIPS 204 cut cryptographic inventory drift before 2027 supervisory reviews.</p>
</section>
<!-- lead-end -->

> **Executive Summary:** Aligning ISO 20022 schema governance with post-quantum key inventories prevents dual-migration rework across high-value clearing corridors.

## Cryptographic Inventory Across Payment Gateways

{filler}

{diagram}

## Operational Controls for Clearing Gateways

Regulated institutions map every [NIST FIPS 203](https://csrc.nist.gov/pubs/fips/203/final "NIST FIPS 203 ML-KEM Standard") endpoint across treasury connectors. {extra_body}

## Supervisory Evidence and Governance Metrics

 quarterly attestations record algorithm identifiers alongside message schemas.

## Frequently Asked Questions

### How does PQC affect ISO 20022 payload sizes?

Detached or transport-layer ML-DSA signatures increase envelope overhead without breaking XML element validation when gateways size buffers explicitly.

## References

1. [NIST FIPS 203 Standard](https://csrc.nist.gov/pubs/fips/203/final "NIST Module-Lattice-Based Key-Encapsulation Mechanism Standard")
"""


def _build_loc_md(
    lang: str,
    title: str,
    description: str,
    banner_alt: str,
    body_prose: str,
    *,
    include_diagram: bool = True,
    stub: bool = False,
) -> str:
    diagram = _MERMAID_LOC if include_diagram else ""
    stub_line = "<!-- translation-stub: replace this body in Claude Code -->\n" if stub else ""
    return f"""---
author: "Sebastien Rousseau"
banner: "https://cloudcdn.pro/stocks/images/circuit_board_cityscape.webp"
banner_alt: "{banner_alt}"
date: "December 24, 2026"
description: "{description}"
excerpt: "{description}"
hreflang: "{lang}"
keywords: "ISO 20022, PQC"
language: "{lang}"
permalink: "/{lang}/test/"
seo_title: "{title}"
subtitle: "{description[:80]}"
tags: "paiements, iso-20022, pqc"
title: "{title}"
twitter_description: "{description}"
twitter_title: "{title}"
---

{stub_line}# {title}

## Gouvernance cryptographique

{body_prose}

{diagram}
"""


def _seed_workspace(tmp_path: Path, *, fix_loc_slugs: bool = True) -> tuple[Path, Path]:
    posts = tmp_path / "_posts"
    posts.mkdir(parents=True)
    (posts / "index.md").write_text(
        '<div class="newsroom-grid feat-latest-grid">\n</div>\n<div class="feat-cta-row"></div>\n',
        encoding="utf-8",
    )
    (tmp_path / "_data" / "seo").mkdir(parents=True)
    (tmp_path / "_data" / "seo" / "locale-indexing.json").write_text(
        json.dumps({"indexed": ["en", "fr"]}),
        encoding="utf-8",
    )

    en_slug = "2026-12-24-pqc-iso20022-treasury-controls"
    en_path = posts / f"{en_slug}.md"
    en_path.write_text(_build_en_md(), encoding="utf-8")

    locales = {
        "fr": (
            "Controles de tresorerie ISO 20022 post quantiques en 2027",
            "Controles pratiques de cryptographie post-quantique et gouvernance ISO 20022 pour les banques de gros avant les echeances prudentielles de 2027.",
            "Architecture bancaire illustrant la cryptographie post-quantique",
            _fr_prose(320),
        ),
        "de": (
            "Post-Quanten-ISO-20022-Treasury-Kontrollen fuer Banken 2027",
            "Praktische Post-Quanten-Kryptografie und ISO-20022-Kontrollen fuer Grossbanken vor den Aufsichtsfristen im Jahr 2027.",
            "Bankinfrastruktur fuer Post-Quanten-Kryptografie",
            "Diese Architektur staerkt die Abwicklung im Zahlungsverkehr. " * 20,
        ),
        "es": (
            "Controles de tesoreria ISO 20022 postcuanticos en 2027",
            "Controles practicos de criptografia postcuantica e ISO 20022 para bancos mayoristas ante los hitos regulatorios de 2027.",
            "Infraestructura bancaria de criptografia postcuantica",
            "Esta arquitectura refuerza la compensacion mayorista regulada. " * 20,
        ),
        "ja": (
            "2027年に向けた耐量子ISO 20022トレジャリー統制",
            "2027年の規制マイルストーンに向けたホールセール銀行のための耐量子暗号およびISO 20022トレジャリー統制の実践ガイド。",
            "耐量子暗号インフラを示す回路基板の都市風景",
            "本アーキテクチャは規制下のホールセール決済の耐障害性を高めます。" * 25,
        ),
    }

    from _romanise import derive_slug

    for lang, (loc_title, loc_desc, loc_alt, loc_prose) in locales.items():
        lang_dir = posts / lang
        lang_dir.mkdir(parents=True, exist_ok=True)
        loc_slug = (
            f"2026-12-24-{derive_slug(loc_title, lang, '2026')}"
            if fix_loc_slugs
            else f"2026-12-24-wrong-hand-typed-slug-{lang}"
        )
        (lang_dir / f"{loc_slug}.md").write_text(
            _build_loc_md(lang, loc_title, loc_desc, loc_alt, loc_prose),
            encoding="utf-8",
        )
        i18n_dir = tmp_path / "_data" / "i18n" / lang
        i18n_dir.mkdir(parents=True, exist_ok=True)
        (i18n_dir / "slugs.json").write_text(
            json.dumps({"static": {}, "articles": {en_slug: loc_slug}}),
            encoding="utf-8",
        )

    return tmp_path, en_path


def test_clean_five_locale_article_passes_and_takes_homepage_slot_one(tmp_path: Path) -> None:
    root, en_path = _seed_workspace(tmp_path)
    res = pa.run_preflight(en_path, root=root, skip_date=True, skip_network=True)
    assert res.defects == ()
    assert res.homepage_slot == 1
    assert res.homepage_top_six[0] == en_path.stem
    assert set(res.locale_files) == {"fr", "de", "es", "ja"}


def test_fix_dashes_and_fix_slugs_heal_defects_in_place(tmp_path: Path) -> None:
    root, en_path = _seed_workspace(tmp_path, fix_loc_slugs=False)
    en_path.write_text(
        en_path.read_text(encoding="utf-8").replace("controls for", "controls \u2014 for"),
        encoding="utf-8",
    )
    bad = pa.run_preflight(en_path, root=root, skip_date=True, skip_network=True)
    assert any("em dash" in d for d in bad.defects)
    assert any("not derivable" in d for d in bad.defects)

    healed = pa.run_preflight(
        en_path,
        root=root,
        fix_dashes=True,
        fix_slugs=True,
        skip_date=True,
        skip_network=True,
    )
    assert healed.defects == ()
    assert "\u2014" not in en_path.read_text(encoding="utf-8")


def test_detects_missing_locale_stub_mermaid_purity_and_homepage_issues(tmp_path: Path) -> None:
    root, en_path = _seed_workspace(tmp_path)
    # 1. Non-pillar tag + spatial reference + overlong seo_title
    en_path.write_text(
        _build_en_md(
            seo_title="A" * 75,
            tags="music, jazz",
            topic_clusters="not-a-real-cluster",
            extra_body="Please see the chart on the right for details.",
        ),
        encoding="utf-8",
    )
    # 2. Remove JA file, put stub + EN leak + missing diagram in FR
    for p in (root / "_posts" / "ja").glob("*.md"):
        p.unlink()
    fr_file = next((root / "_posts" / "fr").glob("*.md"))
    fr_file.write_text(
        _build_loc_md(
            "fr",
            "Post-Quantum ISO 20022 Treasury Controls for 2027",
            "Short desc.",
            "Circuit board skyline illustrating banking cryptography infrastructure",
            "Wholesale banks aligning ISO 20022 migration artefacts with NIST FIPS 203 cut drift on January 24, 2026.",
            include_diagram=False,
            stub=True,
        ),
        encoding="utf-8",
    )

    res = pa.run_preflight(en_path, root=root, skip_date=True, skip_network=True)
    joined = "\n".join(res.defects)
    assert "seo_title" in joined or "<title>" in joined
    assert "spatial" in joined
    assert "homepage" in joined.lower()
    assert "[ja]" in joined
    assert "translation-stub" in joined or "stub" in joined
    assert "mermaid" in joined.lower() or "diagram" in joined.lower()
    assert "English" in joined or "purity" in joined.lower()
    assert "topic_clusters" in joined
    assert frozenset(bt.TOPICS) == pa.VALID_TOPIC_CLUSTERS
    assert "missing `topic_clusters`" in "\n".join(pa._check_topic_clusters({}, "x.md"))


def test_detects_duplicate_titles_and_cli_main_exit_codes(tmp_path: Path) -> None:
    root, en_path = _seed_workspace(tmp_path)
    dup_other = root / "_posts" / "2026-12-20-earlier-post.md"
    dup_other.write_text(_build_en_md(), encoding="utf-8")

    rc_fail = pa.main([str(en_path), "--root", str(root), "--no-date-check", "--no-network"])
    assert rc_fail == 1

    dup_other.unlink()
    rc_ok = pa.main([str(en_path), "--root", str(root), "--no-date-check", "--no-network"])
    assert rc_ok == 0


def test_edge_branches_nondated_image_order_thin_slug_fallback_and_today(
    tmp_path: Path, monkeypatch: object
) -> None:
    # 1. Non-dated filename
    about = tmp_path / "about.md"
    about.write_text("# About\n", encoding="utf-8")
    res_nondated = pa.run_preflight(about, root=tmp_path)
    assert any("YYYY-MM-DD-" in d for d in res_nondated.defects)

    # 2. Image before H1 + thin word count + missing lang dir + missing slugs.json fallback
    root, en_path = _seed_workspace(tmp_path)
    for p in (root / "_posts" / "es").glob("*.md"):
        p.unlink()
    (root / "_posts" / "es").rmdir()
    (root / "_data" / "i18n" / "de" / "slugs.json").unlink()
    de_file = next((root / "_posts" / "de").glob("*.md"))
    de_file.rename(de_file.with_name("2026-12-24-wrong-de-slug.md"))

    # Make JA derived slug match EN slug by giving JA title the exact EN stem tokens
    ja_file = next((root / "_posts" / "ja").glob("*.md"))
    ja_file.write_text(
        _build_loc_md(
            "ja",
            "pqc iso20022 treasury controls",
            "2027年の規制マイルストーンに向けたホールセール銀行のための耐量子暗号およびISO 20022トレジャリー統制の実践ガイド。",
            "耐量子暗号インフラ",
            "本文 " * 40,
        ),
        encoding="utf-8",
    )

    # Image before H1 and thin words
    thin_md = _build_en_md(words=20).replace(
        "# Post-Quantum", "![hero](https://a.test/x.webp)\n\n# Post-Quantum"
    )
    en_path.write_text(thin_md, encoding="utf-8")

    # Add 6 newer pillar posts so target drops out of top-6
    for day in range(25, 31):
        newer = root / "_posts" / f"2026-12-{day}-newer-post-{day}.md"
        newer.write_text(
            _build_en_md(
                title=f"Newer Pillar Post Number {day} for Treasury",
                seo_title=f"Newer Pillar Post {day}",
                description=f"Unique description number {day} covering post-quantum ISO 20022 controls for regulated wholesale banking institutions.",
            ),
            encoding="utf-8",
        )

    res_edges = pa.run_preflight(
        en_path, root=root, fix_slugs=True, skip_date=True, skip_network=True
    )
    joined = "\n".join(res_edges.defects)
    assert "image appears before H1" in joined
    assert "Reader View minimum" in joined
    assert "[es] missing active locale" in joined
    assert "[ja] derived slug equals English slug" in joined
    assert "not ranked in the top-6" in joined

    # 3. Missing target CLI + --today lookup
    assert pa.main(["--root", str(tmp_path)]) == 1
    assert pa.main(["--today", "--root", str(tmp_path / "empty")]) == 1

    import datetime as _dt

    class _FakeDatetime:
        @staticmethod
        def now(_tz: object = None) -> _dt.datetime:
            return _dt.datetime(2026, 12, 24, 12, 0, tzinfo=_dt.UTC)

    class _FakeDT:
        UTC = _dt.UTC
        datetime = _FakeDatetime

    monkeypatch.setattr(pa, "_dt", _FakeDT)  # type: ignore[attr-defined]
    assert pa._resolve_target(None, True, root) == en_path
