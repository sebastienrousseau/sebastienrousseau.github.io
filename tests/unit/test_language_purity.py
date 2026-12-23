# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for scripts/postbuild/check_language_purity.py."""

from __future__ import annotations

from pathlib import Path

import check_language_purity as clp

EN_PAGE = """<!DOCTYPE html>
<html lang="en-GB">
<head>
  <title>Wholesale Payments Architecture Guide</title>
  <meta name="description" content="Regulated firms retain full accountability for autonomous payment agents.">
</head>
<body>
  <header aria-label="Primary site navigation">
    <input placeholder="Search articles and research">
  </header>
  <main>
    <img src="/a.webp" alt="Diagram of wholesale payment settlement finality">
    <p>Regulated firms retain full accountability for autonomous payment agents in production.</p>
    <pre><code>const message = "do not index code samples in reference";</code></pre>
    <span translate="no">Model Context Protocol Specification</span>
  </main>
  <footer>All rights reserved worldwide today</footer>
</body>
</html>
"""


def test_purity_fragments_flags_english_alt_paragraph_title_meta_and_chrome() -> None:
    ref = clp.english_reference_phrases(EN_PAGE)
    assert "Diagram of wholesale payment settlement finality" in ref
    assert "do not index code samples in reference" not in ref
    assert "Model Context Protocol Specification" not in ref

    leaking_fr = """<!DOCTYPE html>
    <html lang="fr-FR">
    <head>
      <title>Wholesale Payments Architecture Guide</title>
      <meta name="description" content="Regulated firms retain full accountability for autonomous payment agents.">
    </head>
    <body>
      <header aria-label="Primary site navigation"></header>
      <main>
        <img src="/a.webp" alt="Diagram of wholesale payment settlement finality">
        <p>Regulated firms retain full accountability for autonomous payment agents in production.</p>
      </main>
    </body>
    </html>
    """
    frags = clp.purity_fragments(leaking_fr, ref, lang="fr")
    kinds = {f.kind for f in frags}
    assert "title" in kinds
    assert "meta:description" in kinds
    assert "attr:aria-label" in kinds
    assert "attr:alt" in kinds
    assert "body" in kinds


def test_translate_no_is_honoured_on_indexable_non_english_page() -> None:
    ref = clp.english_reference_phrases(EN_PAGE)
    clean_fr = """<!DOCTYPE html>
    <html lang="fr-FR">
    <head>
      <title>Architecture des paiements de gros</title>
      <meta name="description" content="Les banques conservent la responsabilite des agents.">
    </head>
    <body>
      <main>
        <p>Nous citons <cite translate="no">Wholesale Payments Architecture Guide</cite> ici.</p>
        <img src="/a.webp" alt="Schema du reglement final des paiements">
        <time datetime="2026-12-10">10 décembre 2026</time>
      </main>
    </body>
    </html>
    """
    assert clp.purity_fragments(clean_fr, ref, lang="fr") == []


def test_english_month_abbreviation_in_localised_date_is_flagged() -> None:
    ref = clp.english_reference_phrases(EN_PAGE)
    bad_date_fr = """<!DOCTYPE html>
    <html lang="fr-FR">
    <head><title>Article en francais</title></head>
    <body>
      <main>
        <time datetime="2026-12-10">10 Dec 2026</time>
      </main>
    </body>
    </html>
    """
    frags = clp.purity_fragments(bad_date_fr, ref, lang="fr")
    assert any(f.kind == "date" and "10 Dec 2026" in f.text for f in frags)


def test_cli_fails_on_indexable_leak_and_passes_when_noindex(tmp_path: Path) -> None:
    public = tmp_path / "public"
    (public / "en-post").mkdir(parents=True)
    (public / "fr" / "post").mkdir(parents=True)
    (public / "en-post" / "index.html").write_text(EN_PAGE, encoding="utf-8")

    fr_page = public / "fr" / "post" / "index.html"
    fr_page.write_text(
        """<!DOCTYPE html>
        <html lang="fr-FR">
        <head><title>Titre francais</title></head>
        <body>
          <img src="/a.webp" alt="Diagram of wholesale payment settlement finality">
          <p>Regulated firms retain full accountability for autonomous payment agents in production.</p>
        </body>
        </html>""",
        encoding="utf-8",
    )
    assert clp.main(["--public", str(public)]) == 1

    # Adding noindex turns the page into informational summary only -> exit 0
    fr_page.write_text(
        """<!DOCTYPE html>
        <html lang="fr-FR">
        <head>
          <meta name="robots" content="noindex, follow">
          <title>Titre francais</title>
        </head>
        <body>
          <img src="/a.webp" alt="Diagram of wholesale payment settlement finality">
          <p>Regulated firms retain full accountability for autonomous payment agents in production.</p>
        </body>
        </html>""",
        encoding="utf-8",
    )
    assert clp.main(["--public", str(public)]) == 0


def test_clause_matching_short_phrases_comments_and_missing_public(tmp_path: Path) -> None:
    en_html = """<!DOCTYPE html>
    <html lang="en-GB">
    <head><title>Short</title></head>
    <body>
      <!-- HTML comment exercising comment flush -->
      <p>Two words</p>
      <p>https://lib.rs/crates/cmn</p>
      <p>Sebastien Rousseau London</p>
      <p>First standalone English sentence here. Second standalone English sentence here.</p>
    </body>
    </html>
    """
    ref = clp.english_reference_phrases(en_html)
    assert "Two words" not in ref
    assert "Sebastien Rousseau London" not in ref
    assert "Second standalone English sentence here." in ref
    assert clp.purity_fragments(en_html, ref, lang="en") == []

    # Mixed paragraph where only the second clause is leaked English
    mixed_fr = (
        '<html lang="fr"><head><title> Propre </title></head>'
        "<body><p>Phrase traduite correctement. Second standalone English sentence here.</p></body></html>"
    )
    frags = clp.purity_fragments(mixed_fr, ref, lang="fr")
    assert len(frags) == 1 and "Second standalone" in frags[0].text

    # Clean translated page + missing --public dir
    public = tmp_path / "public"
    (public / "en").mkdir(parents=True)
    (public / "fr").mkdir(parents=True)
    (public / "en" / "index.html").write_text(en_html, encoding="utf-8")
    (public / "fr" / "index.html").write_text(
        '<html lang="fr"><head><title>Bonjour</title></head><body><p>Tout est traduit.</p></body></html>',
        encoding="utf-8",
    )
    assert clp.main(["--public", str(public)]) == 0
    assert clp.main(["--public", str(tmp_path / "does-not-exist")]) == 1
