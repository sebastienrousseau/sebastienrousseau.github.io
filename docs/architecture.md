# Architecture

> Last Updated: December 27, 2026 (counts derived in `project-docs/facts.json` and `public/build-manifest.json`)

This guide shows the build steps of the Static Site Generator site builder for the Sebastien Rousseau web site.

## Contents

This list shows the main topics in this guide.

- [Top-level flow](#top-level-flow)
- [The build pipeline](#the-build-pipeline)
- [`scripts/` inventory](#scripts-inventory)
- [`postbuild_lib/` modules](#postbuild_lib-modules)
- [Single-page postbuild orchestration](#single-page-postbuild-orchestration)
- [Pure-function discipline](#pure-function-discipline)
- [Edge layer (Cloudflare)](#edge-layer-cloudflare)

---

## Top-level flow

The main flow shows how source files move from the Git repository to the web edge.

```mermaid
%%{init: {'theme':'neutral'} }%%
flowchart TB
 subgraph Source["Source (Git, counts in project-docs/facts.json)"]
 EN[_posts/*.md<br/>dated English corpus]
 T[_posts/<lang>/*.md<br/>active locale translations]
 L[_layouts/*.html<br/>theme layouts]
 D[_data/i18n/<lang>/<br/>locale string & slug maps]
 REG[scripts/lib/_lang_registry.py<br/>active locale registry]
 end

 subgraph Build["Build (build.sh)"]
 SSG[Static Site Generator<br/>Rust binary]
 BT[build_topics.py]
 BR[build_translations.py]
 BF[build_lang_feeds.py]
 BA[build_agent_api.py]
 BL[build_lead_magnets.py]
 PB[postbuild.py<br/>HTML & SEO passes]
 end

 subgraph Gates["CI gates"]
 G[ruff · radon · pytest 100%<br/>JSON-LD validate<br/>i18n parity<br/>pa11y AAA · Lighthouse<br/>CSP strict-shape<br/>EN-leakage · Workers]
 end

 subgraph Output["Output"]
 P[public/<br/>build-manifest.json]
 DC[GH Pages<br/>artifact deploy]
 CF[Cloudflare CDN<br/>PQC TLS]
 WORK[Worker: lang-router<br/>cookie/?lang routing<br/>+ edge security headers]
 LABS[labs/ → /labs/<crate>/<br/>Rust → WASM, strict CSP]
 end

 Source --> SSG
 SSG --> BT --> BR --> BF --> BA --> BL --> PB
 REG --> BR
 REG --> BF
 REG --> BA
 PB --> Gates
 Gates --> P
 P -->|upload-pages-artifact| DC
 DC -->|deploy-pages| CF
 CF --> WORK
 ```

The build is a simple chain where each tool reads files and saves files, which makes it easy to run a single tool by hand to test it.

---

## The build pipeline

`build.sh` is the single source of truth for build order. It runs three
phases: listing-regen + enrichment on a throwaway `_posts_build` copy, the
`ssg` Rust compile, then a chain of post-compile generators and a per-page
postbuild pass over `public/`. The steps below are in execution order;
`tests/unit/test_architecture_doc_current.py` fails if a
`python3 scripts/...py` step is added to `build.sh` without an entry here.

### Phase A: pre-compile (operates on the `_posts_build` copy + `_data/`)

0. **`scripts/postbuild/drop_retired_locales.py`**: deletes `_posts_build/<code>/` for every language the registry marks `retired` (ADR-0015, amendment of 17 December 2026), so ssg never compiles them; their sources stay in `_posts/`. Refuses to run on `_posts` itself.
1. **`scripts/postbuild/regen_slug_maps.py`**: rewrites `_data/i18n/<lang>/slugs.json` from the actual `_posts/<lang>/*.md` filenames (idempotent; keeps EN↔locale slug pairs in sync).
2. **`scripts/postbuild/regen_homepage.py`**: rewrites the "From the desk" card grid in `index.md` from the most recent dated EN posts.
3. **`scripts/postbuild/post_enrich.py`**: injects article furniture (lead aside, related-posts, review date) into the build copy. Requires `--dir` (ADR-0003; never mutates committed source by default).
   Then **`scripts/generators/build_about_profile.py`** renders the About page's leadership timeline and credentials from `_data/profile.yml` into the build copy, at the `<!-- profile:about -->` marker. Requires `--dir`, like `post_enrich.py`.
4. **`scripts/generators/build_tags.py`**: builds the tag taxonomy and per-post tag badges/meta.
5. **`scripts/postbuild/backfill_permalink.py`**: backfills a `permalink:` into any build-copy post that lacks one (older locale archive posts), derived from the post's locale dir + slug. ssg ≥ 0.0.45 derives the RSS channel `<link>` from `permalink` and aborts without it; source stays untouched (ADR-0002).
6. **`scripts/postbuild/backfill_seo_title.py`**: copies `title:` to `seo_title:` in any build-copy post that has no `seo_title`. The layouts' `<title>` reads `{{seo_title}}`, so a hand-written short title wins and every other post keeps its headline; source stays untouched.
7. **`scripts/postbuild/backfill_news_date.py`**: backfills `news_publication_date:` into any build-copy post that lacks one, derived from the post's own `date:`. ssg's news-sitemap generator falls back to the *current time* when the field is blank, stamping a build timestamp onto an article as its publication date (#433); only 141 of 3,640 dated posts declared it. Deterministic by construction (a function of the post's date, never of the clock), so the byte-identical rebuild gate still holds. An unparseable date leaves the post as found; source stays untouched (ADR-0003).

The site chrome (header menu, announcement bar, footer columns and social row) is generated, not hand-edited: `scripts/generators/sync_site_chrome.py` writes it into every layout from the table in `scripts/lib/_site_nav.py`, and `tests/unit/test_site_nav.py` fails when a layout drifts. Run it with `--check` to see drift; after a stylesheet change, `design_system.apply` re-embeds `assets/css/design-system.css` in each layout.

### Phase B: `ssg` (Static Site Generator)

The Rust tool reads the `_posts_build` markdown and `_layouts/` and writes the English pages to `public/`, choosing each layout from the frontmatter. It externalises inline CSS/JS to `/_csp/<hash>` files with placeholder integrity hashes that postbuild later replaces with real SHA-256 values.

### Phase C: post-compile generators (operate on `public/`)

- **`scripts/postbuild/fix_escaped_ssg_html.py`**: repairs entity-escaped head metas and escaped enrich/lead body blobs that local ssg builds emit (renders as raw-markup prose otherwise). Head-bounded meta unescape with keep-first dedupe of the leaked meta names, plus whole-region unescape of each `&lt;div lang=`-marked blob, skipping `<pre>`/`<code>`. Runs first in Phase C so downstream generators fork a sane `/articles/` shell; idempotent and a no-op on CI, where ssg emits real tags.
- **`scripts/postbuild/repoint_sw_precache.py`**: repoints `/main.js` and `/highlight.css` inside `sw*.js` to their fingerprinted filenames and fails the build if any `PRECACHE` entry does not resolve on disk.
- **`scripts/postbuild/recolor_syntect_aaa.py`**: remaps syntect Base16 Ocean Dark inline code-block styles to WCAG 2.2 AAA-compliant contrast values on `#000000`.
5. **`scripts/seo_and_audit/fetch_metrics.py`**: fetches live crates.io download + GitHub star/fork totals into `_data/proof/metrics.json`.
6. **`scripts/generators/build_case_studies.py`**: renders the outcome-led case-study pages.
7. **`scripts/generators/build_topics.py`**: topic-cluster pillar pages and the topic hub from the `TOPICS` taxonomy (per-locale clones generated downstream).
8. **`scripts/generators/build_tag_landings.py`**: per-tag landing pages.
9. **`scripts/generators/build_listings.py`**: the `/articles/` index and related listing pages, scanned from `_posts/`.
10. **`scripts/generators/build_oembed.py`**: oEmbed JSON endpoints for each page.
11. **`scripts/generators/build_translations/__main__.py`**: the localised page tree for every active language in the registry: swaps body text, chrome, UI strings, hreflang, and search indexes.
- **`scripts/postbuild/scope_root_search_index.py`** - keeps only English pages in the root `search-index.json`, the English shard of the search runtime. ssg indexes the locale pages too, which made the file 41 MiB (over the 25 MiB Workers static-asset limit) and listed every locale twice under "Search all languages"; each locale's own shard, written by `build_translations`, already covers it. Runs right after `build_translations`; idempotent. `tests/validation/test_search_indexes.py` fails the build if a locale entry returns or the file passes 25 MiB.
12. **`scripts/generators/build_search_ui.py`**: per-locale `search-ui.json` UI microcopy for the client-side search runtime (ADR-0010), projected from `_data/i18n/<lang>/strings.json`.
- **`scripts/generators/build_speaking.py`**: renders the `/speaking/` authority hub (bios, outcome-framed talk topics, invite CTA) from `_data/proof/speaking.yml`, reusing the `/articles/` shell. English-only; runs after `build_translations`, before `postbuild`.
- **`scripts/generators/build_iso20022_mcp.py`**: renders the premium `/iso20022-mcp/` hub (the What-is-MCP explainer, the suite cards, quickstart FAQ, CTA) from an inline content dict, reusing the `/articles/` shell like `build_speaking`. English-only; runs after `build_speaking`.
- **`scripts/generators/build_trust.py`**: renders the `/trust/` enterprise-governance page (provenance, licensing, single-maintainer governance, recognition) from `_data/proof/recognition.yml` + platform provenance facts, reusing the `/articles/` shell. English-only; same slot as `build_speaking.py`.
- **`scripts/generators/build_changelog.py`**: generates the `/changelog` page (dated posts grouped by month), the homepage "what's new" strip, and a `/status` page + `status.json` build badge; deterministic (derived from committed post front-matter). No new JS/CSS; CSP-safe.
- **`scripts/generators/build_trackers.py`**: renders the ISO 20022 market-infrastructure tracker and payments PQC-readiness tracker (`/trackers/` and `/data/trackers/*.{csv,json}`) with `Dataset` JSON-LD and CSP-safe SVG charts.
- **`scripts/generators/build_message_references.py`**: renders the 11 plain-English ISO 20022 message reference guides (`/iso20022-references/`) from `_data/references/*.yml` behind a verbatim-boilerplate copyright gate.
- **`scripts/generators/build_qsbs_spec.py`**: publishes the Quantum-Safe Banking Scorecard v1.0 specification (`/spec/qsbs-1.0/` and `/spec/qsbs-1.0.schema.json`) and validates scoring parity against `scoring.js`.
- **`scripts/generators/build_research_series.py`**: renders the quarterly research series hubs (`/series/`) and `/media-kit/` derived from `_data/profile.yml`.
13. **`scripts/generators/build_lang_feeds.py`**: RSS, Atom, news-sitemap, and JSON feeds per language.
14. **`scripts/generators/build_agent_api.py`**: JSON endpoints exposing articles/topics for AI and search clients.
15. **`scripts/generators/build_lead_magnets.py`**: compiles source files into PDF resources (checklists, etc.).
16. **`scripts/generators/build_datasets.py`**: publishes the index and scorecard articles as machine-readable data. Each declares its index table in front-matter (`dataset_table`) rather than the table being inferred; the generator writes `public/data/<slug>.json` and `.csv` plus the `_data/datasets.json` manifest that the postbuild `Dataset` JSON-LD pass reads. Runs before `postbuild.py`.
17. **`scripts/generators/build_news_sitemap.py`**: the Google News sitemap.

### Phase D: postbuild + finalisation

- **`scripts/postbuild/localise_banner_alts.py`**: gives article-card images on translated pages the `banner_alt` of the translation (matched by the English `banner_alt`, or by the card's link to a translated article). Runs just before `mark_untranslated_english.py`; idempotent.
- **`scripts/postbuild/mark_untranslated_english.py`**: gives `lang="en"` to English left untranslated in `<main>` of translated pages (WCAG 3.1.2): any text node of three or more words that appears verbatim on an English page. Runs after every locale generator and before `postbuild.py`; idempotent.
17. **`scripts/postbuild/postbuild.py`**: the per-page optimisation pass: real SRI hashes, per-page CSP JSON-LD hashes, structured data, og/twitter tags, image width/height stamping, asset fingerprinting, breadcrumbs, and the rest of the page furniture.
- **`scripts/postbuild/sync_lab_chrome.py`** - copies the rendered site header, footer, shared stylesheets and fingerprinted scripts from the built homepage into the standalone labs, so their navigation cannot drift from the site. Each lab keeps its own restrictive CSP and script. Runs right after `postbuild.py`, which fingerprints the assets it copies; idempotent, and it fails the build if a lab output or a chrome region is missing.
18. **`scripts/seo_and_audit/build_rag_corpus.py`**: the RAG/LLM corpus (`feed.jsonl`, per-tag JSONL, MCP resources).
19. **`scripts/postbuild/prune_duplicate_sitemaps.py`**: deletes the per-directory `sitemap.xml` / `news-sitemap.xml` copies ssg writes into every output directory (which carried malformed double-slash URLs and stale copies such as `/fr/news-sitemap.xml`). Keeps the root sitemap, the root news sitemap, and the per-locale news sitemaps `build_lang_feeds.py` writes deliberately. Runs after every sitemap writer; idempotent.
20. **`scripts/postbuild/fix_lang_switcher.py`**: rewrites the language-switcher hrefs to per-locale targets.
21. **`scripts/postbuild/finalize_seo.py`** - the last SEO pass: `noindex` and hreflang removal for the locales outside `_data/seo/locale-indexing.json` (`postbuild_lib/locale_indexing.py`), sitemap pruning, unique titles and descriptions among indexable pages (`postbuild_lib/unique_meta.py`), real sitemap `<lastmod>` dates (`postbuild_lib/sitemap_lastmod.py`), and the sitemap index (`postbuild_lib/sitemap_index.py`): `/sitemap.xml` becomes a `<sitemapindex>` listing one child per indexed language and content type (`/sitemaps/en-articles.xml`, `/sitemaps/en-pages.xml`, `/sitemaps/fr-articles.xml`, `/sitemaps/fr-pages.xml`) and the news sitemaps, each with the newest `<lastmod>` of its child. Runs after `fix_lang_switcher.py`, which reads the hreflang links it strips; idempotent.
- **`scripts/postbuild/og_cards.py`**: generates deterministic 1200x630 PNG social cards under `/_og/` and sets `og:image*` and `twitter:image` metadata on indexable pages.
- **`scripts/postbuild/markdown_twins.py`**: writes clean `index.md` Markdown twins beside indexable English pages, injects `<link rel="alternate" type="text/markdown">`, and indexes twins in `public/llms.txt`.
- **`scripts/postbuild/check_language_purity.py`**: fails the build when any indexable non-English page carries unexempted verbatim English leaks or English month names in localised dates.
22. **`scripts/build_worker_assets.py`** - writes `worker-assets/lang-registry.json` and `worker-assets/redirects.json` (every meta-refresh stub, old path to final path) for the lang-router Worker's `ASSETS` binding. The Worker serves the committed copy, so CI runs `scripts/seo_and_audit/check_redirect_map.py` after the build: the map regenerated from `public/` must match git `HEAD`, every target must render, no source may be a live page, there are no chains or loops, and every kept-locale entry in `_data/redirects/articles.json` is mapped or listed with its reason in `_data/redirects/map-exemptions.json`. The hourly `deploy-drift` workflow runs `scripts/seo_and_audit/check_live_redirects.py`, which samples 20 map entries on the live site and asserts each answers one 301; run it by hand after a Worker deploy.
23. **`scripts/security/sigstore_sign.py`**: signs dated articles with Sigstore (best-effort; skipped when no signing config is present).
24. **`scripts/build/write_manifest.py`**: writes `public/build-manifest.json` recording commit SHA, `ssg` version, dependency lock hash, `SOURCE_DATE_EPOCH`, per-locale page counts, and total files/bytes.

After these, `build.sh` runs the validation gate (`tests/validation/`) under `set -euo pipefail`, so any CSP/hreflang/i18n/RTL/sitemap/JSON-LD failure fails the build.

The gate ends with **`scripts/seo_and_audit/pageweight.py`** (enforcing the 45 KiB gzipped HTML+CSS article budget and single JSON-LD `@graph` block) and **`scripts/seo_and_audit/check_unique_titles.py`**: within each locale, no two indexable pages (self-canonical, not `noindex`, not a redirect stub, outside `/labs/`) may share a `<title>` or a meta description.

---

## `scripts/` inventory

This list cataloges the Python files that manage translations, feeds, and test gates.

| Group | Modules |
|---|---|
| **Build stages** | `build_topics.py`, `build_translations/`, `build_lang_feeds.py`, `build_agent_api.py`, `build_lead_magnets.py`, `build_trackers.py`, `build_message_references.py`, `build_qsbs_spec.py`, `build_research_series.py`, `postbuild.py` |
| **Postbuild library** | `postbuild_lib/` modular package (`article_furniture.py`, `github_stats.py`, `output.py`, `schemas.py`, `seo.py`, `pageweight_opt.py`, `locale_indexing.py`, `thin_listings.py`, `corrections_and_trust.py`, and companion passes) |
| **Single source of truth** | `_lang_registry.py` (active locale matrix), `project-docs/facts.json` (derived counts), `build_topics.py` (topic taxonomy), `gen_projects.py` (projects portfolio source) |
| **In-repo CI gates** | `tests/validation/` suite (count derived in `project-docs/facts.json`: CSP, SRI, hreflang, i18n parity, language purity, JSON-LD, RTL, search indexes, sitemaps, OG cards, Markdown twins, verified numbers, conversion forms, build manifest) |
| **One-shot generators** | `gen_articles.py`, `gen_projects.py`, `gen_layouts.py`, `fetch_github_stats.py`, `fix_cdn_urls.py`, `topic_link.py`, `postbuild.py:scrub_localhost_urls()`, `sigstore_sign.py` |
| **External validators** | `validate_jsonld.py`, `audit_links.py`, `quality_scorecard.py`, `pageweight.py`, `check_unique_titles.py` |

---

## `postbuild_lib/` modules

The library files handle details like metadata tags, statistics, and page markup.

```mermaid
%%{init: {'theme':'neutral'} }%%
flowchart LR
 PB["postbuild.py"]
 PB --> AF[article_furniture<br/>tag badges,<br/>meta bar, author<br/>card, prev/next]
 PB --> GH[github_stats<br/>repo star/fork<br/>pills injection]
 PB --> OUT[output<br/>llms.txt,<br/>sitemap splice,<br/>XML feed fix]
 PB --> SC[schemas<br/>SoftwareSourceCode,<br/>FAQPage, Dataset]
 PB --> SEO[seo<br/>og:image, HowTo,<br/>about/mentions,<br/>image w/h]
 ```

| Module | Coverage | Responsibility |
|---|---:|---|
| `article_furniture.py` | 100% | Tag badges, article meta bar, anchor links + ToC, citations graph, sources list, prev/next nav, hreflang, sigstore attestation, mermaid blocks. |
| `github_stats.py` | 100% | Inject star/fork/license/last-commit pills onto project cards. |
| `output.py` | 100% | `llms.txt`, `llms-full.txt`, sitemap splice, RSS/Atom/news-sitemap URL repair, JSON Feed write, robots.txt. |
| `schemas.py` | 100% | SoftwareSourceCode JSON-LD on /projects/; FAQPage, Dataset and article identity. |
| `seo.py` | 100% | `og:image` repair, HowTo schema, `about`/`mentions` Wikidata cross-links, image w/h stamping, `og:url`/`og:locale`/`og:site_name` completion, word count injection. |
| `pageweight_opt.py`, `locale_indexing.py`, `thin_listings.py`, `corrections_and_trust.py`, and companion passes | 100% | JSON-LD `@graph` merge, dated-article CSS splitting, indexability gating, thin-listing `noindex`, editorial corrections, trust footer, and duplicate-form deduplication. |

The main script uses these modules to enhance the pages.

---

## Single-page postbuild orchestration

The page optimization steps run in a set order to keep the security hashes valid.

```mermaid
%%{init: {'theme':'neutral'} }%%
sequenceDiagram
 autonumber
 participant FS as "public/<page>"
 participant PB as postbuild.py
 participant SEO as seo
 participant SC as schemas
 participant AF as article_furniture
 participant GH as github_stats
 participant CSP as inject_jsonld_hashes

 FS->>PB: Read original HTML
 PB->>PB: scrub_localhost_urls
 PB->>PB: stamp_asset_fingerprints
 PB->>PB: fix_sri (real sha256)
 PB->>SEO: inject_itemlist
 PB->>SC: inject_tech_article
 PB->>SC: inject_software_source_code
 PB->>SEO: fix_social_image
 PB->>SEO: inject_og_completeness
 PB->>SEO: stamp_image_dimensions
 PB->>SEO: inject_howto
 PB->>SEO: inject_word_count
 PB->>SEO: inject_about
 PB->>AF: inject_article_furniture (tag badges, meta bar)
 PB->>AF: inject_sigstore_attestation
 PB->>AF: inject_anchor_links_and_toc
 PB->>AF: inject_citations
 PB->>AF: inject_sources_list
 PB->>AF: inject_mermaid
 PB->>AF: inject_nav_active
 PB->>AF: inject_prev_next_nav
 PB->>AF: inject_hreflang
 PB->>AF: inject_speculation_rules
 PB->>GH: inject_github_stats
 PB->>AF: hoist_body_link_stylesheets
 PB->>CSP: inject_jsonld_hashes (final)
 FS->>PB: Patched HTML written
 ```

The final step computes security hashes of the script blocks for the security header, which means any later changes to the page will block the scripts from running.

---

## Pure-function discipline

The build tools run as pure functions that do not share state or modify global values, which means each function reads a page and writes the output directly to a file.

---

## Edge layer (Cloudflare)

The edge layer uses a Cloudflare Worker to route visitors and set security headers quickly. The platform supports post-quantum certificate options that browsers display.

```mermaid
%%{init: {'theme':'neutral'} }%%
flowchart LR
 REQ[Browser request] --> CF
 subgraph CF["Cloudflare edge"]
 PQ[PQC TLS<br/>X25519MLKEM768]
 WORK[lang-router Worker<br/>routing + security headers<br/>~50ms]
 CACHE[CDN cache]
 end
 CF --> PAGES[GitHub Pages<br/>docs/]
 PAGES --> CACHE
 ```

The edge router is the single source of truth for language routing and security headers, and it sets headers based on paths and runs tests to ensure the rules remain stable.

Two more edge duties live in `workers/edge-routes.js`. HTML page navigations are fetched with `cf.cacheEverything` and cached at the edge for 600 s (200 responses only; every other status is never stored), matching GitHub Pages' own `max-age=600` so no purge-on-deploy step is needed. Renamed URLs listed in `worker-assets/redirects.json` (the old locale slugs from ADR-0012) get one 301 to their final URL before origin is touched; the meta-refresh stub pages remain in the build as a fallback.

---

## WASM labs

We compile Rust projects to WebAssembly to provide interactive tools on the site. Each project lives in its own folder and builds a package for the labs page.
The build tool copies these files automatically during compilation. The lab pages run with a strict security policy to execute code safely, and you can add a new lab page by adding a project folder to the demos directory.
