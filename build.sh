#!/usr/bin/env bash
set -euo pipefail

# Build sebastienrousseau.com with Static Site Generator (SSG), then post-process the output:
#   1. Replace Static Site Generator's placeholder integrity="sha256-<short-hex>" with real
#      base64 SHA-256 hashes computed from the actual file content. Browsers
#      will then enforce SRI on every /_csp/* asset, which is what the attribute
#      is supposed to do.
#   2. Asset fingerprinting emits main.<hash>.js but layouts reference /main.js.
#      Copy fingerprinted assets to their bare names so the references resolve.
#   3. Compute SHA-256 of every inline <script type="application/ld+json"> block
#      per page and inject those hashes into that page's CSP script-src. The
#      'unsafe-inline' carve-out is removed; the inline JSON-LD is then allowed
#      strictly by hash, not blanket-inline.
#
# Usage: ./build.sh          (build + patch only)
#        ./build.sh --serve  (build, patch, then serve public/ on :8000)

SERVE=0
[[ "${1:-}" == "--serve" ]] && SERVE=1

# Pin the build clock so the output is a function of the SOURCE, not of when
# the build ran.
#
# ssg stamps `metadata.timestamp` into sbom.cdx.json from the wall clock unless
# SOURCE_DATE_EPOCH is set, so two builds of the same commit produced two
# different SBOMs and the byte-identical-rebuild gate failed on that one file
# long after every real non-determinism had been fixed. `pandoc`/LaTeX honour
# the same variable, so pinning it here covers anything else that reaches for
# a clock.
#
# The value is the last commit's timestamp: the reproducible-builds
# convention. It makes the SBOM describe when the content was authored rather
# than when CI happened to run, which is the more useful claim anyway. An
# already-exported value wins, so a caller can pin it explicitly.
if [ -z "${SOURCE_DATE_EPOCH:-}" ]; then
  SOURCE_DATE_EPOCH="$(git log -1 --format=%ct 2>/dev/null || date -u +%s)"
  export SOURCE_DATE_EPOCH
fi

# Regenerate listings that are derived from `_posts/` on every build so
# article PRs can ship as additive-only diffs (just the new article
# source + 27 locale translations, no homepage rotation, no slug-map
# edits). Without these regens, each PR would have to hand-edit the
# same shared files and stacked PRs would collide.
#
#   - regen_slug_maps.py rewrites `_data/i18n/<lang>/slugs.json` from
#     the actual `_posts/<lang>/*.md` filenames.
#   - regen_homepage.py rewrites the 6-card grid in `_posts/index.md`
#     from the top-6 most recent dated EN posts.
#
# Both are idempotent: a no-op rebuild leaves the working tree clean.
# Refuse to build with an ssg other than the pinned one.
#
# CI asserts the version in the workflow before building. Nothing asserted it
# locally, so `./build.sh` used whatever `ssg` resolved to on PATH, and a
# global mise entry (`cargo:ssg`) shadows ~/.cargo/bin, so a repo-local
# `cargo install --version` can be silently overridden. That is not
# hypothetical: it produced a 14,045-page tree with 7,240 /tags/ pages titled
# "My SSG Site" against the pinned compiler's 6,856 and 48, because ssg >=0.0.50
# splits `tags:` on ASCII "," only and collapses a locale post's whole tag list
# into one tag (see the SSG_VERSION comment in .github/workflows/ci.yml, #431).
#
# There is a second way local and CI diverge, and it is not a mistake anyone
# made. mise withholds releases below `minimum_release_age`, a supply-chain
# guard against adopting a freshly published version, so with SSG_VERSION
# tracking `latest`, CI installs a new ssg the moment it is published while
# this machine keeps resolving the previous one for about a day. `mise
# ls-remote cargo:ssg` says so explicitly: "N newer releases hidden by
# minimum_release_age". Symptom: `./build.sh` prints an older version than the
# CI log for the same commit, and no config is wrong.
#
#   Check   mise ls-remote cargo:ssg   (hidden releases are reported)
#   Adopt   MISE_MINIMUM_RELEASE_AGE=0 mise install cargo:ssg@<version>
#           cargo install ssg --locked --version <version> --force
#
# The second command is the one that matters: `mise which ssg` resolves to
# ~/.cargo/bin/ssg, so installing into mise alone does not change what runs.
#
# A wrong build that looks plausible is worse than no build, so fail loudly.
# The version is read from ci.yml, which is the single source of truth for the
# pin (ADR-0002): the Makefile derives it the same way.
_ssg_want="$(sed -n 's/^[[:space:]]*SSG_VERSION:[[:space:]]*"\([^"]*\)".*/\1/p' \
  .github/workflows/ci.yml | head -1)"
_ssg_have="$(ssg --version 2>/dev/null | awk '{print $2}' || true)"
if [ -z "${_ssg_have}" ]; then
  echo "error: ssg is not on PATH. Install it with: make bootstrap" >&2
  exit 1
fi
# SSG_VERSION=latest means track the newest release; there is nothing to
# assert against locally, so just record what built the site. A concrete
# version is asserted exactly.
if [ "${_ssg_want}" = "latest" ]; then
  echo "ssg ${_ssg_have} (tracking latest; mise may hold back a newer release: see above)"
  _ssg_want=""
fi
if [ -n "${_ssg_want}" ] && [ "${_ssg_have}" != "${_ssg_want}" ]; then
  echo "error: ssg ${_ssg_have:-not found} is on PATH but ${_ssg_want} is pinned." >&2
  echo "       which ssg -> $(command -v ssg 2>/dev/null || echo none)" >&2
  echo "       Fix with:  cargo install ssg --locked --version ${_ssg_want} --force" >&2
  echo "       If a mise shim shadows it, check \`mise ls\` and your global config." >&2
  exit 1
fi

# Start from an empty output tree. ssg writes INTO public/ rather than
# replacing it, so without this every build layered onto the last one and
# public/ became an archaeological record: 7,172 stale /tags/ pages from a
# superseded tag scheme (6,508 of them linking no articles, all titled
# "My SSG Site"), a 13,940-URL sitemap against production's 6,816, and a
# 32.5 MB search index against production's 806 KB. CI never saw it because
# a CI checkout is already empty, so `make verify` and `make serve` measured
# a tree neither CI nor production ever had. The SRI pass also re-stamped
# already-stamped links, emitting duplicate integrity="" attributes on half
# the tree. Cleaning here is what makes the build reproducible; the
# `reproducible` job in ci.yml builds twice and diffs to prove it stays so.
rm -rf public

# Create a temporary copy of the content directory to build from
rm -rf _posts_build
cp -R _posts _posts_build

# ssg's metadata-extraction pass scans EVERY *.md under the content dir for
# front matter. Translator/maintainer docs (e.g. _posts/<lang>/README.md) have
# none, which trips "Failed to extract metadata: No valid front matter found"
# on ssg >=0.0.44. Strip non-content markdown from the build copy (committed
# source is untouched).
find _posts_build -name 'README.md' -delete

# Retired locales (ADR-0015, amendment of 17 December 2026) keep their
# sources under _posts/<code>/ but are not built; the Worker answers 410.
python3 scripts/postbuild/drop_retired_locales.py --dir _posts_build

# Run homepage rotation and post-enrichment on the temporary directory
python3 scripts/postbuild/regen_slug_maps.py
python3 scripts/postbuild/regen_homepage.py --dir _posts_build
python3 scripts/postbuild/post_enrich.py --dir _posts_build
# About: leadership timeline and credentials from _data/profile.yml.
python3 scripts/generators/build_about_profile.py --dir _posts_build
# Rewrite the /tags/ cover page from _data/taxonomy.yml so the
# editorial pillar grid replaces the legacy monolithic anchor list.
# Lenient on missing taxonomy (WS3 commit 1 must have shipped first).
python3 scripts/generators/build_tags.py --dir _posts_build
# Backfill a permalink into any archive post that predates the convention.
# ssg >=0.0.45 derives the RSS channel <link> from permalink and aborts if
# it is missing; source stays untouched (build-copy only). See ADR-0002.
python3 scripts/postbuild/backfill_permalink.py --dir _posts_build
# Give every post a seo_title (a copy of title when it declares none): the
# layouts' <title> reads {{seo_title}}, so a post's shorter search title
# reaches the <title> element and not only og:title (plan F36).
python3 scripts/postbuild/backfill_seo_title.py --dir _posts_build
# Backfill news_publication_date from each post's own date. ssg's news-sitemap
# generator falls back to the CURRENT TIME when the field is blank, which
# stamps a build timestamp onto an article as its publication date (#433).
# Only 141 of 3,640 dated posts declare it; the rest each logged a parse
# warning every build. Build-copy only, and derived from the post's date, so
# it stays deterministic for the byte-identical rebuild gate.
python3 scripts/postbuild/backfill_news_date.py --dir _posts_build

# Compile the site from the temporary directory instead of _posts.
# No `-n/--new`: until ssg 0.0.62 it only set an unrendered site_name, but
# from 0.0.63 `--new NAME` scaffolds a fresh project and exits, so
# `-n=docs` built nothing into public/.
ssg --no-tag-pages -c=_posts_build -t=_layouts -o=public

# Clean up the temporary directory
rm -rf _posts_build

# Repair entity-escaped head metas + body enrich blocks that some local
# ssg builds emit (they render as visible raw-markup text). Head-bounded
# metas site-wide; body pass gated on the escaped enrich marker and
# skipping pre/code, so article content is never touched. Idempotent;
# a no-op on CI. Must run BEFORE the page generators fork the /articles
# shell and before postbuild's SRI/CSP passes.
python3 scripts/postbuild/fix_escaped_ssg_html.py

# Static Site Generator doesn't pick up theme-init.js as a managed asset; we ship it as-is.
cp -f _layouts/theme-init.js public/theme-init.js

# On-site search runtime (DX plan Phase 2, ADR-0010). Same hands-off pattern as
# theme-init.js: SSG doesn't manage these, so ship them verbatim to public/. Both
# are lazy-loaded on first Cmd/Ctrl-K (or on /search) by main.js, never on the
# initial LCP path, and are same-origin under script-src/style-src 'self', so
# they need no CSP change and no SRI attribute. postbuild minifies them in place.
cp -f _layouts/search.js public/search.js
cp -f _layouts/search.css public/search.css
# Interactive <index-scorecard> web component (progressive enhancement: see
# docs/adr/0001-index-scorecard-architecture.md). Stage the component + its
# pure scoring core into public/_csp/ *before* postbuild runs so the existing
# asset pipeline minifies them, computes their SRI digest, and the injection
# pass can stamp integrity="sha256-…" on the module <script>. script-src 'self'
# already permits same-origin modules; no CSP change is required.
if [[ -d assets/js/index-scorecard ]]; then
  mkdir -p public/_csp
  cp -f assets/js/index-scorecard/scoring.js public/_csp/scoring.js
  cp -f assets/js/index-scorecard/index-scorecard.js public/_csp/index-scorecard.js
fi

# Interactive <iso20022-simulator> web component for /iso20022-mcp/: same
# staging pattern as index-scorecard above: component + pure core + the baked
# MCP transcript data module land in public/_csp/ before postbuild so the
# asset pipeline minifies them and fix_sri stamps integrity on the module
# <script> the hub generator emits. The data module is real captured
# tools/call transcripts (see the file header for capture date + servers);
# the component performs no network calls, so no CSP change is required.
# Official "Listen on Apple Music" badge, downloaded from Apple's Marketing
# Tools toolbox. Apple's identity guidelines require the artwork be used
# unaltered, so it ships as a file and is referenced with <img> rather than
# inlined and restyled. Same staging pattern as the JS above: land it in
# public/_csp/ before postbuild so the asset pipeline handles it.
if [[ -f assets/img/listen-on-apple-music.svg ]]; then
  mkdir -p public/_csp
  cp -f assets/img/listen-on-apple-music.svg public/_csp/listen-on-apple-music.svg
fi

# Client logos at their display size (at most 176 px wide in the rail).
# The CDN originals are 80 to 547 KB each, about 1.5 MB for the six,
# for tiles a few KB covers. Same staging as above: public/_csp/ before
# postbuild, so the asset pipeline fingerprints them.
mkdir -p public/_csp
for img in assets/img/logo-*.webp assets/img/hero-portrait-*.webp; do
  [[ -f "${img}" ]] && cp -f "${img}" "public/_csp/$(basename "${img}")"
done
# Site icons: the SR monogram, served same-origin from the root.
for icon in favicon.ico apple-touch-icon.png icon-192.png icon-512.png; do
  [[ -f "assets/img/${icon}" ]] && cp -f "assets/img/${icon}" "public/${icon}"
done

if [[ -d assets/js/mcp-simulator ]]; then
  mkdir -p public/_csp
  cp -f assets/js/mcp-simulator/iso20022-simulator-core.js public/_csp/iso20022-simulator-core.js
  cp -f assets/js/mcp-simulator/iso20022-simulator-data.js public/_csp/iso20022-simulator-data.js
  cp -f assets/js/mcp-simulator/iso20022-simulator.js public/_csp/iso20022-simulator.js
fi

if [[ -f assets/js/vendor/web-vitals.js ]]; then
  mkdir -p public/_csp
  cp -f assets/js/vendor/web-vitals.js public/_csp/web-vitals.js
fi

# Mirror .well-known/ into the build output so the OpenPGP Web Key
# Directory (WKD) endpoint is served at
#   https://sebastienrousseau.com/.well-known/openpgpkey/hu/<hash>
# Researchers verify the disclosure key here per .github/SECURITY.md
# in the sebastienrousseau/dotfiles repo. Files are static; no
# post-processing applies.
if [[ -d .well-known ]]; then
  mkdir -p public/.well-known
  cp -R .well-known/. public/.well-known/
fi

# The homepage hero shows the GitHub profile's live clock from
# /api/clock/clock-<light|dark>.svg, which the lang-router Worker serves
# (workers/clock.js). Off the edge (local builds, CI's pa11y and
# Lighthouse) and when the Worker cannot reach the profile, the origin
# serves these stopped copies of the profile's everyday clock panels.
# Refresh them with `make clock-sync`.
mkdir -p public/api/clock
cp -f assets/clock/clock-light.svg assets/clock/clock-dark.svg public/api/clock/

# Mirror fonts/ (self-hosted Inter + Newsreader + JetBrains Mono variable
# WOFF2, latin + latin-ext subsets) into public/fonts/. Same hands-off
# pattern as .well-known: files are static, served as-is, immutable cache.
if [[ -d fonts ]]; then
  mkdir -p public/fonts
  cp -R fonts/. public/fonts/
fi

# Compile and copy all client-side lab demos under labs/ into public/labs/.
# If a directory contains Cargo.toml, it is built with wasm-pack and the WASM
# artifacts (and any web shell content) are staged. Otherwise, it is a pure
# JavaScript/HTML/CSS demo and copied directly.
if [[ -d labs ]]; then
  mkdir -p public/labs
  if [[ -f labs/README.md ]]; then
    cp labs/README.md public/labs/README.md
  fi
  for demo in labs/*/; do
    [[ -d "$demo" ]] || continue
    name=$(basename "$demo")
    if [[ -f "$demo/Cargo.toml" ]]; then
      if command -v wasm-pack >/dev/null 2>&1; then
        echo "wasm-pack[$name]: building"
        (cd "$demo" && wasm-pack build --target web --release 2>&1 | tail -3)
        mkdir -p "public/labs/$name"
        cp "$demo/pkg/${name//-/_}.js" "public/labs/$name/"
        cp "$demo/pkg/${name//-/_}_bg.wasm" "public/labs/$name/"
        if [[ -d "$demo/web" ]]; then
          cp -R "$demo/web/." "public/labs/$name/"
        fi
      else
        echo "warning: wasm-pack not found, skipping Rust compilation for $name"
        if [[ -d "$demo/web" ]]; then
          mkdir -p "public/labs/$name"
          cp -R "$demo/web/." "public/labs/$name/"
        fi
      fi
    else
      mkdir -p "public/labs/$name"
      cp -R "$demo/." "public/labs/$name/"
    fi
  done
fi

# Copy the fingerprinted service worker to its unfingerprinted alias.
#
# ONLY sw.js. A service worker's scope is bound to the path it is registered
# from, so it needs a stable URL: a fingerprinted worker would orphan its own
# registration on every deploy. main.js is registered from it at /sw.js, and
# every page's speculation-rules block excludes that exact path.
#
# The other three aliases this loop used to create (main.js, highlight.css,
# theme-init.js) were dead: postbuild rewrites every reference to the
# fingerprinted name via _FP_ASSET_MAP, and theme-init is inlined into the
# head outright. Measured on the built tree: /main.js, /highlight.css and
# /theme-init.js are referenced by 0 of 6,856 pages, while /sw.js is
# referenced by all of them. Shipping the unreferenced copies also cost them
# `cache-control: max-age=0, must-revalidate`, the opposite of the immutable
# caching the fingerprinted originals get. The comment here previously
# asserted all four were needed, which is what kept them alive.
for f in public/sw.*.js; do
  [[ -f "$f" ]] || continue
  base=$(basename "$f")
  short="${base%%.*}.${base##*.}"
  [[ "$short" == "$base" ]] && continue
  cp -f "$f" "public/$short"
done

# Point the service worker's precache list at the fingerprinted filenames.
#
# sw.js lists "/main.js" and "/highlight.css" by bare name, but asset
# fingerprinting emits main.<hash>.js / highlight.<hash>.css and the bare
# aliases are deliberately no longer written (see the note above: they were
# referenced by 0 of 6,856 pages). That measurement counted pages and missed
# sw.js, which is not HTML and so is never touched by postbuild's
# stamp_asset_fingerprints() rewrite.
#
# The consequence is not a cosmetic 404: cache.addAll() is atomic, so one
# missing entry rejects the whole batch and NOTHING is precached, including
# the offline page the worker exists to serve. The rejection is caught and
# discarded, so it fails silently.
#
# Resolve the real names here (they exist by now; ssg emitted them above) and
# fail the build if the rewritten list does not resolve on disk.
python3 - <<'SWFIX'
import pathlib, re, sys

pub = pathlib.Path("public")
subs = {}
for bare, pattern in (("main.js", "main.*.js"), ("highlight.css", "highlight.*.css")):
    hits = sorted(q.name for q in pub.glob(pattern) if q.name != bare)
    if len(hits) == 1:
        subs[bare] = hits[0]
    elif hits:
        sys.exit(f"sw precache: ambiguous fingerprint for {bare}: {hits}")

changed = 0
for sw in list(pub.glob("sw.*.js")) + [pub / "sw.js"]:
    if not sw.is_file():
        continue
    src = sw.read_text()
    out = src
    for bare, fp in subs.items():
        out = out.replace(f'"/{bare}"', f'"/{fp}"')
    if out != src:
        sw.write_text(out)
        changed += 1

sw = pub / "sw.js"
if sw.is_file():
    listed = re.search(r"PRECACHE\s*=\s*\[(.*?)\]", sw.read_text(), re.S)
    missing = [
        u for u in re.findall(r'"(/[^"]+)"', listed.group(1) if listed else "")
        if not (pub / u.lstrip("/")).exists() and not u.endswith("/")
    ]
    if missing:
        sys.exit(f"sw precache references files not in the build: {missing}")

print(f"    service worker  : precache repointed in {changed} file(s); all entries resolve")
SWFIX

# Rewrite syntect Base16 Ocean Dark inline styles to AAA-compliant values.
#
# The SSG bundles Base16 Ocean Dark as its syntect highlighter theme. The
# theme's token palette does not all clear 7:1 contrast against its own
# background (#2b303b). pa11y under WCAG2AAA flags multiple tokens: the
# comment colour (#65737e on #2b303b = 2.71:1) is the worst, the red error
# colour (#bf616a) sits at 3.62:1, and tokens like #8fa1b3 / #b48ead /
# #d08770 land in the 4-5:1 band that still fails AAA.
#
# A CSS override against the inner <pre style="bg"> wrapper doesn't reach
# this page because the SSG does not link /highlight.css on syntect-only
# pages (the existing rules only target pre.highlight). The reliable fix
# is to rewrite the inline styles directly in the served HTML: swap the
# inner-pre bg to pure black (max contrast headroom), then brighten the
# two tokens that still fall short on black. The remaining Base16 tokens
# all clear 7:1 on #000 once the bg swap is in place.
python3 - <<'PY'
from pathlib import Path
import re

# Inline-style remap. Keys are the original Ocean Dark inline values that
# the SSG emits; values are AAA-passing replacements measured against a
# pure-black background.
REMAP = {
    "background-color:#2b303b": "background-color:#000000",
    # Tokens that still fail 7:1 on #000 get explicit replacements.
    "color:#65737e": "color:#aab8cc",  # comments, 2.71:1 → 9.78:1 on #000
    "color:#bf616a": "color:#ff8a93",  # red errors, 6.27:1 on #000 → 9.40:1
}
# Match either `style="...background-color:#2b303b..."` (the inner-pre wrapper)
# or `style="color:#XXXXXX"` (per-token spans). Restrict to syntect outputs
# by anchoring the bg-color value as a sentinel for the rest of the file.
SENTINEL = re.compile(r'style="background-color:#2b303b')

touched = 0
total_subs = 0
root = Path("public")
for html in root.rglob("*.html"):
    text = html.read_text(encoding="utf-8")
    if not SENTINEL.search(text):
        continue
    new = text
    subs = 0
    for src, dst in REMAP.items():
        n = new.count(src)
        if n:
            new = new.replace(src, dst)
            subs += n
    if subs:
        html.write_text(new, encoding="utf-8")
        touched += 1
        total_subs += subs
print(f"syntect-aaa-recolor: {touched} html files, {total_subs} inline-style substitutions")
PY

# Authority Playbook surfaces: fetch externally verifiable metrics first
# (graceful fallback if any single fetch errors) so the case-study templates
# can render aggregate numbers from the same source the homepage does.
python3 scripts/seo_and_audit/fetch_metrics.py
# Outcome-led case studies: reads `_data/proof/case-studies/*.yml` and
# forks the FT-tier `/articles/index.html` shell as template skeleton.
python3 scripts/generators/build_case_studies.py
# Speaking page: reads `_data/proof/speaking.md` (markdown-driven) and forks
# the `/articles/index.html` shell + translate_chrome for every active locale,
# like build_case_studies. Runs BEFORE build_translations so its locale forks
# land in the same pass and enter postbuild's SRI / CSP / sitemap passes.
python3 scripts/generators/build_speaking.py
python3 scripts/generators/build_iso20022_mcp.py
SKIP_PILLAR_SECTIONS=1 python3 scripts/generators/build_topics.py
# Per-tag landing pages: reads the ssg-emitted /tags/index.html as
# template skeleton + the canonical taxonomy, and writes
# /tags/<slug>/index.html per landing-eligible canonical (>=3 posts).
# Locale forks land in a follow-up WS3 commit.
python3 scripts/generators/build_tag_landings.py
# Paged article listings: /articles/page/N/ + locale forks. Must run
# after ssg has produced /articles/index.html (used as template
# skeleton) and before build_translations (so the locale variants the
# generator emits don't get clobbered).
python3 scripts/generators/build_listings.py
# Static oEmbed JSON per article (build-time, zero-Worker pattern).
# Notion / Discord / Slack / WordPress / Atlassian use this for the
# rich link card when readers paste-share a sebastienrousseau.com URL.
python3 scripts/generators/build_oembed.py
python3 scripts/generators/build_translations/__main__.py
# Remove locale forks of the whitepaper landing page. The
# `2026-banking-architecture-whitepaper` post declares `hreflang: "en"`, so it
# is served EN-only; the locale copies ssg emits carry chrome the
# (non-dated-aware) Python localiser skips, leaving unlocalised English that
# trips test_lang_no_leakage / test_jsonld_localized. Dropping them keeps the
# page EN-only as its front matter declares. See
# docs/operations/ci-flake-triage.md §4.
#
# NB: this previously read "has no locale translation sources". That was
# wrong: 27 are committed under _posts/<lang>/. They are deliberately not
# published because the front matter says EN-only, which is a different
# statement from them not existing. Under the pinned ssg nothing links to the
# deleted URLs, so there is no broken link; newer ssg emits locale tag pages
# that do link to them (27 broken). Tracked in #431.
for _wp in public/*/2026-banking-architecture-whitepaper; do
  [ -d "$_wp" ] && [ "$_wp" != "public/2026-banking-architecture-whitepaper" ] && rm -rf "$_wp"
done
# ssg's root search-index.json indexes the locale pages too (41 MiB, every
# locale twice under "Search all languages"); keep English only. Each
# locale's own shard was just written by build_translations.
python3 scripts/postbuild/scope_root_search_index.py
python3 scripts/generators/build_topics.py
# Per-locale search UI microcopy (search-ui.json) for the client-side search
# runtime: projected from _data/i18n/<lang>/strings.json (ADR-0010). Runs after
# build_translations so every public/<lang>/ directory exists.
python3 scripts/generators/build_search_ui.py
python3 scripts/generators/build_lang_feeds.py
python3 scripts/generators/build_lead_magnets.py
python3 scripts/generators/build_news_sitemap.py
# Authority hub page: /trust/ (provenance, licensing, governance, recognition).
# Reuses the /articles/ shell and, like build_changelog, runs AFTER
# build_translations so it lands only on the English tree, and BEFORE postbuild
# so the sitemap-augment pass adds it and its inline JSON-LD is CSP-hashed.
# (build_speaking moved earlier: it now forks all locales like build_case_studies.)
python3 scripts/generators/build_trust.py
# Changelog + "what's new" strip + build/deploy/uptime status (Phase 5).
# Runs AFTER build_translations so the homepage strip only lands on the
# English public/index.html (locale homepages are forked earlier and must
# not carry untranslated English entries), and BEFORE postbuild so the new
# /changelog/ + /status/ pages are picked up by the sitemap-augment pass and
# their inline JSON-LD is hashed into the per-page CSP. Deterministic:
# derives from committed dated-post front matter, no wall-clock time.
python3 scripts/generators/build_datasets.py
python3 scripts/generators/build_changelog.py
python3 scripts/generators/build_trackers.py
python3 scripts/generators/build_message_references.py
python3 scripts/generators/build_qsbs_spec.py
python3 scripts/generators/build_research_series.py
# Mark English left untranslated on locale pages as lang="en" (WCAG 3.1.2).
# ssg 0.0.69 no longer wraps every Markdown body in <div lang="en">, which
# also mislabelled translated bodies; this marks only the English parts. Runs
# after every generator that writes locale pages and before postbuild, so
# the later passes see the final HTML.
# Card images on translated pages take their article's translated alt text.
python3 scripts/postbuild/localise_banner_alts.py
python3 scripts/postbuild/mark_untranslated_english.py
python3 scripts/postbuild/postbuild.py
python3 scripts/postbuild/localise_banner_alts.py
python3 scripts/postbuild/sync_lab_chrome.py
python3 scripts/generators/build_agent_api.py
# RAG-ready corpus export: JSONL one-object-per-article + per-tag
# subsets. Consumed by Claude / ChatGPT / Perplexity / LangChain etc.
# Runs after postbuild so body_text reflects the final article HTML
# (table-card data-labels stamped, breadcrumb chrome injected, etc.).
python3 scripts/seo_and_audit/build_rag_corpus.py
# Rewrite the in-page language switcher so each .ap-lang-item link
# points to the localised URL of THIS page (per the page's own
# hreflang alternates), not just /<lang>/. Without this, clicking
# "🇫🇷 Français" while reading an article sends the user to the
# French homepage instead of the French translation of that article.
# Must run after build_translations.py + postbuild.py have finalised
# every page's hreflang head links.
# Delete the ~7,400 per-directory sitemap / news-sitemap copies ssg scatters
# through public/ (17 MB of the deploy artifact, full of malformed
# double-slash URLs). They are crawlable: /fr/news-sitemap.xml was served in
# production as one of these stale copies. Runs after every sitemap writer so
# the legitimate root + per-locale files survive. Idempotent.
python3 scripts/postbuild/prune_duplicate_sitemaps.py
python3 scripts/postbuild/fix_lang_switcher.py
# SEO recovery pass (v0.0.30): noindex + hreflang removal for the locales
# outside _data/seo/locale-indexing.json, sitemap pruning, unique titles and
# descriptions, and real sitemap <lastmod> dates. Must run after
# fix_lang_switcher.py, which reads the hreflang links this strips, and
# after every sitemap writer. See scripts/postbuild/finalize_seo.py.
python3 scripts/postbuild/finalize_seo.py
python3 scripts/postbuild/og_cards.py
python3 scripts/postbuild/markdown_twins.py
python3 scripts/postbuild/check_language_purity.py
# Worker assets: lang registry + the old-URL -> new-URL 301 map derived from
# the meta-refresh stubs just built. Commit worker-assets/ when it changes;
# the lang-router Worker deploys it as its ASSETS binding.
python3 scripts/build_worker_assets.py
# Sigstore signing pass: no-op unless _data/sigstore/config.json exists
# (the cosign private key is machine-local, never in CI). Always mirror
# the *committed* bundles from sigstore-bundles/ into public/sigstore/
# first, so CI deploys ship the signatures even though CI has no key.
# Local builds with the key set will then overwrite each bundle with a
# fresh signature (and write it back to sigstore-bundles/) for any
# article whose HTML changed.
if [[ -d sigstore-bundles ]]; then
  mkdir -p public/sigstore
  cp -a sigstore-bundles/. public/sigstore/
fi
# Allow the signing pass to fail (e.g. wrong COSIGN_PASSWORD on this
# machine) without breaking the build: the committed bundles still ship.
python3 scripts/security/sigstore_sign.py || true
python3 scripts/build/write_manifest.py
python3 tests/validation/test_search_indexes.py
python3 tests/validation/test_search_ui_parity.py
python3 tests/validation/test_i18n_parity.py
python3 tests/validation/test_i18n_strings.py
python3 tests/validation/test_i18n_labels.py
python3 tests/validation/test_i18n_takeaway_labels.py
python3 tests/validation/test_i18n_render_data.py
python3 tests/validation/test_i18n_author.py
python3 tests/validation/test_i18n_playlists.py
python3 tests/validation/test_i18n_listings.py
python3 tests/validation/test_i18n_projects.py
python3 tests/validation/test_i18n_speaking.py
python3 tests/validation/test_i18n_cross_locale_script.py --strict
python3 tests/validation/test_hreflang_reciprocity.py
python3 tests/validation/test_jsonld_localized.py
python3 tests/validation/test_sitemap_completeness.py
python3 tests/validation/test_sitemap_indexable.py
python3 tests/validation/test_lang_no_leakage.py
python3 tests/validation/test_localised_titles.py
python3 tests/validation/test_body_translation.py --strict
python3 tests/validation/test_rtl_safe.py --strict
# Locale slug policy (ADR-0012): every locale localises its article slugs.
# Ratcheted: fails only when a locale goes backwards against the recorded
# baseline, and prints the remaining backlog every run.
python3 tests/validation/test_slug_policy.py --strict
python3 tests/validation/test_slug_derivable.py
python3 tests/validation/test_no_pipeline_artefacts.py
python3 tests/validation/test_url_integrity.py
# The two WCAG 2.2 criteria ssg classifies as "manual" are decidable by
# measurement here (2.5.7 has nothing to apply to; 3.2.6 is a footer link on
# every page). Gated so they cannot silently regress into being manual again.
python3 tests/validation/test_wcag_manual_criteria.py
python3 tests/validation/test_csp_strict.py
python3 tests/validation/test_sri_integrity.py
python3 tests/validation/test_shared_manifest.py
python3 tests/validation/test_retired_contact.py
python3 tests/validation/test_meta_description_clean.py
# No page carries <meta name="keywords"> (finalize_seo removes it; plan F19).
python3 tests/validation/test_no_meta_keywords.py
python3 tests/validation/test_canonical_consistency.py
python3 tests/validation/test_structured_data.py
# Author facts on every built page match _data/profile.yml.
python3 tests/validation/test_profile_built.py
python3 tests/validation/test_no_inline_js.py
python3 tests/validation/test_og_cards.py
python3 tests/validation/test_markdown_twins.py
python3 tests/validation/test_editorial_audit_sitemap.py
python3 tests/validation/test_indexed_locales_reviewed.py
python3 tests/validation/test_hub_template.py
python3 tests/validation/test_reader_view_and_seo.py
python3 tests/validation/test_gsc_bing_ahrefs_zero_issues.py
python3 tests/validation/test_verified_numbers.py
python3 tests/validation/test_build_manifest.py
python3 tests/validation/test_conversion_forms.py
python3 scripts/seo_and_audit/pageweight.py --sample 0 --p95-article-gzip-kb 45 --max-article-gzip-kb 60 --max-jsonld-blocks 1
python3 scripts/seo_and_audit/check_unique_titles.py
# Cloudflare Worker (edge Accept-Language router + security headers):
# pure-logic tests, no Cloudflare runtime required. 100% line/branch/
# function coverage is enforced via Node's built-in test coverage so the
# CSP and locale-routing decision tree stays exhaustively tested.
# Skip silently if node isn't on the path.
if command -v node >/dev/null 2>&1; then
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='workers/lang-router.js' \
    --test-coverage-include='workers/edge-routes.js' \
    --test-coverage-include='workers/crawl-redirects.js' \
    --test-coverage-include='workers/live-kpi.js' \
    --test-coverage-include='workers/clock.js' \
    --test-coverage-include='workers/locale.js' \
    --test-coverage-include='workers/retired-locales.js' \
    workers/test_lang_router.mjs workers/test_edge_routes.mjs \
    workers/test_edge_redirects.mjs \
    workers/test_crawl_redirects.mjs workers/test_live_kpi.mjs \
    workers/test_clock.mjs workers/test_locale_routing.mjs \
    workers/test_site_origin.mjs
  # ActivityPub sibling: same 100% line/branch/function coverage gate,
  # tested in isolation so the webfinger / actor / inbox / outbox decision
  # tree stays exhaustively covered as it grows past starter scope.
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='workers/activitypub.js' \
    workers/test_activitypub.mjs
  # MCP sibling: exposes the corpus over /mcp/v1/* as a read-only API.
  # Same exhaustive-coverage gate; hermetic (stubs globalThis.fetch for
  # manifest + JSONL). 100/100/100 mandatory because the route is the
  # discovery surface that AI clients hit.
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='workers/mcp.js' \
    workers/test_mcp.mjs
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='workers/events.js' \
    workers/test_events.mjs
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='assets/js/vendor/web-vitals.js' \
    tests/unit/web-vitals/web-vitals.test.mjs
  # index-scorecard scoring core: the single source of truth for the
  # self-assessment composite maths + URL-state codec, imported unchanged by
  # the browser component. Golden-file pinned + gated at 100/100/100 so the
  # number a reader shares can never silently drift.
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='assets/js/index-scorecard/scoring.js' \
    tests/unit/index-scorecard/scoring.test.mjs
  # iso20022-simulator core + baked capture data: the pure logic behind the
  # /iso20022-mcp/ interactive simulator, imported unchanged by the browser
  # component. Golden-file pinned + gated at 100/100/100 so neither the
  # captured transcripts nor their sentence-to-XML mappings can silently
  # drift from what the live servers actually returned.
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='assets/js/mcp-simulator/iso20022-simulator-core.js' \
    --test-coverage-include='assets/js/mcp-simulator/iso20022-simulator-data.js' \
    tests/unit/mcp-simulator/simulator-core.test.mjs
  node --test \
    --experimental-test-coverage \
    --test-coverage-lines=100 \
    --test-coverage-branches=100 \
    --test-coverage-functions=100 \
    --test-coverage-include='assets/js/mcp-explorer/mcp-explorer-core.js' \
    tests/unit/mcp-explorer/explorer-core.test.mjs
fi

# Deployment is the public/ Pages artifact uploaded by CI
# (.github/workflows/ci.yml): nothing is served from a git-tracked
# directory, so no local mirror step is needed.

if (( SERVE )); then
  exec python3 -m http.server 8000 --directory public --bind 127.0.0.1
fi
