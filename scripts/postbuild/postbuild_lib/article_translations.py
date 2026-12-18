# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""Link each article's BlogPosting to its translations (plan F54, WP-I7).

A dated article declares one article entity, the BlogPosting its layout
writes. This pass gives it a stable ``@id`` (``<canonical>#article``) and
ties the language versions together:

* a translation gets ``translationOfWork`` pointing at the English
  article's ``#article``;
* the English article gets ``workTranslation`` listing the translations
  in the locales search engines may index (``_locale_indexing``, the same
  registry that decides noindex, hreflang and the sitemap), so the list
  grows by itself when a locale is indexed.

The translation URLs come from the page's own ``hreflang`` alternates,
which postbuild writes before this pass runs. Pure ``(html) -> html``
and idempotent; runs before the CSP hash pass.
"""

from __future__ import annotations

import html as _html
import json
import re
from typing import Any

from _locale_indexing import indexed_codes

_CANONICAL_RE = re.compile(
    r'<link\s+rel=["\']canonical["\']\s+href=["\']([^"\']+)["\']', re.IGNORECASE
)
_LANG_RE = re.compile(r'<html\b[^>]*\blang=["\']?([a-zA-Z-]+)', re.IGNORECASE)
_ALT_RE = re.compile(r"<link\b(?=[^>]*\brel=[\"']?alternate)[^>]*>", re.IGNORECASE)
_ATTR_RE = re.compile(r'\b(hreflang|href)=["\']([^"\']+)["\']', re.IGNORECASE)
_LD_RE = re.compile(
    r'(<script[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)',
    re.IGNORECASE | re.DOTALL,
)
_LINK_KEYS = ("translationOfWork", "workTranslation")


def _base(tag: str) -> str:
    return tag.split("-", 1)[0].lower()


def _alternates(html: str) -> dict[str, str]:
    """``{language base: href}`` from the page's hreflang links."""
    out: dict[str, str] = {}
    for tag in _ALT_RE.findall(html):
        attrs = {k.lower(): v for k, v in _ATTR_RE.findall(tag)}
        lang, href = attrs.get("hreflang", ""), attrs.get("href", "")
        if lang and href and lang != "x-default":
            out.setdefault(_base(lang), _html.unescape(href))
    return out


def _ref(url: str) -> dict[str, str]:
    return {"@id": f"{url}#article"}


def translation_links(lang: str, alternates: dict[str, str]) -> dict[str, Any]:
    """The translation properties a BlogPosting in ``lang`` should carry."""
    if _base(lang) != "en":
        english = alternates.get("en")
        return {"translationOfWork": _ref(english)} if english else {}
    codes = sorted(indexed_codes() - {"en"})
    refs = [_ref(alternates[code]) for code in codes if code in alternates]
    return {"workTranslation": refs} if refs else {}


def _find_posting(data: object) -> dict | None:
    if isinstance(data, list):
        return next((n for n in map(_find_posting, data) if n is not None), None)
    if not isinstance(data, dict):
        return None
    if data.get("@type") == "BlogPosting":
        return data
    return _find_posting(list(data.values()))


def _relink(node: dict, canonical: str, links: dict[str, Any]) -> None:
    node["@id"] = f"{canonical}#article"
    for key in _LINK_KEYS:
        node.pop(key, None)
    node.update(links)


def link_translations(html: str) -> str:
    """Give the page's BlogPosting its ``@id`` and translation links."""
    canon = _CANONICAL_RE.search(html)
    if canon is None or '"BlogPosting"' not in html:
        return html
    canonical = _html.unescape(canon.group(1))
    lang_m = _LANG_RE.search(html)
    links = translation_links(lang_m.group(1) if lang_m else "en", _alternates(html))

    def patch(m: re.Match[str]) -> str:
        try:
            data = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        node = _find_posting(data)
        if node is None:
            return m.group(0)
        _relink(node, canonical, links)
        body = json.dumps(data, separators=(",", ":"), ensure_ascii=False)
        return m.group(1) + body + m.group(3)

    return _LD_RE.sub(patch, html)
