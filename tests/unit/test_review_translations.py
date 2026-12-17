# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The translation reviewer: parsing, each check, pairing and the report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "editorial"))

import review_translations as rt
from translation_review import checks
from translation_review import markdown as md

EN = """---
title: "The pacs.008 deadline"
description: "In November 2026 SWIFT stops accepting unstructured addresses in pacs.008 messages, and 65 % of traffic is not ready yet."
banner_alt: "A payment message"
language: "en"
---

The rule covers 4,500 banks and ISO 20022 messages such as pacs.008.

## What changes

- Town name is mandatory.
- Country is mandatory.

| Field | Status |
|---|---|
| TwnNm | Mandatory |

![Diagram](https://cloudcdn.pro/x.webp)

```python
print("hi")
```

Read [the SWIFT note](https://www.swift.com/note "SWIFT") and [the guide][1].

<!-- lead-start -->
<aside>Related reading: 2026 in review</aside>
<!-- lead-end -->

[1]: https://sebastienrousseau.com/guide/

![divider](https://cloudcdn.pro/divider.svg)

**Thank you for your time!**
"""

FR = """---
title: "L'échéance pacs.008"
description: "En novembre 2026, SWIFT refusera les adresses non structurées dans les messages pacs.008 ; 65 % du trafic n'est pas prêt."
banner_alt: "Un message de paiement"
language: "fr"
---

La règle concerne 4 500 banques et les messages ISO 20022 comme pacs.008.

## Ce qui change

- Le nom de la ville est obligatoire.
- Le pays est obligatoire.

| Champ | Statut |
|---|---|
| TwnNm | Obligatoire |

![Schéma](https://cloudcdn.pro/x.webp)

```python
print("hi")
```

Lisez [la note SWIFT](https://www.swift.com/note "SWIFT") et [le guide](/fr/guide/).
"""


def _review(en: str, fr: str, lang: str = "fr") -> list[checks.Finding]:
    return checks.review(md.parse(en), md.parse(fr), lang)


def _kinds(findings: list[checks.Finding]) -> set[tuple[str, str]]:
    return {(f.check, f.severity) for f in findings}


# -- Parsing -------------------------------------------------------------------


def test_parse_strips_furniture_and_resolves_reference_links() -> None:
    post = md.parse(EN)
    assert post.front["title"] == "The pacs.008 deadline"
    assert "Related reading" not in post.prose
    assert "Thank you" not in post.prose
    assert "https://sebastienrousseau.com/guide/" in post.links
    assert (post.headings, post.list_items, post.table_rows, post.images) == (1, 2, 3, 1)
    assert len(post.code_blocks) == 1


def test_front_matter_is_optional() -> None:
    assert md.front_matter("no front matter") == ({}, "no front matter")


def test_references_are_left_out_of_the_english_check() -> None:
    body = (
        "Texte.\n\n## Références\n\n- SWIFT, (2026). The rule for the banks that are not ready.\n"
    )
    post = md.parse(body)
    assert "rule" in post.prose and "rule" not in post.sentences_text


# -- A faithful translation passes ---------------------------------------------


def test_a_faithful_translation_has_no_failure() -> None:
    assert not [f for f in _review(EN, FR) if f.severity == checks.FAIL]


# -- Each check catches its defect ---------------------------------------------


def test_missing_figures_fail_but_spelt_out_small_numbers_only_warn() -> None:
    en = EN.replace("4,500 banks", "4,500 banks in 35 countries")
    lost = FR.replace("4 500 banques", "des banques")
    assert ("numbers", "fail") in _kinds(_review(en, lost))
    small = EN.replace("4,500", "3")
    assert ("numbers", "warn") in _kinds(_review(small, FR.replace("4 500", "trois")))
    assert ("numbers", "warn") in _kinds(_review(en, lost, "ja"))


def test_message_identifiers_must_survive() -> None:
    assert ("identifiers", "fail") in _kinds(_review(EN, FR.replace("pacs.008", "pacs")))


def test_acronyms_accept_the_local_form() -> None:
    en = EN.replace("The rule", "The AI rule from SWIFT")
    assert ("acronyms", "warn") not in _kinds(_review(en, FR.replace("La règle", "La règle IA")))
    assert ("acronyms", "warn") in _kinds(_review(en, FR.replace("SWIFT", "Swift")))


def test_dropped_sources_fail_and_internal_drift_warns() -> None:
    dropped = FR.replace("https://www.swift.com/note", "/fr/note/")
    assert ("links", "fail") in _kinds(_review(EN, dropped))
    extra = FR + "\n[a](/a/) [b](/b/) [c](/c/)\n"
    assert ("links", "warn") in _kinds(_review(EN, extra))


def test_an_eu_source_may_link_the_translation_s_own_language_edition() -> None:
    law = "https://eur-lex.europa.eu/legal-content/{}/TXT/?uri=CELEX%3A32022R2554"
    en = EN.replace("## What changes", f"See [DORA]({law.format('EN')}).\n\n## What changes")
    fr = FR.replace("## Ce qui change", f"Voir [DORA]({law.format('FR')}).\n\n## Ce qui change")
    assert len(md.parse(en).links) == len(md.parse(EN).links) + 1
    assert ("links", "fail") not in _kinds(_review(en, fr))


def test_an_image_tag_named_in_code_is_not_an_image() -> None:
    fr = FR.replace("## Ce qui change", "Les balises `<img>` sont réécrites.\n\n## Ce qui change")
    assert ("structure", "fail") not in _kinds(_review(EN, fr))


def test_a_reference_definition_title_is_not_prose() -> None:
    post = md.parse('Read the paper.\n\n[00]: /research/ "ISO 20022 Research"\n')
    assert "ISO 20022" not in post.prose


@pytest.mark.parametrize(
    "mutation",
    [
        ("## Ce qui change", "Ce qui change"),
        ("| TwnNm | Obligatoire |\n", ""),
        ("![Schéma](https://cloudcdn.pro/x.webp)", ""),
        ('```python\nprint("hi")\n```', ""),
        ("- Le pays est obligatoire.", "- Le pays.\n- Un.\n- Deux."),
    ],
)
def test_structure_changes_fail(mutation: tuple[str, str]) -> None:
    assert ("structure", "fail") in _kinds(_review(EN, FR.replace(*mutation)))


def test_truncated_or_empty_prose() -> None:
    cut = FR.split("## Ce qui change")[0]
    assert ("length", "fail") in _kinds(_review(EN, cut))
    assert checks.check_length(md.parse(""), md.parse(FR), "fr") == []


def test_leftover_english_warns_once_and_fails_on_three_sentences() -> None:
    sentence = "This is the part that was not translated and they should fix it. "
    one = FR.replace("## Ce qui change", sentence + "\n\n## Ce qui change")
    assert ("english", "warn") in _kinds(_review(EN, one))
    three = FR.replace("## Ce qui change", sentence * 3 + "\n\n## Ce qui change")
    assert ("english", "fail") in _kinds(_review(EN, three))


def test_anglicisms_warn() -> None:
    assert ("style", "warn") in _kinds(_review(EN, FR.replace("L'échéance", "La deadline")))


def test_names_and_cited_titles_are_not_anglicisms() -> None:
    named = FR.replace("## Ce qui change", "Selon Evident Insights.\n\n## Ce qui change")
    cited = FR + "\n## Références\n\n- SWIFT, (2026). *The roadmap* ⧉.\n"
    assert ("style", "warn") not in _kinds(_review(EN, named))
    assert ("style", "warn") not in _kinds(_review(EN, cited))


def test_front_matter_checks() -> None:
    kinds = _kinds(
        _review(EN, FR.replace('title: "L\'échéance pacs.008"', 'title: "The pacs.008 deadline"'))
    )
    assert ("front", "fail") in kinds
    assert ("front", "fail") in _kinds(_review(EN, FR.replace('language: "fr"', 'language: "de"')))
    assert ("front", "warn") in _kinds(
        _review(EN, FR.replace('language: "fr"', 'language: "fr-FR"'))
    )
    short = FR.replace("En novembre 2026, SWIFT refusera", "Court")
    short = (
        short.split("description:")[0]
        + 'description: "Court."\nlanguage: "fr"\n---\n'
        + FR.split("---\n", 2)[2]
    )
    assert ("front", "warn") in _kinds(_review(EN, short))
    long_title = FR.replace("L'échéance pacs.008", "L'échéance " + "très " * 20)
    assert ("front", "warn") in _kinds(_review(EN, long_title))


# -- Pairing, report and CLI ---------------------------------------------------


def _site(tmp_path: Path) -> Path:
    (tmp_path / "_posts" / "fr").mkdir(parents=True)
    (tmp_path / "_data" / "i18n" / "fr").mkdir(parents=True)
    (tmp_path / "_posts" / "2026-01-01-a.md").write_text(EN, "utf-8")
    (tmp_path / "_posts" / "2026-01-02-b.md").write_text(EN, "utf-8")
    (tmp_path / "_posts" / "fr" / "2026-01-01-un.md").write_text(FR, "utf-8")
    slugs = {
        "articles": {
            "2026-01-01-a": "2026-01-01-un",
            "2026-01-02-b": "2026-01-02-deux",
            "2026-01-03-gone": "2026-01-03-parti",
        }
    }
    (tmp_path / "_data" / "i18n" / "fr" / "slugs.json").write_text(json.dumps(slugs), "utf-8")
    return tmp_path


def test_review_lang_pairs_articles_and_reports_a_missing_translation(tmp_path: Path) -> None:
    root = _site(tmp_path)
    assert [p[0] for p in rt.pairs("fr", root)] == ["2026-01-01-a", "2026-01-02-b"]
    records = rt.review_lang("fr", root)
    assert [r["verdict"] for r in records] == ["pass", "fail"]
    assert records[1]["findings"][0]["check"] == "missing"
    table = rt.summary(records)
    assert "| fr | 2 | 1 | 1 |" in table and "| fr | missing | 1 |" in table


def test_main_writes_reports_and_strict_exits_on_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = str(_site(tmp_path))
    out_json, out_md = tmp_path / "r.json", tmp_path / "r.md"
    args = ["--lang", "fr", "--root", root, "--json", str(out_json), "--markdown", str(out_md)]
    assert rt.main(args) == 0
    assert len(json.loads(out_json.read_text())) == 2
    assert out_md.read_text().startswith("# Translation review")
    assert "fr: 2 pages, 1 pass, 1 fail" in capsys.readouterr().out
    assert rt.main(["--lang", "fr", "--root", root, "--strict"]) == 1


def test_a_period_label_before_a_year_is_not_a_thousands_group() -> None:
    # "Q4 2025" is a quarter and a year, not the number 4 202 followed by 5.
    assert checks._numbers("Q4 2025 and H2 2026") == {"4", "2025", "2", "2026"}
    assert checks._numbers("4 500 and 1 234 567") == {"4500", "1234567"}


def test_the_review_date_is_furniture_inside_or_outside_the_enrich_block() -> None:
    # English keeps the date after its text; a translation keeps it in its
    # enrich block, as the build requires. Neither counts as prose.
    reviewed = (
        '<p class="post-reviewed">Last reviewed <time datetime="2026-06-29">2026-06-29</time>.</p>'
    )
    post = md.parse(f"Text.\n\n{reviewed}\n")
    assert "2026" not in post.prose and "reviewed" not in post.prose
