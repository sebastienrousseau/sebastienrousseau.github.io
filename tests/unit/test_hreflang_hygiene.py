# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Unit tests for postbuild_lib.hreflang_hygiene."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))
sys.path.insert(0, str(ROOT / "scripts" / "postbuild"))

from postbuild_lib import hreflang_hygiene as hh

SITE = "https://sebastienrousseau.com"


def _write(root: Path, rel: str, body: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(body, encoding="utf-8")
    return p


def test_canonical_and_normalise_helpers() -> None:
    assert hh._canonical_url_for_rel("index.html") == f"{SITE}/"
    assert hh._canonical_url_for_rel("about/index.html") == f"{SITE}/about/"
    assert hh._canonical_url_for_rel("standalone.html") == f"{SITE}/standalone.html"
    assert hh._normalise_href(SITE) == f"{SITE}/"
    assert hh._normalise_href(f"{SITE}/articles") == f"{SITE}/articles/"
    assert hh._normalise_href(f"{SITE}/rss.xml") == f"{SITE}/rss.xml"
    assert hh._normalise_href("https://example.org/x") == "https://example.org/x"


def test_clean_hreflang_strips_noindex_monolingual_and_dead_targets(tmp_path: Path) -> None:
    # 1. Paired EN + FR indexable pages (with slashless href that gets normalised)
    _write(
        tmp_path,
        "about/index.html",
        f'<html><head><link rel="canonical" href="{SITE}/about/">'
        f'<link rel="alternate" href="{SITE}/about" hreflang="en" />'
        f'<link rel="alternate" hreflang="fr" href="{SITE}/fr/a-propos/" />'
        f'<link rel="alternate" hreflang="de" href="{SITE}/de/ueber/" />'
        f'<link rel="alternate" hreflang="x-default" href="{SITE}/about/" />'
        "</head><body>ok</body></html>",
    )
    _write(
        tmp_path,
        "fr/a-propos/index.html",
        f'<html><head><link rel="canonical" href="{SITE}/fr/a-propos/">'
        f'<link rel="alternate" hreflang="en" href="{SITE}/about/" />'
        f'<link rel="alternate" hreflang="fr" href="{SITE}/fr/a-propos/" />'
        f'<link rel="alternate" hreflang="x-default" href="{SITE}/about/" />'
        "</head><body>ok</body></html>",
    )
    # 2. Noindex page carrying hreflang -> all stripped
    _write(
        tmp_path,
        "de/ueber/index.html",
        f'<html><head><meta name="robots" content="noindex, follow">'
        f'<link rel="canonical" href="{SITE}/de/ueber/">'
        f'<link rel="alternate" hreflang="de" href="{SITE}/de/ueber/" />'
        "</head><body>noindex</body></html>",
    )
    # 3. Monolingual indexable page with stale forked /articles hreflang -> stripped
    _write(
        tmp_path,
        "trackers/index.html",
        f'<html><head><link rel="canonical" href="{SITE}/trackers/">'
        f'<link rel="alternate" href="{SITE}/articles" hreflang="en" />'
        "</head><body>monolingual</body></html>",
    )
    # 4. Indexable page with no hreflang at all -> untouched
    _write(
        tmp_path,
        "status/index.html",
        f'<html><head><link rel="canonical" href="{SITE}/status/"></head><body>ok</body></html>',
    )
    # 5. Labs page -> skipped completely
    _write(
        tmp_path,
        "labs/demo/index.html",
        f'<html><head><link rel="alternate" hreflang="en" href="{SITE}/labs/demo/"></head></html>',
    )

    removed = hh.clean_hreflang(tmp_path)
    assert removed == 3  # de on about + de/ueber + monolingual trackers

    about = (tmp_path / "about/index.html").read_text(encoding="utf-8")
    assert f'href="{SITE}/about/"' in about
    assert 'hreflang="fr"' in about
    assert 'hreflang="x-default"' in about
    assert 'hreflang="de"' not in about

    assert "hreflang" not in (tmp_path / "de/ueber/index.html").read_text(encoding="utf-8")
    assert "hreflang" not in (tmp_path / "trackers/index.html").read_text(encoding="utf-8")
    assert "hreflang" in (tmp_path / "labs/demo/index.html").read_text(encoding="utf-8")

    # Idempotent on second run
    assert hh.clean_hreflang(tmp_path) == 0
