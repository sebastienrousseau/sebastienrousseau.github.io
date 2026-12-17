# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""The retranslate CLI: planning, budget, translation and writing.

DeepL is replaced by ``FakeApi``, which records every call."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import ClassVar

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "editorial"))

import retranslate

# -- retranslate CLI ---------------------------------------------------------------

EN_POST = """---
title: "Payments"
language: "en"
---

<!-- lead-start -->
Lead in English.
<!-- lead-end -->

## Why it matters

Read [the rules](https://example.com) and run `make`.

![divider](https://cloudcdn.pro/divider.svg)

Sign-off.
"""

FR_POST = """---
title: "Paiements"
language: "fr"
---

<!-- lead-start -->
Résumé en français.
<!-- lead-end -->

## Ancien titre

Ancien texte.
"""


@pytest.fixture
def site(tmp_path):
    (tmp_path / "_posts" / "fr").mkdir(parents=True)
    (tmp_path / "_data" / "i18n" / "fr").mkdir(parents=True)
    (tmp_path / "_posts" / "2026-01-01-payments.md").write_text(EN_POST, "utf-8")
    (tmp_path / "_posts" / "fr" / "2026-01-01-paiements.md").write_text(FR_POST, "utf-8")
    (tmp_path / "_posts" / "2026-01-02-other.md").write_text(EN_POST, "utf-8")
    slugs = {
        "articles": {
            "2026-01-01-payments": "2026-01-01-paiements",
            "2026-01-02-other": "2026-01-02-autre",
        }
    }
    (tmp_path / "_data" / "i18n" / "fr" / "slugs.json").write_text(json.dumps(slugs), "utf-8")
    return tmp_path


class FakeApi:
    """Stands in for ``dc.Client``: French by lookup, with one damaged unit."""

    FRENCH: ClassVar[dict[str, str]] = {
        "Why it matters": "Pourquoi c’est important",
        'Read <a i="1">the rules</a> and run <x i="0"/>.': "Lisez les règles et lancez.",
    }

    def __init__(self, used: int = 0, limit: int = 1_000_000) -> None:
        self.used, self.limit = used, limit
        self.calls: list[tuple[list[str], bool, str]] = []
        self.glossaries: list[tuple[str, str]] = []

    def usage(self) -> tuple[int, int]:
        return self.used, self.limit

    def glossary(self, name: str, target: str, tsv: Path) -> str:
        self.glossaries.append((name, target))
        return "g1"

    def translate(self, texts, target, *, html, glossary):
        self.calls.append((list(texts), html, glossary))
        return [self.FRENCH.get(t, t) for t in texts]


def test_plan_takes_the_english_body_and_the_translated_head(site):
    [job] = retranslate.plan("fr", ["2026-01-01-payments"], site)
    assert job.target.name == "2026-01-01-paiements.md"
    assert [u.xml for u in job.doc.units] == [
        "Why it matters",
        'Read <a i="1">the rules</a> and run <x i="0"/>.',
    ]
    assert job.head.startswith('---\ntitle: "Paiements"')
    assert "Résumé en français." in job.head
    assert job.chars == len("Why it matters") + len(job.doc.units[1].xml)


def test_plan_refuses_a_slug_without_a_translation(site):
    with pytest.raises(SystemExit, match="no fr translation file for 2026-01-02-other"):
        retranslate.plan("fr", ["2026-01-02-other"], site)
    with pytest.raises(SystemExit, match="no fr translation file for nope"):
        retranslate.plan("fr", ["nope"], site)


def test_head_without_front_matter_or_lead(tmp_path):
    path = tmp_path / "x.md"
    path.write_text("Just text.\n", "utf-8")
    assert retranslate._head(path) == ""


def test_translate_applies_typography_and_keeps_a_damaged_unit_in_english(site):
    [job] = retranslate.plan("fr", ["2026-01-01-payments"], site)
    api = FakeApi()
    text, kept = retranslate.translate(job, api, "fr", "g1")
    assert "## Pourquoi c'est important" in text
    assert "Read [the rules](https://example.com) and run `make`." in text
    assert kept == 1
    # Two batches (XML, then HTML: empty here) and one retry of the damaged unit.
    assert [(len(t), html) for t, html, _ in api.calls] == [(2, False), (0, True), (1, False)]


def test_dry_run_sends_nothing(site, capsys):
    api = FakeApi()
    argv = ["--lang", "fr", "--slug", "2026-01-01-payments", "--dry-run", "--root", str(site)]
    assert retranslate.main(argv, api) == 0
    assert api.calls == []
    assert "total" in capsys.readouterr().out


def test_budget_stops_before_sending(site):
    api = FakeApi(used=999_990)
    argv = ["--lang", "fr", "--slug", "2026-01-01-payments", "--root", str(site)]
    with pytest.raises(SystemExit, match="nothing sent"):
        retranslate.main(argv, api)
    with pytest.raises(SystemExit, match="nothing sent"):
        retranslate.main([*argv, "--max-chars", "5"], FakeApi())
    assert api.calls == []


def test_main_writes_the_page_and_reviews_it(site, capsys):
    (site / "_data" / "i18n" / "fr" / "glossary.tsv").write_text("a\tb\n", "utf-8")
    api = FakeApi()
    argv = ["--lang", "fr", "--slug", "2026-01-01-payments", "--root", str(site)]
    assert retranslate.main(argv, api) == 0
    written = (site / "_posts" / "fr" / "2026-01-01-paiements.md").read_text("utf-8")
    assert written.startswith('---\ntitle: "Paiements"')
    assert "Ancien texte" not in written
    assert api.glossaries == [("site-en-fr", "fr")]
    out = capsys.readouterr().out
    assert "1 unit(s) left in English" in out
    assert "wrote _posts/fr/2026-01-01-paiements.md" in out


def test_main_without_a_glossary_and_with_a_clean_translation(site, capsys, monkeypatch):
    monkeypatch.setitem(
        FakeApi.FRENCH,
        'Read <a i="1">the rules</a> and run <x i="0"/>.',
        'Lisez <a i="1">les règles</a> et lancez <x i="0"/>.',
    )
    api = FakeApi()
    argv = ["--lang", "fr", "--slug", "2026-01-01-payments", "--root", str(site)]
    assert retranslate.main(argv, api) == 0
    assert api.glossaries == []
    assert {g for _, _, g in api.calls} == {""}
    assert "left in English" not in capsys.readouterr().out


def test_main_builds_a_real_client_when_none_is_given(site, monkeypatch):
    made = []

    class Spy(FakeApi):
        def __init__(self, key):
            made.append(key)
            super().__init__()

    monkeypatch.setattr(retranslate.dc, "auth_key", lambda: "k:fx")
    monkeypatch.setattr(retranslate.dc, "Client", Spy)
    argv = ["--lang", "fr", "--slug", "2026-01-01-payments", "--root", str(site)]
    assert retranslate.main(argv) == 0
    assert made == ["k:fx"]


MANUAL_LEAD = """<!-- lead-start: manual -->
<aside class="post-lead" aria-label="Article summary">
<p>The current summary.</p>
</aside>
<!-- lead-end -->"""


def test_a_hand_written_english_lead_replaces_the_translation_s_lead(site):
    en = site / "_posts" / "2026-01-01-payments.md"
    en.write_text(EN_POST.replace("## Why it matters", MANUAL_LEAD + "\n\n## Why it matters"))
    [job] = retranslate.plan("fr", ["2026-01-01-payments"], site)
    assert "Résumé en français." not in job.head
    assert job.doc.units[0].kind == "html"
    text, _ = retranslate.translate(job, FakeApi(), "fr", "")
    assert text.count("lead-start") == 1
    assert '<aside class="post-lead" aria-label="Résumé de l\'article">' in text


def test_furniture_labels_follow_the_locale():
    html = (
        '<aside class="post-lead" aria-label="Article summary"></aside>'
        '<aside class="author-card" aria-label="About the author"></aside>'
        '<a aria-label="Article summary">kept</a>'
    )
    assert retranslate.localise_furniture(html, "fr") == (
        '<aside class="post-lead" aria-label="Résumé de l\'article"></aside>'
        '<aside class="author-card" aria-label="À propos de l\'auteur"></aside>'
        '<a aria-label="Article summary">kept</a>'
    )


def test_the_translation_s_closing_furniture_is_kept(site):
    fr = site / "_posts" / "fr" / "2026-01-01-paiements.md"
    card = '<!-- enrich-start -->\n<p class="post-reviewed">Revu.</p>\n<!-- enrich-end -->'
    fr.write_text(FR_POST + "\n" + card + "\n", "utf-8")
    [job] = retranslate.plan("fr", ["2026-01-01-payments"], site)
    text, _ = retranslate.translate(job, FakeApi(), "fr", "")
    assert text.endswith("\n\n" + card + "\n")
    assert text.count("enrich-start") == 1
