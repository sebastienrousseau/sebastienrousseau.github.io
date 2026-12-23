# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT

"""SEO + Schema.org injection passes.

This module owns the section-4-through-6 helpers that postbuild
applies to every rendered HTML page:

* fix_social_image: rebuild og:image / twitter:image from the
  BlogPosting JSON-LD's image[0] when SSG picked a body inline.
* build_about_graph + inject_about: link articles to canonical
  entities so AI engines can ground them in Wikidata / their KGs.
* compute_word_count + inject_word_count: set wordCount inside
  every BlogPosting block.
* _build_howto_jsonld + inject_howto: emit HowTo schema for
  step-by-step posts.
* stamp_image_dimensions: width + height attributes for every img.
* _lang_to_og_locale + inject_og_completeness: fill og:url /
  og:locale / og:site_name when SSG omits them.
* _current_stem: small helper used by inject_about + inject_howto.

Each entry point is a pure function over HTML text; module-level
state is regex constants only.
"""

from __future__ import annotations

import html as _html
import json as _json
import re
from pathlib import Path

PUBLIC = Path("public")
POSTS = Path("_posts")


# ---------------------------------------------------------------------------
# 4. og:image / twitter:image rewrite
# ---------------------------------------------------------------------------

# Static Site Generator's auto-generated og:image scans the body and picks up the first
# <img> tag, which is often a decorative divider.svg or a body inline image
# rather than the article banner. The result: link previews on Twitter,
# LinkedIn, Slack, etc. show a one-pixel line instead of the article's
# headline image. Rebuild og:image + twitter:image from the BlogPosting
# graph's ImageObject (which we control: it reads from {{banner}} in the
# layout).

_blogposting_image_re = re.compile(
    r'"@type":"BlogPosting"[^{}]*'
    r'"image":\{[^{}]*?"url":"([^"]+)"'
    r'(?:[^{}]*?"width":"([^"]*)")?'
    r'(?:[^{}]*?"height":"([^"]*)")?',
    re.DOTALL,
)


# ---------------------------------------------------------------------------
# 4b. about / mentions: link the post to canonical entities so AI engines
#     can ground the article inside their knowledge graphs.
# ---------------------------------------------------------------------------

# Entity name (matched case-insensitively against keywords) -> tuple of
#   (authoritative_external_url, optional_wikidata_qid, optional_canonical_post_stem)
# Wikipedia URL grounds AI overviews. Wikidata Q-number is added as a second
# sameAs entry so engines that reconcile on the Wikidata knowledge graph
# (Google KG, SPARQL, AI agents) can pin the entity precisely. Canonical
# post stem points at the post on this site that is the authoritative
# write-up: also added to sameAs so the site is treated as a co-authority.
# A page never self-anchors.
ENTITY_AUTHORITY: dict[str, tuple[str, str | None, str | None]] = {
    "CRYSTALS-Kyber": (
        "https://en.wikipedia.org/wiki/Kyber",
        "Q116727584",
        "2023-11-19-crystals-kyber-the-safeguarding-algorithm-in-a-quantum-age",
    ),
    "post-quantum cryptography": (
        "https://en.wikipedia.org/wiki/Post-quantum_cryptography",
        "Q1364608",
        "2025-09-01-quantum-safe-payments-epaa",
    ),
    "lattice-based cryptography": (
        "https://en.wikipedia.org/wiki/Lattice-based_cryptography",
        "Q6499614",
        "2024-04-15-quantum-algorithm-challenges-lattice-based-cryptography",
    ),
    "Quantum key distribution": (
        "https://en.wikipedia.org/wiki/Quantum_key_distribution",
        "Q768051",
        "2023-12-11-quantum-key-distribution-revolutionising-security-in-banking",
    ),
    "Shor's algorithm": (
        "https://en.wikipedia.org/wiki/Shor%27s_algorithm",
        "Q717409",
        "2026-04-11-quantum-thresholds-are-moving-again",
    ),
    "homomorphic encryption": (
        "https://en.wikipedia.org/wiki/Homomorphic_encryption",
        "Q2154943",
        "2024-03-25-fully-homomorphic-encryption-in-a-banking-quantum-era",
    ),
    "Quantum computing": ("https://en.wikipedia.org/wiki/Quantum_computing", "Q484641", None),
    "NIST PQC": ("https://csrc.nist.gov/projects/post-quantum-cryptography", None, None),
    "ISO 20022": (
        "https://www.iso20022.org/",
        "Q15727611",
        "2023-09-29-automating-iso-20022-compliant-payment-file-creation-with-pain001",
    ),
    "SWIFT gpi": ("https://www.swift.com/our-solutions/swift-gpi", None, None),
    "SEPA": ("https://en.wikipedia.org/wiki/Single_Euro_Payments_Area", "Q286094", None),
    "Large language model": (
        "https://en.wikipedia.org/wiki/Large_language_model",
        "Q115305900",
        "2026-05-11-lucy-besson-knowledge-transfer-ai-quantum",
    ),
    "Generative AI": (
        "https://en.wikipedia.org/wiki/Generative_artificial_intelligence",
        "Q108766533",
        "2023-11-12-exploring-generative-ai",
    ),
    "Artificial intelligence": (
        "https://en.wikipedia.org/wiki/Artificial_intelligence",
        "Q11660",
        None,
    ),
    "Multimodal learning": (
        "https://en.wikipedia.org/wiki/Multimodal_learning",
        "Q117259025",
        "2024-03-18-advancing-ai-with-multimodal-llms-insights-from-mm1",
    ),
    "Rust": ("https://en.wikipedia.org/wiki/Rust_(programming_language)", "Q575650", None),
    "Python": ("https://en.wikipedia.org/wiki/Python_(programming_language)", "Q28865", None),
    "Blockchain": (
        "https://en.wikipedia.org/wiki/Blockchain",
        "Q20514253",
        "2018-01-02-blockchain-the-technology-that-matters-in-2018",
    ),
    "Bitcoin": (
        "https://en.wikipedia.org/wiki/Bitcoin",
        "Q131723",
        "2018-01-01-bitcoin-the-year-in-review",
    ),
    "Ethereum": (
        "https://en.wikipedia.org/wiki/Ethereum",
        "Q21825854",
        "2018-01-24-the-erc-20-token-standard",
    ),
    "ERC-20": (
        "https://en.wikipedia.org/wiki/Ethereum#Tokens",
        None,
        "2018-01-24-the-erc-20-token-standard",
    ),
}

SITE_ROOT = "https://sebastienrousseau.com"


_keywords_re = re.compile(
    r'"@type":"BlogPosting"[\s\S]*?"keywords":"([^"]*)"',
)
_blogposting_url_re = re.compile(
    # The BlogPosting-level url is followed by ",datePublished":,
    # which lets us distinguish it from the image-object's nested url.
    r'"url":"([^"]+)","datePublished":',
)


def _current_stem(html: str) -> str | None:
    m = _blogposting_url_re.search(html)
    if not m:
        return None
    url = m.group(1)
    # Strip trailing /index.html or trailing slash to reach the bare path.
    for suffix in ("/index.html", "/"):
        if url.endswith(suffix):
            url = url[: -len(suffix)]
    return url.rsplit("/", 1)[-1] if "/" in url else None


def _keywords_from_html(html: str) -> list[str]:
    """Pull and clean the comma-separated keywords meta tag."""
    m = _keywords_re.search(html)
    if not m or not m.group(1):
        return []
    return [k.strip() for k in m.group(1).split(",") if k.strip()]


def _keyword_matches_entity(kw_lower: str, entity_lower: str) -> bool:
    """True if the keyword overlaps the entity name in either direction."""
    return kw_lower == entity_lower or entity_lower in kw_lower or kw_lower in entity_lower


def _same_as_anchors(
    ext_url: str, qid: str | None, canonical_stem: str | None, own_stem: str | None
) -> list[str]:
    """Build the ``sameAs`` list for an entity: authoritative external URL,
    plus Wikidata Q-number anchor, plus the user's canonical post (skipped
    when the current page IS the canonical post)."""
    out: list[str] = [ext_url]
    if qid:
        out.append(f"https://www.wikidata.org/wiki/{qid}")
    if canonical_stem and canonical_stem != own_stem:
        out.append(f"{SITE_ROOT}/{canonical_stem}/index.html")
    return out


def _build_entity_node(
    entity: str, ext_url: str, qid: str | None, canonical_stem: str | None, own_stem: str | None
) -> dict[str, object]:
    same_as = _same_as_anchors(ext_url, qid, canonical_stem, own_stem)
    return {
        "@type": "Thing",
        "name": entity,
        "sameAs": same_as if len(same_as) > 1 else same_as[0],
    }


def _match_entities_for_keywords(
    keywords: list[str], own_stem: str | None
) -> list[dict[str, object]]:
    """Walk the keyword list once and emit one entity node per first match."""
    seen: set[str] = set()
    matches: list[dict[str, object]] = []
    for kw in keywords:
        kw_l = kw.lower()
        for entity, (ext_url, qid, canonical_stem) in ENTITY_AUTHORITY.items():
            if entity in seen:
                continue
            if _keyword_matches_entity(kw_l, entity.lower()):
                seen.add(entity)
                matches.append(_build_entity_node(entity, ext_url, qid, canonical_stem, own_stem))
                break
    return matches


def build_about_graph(html: str) -> str | None:
    """Build the BlogPosting ``about`` + ``mentions`` JSON-LD fragment.
    First entity match becomes the primary subject; up to five more land
    in ``mentions``. Returns None when no keyword resolves to an entity."""
    keywords = _keywords_from_html(html)
    if not keywords:
        return None
    matches = _match_entities_for_keywords(keywords, _current_stem(html))
    if not matches:
        return None
    primary = matches[0]
    rest = matches[1:6]  # cap secondary entities at 5 to keep schema lean
    fragment_parts = [f'"about":{_json.dumps(primary, separators=(",", ":"))}']
    if rest:
        fragment_parts.append(f'"mentions":{_json.dumps(rest, separators=(",", ":"))}')
    return ",".join(fragment_parts)


def inject_about(html: str) -> str:
    fragment = build_about_graph(html)
    if not fragment:
        return html
    # Insert after "wordCount" (or after "headline" if wordCount was skipped),
    # so the entity graph sits at a stable position in the BlogPosting.
    return re.sub(
        r'("@type":"BlogPosting"[^{]*?)("headline":)',
        rf"\1{fragment},\2",
        html,
        count=1,
    )


# ---------------------------------------------------------------------------
# 5. wordCount injection into BlogPosting
# ---------------------------------------------------------------------------

_main_re = re.compile(r"<main\b[^>]*>([\s\S]*?)</main>", re.IGNORECASE)
_aside_re = re.compile(r"<aside\b[^>]*>([\s\S]*?)</aside>", re.IGNORECASE)
_html_tag_re = re.compile(r"<[^>]+>")
_whitespace_re = re.compile(r"\s+")


def compute_word_count(html: str) -> int | None:
    main_m = _main_re.search(html)
    if not main_m:
        return None
    content = main_m.group(1)
    # Drop asides (lead block, related-cards, etc.): they're already
    # represented by speakable + isPartOf and aren't the article body.
    content = _aside_re.sub("", content)
    text = _html_tag_re.sub(" ", content)
    text = _whitespace_re.sub(" ", text).strip()
    if not text:
        return None
    return len(text.split())


# One or more ``"wordCount":N,`` keys sitting immediately before
# ``"headline":``: the shape a previous run of this pass leaves behind.
_EXISTING_WORDCOUNT_RUN_RE = re.compile(r'(?:"wordCount":\d+,)+(?="headline":)')


def inject_word_count(html: str) -> str:
    """Set ``wordCount`` on the BlogPosting JSON-LD.

    The comment here used to claim the key was only inserted "if not
    already present"; nothing checked. Postbuild is re-run over built
    pages, so each run inserted another copy directly after the
    ``@type`` and the object accumulated duplicate keys:
    ``"wordCount":2127,"wordCount":2656,"wordCount":2656,…``: 17 bytes
    a run, on ~1,600 dated pages, with no fixed point.

    Stripping the existing run before inserting makes the pass
    idempotent, keeps the value tracking the body when later passes add
    content, and heals a tree that already accumulated copies.
    """
    n = compute_word_count(html)
    if not n:
        return html
    html = _EXISTING_WORDCOUNT_RUN_RE.sub("", html)
    return re.sub(
        r'("@type":"BlogPosting"[^{]*?)("headline":)',
        rf'\1"wordCount":{n},\2',
        html,
        count=1,
    )


# Non-BlogPosting pages (About, hub/landing pages such as /articles, /papers,
# /research) get their twitter:card from the Static Site Generator, which emits
# `summary` even when a real banner is set: losing the large preview on share.
# Promote to summary_large_image when the og:image is a genuine raster banner
# (webp/png/jpg), never for a logo/portrait/divider (a large card needs a large
# image, and X cannot render an SVG in one).
_og_image_re = re.compile(r'<meta\s+property="og:image"\s+content="([^"]+)"')
_banner_src_re = re.compile(r'[ \t]*<meta name="banner-src" content="([^"]*)"\s*/?>\n?')
_SMALL_OG_MARKERS = ("divider", "/logos/", "sebastienrousseau.webp")


def _is_raster_banner(url: str) -> bool:
    """A genuine large raster image, not an SVG, logo, portrait, or divider."""
    u = url.lower()
    return u.endswith((".webp", ".png", ".jpg", ".jpeg")) and not any(
        marker in u for marker in _SMALL_OG_MARKERS
    )


def _promote_card_for_raster_og(html: str) -> str:
    om = _og_image_re.search(html)
    if not om or not _is_raster_banner(om.group(1)):
        return html
    return re.sub(
        r'(<meta\s+name="twitter:card"\s+content=)"summary"',
        lambda m: m.group(1) + '"summary_large_image"',
        html,
    )


def _fix_nonblogposting_social(html: str) -> str:
    # The page/about layouts emit <meta name="banner-src" content="{{banner}}">
    # so we can rebuild og:image/twitter:image from the real banner, ssg
    # otherwise scrapes the first body <img> (a share-button icon) as og:image.
    # Strip the private marker either way; promote only for a genuine raster
    # banner (a large card needs a large image).
    bm = _banner_src_re.search(html)
    if not bm:
        return _promote_card_for_raster_og(html)
    html = html.replace(bm.group(0), "")
    banner = bm.group(1).strip()
    if not _is_raster_banner(banner):
        return _promote_card_for_raster_og(html)

    def sub_attr(pattern: str, value: str, text: str) -> str:
        return re.sub(pattern, lambda m: m.group(1) + f'"{value}"', text)

    html = sub_attr(r'(<meta\s+property="og:image"\s+content=)"[^"]*"', banner, html)
    html = sub_attr(r'(<meta\s+name="twitter:image"\s+content=)"[^"]*"', banner, html)
    html = sub_attr(
        r'(<meta\s+name="twitter:card"\s+content=)"summary"',
        "summary_large_image",
        html,
    )
    return html


def fix_social_image(html: str) -> str:
    m = _blogposting_image_re.search(html)
    if not m:
        return _fix_nonblogposting_social(html)
    banner = m.group(1)
    width = m.group(2) or ""
    height = m.group(3) or ""
    if not banner or "divider" in banner:
        return html  # Don't propagate a placeholder/divider value

    def sub_attr(pattern: str, value: str, text: str) -> str:
        return re.sub(pattern, lambda m: m.group(1) + f'"{value}"', text)

    html = sub_attr(r'(<meta\s+property="og:image"\s+content=)"[^"]*"', banner, html)
    html = sub_attr(r'(<meta\s+name="twitter:image"\s+content=)"[^"]*"', banner, html)
    if width:
        html = sub_attr(r'(<meta\s+property="og:image:width"\s+content=)"[^"]*"', width, html)
    if height:
        html = sub_attr(r'(<meta\s+property="og:image:height"\s+content=)"[^"]*"', height, html)
    # Force summary_large_image on real BlogPosting pages. Static Site Generator emits
    # `summary` for some posts despite the frontmatter saying otherwise,
    # losing the large banner preview on every share.
    html = sub_attr(
        r'(<meta\s+name="twitter:card"\s+content=)"summary"',
        "summary_large_image",
        html,
    )
    return html


# ---------------------------------------------------------------------------
# 4d. HowTo JSON-LD for practical articles
# ---------------------------------------------------------------------------
#
# Articles that walk through a procedure (CLI usage, migration steps,
# governance checklist) get a HowTo schema so Google can render them
# as a numbered rich result. The data is curated per-article: the
# steps are explicit, in the right order, and decoupled from heading
# styling so we can refactor the article without breaking the schema.

HOWTO_SCHEMAS: dict[str, dict] = {
    "2023-09-29-automating-iso-20022-compliant-payment-file-creation-with-pain001": {
        "name": "Generate an ISO 20022 pain.001 payment file with pain001",
        "description": (
            "Step-by-step procedure to install pain001, supply a CSV "
            "instruction set and an XML template, and emit a validated "
            "ISO 20022 pain.001.001.09 payment-initiation file."
        ),
        "totalTime": "PT15M",
        "supply": [
            "Python 3.9+",
            "pain001 PyPI package",
            "ISO 20022 XML template",
            "Input CSV of payment instructions",
        ],
        "tool": ["pip", "Terminal", "lxml validator"],
        "steps": [
            ("Install pain001", "Install the package from PyPI with `pip install pain001`."),
            (
                "Prepare your inputs",
                "Place your payment-instruction CSV and your ISO 20022 XML template "
                "in the same directory; both must follow the column layout documented "
                "in the README.",
            ),
            ("Run pain001", "Invoke `pain001 -t template.xml -i instructions.csv -o pain001.xml`."),
            (
                "Validate the output",
                "Open the generated XML in lxml or your bank's validator; the file "
                "should parse against the pain.001.001.09 schema with zero errors.",
            ),
        ],
    },
    "2026-05-12-iso-20022-pacs008-structured-address-deadline": {
        "name": "Migrate your pacs.008 messages to structured addresses",
        "description": (
            "How wholesale-payments operators bring their cross-border "
            "messaging into compliance with the SWIFT/ISO 20022 "
            "structured-address mandate."
        ),
        "totalTime": "PT3M",
        "supply": [
            "pacs.008 sample messages",
            "Current address-quality metrics",
            "Mapping rules to ISO 20022 PostalAddress components",
        ],
        "tool": ["pacs008 parser", "ISO 20022 XML validator"],
        "steps": [
            (
                "Inventory unstructured addresses",
                "Audit your outbound pacs.008 traffic. Any address still in a single "
                "free-text field is in scope.",
            ),
            (
                "Map fields to structured components",
                "Decompose the address into Town, PostCode, Country, BuildingNumber, "
                "Street and other ISO 20022 PostalAddress slots.",
            ),
            (
                "Update your message generator",
                "Patch the pacs.008 templating layer so every new message emits "
                "structured fields by default; keep a fallback for receivers that "
                "haven't migrated.",
            ),
            (
                "Test against the deadline",
                "Run end-to-end tests against your scheme's test harness before the "
                "November 2026 enforcement date.",
            ),
        ],
    },
}


def _build_howto_jsonld(spec: dict) -> str:
    steps_json = []
    for i, (name, text) in enumerate(spec["steps"], 1):
        steps_json.append(
            {
                "@type": "HowToStep",
                "position": i,
                "name": name,
                "text": text,
            }
        )
    payload = {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": spec["name"],
        "description": spec["description"],
        "totalTime": spec.get("totalTime", "PT10M"),
        "supply": [{"@type": "HowToSupply", "name": s} for s in spec.get("supply", [])],
        "tool": [{"@type": "HowToTool", "name": t} for t in spec.get("tool", [])],
        "step": steps_json,
    }
    return (
        f'<script type="application/ld+json">{_json.dumps(payload, separators=(",", ":"))}</script>'
    )


def inject_howto(page: Path, html: str) -> str:
    """Append a curated HowTo JSON-LD block to opt-in articles."""
    slug = page.parent.name
    spec = HOWTO_SCHEMAS.get(slug)
    if not spec:
        return html
    if '"@type":"HowTo"' in html or '"@type": "HowTo"' in html:
        return html  # Already injected: idempotent.
    block = _build_howto_jsonld(spec)
    return re.sub(r"</body>", block + "</body>", html, count=1)


# ---------------------------------------------------------------------------
# 4c. Image width/height: eliminate CLS
# ---------------------------------------------------------------------------
#
# Browser allocates a placeholder of size width×height before the
# bytes arrive; without those attrs the layout reflows once the
# image lands → cumulative layout shift. Static Site Generator's Markdown
# pipeline doesn't probe remote dimensions, so every Markdown img
# ships unsized. Stamp them at postbuild time.
#
# We don't need exact dimensions: the browser uses the ratio. A
# manifest pins the common assets to their real size; everything
# else gets a 16:9 (1200×675) default which matches the dominant
# banner shape used across the site.

_IMG_TAG_RE = re.compile(r"<img\b([^>]*?)/?>", re.IGNORECASE)
_IMG_SRC_RE = re.compile(r"""\bsrc=["']?([^"'\s>]+)""", re.IGNORECASE)

# Known dimensions for high-frequency assets. Keep this short: the
# default below catches everything else.
_IMG_DIMS: dict[str, tuple[int, int]] = {
    "https://cloudcdn.pro/clients/common/images/elements/divider.svg": (40, 6),
    "https://cloudcdn.pro/clients/sebastienrousseau/v1/logos/sebastienrousseau.svg": (160, 40),
    "https://cloudcdn.pro/clients/static-site-generator/v1/banners/banner-static-site-generator.svg": (
        1200,
        675,
    ),
    # Personal portrait: 162×162 native, used at small sizes everywhere.
    "https://cloudcdn.pro/stocks/images/sebastienrousseau.webp": (162, 162),
}

# URL-prefix → (width, height). Lets us pin entire CDN folders without
# enumerating every asset (e.g. all Alien Studio collection thumbnails
# are 800×800; all GitHub banner SVGs are 1000×400).
_IMG_DIMS_PREFIX: tuple[tuple[str, tuple[int, int]], ...] = (
    ("https://cloudcdn.pro/clients/alienstudio/", (800, 800)),
    ("https://cloudcdn.pro/clients/sebastienrousseau/v1/logos/", (240, 60)),
    ("https://cloudcdn.pro/clients/common/images/buttons/", (18, 18)),
    ("https://cloudcdn.pro/stocks/diagrams/", (1200, 800)),
)
_IMG_DEFAULT = (1200, 675)  # 16:9, matches the dominant banner ratio.


def stamp_image_dimensions(html: str) -> tuple[str, int]:  # noqa: C901, per-attr conditional ladder
    """Add width/height + LCP/lazy hints to every <img>. Returns (html, n_patched).

    First image on the page is treated as the LCP candidate and gets
    ``fetchpriority="high"``. Everything after gets ``loading="lazy"`` +
    ``decoding="async"`` (the divider/icon SVGs included: being decorative,
    deferring them is harmless and saves main-thread work)."""
    n = 0
    seen_first = False

    def patch(m: re.Match[str]) -> str:
        nonlocal n, seen_first
        attrs = m.group(1)
        is_first = not seen_first
        seen_first = True
        has_w = bool(re.search(r"\bwidth=", attrs, re.IGNORECASE))
        has_h = bool(re.search(r"\bheight=", attrs, re.IGNORECASE))
        has_loading = bool(re.search(r"\bloading=", attrs, re.IGNORECASE))
        has_decoding = bool(re.search(r"\bdecoding=", attrs, re.IGNORECASE))
        has_fetchpri = bool(re.search(r"\bfetchpriority=", attrs, re.IGNORECASE))

        if has_w and has_h and has_loading and has_decoding and (has_fetchpri or not is_first):
            return m.group(0)

        extras: list[str] = []
        if not has_w or not has_h:
            src_m = _IMG_SRC_RE.search(attrs)
            src = src_m.group(1) if src_m else ""
            if src in _IMG_DIMS:
                w, h = _IMG_DIMS[src]
            else:
                w, h = _IMG_DEFAULT
                for prefix, dims in _IMG_DIMS_PREFIX:
                    if src.startswith(prefix):
                        w, h = dims
                        break
            if not has_w:
                extras.append(f'width="{w}"')
            if not has_h:
                extras.append(f'height="{h}"')
        if not has_decoding:
            extras.append('decoding="async"')
        if is_first and not has_fetchpri:
            extras.append('fetchpriority="high"')
        elif not is_first and not has_loading:
            extras.append('loading="lazy"')
        if not extras:
            return m.group(0)
        n += 1
        return f"<img{attrs} {' '.join(extras)}>"

    return _IMG_TAG_RE.sub(patch, html), n


# ---------------------------------------------------------------------------
# 4b. Open Graph completeness
# ---------------------------------------------------------------------------
#
# Static Site Generator emits `og:title`, `og:description`, `og:type` but skips
# `og:image`, `og:url`, `og:locale`, `og:site_name`, every social
# share renders without a preview image and without locale routing.
# Back-fill them from data the page already carries: the BlogPosting
# image (where present), the page's own URL, and the <html lang>.

BASE_URL = "https://sebastienrousseau.com"
SITE_NAME = "Sebastien Rousseau"

_HTML_LANG_RE = re.compile(r'<html\b[^>]*\blang=["\']?([a-zA-Z-]+)', re.IGNORECASE)
_HEAD_END_RE = re.compile(r"</head>", re.IGNORECASE)
_OG_TAG_RE = re.compile(
    r'<meta\s+(?:property|name)=["\']?(og:[a-z_]+|twitter:[a-z_]+)["\']?',
    re.IGNORECASE,
)


def _lang_to_og_locale(lang: str) -> str:
    """Map a BCP-47 tag to an Open Graph locale (`en_GB`, `fr_FR`)."""
    lang = (lang or "").strip()
    if not lang:
        return "en_GB"
    if "-" in lang:
        a, b = lang.split("-", 1)
        return f"{a.lower()}_{b.upper()}"
    return f"{lang.lower()}_{lang.upper()}"


def _page_canonical_url(page: Path) -> str:
    """Canonical URL for a built page, with the home page collapsing
    ``/index.html`` to ``/``."""
    rel = page.relative_to(PUBLIC).as_posix()
    return f"{BASE_URL}/" if rel == "index.html" else f"{BASE_URL}/{rel}"


def _resolve_og_banner(html: str, present: set[str]) -> list[str]:
    """If ``og:image`` is missing, return the meta-tag additions (image +
    matching twitter:image) needed to populate it."""
    if "og:image" in present:
        return []
    img_m = _blogposting_image_re.search(html)
    banner = (
        img_m.group(1) if img_m else ""
    ) or "https://cloudcdn.pro/stocks/images/sebastienrousseau.webp"
    out = [f'<meta property="og:image" content="{banner}">']
    if "twitter:image" not in present:
        out.append(f'<meta name="twitter:image" content="{banner}">')
    return out


def inject_og_completeness(page: Path, html: str) -> str:
    """Ensure og:image / og:url / og:locale / og:site_name are present."""
    lm = _HTML_LANG_RE.search(html)
    locale = _lang_to_og_locale(lm.group(1) if lm else "en-GB")
    present = {m.group(1).lower() for m in _OG_TAG_RE.finditer(html)}

    additions: list[str] = []
    if "og:url" not in present:
        additions.append(f'<meta property="og:url" content="{_page_canonical_url(page)}">')
    if "og:locale" not in present:
        additions.append(f'<meta property="og:locale" content="{locale}">')
    if "og:site_name" not in present:
        additions.append(f'<meta property="og:site_name" content="{SITE_NAME}">')
    additions.extend(_resolve_og_banner(html, present))

    if not additions:
        return html
    block = "\n".join(additions) + "\n"
    return _HEAD_END_RE.sub(block + "</head>", html, count=1)


# ---------------------------------------------------------------------------
# 4e. Clean meta / og / twitter description
# ---------------------------------------------------------------------------
#
# The SSG derives <meta name="description">, og:description and
# twitter:description by scraping the rendered <body>, which leaves
# double-escaped markup ("&amp;lt;div lang=&quot;en&quot; …") in the social
# preview card: the string that renders when someone shares the URL. The
# clean summary already exists on the page: the Article-family JSON-LD
# `description` (authored from front matter). Reuse it. For the EN home page,
# whose graph carries only the identity block (no description), fall back to
# the _posts/index.md front-matter description; then to a sanitised scrape so
# no page is ever left with corrupted markup in its description meta.

_JSONLD_BLOCK_RE = re.compile(
    r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>',
    re.IGNORECASE | re.DOTALL,
)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_FM_DESC_RE = re.compile(r'^description:\s*["\']?(.+?)["\']?\s*$', re.MULTILINE)
_DESC_META_RE = re.compile(
    r"<meta\b[^>]*\b(?:name|property)="
    r'"(?:description|og:description|twitter:description)"[^>]*>',
    re.IGNORECASE,
)
_CONTENT_ATTR_RE = re.compile(r'(content=")[^"]*(")', re.IGNORECASE)


def _iter_jsonld_nodes(data: object) -> list[dict]:
    """Flatten every dict node in a parsed JSON-LD payload (handles
    ``@graph`` arrays and nested objects)."""
    out: list[dict] = []
    if isinstance(data, dict):
        out.append(data)
        for v in data.values():
            out.extend(_iter_jsonld_nodes(v))
    elif isinstance(data, list):
        for item in data:
            out.extend(_iter_jsonld_nodes(item))
    return out


# Markers of leaked markup: literal tags, single-escaped, and the
# double-escaped form the SSG body-scrape produces (``&amp;lt;div``, whose
# substring is NOT ``&lt;``). A legitimate ampersand (``R&amp;D``) is fine;
# only the escaped tag-open/close/quote sequences signal corruption.
_CORRUPT_MARKERS = ("<", "&lt;", "&gt;", "&amp;lt;", "&amp;gt;", "&amp;quot;")


def _is_clean_desc(text: str) -> bool:
    return bool(text) and len(text) >= 20 and not any(marker in text for marker in _CORRUPT_MARKERS)


def _node_is_article(node: dict) -> bool:
    t = node.get("@type", "")
    types = t if isinstance(t, list) else [t]
    return any("Article" in str(x) or "Posting" in str(x) for x in types)


def _clean_descriptions(html_text: str) -> list[tuple[bool, str]]:
    """Every clean JSON-LD description as ``(is_article_node, text)``."""
    out: list[tuple[bool, str]] = []
    for block in _JSONLD_BLOCK_RE.findall(html_text):
        try:
            data = _json.loads(block)
        except ValueError:
            continue
        for node in _iter_jsonld_nodes(data):
            desc = node.get("description")
            if isinstance(desc, str) and _is_clean_desc(desc):
                out.append((_node_is_article(node), desc))
    return out


def _desc_from_jsonld(html_text: str) -> str | None:
    """Cleanest description from the page JSON-LD, preferring Article-family
    nodes over the identity graph."""
    generic: str | None = None
    for is_article, desc in _clean_descriptions(html_text):
        if is_article:
            return desc
        if generic is None:
            generic = desc
    return generic


def _home_front_matter(page: Path) -> str | None:
    """Raw front-matter text of ``_posts/index.md`` when *page* is the EN home
    page, else ``None``. The home page is the one page carrying neither an
    Article-family JSON-LD node nor a generator-authored description, so its
    authored copy has to come from source."""
    try:
        rel = page.relative_to(PUBLIC).as_posix()
    except ValueError:
        return None
    if rel != "index.html":
        return None
    src = POSTS / "index.md"
    if not src.is_file():
        return None
    return src.read_text(encoding="utf-8")[:4000]


def _desc_from_source(page: Path) -> str | None:
    """Front-matter description for the EN home page: the only page whose
    JSON-LD carries no description."""
    fm = _home_front_matter(page)
    if fm is None:
        return None
    m = _FM_DESC_RE.search(fm)
    return m.group(1).strip() if m else None


_FM_BANNER_RE = re.compile(r'^banner:\s*["\']?(\S+?)["\']?\s*$', re.MULTILINE)
_FM_BANNER_W_RE = re.compile(r'^banner_width:\s*["\']?(\d+)["\']?\s*$', re.MULTILINE)
_FM_BANNER_H_RE = re.compile(r'^banner_height:\s*["\']?(\d+)["\']?\s*$', re.MULTILINE)


def fix_home_social_image(page: Path, html: str) -> str:
    """Point the home page's social card at its authored landscape banner.

    The home page uses the ``index`` layout, which emits no ``banner-src``
    marker and no BlogPosting node, so ``fix_social_image`` left ssg's scrape
    in place: a 1597x1597 square portrait on a ``summary_large_image`` card,
    with no ``og:image:width``/``og:image:height`` for platforms to lay out
    against. Every other page type sources the card from the front-matter
    banner; do the same here. Idempotent."""
    fm = _home_front_matter(page)
    if fm is None:
        return html
    bm = _FM_BANNER_RE.search(fm)
    if not bm or not _is_raster_banner(bm.group(1)):
        return html
    banner = bm.group(1)

    def sub_attr(pattern: str, value: str, text: str) -> str:
        return re.sub(pattern, lambda m: m.group(1) + f'"{value}"', text, count=1)

    html = sub_attr(r'(<meta\s+property="og:image"\s+content=)"[^"]*"', banner, html)
    html = sub_attr(r'(<meta\s+name="twitter:image"\s+content=)"[^"]*"', banner, html)
    dims = [
        ("og:image:width", _FM_BANNER_W_RE.search(fm)),
        ("og:image:height", _FM_BANNER_H_RE.search(fm)),
    ]
    for prop, match in dims:
        if not match:
            continue
        value = match.group(1)
        pattern = rf'(<meta\s+property="{re.escape(prop)}"\s+content=)"[^"]*"'
        if re.search(pattern, html):
            html = sub_attr(pattern, value, html)
        else:
            html = _HEAD_END_RE.sub(
                f'<meta property="{prop}" content="{value}">\n</head>', html, count=1
            )
    return html


def _sanitised_scrape(html_text: str) -> str | None:
    """Last resort: recover readable text from the corrupted meta by
    unescaping until stable, stripping tags, and truncating."""
    m = re.search(
        r'<meta\b[^>]*\bname="description"[^>]*\bcontent="([^"]*)"',
        html_text,
        re.IGNORECASE,
    )
    if not m:
        return None
    text = m.group(1)
    for _ in range(3):
        nxt = _html.unescape(text)
        if nxt == text:
            break
        text = nxt
    text = _WS_RE.sub(" ", _TAG_RE.sub(" ", text)).strip()
    if len(text) < 20:
        return None
    if len(text) > 157:
        text = text[:157].rsplit(" ", 1)[0] + "…"
    return text


# ---------------------------------------------------------------------------
# 4g. Single-source KPI numbers from metrics.json
# ---------------------------------------------------------------------------
#
# The home / projects / about pages hard-coded their own KPI figures, which
# drifted (37.1M vs 37.3M downloads; 663 vs 664 stars; 73/84/88 articles).
# metrics.json is the fetched source of truth; fill any
# `<span class="kpi-cell-value" data-kpi="KEY">` from it at build time so one
# number appears everywhere.

_METRICS_JSON = POSTS.parent / "_data" / "proof" / "metrics.json"
# The homepage proof-rail is a raw-HTML block inside `_posts/index.md`.
# SSG's markdown/custom-block parser HTML-escapes the leading `<` of those
# inline tags (`<span>` -> `&lt;span>`, `</span>` -> `&lt;/span>`) before
# postbuild runs, so a `<span`-anchored pattern silently misses it and the
# KPI values never fill (they show the stale hardcoded source numbers until
# a later entity-decode pass restores the tags: too late). Tolerate both
# the raw and the escaped tag delimiters so the fill lands either way.
#
# The homepage is *also* emitted minified by the ssg release CI pins, which
# strips attribute quotes and may reorder attributes
# (`<span class=kpi-cell-value data-kpi=downloads_total>`). A pattern that
# hard-codes `class="…"` before `data-kpi="…"` silently misses that form
# too, which is how the live "By the numbers" rail stayed frozen on
# 37.1M / 663 / 84 while /about/ and /projects/ (emitted unminified) showed
# the fetched figures. Match on `data-kpi` alone and read the attributes
# out of the captured tag, so quoting style and attribute order don't
# matter.
_KPI_SPAN_RE = re.compile(
    r"((?:&lt;|<)span(?![-\w])[^>]*\bdata-kpi\s*=[^>]*>)"
    r"([^<&]*)"
    r"((?:&lt;|<)/span>)",
    re.IGNORECASE,
)
# Attribute reader tolerating double-quoted, single-quoted and bare values.
_ATTR_VALUE_RE_CACHE: dict[str, re.Pattern[str]] = {}
_kpi_cache: dict[str, str] | None = None


def _attr_value(tag: str, name: str) -> str:
    """Return ``name``'s value from an opening tag, or ``""`` if absent.

    Handles ``a="b"``, ``a='b'`` and minified bare ``a=b``.
    """
    pat = _ATTR_VALUE_RE_CACHE.get(name)
    if pat is None:
        pat = re.compile(
            rf"\b{re.escape(name)}\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s\"'=<>`]+))",
            re.IGNORECASE,
        )
        _ATTR_VALUE_RE_CACHE[name] = pat
    m = pat.search(tag)
    if not m:
        return ""
    return next((g for g in m.groups() if g is not None), "")


def _format_metric(value: object, fmt: str) -> str:
    """A figure as the GitHub profile prints it (tools/metrics.py compact):
    one decimal, a trailing ".0" dropped, so 2,000,000 is "2M"."""
    if not isinstance(value, (int, float)):
        return str(value)
    if fmt == "compact":
        for size, suffix in ((1_000_000, "M"), (1_000, "K")):
            if value >= size:
                return f"{value / size:.1f}".removesuffix(".0") + suffix
    return str(int(value))


def _kpi_metrics() -> dict[str, str]:
    global _kpi_cache
    if _kpi_cache is not None:
        return _kpi_cache
    out: dict[str, str] = {}
    try:
        data = _json.loads(_METRICS_JSON.read_text(encoding="utf-8"))
        for stat in data.get("stats", []):
            key = stat.get("key")
            if key:
                # The profile's printed figure wins: the page then matches
                # the profile byte for byte (fetch_metrics.py records it).
                shown = stat.get("display")
                out[key] = (
                    shown
                    if isinstance(shown, str)
                    else _format_metric(stat.get("value"), stat.get("format", "plain"))
                )
    except (OSError, ValueError):
        out = {}
    _kpi_cache = out
    return _kpi_cache


# Classes that opt a `data-kpi` span into the fill. `kpi-cell-value` is the
# big number in a KPI rail cell; `kpi-inline` is the same figure quoted mid
# sentence, which needs no rail styling but must not drift from the rail.
# /about/ said "73 signed, dated pieces" while the rail beside it said 105:
# the prose was a hand-maintained copy of a number that already had a live
# source. An opt-in class keeps `data-kpi` alone from being the contract.
_KPI_FILL_CLASSES = frozenset({"kpi-cell-value", "kpi-inline"})


def inject_kpi_metrics(html_text: str) -> str:
    """Fill every ``data-kpi``-tagged KPI cell from metrics.json. Pages
    without such cells are untouched. Idempotent."""
    metrics = _kpi_metrics()
    # Bare `data-kpi`: the minified homepage has no quote after the `=`.
    if not metrics or "data-kpi" not in html_text:
        return html_text

    def _fill(m: re.Match[str]) -> str:
        open_tag = m.group(1)
        if not _KPI_FILL_CLASSES & set(_attr_value(open_tag, "class").split()):
            return m.group(0)
        val = metrics.get(_attr_value(open_tag, "data-kpi"))
        return f"{open_tag}{val}{m.group(3)}" if val else m.group(0)

    return inject_kpi_stamp(_KPI_SPAN_RE.sub(_fill, html_text))


# The "Updated <time>" stamp beside the rail was hand-typed, so the numbers
# refreshed weekly while the stamp stayed on 15 Oct 2026 -- a fresh figure
# under a stale date reads as a stale figure. Fill it from the same file's
# `$generated_at`. Tolerates the raw, entity-escaped and minified forms the
# KPI spans above already have to survive.
_KPI_STAMP_RE = re.compile(
    r"((?:&lt;|<)span(?![-\w])[^>]*\bclass\s*=\s*[\"']?proof-updated\b[^>]*>"
    r"[^<&]*?(?:&lt;|<)time(?![-\w])[^>]*?\bdatetime\s*=\s*[\"']?)"
    r"(\d{4}-\d{2}-\d{2})"
    r"([\"']?[^>]*>)"
    r"([^<&]*)"
    r"((?:&lt;|<)/time>)",
    re.IGNORECASE,
)
_kpi_stamp_cache: tuple[str, tuple[int, int, int]] | None = None

# Short month names for the stamp, by page language; any other language
# keeps the English form.
_STAMP_MONTHS = {
    "en": ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"),
    "fr": (
        "janv.",
        "févr.",
        "mars",
        "avr.",
        "mai",
        "juin",
        "juill.",
        "août",
        "sept.",
        "oct.",
        "nov.",
        "déc.",
    ),
    "de": (
        "Jan.",
        "Feb.",
        "März",
        "Apr.",
        "Mai",
        "Juni",
        "Juli",
        "Aug.",
        "Sept.",
        "Okt.",
        "Nov.",
        "Dez.",
    ),
    "es": (
        "ene.",
        "feb.",
        "mar.",
        "abr.",
        "may.",
        "jun.",
        "jul.",
        "ago.",
        "sept.",
        "oct.",
        "nov.",
        "dic.",
    ),
}
_STAMP_LANG_RE = re.compile(r"<html\b[^>]*\blang=[\"']?([A-Za-z]{2})", re.IGNORECASE)


def _kpi_stamp() -> tuple[str, tuple[int, int, int]] | None:
    """``(iso_date, (year, month, day))`` from metrics.json, or None."""
    global _kpi_stamp_cache
    if _kpi_stamp_cache is not None:
        return _kpi_stamp_cache
    try:
        data = _json.loads(_METRICS_JSON.read_text(encoding="utf-8"))
        raw = str(data.get("$generated_at", ""))[:10]
        y, mo, d = (int(p) for p in raw.split("-"))
    except (OSError, ValueError, AttributeError):
        return None
    _kpi_stamp_cache = (raw, (y, mo, d))
    return _kpi_stamp_cache


def _stamp_label(html_text: str, ymd: tuple[int, int, int]) -> str:
    """The date as the page's language writes it: 17 Dec 2026,
    17 déc. 2026, 17. Dez. 2026, 17 dic. 2026, 2026年12月17日."""
    y, mo, d = ymd
    m = _STAMP_LANG_RE.search(html_text)
    lang = m.group(1).lower() if m else "en"
    if lang == "ja":
        return f"{y}年{mo}月{d}日"
    month = _STAMP_MONTHS.get(lang, _STAMP_MONTHS["en"])[mo - 1]
    return f"{d}. {month} {y}" if lang == "de" else f"{d} {month} {y}"


def inject_kpi_stamp(html_text: str) -> str:
    """Point the proof rail's ``Updated <time>`` at metrics.json's
    ``$generated_at``, written in the page's language. Pages without the
    stamp are untouched. Idempotent."""
    if "proof-updated" not in html_text:
        return html_text
    stamp = _kpi_stamp()
    if stamp is None:
        return html_text
    iso, ymd = stamp
    label = _stamp_label(html_text, ymd)
    return _KPI_STAMP_RE.sub(
        lambda m: f"{m.group(1)}{iso}{m.group(3)}{label}{m.group(5)}", html_text
    )


# ---------------------------------------------------------------------------
# 4h. Canonicalise internal links to the pretty (trailing-slash) form
# ---------------------------------------------------------------------------
#
# Canonicals and sitemap.xml both advertise the pretty form (`/about/`), but
# the generators emit internal hrefs as `/about/index.html`. Both URLs return
# 200, so Googlebot follows the `index.html` variant out of the page body,
# reads the canonical pointing at the pretty form, and files the crawl under
# "Alternate page with proper canonical tag": the not-indexed bucket in
# Search Console. Measured on production: 117 distinct `/…/index.html` URLs
# reachable from the English pages alone (74 dated articles, 43 landing
# pages), none of them present in the 6,410-URL sitemap.
#
# Rewriting at the output layer fixes every generator at once, including
# topic_link.py, which actively emits the `index.html` form into the source
# markdown, without touching 1,866 source files.
#
# The pattern has to tolerate unquoted attribute values, because the ssg
# release CI pins minifies pages and strips attribute quotes; that is the
# same shape that silently defeated the KPI-rail substitution.
_INTERNAL_INDEX_HREF_RE = re.compile(
    r"""(?P<attr>\b(?:href|action)\s*=\s*)          # attribute we rewrite
        (?P<q>["']?)                                 # optional quote
        # Middle segment optional so a bare `/index.html` (the home page,
        # whose canonical is `/`) is caught too, not just `/about/index.html`.
        (?P<path>(?:https://sebastienrousseau\.com)?/(?:[^"'\s>]*?/)?)
        index\.html
        (?P<tail>[#?][^"'\s>]*)?                     # keep #fragment / ?query
        (?P=q)                                       # matching close quote
    """,
    re.IGNORECASE | re.VERBOSE,
)


def canonicalise_internal_links(html_text: str) -> tuple[str, int]:
    """Rewrite internal ``…/index.html`` hrefs to their pretty form.

    ``/about/index.html`` -> ``/about/``. Absolute self-links are handled
    too. Fragments and query strings are preserved. External links, and
    any ``index.html`` that is not the last path segment, are untouched.

    Returns ``(html, n_rewritten)``. Idempotent.
    """
    if "index.html" not in html_text:
        return html_text, 0

    def _fix(m: re.Match[str]) -> str:
        q = m.group("q")
        return f"{m.group('attr')}{q}{m.group('path')}{m.group('tail') or ''}{q}"

    out, n = _INTERNAL_INDEX_HREF_RE.subn(_fix, html_text)
    return out, n


_ARTICLE_TYPE_RE = re.compile(
    r'"@type"\s*:\s*"(?:BlogPosting|NewsArticle|TechArticle|ScholarlyArticle|Article)"'
)
_OGTYPE_WEBSITE_RE = re.compile(
    r'(<meta\b[^>]*\bproperty="og:type"[^>]*\bcontent=")website(")', re.IGNORECASE
)
_OGTYPE_ARTICLE_RE = re.compile(
    r'(<meta\b[^>]*\bproperty="og:type"[^>]*\bcontent=")article(")', re.IGNORECASE
)


_LDJSON_FULL_RE = re.compile(
    r'<script\b[^>]*type=["\']?application/ld\+json["\']?[^>]*>[\s\S]+?</script>',
    re.IGNORECASE,
)
_INLANG_VALUE_RE = re.compile(r'("inLanguage"\s*:\s*")([^"]*)(")')


def align_jsonld_inlanguage(html_text: str) -> str:
    """Align every JSON-LD ``inLanguage`` whose base language differs from the
    page's ``<html lang>`` base.

    The translation-time localiser walks each page's JSON-LD, but a handful of
    content items (a non-dated whitepaper, some late-added articles) slip
    through with the EN identity graph's ``inLanguage="en-GB"`` on their
    WebSite / ProfilePage nodes while ``<html lang>`` is the locale, which
    ``test_jsonld_localized`` flags. This postbuild belt-and-suspenders pass
    runs on every page and only touches mismatched values, so correctly
    localised pages (and all EN pages) are left byte-for-byte unchanged.
    Idempotent."""
    lm = _HTML_LANG_RE.search(html_text)
    if not lm:
        return html_text
    page_lang = lm.group(1)
    page_base = page_lang.split("-")[0].lower()

    def _fix_value(mm: re.Match[str]) -> str:
        if mm.group(2).split("-")[0].lower() == page_base:
            return mm.group(0)
        return f"{mm.group(1)}{page_lang}{mm.group(3)}"

    def _fix_block(m: re.Match[str]) -> str:
        return _INLANG_VALUE_RE.sub(_fix_value, m.group(0))

    return _LDJSON_FULL_RE.sub(_fix_block, html_text)


def fix_article_og_type(html_text: str) -> str:
    """Align ``og:type`` with the page's JSON-LD.

    Dated posts carry an Article-family node but the SSG may set
    ``og:type=website``; promote those to ``article`` so social + news
    crawlers classify them correctly. The reverse also happens: the home
    page has no Article node yet shipped ``og:type=article``, which
    mistypes the site's most-shared URL, so demote a page with no
    Article-family node back to ``website``. Idempotent."""
    if _ARTICLE_TYPE_RE.search(html_text):
        return _OGTYPE_WEBSITE_RE.sub(r"\1article\2", html_text, count=1)
    return _OGTYPE_ARTICLE_RE.sub(r"\1website\2", html_text, count=1)


def _current_meta_description(html_text: str) -> str | None:
    m = re.search(
        r'<meta\b[^>]*\bname="description"[^>]*\bcontent="([^"]*)"',
        html_text,
        re.IGNORECASE,
    )
    return m.group(1) if m else None


_CONTENT_CAPTURE_RE = re.compile(r'content="([^"]*)"', re.IGNORECASE)


def _tag_is_corrupt(tag: str) -> bool:
    cm = _CONTENT_CAPTURE_RE.search(tag)
    return cm is not None and any(mk in cm.group(1) for mk in _CORRUPT_MARKERS)


# Endings left behind when SSG truncates a body scrape mid-clause onto a
# social description meta tag while the page's <meta name="description">
# is a clean sentence ending in terminal punctuation.
_SCRAPE_CUTOFF_SUFFIXES = (
    " when",
    " the",
    " and",
    " to",
    " of",
    " for",
    " in",
    " Runs",
    " New here?",
    "…",
)


def _social_tag_is_truncated_scrape(tag: str, clean_desc: str) -> bool:
    """True when an ``og:description`` / ``twitter:description`` tag holds a
    truncated body scrape that disagrees with the page's clean description."""
    if 'name="description"' in tag.lower():
        return False
    cm = _CONTENT_CAPTURE_RE.search(tag)
    val = cm.group(1).strip() if cm else ""
    if not val or val == clean_desc:
        return False
    return (
        "&middot;" in val
        or not val.endswith((".", "!", "?", '"', "'"))
        or val.endswith(_SCRAPE_CUTOFF_SUFFIXES)
    )


def clean_meta_description(page: Path, html_text: str) -> str:
    """Rewrite only the corrupted ``description`` / ``og:description`` /
    ``twitter:description`` tags with one clean, attribute-escaped summary.

    Source of truth, in order: the page's own clean ``<meta name=description>``
    (so a topic/category page keeps its real description rather than the
    generic identity-graph one), else the Article-family JSON-LD description,
    else the front-matter description (home page), else a sanitised scrape.
    Each tag is checked independently: clean tags (including generator-set
    ones) are left byte-for-byte unchanged, and any single corrupted tag
    (e.g. only ``twitter:description``) is repaired. Idempotent."""
    current = _current_meta_description(html_text)
    # An authored front-matter description outranks anything the generator
    # scraped, however clean the scrape looks. The home page shipped
    # og:/twitter:description scraped from its own nav chrome, "Read as…
    # Everyone Boards Engineers Regulators What I build …" truncated
    # mid-sentence on a comma, which passed _is_clean_desc (no markup
    # markers) and so was never repaired. Authored copy always wins.
    authored = _desc_from_source(page)
    raw: str | None
    if authored:
        raw = authored
    elif current is not None and _is_clean_desc(current):
        raw = current
    else:
        raw = _desc_from_jsonld(html_text) or _sanitised_scrape(html_text)
    if not raw:
        return html_text
    esc = _html.escape(_html.unescape(raw), quote=True)

    def _fix_tag(m: re.Match[str]) -> str:
        tag = m.group(0)
        # With an authored description, every description tag is normalised
        # onto it. Without one, only demonstrably corrupted tags (or social
        # tags carrying a truncated mid-sentence body scrape) are touched
        # so generator-authored page descriptions survive byte-for-byte.
        if (
            not authored
            and not _tag_is_corrupt(tag)
            and not _social_tag_is_truncated_scrape(tag, esc)
        ):
            return tag
        return _CONTENT_ATTR_RE.sub(lambda mm: f"{mm.group(1)}{esc}{mm.group(2)}", tag, count=1)

    out = _DESC_META_RE.sub(_fix_tag, html_text)

    # A page can reach here with og:/twitter:description present but no
    # <meta name="description"> at all: the home page did, so Google
    # composed its own snippet for every branded query. Insert it.
    if _current_meta_description(out) is None:
        out = _HEAD_END_RE.sub(f'<meta name="description" content="{esc}">\n</head>', out, count=1)
    return out


# ---------------------------------------------------------------------------
# 4f. Canonical / og:url consistency
# ---------------------------------------------------------------------------
#
# The same page shipped three different URL forms: <link rel="canonical">
# = ".../slug/index.html", og:url = ".../slug" (no slash), and the sitemap
# <loc> = ".../slug/" (trailing slash). Search engines treat all three as
# canonicalisation signals, so the disagreement is a real defect. Collapse
# canonical + og:url onto the pretty trailing-slash form the sitemap already
# uses. A stray self-referencing hreflang alternate (bare domain, no slash)
# on the home page is normalised to the same form so the duplicate resolves.

_CANONICAL_LINK_RE = re.compile(r'<link\b[^>]*\brel=["\']?canonical["\']?[^>]*>', re.IGNORECASE)
_OGURL_META_RE = re.compile(r'<meta\b[^>]*\bproperty=["\']?og:url["\']?[^>]*>', re.IGNORECASE)
_HREF_ATTR_RE = re.compile(r'(href=")[^"]*(")', re.IGNORECASE)
_SELF_ALTERNATE_RE = re.compile(
    r'<link\b(?=[^>]*\brel=["\']?alternate["\']?)(?=[^>]*\bhreflang=)'
    rf'[^>]*\bhref=["\']?{re.escape(BASE_URL)}["\'\s>][^>]*>',
    re.IGNORECASE,
)
_ANY_HREFLANG_LINK_RE = re.compile(
    r'<link\b(?=[^>]*\brel=["\']?alternate["\']?[\s/>])(?=[^>]*\bhreflang=)[^>]*>',
    re.IGNORECASE,
)


def _pretty_canonical_url(page: Path) -> str:
    """Trailing-slash canonical form matching the sitemap: home → ``/``,
    ``about/index.html`` → ``/about/``, ``slug/index.html`` → ``/slug/``."""
    rel = page.relative_to(PUBLIC)
    if rel.name != "index.html":
        return f"{BASE_URL}/{rel.as_posix()}"
    parent = rel.parent.as_posix()
    return f"{BASE_URL}/" if parent in ("", ".") else f"{BASE_URL}/{parent}/"


def normalize_canonical(page: Path, html_text: str) -> str:
    """Force <link rel=canonical> and og:url onto one trailing-slash form,
    and normalise a stray bare-domain self-alternate on the home page.
    Idempotent."""
    url = _pretty_canonical_url(page)

    def _set_href(m: re.Match[str]) -> str:
        return _HREF_ATTR_RE.sub(lambda mm: f"{mm.group(1)}{url}{mm.group(2)}", m.group(0), count=1)

    def _set_content(m: re.Match[str]) -> str:
        return _CONTENT_ATTR_RE.sub(
            lambda mm: f"{mm.group(1)}{url}{mm.group(2)}", m.group(0), count=1
        )

    out = _CANONICAL_LINK_RE.sub(_set_href, html_text, count=1)
    out = _OGURL_META_RE.sub(_set_content, out, count=1)
    # Repair a lone layout/shell self-alternate (for example a forked
    # /articles shell carrying href="https://sebastienrousseau.com/articles"
    # without a trailing slash) so fix_lang_switcher points at this page's
    # canonical trailing-slash URL rather than a slashless /articles 301.
    if len(_ANY_HREFLANG_LINK_RE.findall(out)) == 1:
        out = _ANY_HREFLANG_LINK_RE.sub(_set_href, out, count=1)
    # Repair the home-page self-alternate whose href is the bare domain
    # (no trailing slash) when paired alternates are also present.
    if _pretty_canonical_url(page) == f"{BASE_URL}/":
        out = _SELF_ALTERNATE_RE.sub(
            lambda m: (
                m.group(0)
                .replace(f'href="{BASE_URL}"', f'href="{BASE_URL}/"')
                .replace(f"href={BASE_URL}>", f'href="{BASE_URL}/">')
                .replace(f"href={BASE_URL} ", f'href="{BASE_URL}/" ')
            ),
            out,
        )
    return out


# ---------------------------------------------------------------------------
