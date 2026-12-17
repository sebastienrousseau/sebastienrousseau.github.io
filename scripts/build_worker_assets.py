#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Emit static JSON assets the lang-router Worker reads at runtime.

Cloudflare KV Free tier allows 1,000 writes/day. To avoid running into that
limit, anything that can be computed at deploy time goes into the Worker's
``[assets]`` binding instead. The Worker serves these files edge-local with
no KV touch and no Worker compute beyond a single fetch.

Currently emitted:
  - lang-registry.json: active locale codes the lang-router routes to.
  - redirects.json: every meta-refresh redirect stub in the built
    ``public/`` (renamed locale article slugs, ADR-0012, plus the static
    /papers -> /research move), mapped old path -> final path with chains
    collapsed, so the Worker can answer each with one 301. Derived from the
    built stubs rather than from ``_data/redirects/articles.json`` because
    postbuild only materialises a stub when its target renders and its
    source does not: the build output is the ground truth. Skipped (the
    committed file is kept) when ``public/`` has not been built.
  - article-locales.json: every dated article slug, built or a redirect
    stub, mapped to its locale (``en`` for the root, preferred when a slug
    exists in several). The retired ``/api/pdf/<slug>.pdf`` URLs carried no
    locale; the Worker uses this to send a translated article's old PDF
    URL to its locale, and to answer 410 for a slug that was never an
    article. Skipped like redirects.json when ``public/`` is unbuilt.
  - slugs/<lang>.json: for each active locale, English first path segment
    -> the locale's segment (the ``static`` and ``articles`` maps of
    ``_data/i18n/<lang>/slugs.json``). The router sends ``pref-lang=fr`` on
    ``/about/`` to ``/fr/a-propos/``, and serves English when the locale
    has no page for the segment (plan WP-S1.4).

Adding a new asset:
  1. Add a builder function below.
  2. Call it from ``main()``.
  3. Update ``docs/adr/0001-kv-free-tier-policy.md`` if the new
     asset replaces a runtime KV read.

Run from repo root: ``python3 scripts/build_worker_assets.py``.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import _lang_registry as registry

OUT_DIR = ROOT / "worker-assets"
PUBLIC = ROOT / "public"
SITE = "https://sebastienrousseau.com"

# postbuild_lib.redirects injects the refresh tag directly after <head>, so
# it is always inside the first few KB of a stub page.
_HEAD_BYTES = 16384
_REFRESH_RE = re.compile(
    r'<meta\s+http-equiv=["\']?refresh["\']?\s+content=["\']?\d+;\s*url=([^"\'\s>]+)',
    re.IGNORECASE,
)


class RedirectMapError(ValueError):
    """Raised when the stubs form a loop or point off-site."""


def emit_lang_registry() -> Path:
    """Write the active-locale routing table the Worker uses to decide
    whether ``/fr/foo`` is a valid pre-existing locale subtree."""
    active = [lang.code for lang in registry.active()]
    payload = {
        "version": 1,
        "active": active,
        "retired": sorted(lang.code for lang in registry.retired()),
    }
    out = OUT_DIR / "lang-registry.json"
    out.write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8")
    return out


def _page_path(rel: str) -> str:
    """``fr/old/index.html`` -> ``/fr/old/``."""
    return "/" + rel.removesuffix("index.html")


def _target_path(url: str, source: str) -> str:
    """Site-relative path of a refresh target, which must be on this site."""
    if url.startswith(SITE + "/"):
        return url[len(SITE) :]
    if url.startswith("/"):
        return url
    raise RedirectMapError(f"{source}: refresh target {url!r} is not on {SITE}")


def refresh_url(page: Path) -> str | None:
    """The meta-refresh URL of ``page``, or None when it is not a stub."""
    with page.open("r", encoding="utf-8", errors="ignore") as fh:
        m = _REFRESH_RE.search(fh.read(_HEAD_BYTES))
    return m.group(1) if m else None


def stub_redirects(public: Path = PUBLIC) -> dict[str, str]:
    """``{stub path: refresh target path}`` for every redirect stub page."""
    out: dict[str, str] = {}
    for page in sorted(public.rglob("index.html")):
        url = refresh_url(page)
        if url:
            source = _page_path(page.relative_to(public).as_posix())
            out[source] = _target_path(url, source)
    return out


def collapse_chains(redirects: dict[str, str]) -> dict[str, str]:
    """Point every source straight at its final target. Raises on a loop."""
    out: dict[str, str] = {}
    for source in redirects:
        seen = {source}
        target = redirects[source]
        while target in redirects:
            if target in seen:
                raise RedirectMapError(f"redirect loop through {source}")
            seen.add(target)
            target = redirects[target]
        out[source] = target
    return out


def render_redirects(redirects: dict[str, str]) -> str:
    """The exact ``redirects.json`` text for ``redirects`` (sorted, compact).

    One serialiser for the emitter and for ``check_redirect_map.py``, so
    the CI drift check compares bytes the way git does.
    """
    payload = {"version": 1, "redirects": dict(sorted(redirects.items()))}
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n"


def emit_redirects(public: Path = PUBLIC) -> Path | None:
    """Write ``redirects.json`` from the built stubs; None when unbuilt."""
    if not (public / "index.html").is_file():
        return None
    out = OUT_DIR / "redirects.json"
    out.write_text(render_redirects(collapse_chains(stub_redirects(public))), encoding="utf-8")
    return out


_ARTICLE_RE = re.compile(
    r"^(?:([a-z]{2,3}(?:-[a-z]{2,4})?)/)?(\d{4}-\d{2}-\d{2}-[a-z0-9-]+)/index\.html$"
)


def article_locales(public: Path = PUBLIC) -> dict[str, str]:
    """``{article slug: locale}`` for every dated article page, stubs included.

    English wins a slug present in several locales; among translations the
    alphabetically first locale wins, so the output is deterministic.
    """
    active = {lang.code for lang in registry.active()}
    found: dict[str, set[str]] = {}
    for page in public.rglob("index.html"):
        m = _ARTICLE_RE.match(page.relative_to(public).as_posix())
        if not m or (m.group(1) and m.group(1) not in active):
            continue
        found.setdefault(m.group(2), set()).add(m.group(1) or "en")
    return {slug: "en" if "en" in codes else min(codes) for slug, codes in found.items()}


def emit_article_locales(public: Path = PUBLIC) -> Path | None:
    """Write ``article-locales.json``; None when ``public/`` is unbuilt."""
    if not (public / "index.html").is_file():
        return None
    payload = {"version": 1, "articles": dict(sorted(article_locales(public).items()))}
    out = OUT_DIR / "article-locales.json"
    out.write_text(json.dumps(payload, separators=(",", ":")) + "\n", encoding="utf-8")
    return out


I18N = ROOT / "_data" / "i18n"


def static_slugs(i18n: Path = I18N) -> dict[str, dict[str, str]]:
    """``{lang: {en_segment: localised_segment}}`` for every active locale."""
    out: dict[str, dict[str, str]] = {}
    for lang in registry.active():
        if lang.code == "en":
            continue
        path = i18n / lang.code / "slugs.json"
        data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        merged = {**data.get("static", {}), **data.get("articles", {})}
        out[lang.code] = dict(sorted(merged.items()))
    return dict(sorted(out.items()))


def emit_static_slugs(i18n: Path = I18N) -> list[Path]:
    """Write ``slugs/<lang>.json`` from the committed slug maps.

    One file per locale (about 18 KB) rather than one for all: the Worker
    parses only the map of the locale it redirects to, inside its CPU budget.
    """
    out_dir = OUT_DIR / "slugs"
    out_dir.mkdir(parents=True, exist_ok=True)
    maps = static_slugs(i18n)
    # A map left behind by a retired locale would let the Worker route to it.
    for stale in out_dir.glob("*.json"):
        if stale.stem not in maps:
            stale.unlink()
    written = []
    for lang, slugs in maps.items():
        out = out_dir / f"{lang}.json"
        payload = {"version": 1, "slugs": slugs}
        out.write_text(
            json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        written.append(out)
    return written


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    written = [emit_lang_registry(), *emit_static_slugs()]
    redirects = emit_redirects()
    if redirects is None:
        print("skip worker-assets/redirects.json: public/ not built, committed map kept")
    else:
        written.append(redirects)
    locales = emit_article_locales()
    if locales is not None:
        written.append(locales)
    for path in written:
        rel = path.relative_to(ROOT)
        print(f"wrote {rel} ({path.stat().st_size} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
