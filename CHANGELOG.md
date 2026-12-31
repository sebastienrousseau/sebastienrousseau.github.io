<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Changelog

All notable changes to this repository (schema, build pipeline, security, accessibility, and crawler-facing surface) are recorded here.

This site follows [Semantic Versioning](https://semver.org/) in a `0.0.x` series (incrementing strictly by `0.0.1` from `v0.0.1`) for the **build pipeline + schema graph**; content (articles, translations) lands continuously between tags and is not versioned here. Editorial revision history per article lives in each post's `last_reviewed` frontmatter field.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [Unreleased]

## [0.0.98] - 2026-12-31

### Added

- **A new article in all 5 active locales (`en`, `fr`, `de`, `es`, `ja`)**: *MCP Security: Protocol Design Raises Attack Success Rates*, on Maloyan and Namiot (`arXiv:2601.17549`) measuring protocol-level attack amplification across 847 scenarios with PROTOAMP and evaluating the ATTESTMCP extension.

### Fixed

- **CI tool locks pin `ws` and `js-yaml` past high-severity DoS advisories** (`.github/ci-tools/{visual,pa11y,lighthouse}`): updated overrides to `ws` `^8.23.4` / `^7.5.16` (GHSA-rx28-c24h-x234, GHSA-w7p6-25gg-jppr, GHSA-8862-65x6-997w, GHSA-25qv-j4h4-x525) and `js-yaml` `^4.3.3` / `^3.15.3` (GHSA-2xrw-5p2q-h55j) with zero added packages.

## [0.0.97] - 2026-12-30

### Changed

- **The implementation plan covers the move off GitHub Pages** (`docs/IMPLEMENTATION-PLAN.md`): 96 of the 98 project sites are served by Cloudflare. `generator-avionic` and `mini-functions` stay on Pages.

### Fixed

- **Versions 0.0.93 to 0.0.96 have their own changelog sections** (`CHANGELOG.md`): they were merged under one "Unreleased" heading, so none was tagged or released and the daily release check failed on 30 December.

## [0.0.96] - 2026-12-29

### Fixed

- **A project page is found however its address is spelled** (`workers/project-site.js`): Cloudflare redirects a path that is not in its own spelling, such as `%21` for the `!` in a Rust macro's page, where GitHub Pages served the page. The Worker now asks for its spelling itself. This held back `libmake` and `nalufx`.

## [0.0.95] - 2026-12-29

### Fixed

- **A project's first move to Cloudflare no longer fails on a slow start** (`scripts/build/project_sites.py`): a new address takes a minute or two to exist at every Cloudflare location, and the comparison took its 404s for missing files, so none of the first 93 previews passed. A file that does not match is now asked for again for up to two minutes.

## [0.0.94] - 2026-12-29

### Changed

- **93 more project sites move from GitHub Pages to Cloudflare** (`workers/project-sites.json`, `scripts/build/project_sites.py`): after the first three went live with every file matching, every project that can still build its site is listed. Builds from a project's own version tags now count as well as those from its default branch, because two projects publish their manual that way; a pull request or a fork still never does. No address changes, and each site moves only after its build matches what is live. `generator-avionic` and `mini-functions` stay on Pages, because an archived repository cannot build.

### Fixed

- **Search, menus and the Pumkin Raid game work again on project sites** (`workers/project-site.js`, `scripts/build/project_sites.py`): the site's security policy also covered project sites, so it refused the inline scripts their documentation tools write and the game's WebAssembly. Each page may now run exactly the scripts in its own build, listed by SHA-256, and WebAssembly runs only for a project that ships some. The policy of every other page is unchanged, and so is a project page's when its list is missing. The game's 45 MiB WebAssembly file is over Cloudflare's limit for one file, so it is stored and sent compressed.

## [0.0.93] - 2026-12-29

### Added

- **Project sites can leave GitHub Pages** (`.github/workflows/project-sites.yml`, `workers/project-site.js`, `scripts/build/project_sites.py`): 98 project documentation sites under this domain are still served by GitHub Pages, which keeps it from being switched off. Each now gets its own Cloudflare Worker, fed from the build its repository already makes, starting with `acmt001-mcp`, `agtmls` and `bankstatementparser-loader-bacs`. A site moves only after every file matches what is live, no address changes, and a failed switch gives the address back to Pages. Decision and trade-offs: ADR-0018.

### Changed

- **Lighthouse and the visual checks run in parallel parts** (`.github/workflows/ci.yml`): each took about 8 minutes side by side after the build, which set the pace of every deploy. Each is now three jobs of about three minutes. Every page, run, script and threshold is kept: `scripts/seo_and_audit/lighthouse_shard.py` only divides the URLs of `lighthouserc.json`, and `tests/unit/test_ci_shards.py` fails if a page or tool is left out. The two required check names are unchanged and fail, not skip, when a part does not pass.

## [0.0.92] - 2026-12-28

### Fixed

- **A Medium draft can no longer be recorded as published** (`scripts/editorial/medium_syndicate.py`): `record` now looks for the story in the Medium feed of its publication before writing `_data/medium/publications.json`, and refuses a draft, a story in another publication, or an unreadable feed. On 28 December story `b7307bb6d578` was recorded while it held only a title, so the article linked to a page nobody could open. A story scheduled with `--live-from` for a later day is still accepted, because the build holds its link back until then.
- **The hourly drift check waits for a deploy in flight (#630)** (`scripts/seo_and_audit/check_live_content.py`): between a merge and its deploy, the live homepage is correctly behind `main`'s posts. The check now asks whether `main`'s own run is unfinished before it calls a missing article stale. An article the live index already lists must still be on the homepage, and any failure to find out keeps the check strict.

### Changed

- **Faster unit-test step in CI (#628)**: `tests/unit/test_builder_main_smoke.py` gives its 22 builder tests one private copy of the build tree and restores what each test changed, where every test used to copy and delete about 11,500 files; the module went from 109 s to 35 s on the same machine. Coverage now uses Python's `sys.monitoring` tracer (`core = "sysmon"`), which recorded the same coverage over the full suite with 20 % less CPU. No test, threshold or gate was removed or lowered.

## [0.0.91] - 2026-12-28

### Added

- **The 28 December article on Medium**: published in Banking On Quantum as *Post-Quantum Handshake Recovery: What a 20-Line Check Fixes* (story `b7307bb6d578`), recorded in `_data/medium/publications.json` with its canonical link back to this site.
- **A new article in all 5 active locales (`en`, `fr`, `de`, `es`, `ja`)**: *Post-Quantum Handshake Recovery: What a 20-Line Check Fixes*, on Alfarajat et al. (`arXiv:2612.37141`) measuring TLS 1.3 gateway failover from ML-KEM to HQC, departed-client checks, and prepared secrets.

## [0.0.90] - 2026-12-28

### Added

- **Translation-error issue template (C8)**: added `.github/ISSUE_TEMPLATE/translation_error.md` alongside `content_correction.md` so readers can report mistranslations, untranslated English fragments, and broken localised links directly.
- **Paired human and developer CTA DOM gate (C12)**: extended `tests/validation/test_conversion_forms.py` (with unit tests in `tests/unit/test_conversion_forms.py`) to inspect the site-level `<footer>` across every non-redirect page outside `labs/` and error pages, verifying both a human CTA (contact link) and a developer CTA (GitHub, ISO 20022 MCP, projects, or `build-manifest.json` link) alongside email-form hygiene.
- **2027 footer rollover tooling and fintech monetisation playbook**: added `scripts/dev/roll_footer_year.py` (100% unit-tested in `tests/unit/test_roll_footer_year.py`) to deterministically roll `copyright:` frontmatter and locale footer/feed strings from 2026 to 2027 across ASCII and Bengali numerals, and added `docs/fintech-monetization-playbook.md` (£0 Rust SSG + Medium + Kit execution playbook with UK FCA compliance disclaimer).

### Changed

- **Strict 60-character `<title>` bound across all indexed pages (C11)**: tightened `TITLE_MAX` from 70 to 60 in `scripts/seo_and_audit/check_unique_titles.py`, `scripts/editorial/preflight_article.py`, `tests/validation/test_gsc_bing_ahrefs_zero_issues.py`, `scripts/generators/build_trackers.py`, `scripts/generators/build_message_references.py`, `scripts/generators/build_qsbs_spec.py`, and `scripts/generators/build_translations/_pages.py`, and shortened `seo_title` / page titles across 121 indexed English and French pages so all 471 indexable pages render `<title>` within 15 to 60 characters.
- **Implementation Plan parity**: refreshed `docs/IMPLEMENTATION-PLAN.md` to Plan 8 (`2026-12-28`, `v0.0.89` / `feat/v0.0.90`), replacing all remaining Plan 5 (`v0.0.86`) middle-section references.

## [0.0.89] - 2026-12-27

### Added

- **Zero inline Python in `build.sh` (C3)**: extracted the service-worker precache fingerprint rewriter (`scripts/postbuild/repoint_sw_precache.py`) and syntect WCAG 2.2 AAA recolor pass (`scripts/postbuild/recolor_syntect_aaa.py`) into standalone, 100%-covered Python modules, guarded against regression by `test_build_sh_has_no_inline_python`.
- **Live edge, CI-duration, and conversion-form gates**: added `scripts/seo_and_audit/check_edge_probes.py` (`POST /mcp` `initialize`, `pref-lang=fr` redirect, Worker SHA), `scripts/seo_and_audit/check_ci_duration.py` (25-minute default-branch CI budget), `tests/validation/test_conversion_forms.py`, and `postbuild_lib.html_passes.strip_duplicate_footer_newsletter`.
- **Operational alarm automation and submission/audit packages**: added `check_alarms.py --emit-issue` across scheduled workflows (`deploy-drift`, `cert-expiry`, `release-drift`, `lighthouse`, `search-weekly`, `link-audit`), weekly `events_report.py` execution in `search-weekly.yml`, `spec/finos-qsbs-submission.md` (FINOS WG contribution package), and human accessibility/navigation audit protocols (`docs/audits/screen-reader-protocol.md`, `docs/audits/nav-tree-test-protocol.md`).

### Fixed

- **Full-corpus pageweight, live CrUX, freshness gates, and documentation parity**: `build.sh` audits all 143 dated English articles via `pageweight.py --sample 0 --p95-article-gzip-kb 45 --max-article-gzip-kb 60 --max-jsonld-blocks 1`; `verify_deploy.py --crux` is wired into `ci.yml` and `workers.yml`; `content_audit.py` ingests `search-weekly.csv` 28-day Search Console impressions directly into `_data/editorial/audit-2026-12.yml` (143/143 decided); `test_verified_numbers.py` enforces live 40-day AI panel age and `articles_signed` parity (`143`); `test_wcag_manual_criteria.py` enforces 90-day screen-reader audit freshness; `README.md`, `ROADMAP.md`, `GOVERNANCE.md`, `docs/architecture.md`, `docs/WEBSITE-RUNBOOK.md`, `Makefile`, `quality_scorecard.py`, and `docs/IMPLEMENTATION-PLAN.md` (Plan 7) are synced to `project-docs/facts.json` and gated against literal drift.

## [0.0.88] - 2026-12-27

### Added

- **A new article in all 5 active locales (`en`, `fr`, `de`, `es`, `ja`)**: *Payment Consent Can Go Stale Before a Payment Commits*, on the FRESCO study (`arXiv:2612.35541`) of four ways to recheck evidence before a payment is written.
- **The 27 December article on Medium**: published in Banking On AI as *Payment Consent Can Go Stale Before a Payment Commits* (story `295344df3940`, canonical link to the article here) and recorded in `_data/medium/publications.json`.
- **The three 24 December articles on Medium**: *ISO 20022 Is Only the Start: Blockchain Emulation vs Failure Detection* in Banking On AI (story `175bbf630026`), and *Digital Money's Quantum Weak Point: Three Studies, Three Answers* (`a01f435dd078`) and *Quantum-Safe Banking Is a Plumbing Problem, Not an Algorithm Choice* (`66306daf8594`) in Banking On Quantum. Each canonical link points to the article here, and all three are recorded in `_data/medium/publications.json`.
- **The 3 December article recorded as on Medium**: published in Banking On AI as *Nobody Owns Agent Security: Inside a 9,720-Cell MCP Tool-Poisoning Measurement* (story `64d3d2f9af67`).

### Fixed

- **The live check no longer trips the site's own rate limit** (`scripts/seo_and_audit/verify_deploy.py`): it pauses 0.25 seconds between pages, and on HTTP 429 waits as long as `Retry-After` asks (at most 30 seconds a time, 120 in all) and asks for the refused page again. A page that stays refused still fails the job. The `workers` job had failed on HTTP 429 alone after two merges on 27 December.
- **Translations keep their hand-written summary** (`scripts/generators/build_translations/_article.py`): the generator discarded every translated lead and rebuilt one from the description and the first H2s, whatever the source said. It now publishes a lead marked `<!-- lead-start: manual -->` as written, with its article links in the page's own language, as `post_enrich.py` already does in English. Unmarked leads are still generated.
- **Hand-written summaries restored on the May to December 2026 articles**: the ones written by hand now carry that marker in English, French, German, Spanish and Japanese. Leads made of the article's own headings stay generated. Code terms in them use `<code>`, because Markdown backticks are not rendered inside an HTML block, and four June leads move to the `post-lead` markup.
- **Three English summaries recovered**: the treasury automation, JevAct and NIST IR 8547 articles (17 to 19 November) get back the hand-written leads that were overwritten before publication.
- **Medium export keeps diagrams and summaries readable** (`scripts/editorial/medium_syndicate.py`): node labels holding brackets, line breaks or entities now resolve instead of leaking node IDs such as `ISO -> CBPR`, edge text and sequence diagrams are exported, the lead becomes a TL;DR paragraph with a Key takeaways list instead of one block, and the subtitle is no longer printed twice.
- **Banner alt text on the quantum-safe banking article**: it described an engineer at two monitors, but the photo shows a person beside a whiteboard. Corrected in all 5 locales and on the homepage and articles cards.
- **Deterministic CI `rustc` `1.101.0` pin for byte-identical WASM rebuilds (`ADR-0002`)**: `.github/workflows/ci.yml`, `link-audit.yml`, `pr-translation-summary.yml`, and `release.yml` now pin `RUST_TOOLCHAIN: "1.101.0"` explicitly on `dtolnay/rust-toolchain` (and key Cargo caches on `rust-${RUST_TOOLCHAIN}`), eliminating mid-run `rustc` version skew (`1.100.1` vs `1.101.0`) between `Build` and `Reproducible build` when compiling `labs/hsh-demo/hsh_demo_bg.wasm`, guarded by `tests/unit/test_ssg_pin_single_source.py`.
- **Race-free `Release drift` workflow sequencing**: `.github/workflows/release-drift.yml` now runs via `workflow_run` after `Release / Site artefacts` completes instead of firing simultaneously on `release: [published, edited]` (where `GITHUB_TOKEN` checksum edits never re-triggered the check after the 6 release assets finished uploading).

## [0.0.87] - 2026-12-24

### Added

- **Zero-local-compile article preflight, `< 1s` isolated preview, and Medium syndication pipeline**: `scripts/editorial/preflight_article.py` runs a 14-point `< 2s` source-only validation across English and the 4 active non-English locales (`fr`, `de`, `es`, `ja`, verifying cadence consolidation, voice/structure/Mermaid diagrams, snippet bounds and corpus-wide uniqueness, Reader View linear contract, `ADR-0012` slug derivation, French language purity, and Homepage Slot #1 promotion), `scripts/dev/preview_article.py` (`make preview-post`) compiles an isolated 1-article + homepage preview via `ssg 0.0.77` in `< 1s` without mutating `public/`, `scripts/editorial/medium_syndicate.py` exports Medium-ready Markdown (converting Mermaid diagrams into structured callouts) and records 12-hex Medium story IDs for single-PR syndication, and `scripts/editorial/publish-fast.sh` (`make publish-fast`) orchestrates source-only metadata sync (`slugs.json`, `articles.md`, `facts.json`) in seconds.
- **Content-only PR Fast Lane in CI (`scripts/dev/classify_ci_scope.py`)**: content-only pull requests keep all 19 required GitHub branch-protection check names green while executing full `./build.sh` validation gates, delta `pa11y`, and multi-viewport (`320, 768, 1440, 3840px`) visual/Reader-View checks scoped directly to the changed articles across all 5 active locales, cutting content-PR CI wall time to ~5-6 minutes while preserving full code/coverage/rebuild sweeps on `main` and code PRs.
- **Three multi-source research reviews across all 5 active locales (`en`, `fr`, `de`, `es`, `ja`)**: published *ISO 20022 Payment Infrastructure: Blockchain Emulation and Failure Detection Compared*, *Post-Quantum Exposure in Digital Money: Where Three Sources Stand*, and *Quantum-Safe Banking: Where Three Sources Stand on Migration, Latency and Agility* with Reader View lead blocks, localized Mermaid architecture diagrams, and verified primary-source citations.

### Changed

- **Post-deploy origin verification ordering, dynamic homepage visual baseline stability, and `ssg-themes` `v0.0.6` pin**: `.github/workflows/ci.yml` pins `THEME_SHA` to `ssg-themes.github.io` `v0.0.6` (`b025ea3e`) and runs `Verify the deployed origin` after `Deploy sebastienrousseau-site` in `site-worker` so `status.json` and `build-manifest.json` are verified against the newly deployed Worker assets, `.github/ci-tools/visual/visual.mjs` normalizes dynamic `.feat-latest-grid .newsroom-card` text slots during `shoot` only so daily homepage card rotation never causes false-positive `home.png` / `home_390.png` height diffs, and `docs/seo-runbook.md` + `docs/WEBSITE-RUNBOOK.md` record the completed 2026-12-23 Google Search Console, Bing, Cloudflare, and Ahrefs post-release baselines.

## [0.0.86] - 2026-12-22

### Added

- **Lean 4 formal UI and Golden Ratio verification, Category Bento directory, and Reader View (`#618`)**: `.github/ci-tools/lean/DesignSystemProofs.lean` and `verify_lean_ui.mjs` prove the 4px Fibonacci-Golden lattice (`S_n = 4 * F_{n+2}`), Cassini area defect (`+-16 px^2`), modular `sqrt(phi)` type scale, WCAG 2.2 AAA luminance inequalities, and 1,625 live DOM witnesses (`0` `sorry`), `tag_landing_render.py` and `design-system.css` upgrade `/categories/<pillar>/` and `/tags/` into a 3-column Golden Ratio Bento directory with full-card touch targets, and `reader_view.py` promotes narrative `.post-lead` and `.author-card` blocks inside `<article class="report-article">` to `<section>` elements (`#618`).

- **Edge Worker CI deploy, version provenance, and MCP Streamable HTTP (`POST /mcp`)**: `.github/workflows/workers.yml` deploys `workers/lang-router.js` via `npx wrangler@4.173.1` with `GIT_SHA` and `X-Worker-Version` (`ADR-0016`), and `workers/mcp.js` serves sessionless MCP JSON-RPC 2.0 Streamable HTTP (`initialize`, `ping`, `resources/list`, `resources/read`, `tools/list`, `tools/call`) alongside `.well-known/mcp/server.json` at 100 % line, branch, and function coverage.
- **ISO 20022 MCP Tool Schema Explorer, Compliance Pack, and AAA terminal identity**: `/iso20022-mcp/tools.json` indexes all 87 tools across the 9 servers with a client-side progressive-enhancement explorer (`mcp-explorer-core.js` at 100 % coverage) on `/iso20022-mcp-reference/`, `/iso20022-mcp/compliance-pack.pdf` and `.json` provide a pure-Python risk-officer pack and PQC key-dates table on `/iso20022-mcp/`, and `mcp-suite.css` holds >= 7.98:1 light and >= 8.99:1 dark contrast.
- **Open-data trackers, 11 ISO 20022 message references, QSBS v1.0 specification, research series, and media kit**: `build_trackers.py` renders 21-row ISO 20022 market-infrastructure and payments PQC-readiness trackers (`/trackers/` and `/data/trackers/*.{csv,json}`), `build_message_references.py` emits 11 plain-English ISO 20022 message references (`/iso20022-references/`) behind a copyright gate, `build_qsbs_spec.py` publishes `spec/qsbs-1.0.md` and `spec/qsbs-1.0.schema.json` (`/spec/qsbs-1.0/`) targeting FINOS, and `build_research_series.py` renders `/series/` and `/media-kit/`.
- **Pillar hub template, corrections log, verified numbers, OG social cards, and Markdown twins**: `pillar_hub_sections.py` standardizes the four pillar hubs (`test_hub_template.py`), `_data/corrections.yml` renders at `/editorial/#corrections` with a localised `.ap-trust-footer`, `/trust/` links `/data/metrics-sources.json`, `_data/proof/vitals.json`, and `_data/proof/ai-panel.csv` (`test_verified_numbers.py`), `og_cards.py` generates pure-Python 1200x630 PNG social cards under `/_og/` (`test_og_cards.py`), and `markdown_twins.py` emits `index.md` twins linked in `<head>` and `llms.txt` (`test_markdown_twins.py`).
- **Build manifest, mobile Lighthouse CI, scorecard gate, alarms, facts, and Plan v5**: `write_manifest.py` emits `public/build-manifest.json` attested by `attest-build-provenance`, `lighthouserc.mobile.json` adds mobile Lighthouse CI budgets, `quality_scorecard.py` gates CI with per-locale internal-link reach, `check_alarms.py`, `render_docs_facts.py`, `check_cadence.py`, `check_language_purity.py`, `content_audit.py`, `medium_canonicals.py`, and `check_plan.py` enforce repository invariants at 100 % unit-test coverage, and `docs/IMPLEMENTATION-PLAN.md` is updated to Plan v5.

### Changed

- **Hash-strict `script-src` without `'unsafe-inline'` (`ADR-0017`)**: `postbuild_transforms.py` serves `theme-init` as a fingerprinted external script, `tests/validation/test_no_inline_js.py` proves zero inline executable JS or event handlers across `public/`, and `workers/lang-router.js` removes `'unsafe-inline'` from `script-src`.
- **Article page weight under 45 KiB gzipped and single-rebuild reproducibility**: `pageweight_opt.py` merges JSON-LD into one `@graph` block and splits dated-article stylesheets (~38.8 KiB gzipped HTML+CSS, gated by `pageweight.py`), `regen_homepage.py` and `_layouts/index.html` cap homepage `<main>` at <= 7 sections with "Get in touch" as primary CTA, `verify-release-versions.sh` enforces `--max-untagged-hours 24`, and CI's `reproducible` job reuses `build-output` for a single deterministic rebuild.

## [0.0.85] - 2026-12-18

### Changed

- **Titles fit in 70 characters and descriptions in 70 to 160** on every indexed English and French page (plan F36): the title element now reads `seo_title` (`backfill_seo_title.py` copies `title` when a post has none), the French builder does the same, and 202 titles and 223 descriptions were rewritten by hand in front matter and `_data/i18n/fr/`. `check_unique_titles.py` now fails the build on any title over 70 characters or description outside 70 to 160, the site-name suffix included.
- **One article entity per article** (plan F54): every dated article declared itself twice (BlogPosting plus TechArticle or ScholarlyArticle, and NewsArticle on fresh posts). Only the BlogPosting remains, with `@id` `<canonical>#article`; a translation links to the English article with `translationOfWork`, and the English article lists its translations in the indexed locales with `workTranslation`. `validate_jsonld.py` fails a page with two article entities.
- **No page carries `<meta name="keywords">`** (plan F19): Google ignores it, and the home page's still named "blockchain technology". `finalize_seo` removes the tag ssg writes from front matter, the ISO 20022 MCP page and the French pages stop writing their own, and `tests/validation/test_no_meta_keywords.py` fails the build if one returns. Front-matter `keywords` still drive tags, topics, feeds and JSON-LD.
- **Skeletonic Core v0.0.16**: `assets/css/skeletonic-core.min.css` is now the released `css/core/skeletonic.min.css`, byte for byte, in place of the copy taken from the unmerged pull request. `design_system.core_css()` inlines it as released, without a second `@layer skeletonic` wrapper, refuses a file that is not a release build, and keeps it on one line so its `rtl-safe-ignore` annotation covers it.
- **French titles use the terms readers search for**: "prompt engineering" and "open source", and the 2024 prompt engineering article uses "prompt engineering" throughout.
- **Wrangler 4.173.1** deploys the site Worker (from 4.168.0), the newest release past the 7-day npm release-age cooldown.
- **CodeQL**: nine alerts that v0.0.84 reopened are cleared (anchored regexes, a renamed shared constant), and `article_furniture.py` imports its i18n helpers from `postbuild_lib._i18n` again.

## [0.0.84] - 2026-12-17

### Added

- **An /insights/ hub in every indexed and preview language** (`_posts/insights.md`; `/fr/analyses/`, `/de/analysen/`, `/es/analisis/`, `/ja/insaito/`): one page that leads to articles, research, case studies and talks, with sections for the two checklists (`#checklists`) and the newsletter signup (`#newsletter`). Existing URLs are unchanged (ADR-0015).
- **An announcement bar** on every page: "New: Explore the ISO 20022 MCP server" links to `/iso20022-mcp/`, translated in every locale.
- **A glossary link** on the ISO 20022 MCP docs page and the Topics hub, in every language.

- **A culture pillar** (`_data/taxonomy.yml`, `_data/i18n/*/listings.json`): arts and culture articles, such as the UK acid jazz renewal, get their own topic hub instead of sitting under an unrelated pillar. Its label is translated in every locale.
- **A Reader View gate** (`.github/ci-tools/visual/reader-view.mjs`, CI): Mozilla Readability 0.6.0 (pinned) runs on 18 pages in English, French, Arabic and Japanese. Each page must count as readerable (except the contact and search tools), keep its visible H1, start with it on profile pages, and keep at least 75 % of its main text.
- **A sitemap index** (`scripts/postbuild/postbuild_lib/sitemap_index.py`): `/sitemap.xml` keeps its URL but becomes a `<sitemapindex>` listing one child per indexed language and content type (`/sitemaps/en-articles.xml`, `/sitemaps/en-pages.xml`, `/sitemaps/fr-articles.xml`, `/sitemaps/fr-pages.xml`) and the news sitemaps, each with the newest `<lastmod>` of its child. The children hold exactly the 399 URLs of the old flat sitemap, every `<url>` block byte for byte. Noindex locales stay out, as before. The lastmod, prune and redirect-purge passes, the sitemap gates, `validate_jsonld.py`, the Pages-shadowing alarm and the visual CI tools follow the index into its children.
- **A language-purity test** (`tests/unit/test_i18n_language_purity.py`): flags locale strings that are in another language. It found 182 values in sv, cs, th, id and uk; all are corrected.
- **A translation reviewer** (`scripts/editorial/review_translations.py`): compares each translated article with its English source (figures, ISO 20022 message ids, sources, links, headings, tables, code, leftover English, front matter, length). French, German, Spanish and Japanese all pass 139 of 139 articles.
- **DeepL retranslation** (`scripts/editorial/retranslate.py`): only prose reaches DeepL; code, URLs and Markdown become placeholders. It keeps a character budget, uses the French glossary, and reads its key from the keyring without logging it.
- **A Mermaid diagram for every new article** (`WEBSITE-STANDARD.md` section 4): `check_voice.py` fails a draft without one, and `test_article_diagrams.py` fails the build on any locale of an article dated 2026-12-17 or later without one.
- **An em dash gate** (`tests/unit/test_no_em_dashes.py`, `scripts/editorial/strip_em_dashes.py`): fails on any U+2014 or U+2015 in a tracked file or in the built site. The strip tool replaces each dash by reading its context.
- **A featured white paper on /insights/**: the hub opens with a photo card for the EPAA white paper, as /suite/ does, in all five languages.

### Changed

- **The header menu has four sections**: Topics, Insights, Open source and About, plus "Get in touch". Topics lists the seven pillars, Playlists and All topics; Insights lists Articles, Research, Case studies, Talks, Checklists and Newsletter; Open source features the ISO 20022 MCP server with its Docs and API, then Payments, Post-quantum, Developer platform, Trust and All projects; About lists Biography, Glossary and Contact. One table (`scripts/lib/_site_nav.py`) drives the menu, the footer and the translations (`_data/i18n/<lang>/nav.json`); `scripts/generators/sync_site_chrome.py` writes it into all 12 layouts and a test fails on drift. The French, German, Spanish and Japanese menus link to the locale's own pages, pillar pages included.
- **The footer mirrors the menu** in four columns, with a social row (X, LinkedIn, Medium, YouTube, RSS) above the unchanged legal row.
- **Breadcrumbs follow the menu**: Home > Insights > Research, Home > Insights > Articles > title, Home > Topics > pillar, Home > Open source > Payments, Home > About > Glossary. The JSON-LD `BreadcrumbList` carries the section level in the page's language, with the section pointing at the locale hub, and the visible trail is drawn from it on every page three or more levels deep. Pages that carried two lists, or a wrong one (Trust under Articles, pillars under a "Tags Index"), now carry one.
- **The header marks the current page**: its own link has `aria-current="page"` and the entries above it `aria-current="true"`. The old pass looked for `/x/index.html` links after they had become `/x/`, so it marked nothing.

- **/projects/ is a shelf of product cards**: each area and category is a horizontally scrolling row of cards, with logo or image on top, title, summary and a "Learn more" link, under a two-part heading. Previous and next buttons appear only when a row overflows, and each row is a named, keyboard-scrollable region. The hero is left-aligned, and its headline, rotating words and buttons are translated in all 34 locales.
- **/projects/ has a page title that matches its headline**: "Open Source for Banks: ISO 20022 & Post-Quantum Libraries", translated in every locale. The old title, "Innovative and Creative Solutions Built with Open Source", matched neither the headline nor any product keyword.
- **Every middle column is as wide as the header**: article bodies, summaries, tables, forms and the newsletter form span the header's content width on every page, with no narrower reading measure. `column-width.mjs` checks 15 pages at 5 widths, and the design-system gate's prose rule now requires both header edges.
- **The home page reads correctly in Reader View**: the hero is inside `<main>` and opens it with the H1, and the audience selector is marked as complementary. Readability keeps 86 % to 87 % of the home page text in English, French and Arabic.
- **Home page copy is translated in every locale** (`_data/i18n/*/home_patches.json`): the headline, credentials, captions, video labels, publication blurbs and sidebar no longer fall back to English.
- **Five languages, thirty retired** (ADR-0015): English, French, German, Spanish and Japanese stay. Every URL under the thirty retired prefixes answers `410 Gone` with `X-Robots-Tag: noindex`. English and French are indexed; German, Spanish and Japanese stay `noindex` until a native reader has checked them.
- **/library/ moves to /topics/** with a 301 in every language; `check_url_freeze.py` reports a pure slug swap as a notice, not a URL move.
- **French is reviewed end to end**: 12 articles retranslated and 8 fixed by hand, then every static page (contact form restored, terms, about, accessibility, suite and tags retranslated) and the chrome around them.
- **German, Spanish and Japanese pass the review**: 11, 12 and 44 articles retranslated, plus hand fixes; the crossed 2026-06-20 and 2026-06-25 slug pairs are uncrossed with no URL change.
- **No em dash anywhere**: 3,800 files and every page of the built site, in every language, including the Japanese horizontal bar. Sigstore bundles keep theirs, because their signed format requires it.
- **Research PDFs say they are in English** on every locale page, and the proof-rail date is written in the page's language.

### Fixed

- **Home bands no longer scroll sideways**: the full-width bands were sized with `100vw`, which includes a classic scrollbar, so they overflowed by half its width on desktop browsers. They now use `100cqw` from the root container.
- **The latest-stories rail stays in the column at 3840 px**: its end padding came from the viewport, so on very wide screens it exceeded the column and the rail spread past the header's right edge. The padding is now the column width minus one card.
- **Topic hub spacing is on the 4 px grid**: the fluid paddings of the topic hub resolved to fractional pixels.
- **The design-system gate checks the current home markup**: its intro, frame and heading rules selected a class the home layout no longer has, so they had stopped running.
- **`make coverage` no longer rewrites committed source** (`tests/validation/coverage-build.sh`): it ran `gen_layouts`, `gen_articles` and `gen_papers` against the working tree, and they replaced `_layouts/`, `_posts/articles.md` and the home page's publication cards with their own stale templates (an e-mail form sent by GET, among others). They now run only inside the unit suite's disposable clone, and the script fails if any tracked file outside `public/` changes during the run. It also reads the coverage config from `pyproject.toml`: the `.coveragerc` it wrote shadowed it, dropped the `__main__` exclusion and reported 59 false misses.
- **Mermaid diagrams render under the strict CSP** in light and dark, with no black shapes or clipped labels, and diagram pages no longer widen `style-src`.
- **Every redirect page is `noindex`**, including the `/fr/<english-slug>/` stubs.
- **The case-study breadcrumb names Insights**, as the menu does.
- **Dependencies**: `semver` is pinned past GHSA-rfgr-cjwv-66j6 (ReDoS) in the Lighthouse tooling, and two CodeQL findings are cleared.

## [0.0.83] - 2026-12-12

### Fixed

- **Version references agree with the releases** (`pyproject.toml`, `CITATION.cff`, `docs/releases/`): both files stayed at 0.0.76 while 0.0.77 to 0.0.82 shipped, and those versions had no release page, so `verify-release-versions.sh` in the daily release-drift check failed. Both now name 0.0.83, and `docs/releases/` has a page for 0.0.77 to 0.0.83, taken from each published release's highlights.

## [0.0.82] - 2026-12-12

### Changed

- **English is the only indexed locale again** (`_data/seo/locale-indexing.json`, ADR-0015 amendment of 12 December 2026, decision D28 A): the twelve locales indexed since 25 November go back to `noindex, follow`, out of the sitemaps and the hreflang clusters. Every translation stays published. In the 28 days to 8 December they had 123 impressions and 1 click, against 264 and 4 for English. A translated page will be indexed one at a time, once a person has reviewed it.

### Fixed

- **Localised tag pages are `noindex`** (`postbuild_lib/thin_listings.py`): the thin-listing rule matched only `tags/` and `categories/`, so `/fr/etiquettes/<term>/` and every other locale's tag section stayed indexable. Each locale's tag slug now comes from its `slugs.json`.
- **A doubled locale path is one 301** (`workers/lang-router.js`): `/nl/th/<English slug>/` went to `/th/<English slug>/` and then to the Thai slug. It now resolves through the renamed-URL map in one hop.
- **No internal links end in `index.html`** (`article_furniture.py`, `sharing.py`, `navigation.py`): the article byline and author strap linked `/about/index.html`, and 38 older posts named their own `index.html` URL in the BreadcrumbList and the visible breadcrumb. Each is a second URL that Search Console files as "Alternate page with proper canonical tag". A build-output test now fails on any such link.

## [0.0.81] - 2026-12-12

### Fixed

- **Search alert ignores one-search swings** (`scripts/seo_and_audit/search_stats.py`): a kept locale now raises the weekly `search-alert` only when it fell 30 % or more from at least 20 impressions the week before (`MIN_PREVIOUS_IMPRESSIONS`). The first run with the Search Console key opened #589 for Italian (2 to 1) and Simplified Chinese (5 to 2). English, at 59 that week, still triggers it.
- **Medium story `aa9df79969d2` attached to its article**: it was recorded against the 2026-07-01 Agentic AI Index article but is the 2026-06-03 one, whose canonical it declares (`_data/medium/publications.json`). Found by reading the canonical on 87 of the 89 stories.

## [0.0.80] - 2026-12-10

### Added

- **The 9 December article on Medium**: published in Banking On AI as *Agentic Payments in Wholesale Banking: Delegate the Decision, Not Just the Payment* (story `d26a8918e322`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

## [0.0.79] - 2026-12-10

### Changed

- **CI runs the unit suite once, not three times** (`.github/workflows/ci.yml`): the build job ran all of `tests/unit/` before the build (postbuild_lib at 100 %), after it (postbuild_lib + build_translations at 100 %) and again for the whole-tree ratchet (scripts/ at 94 %), about 20 minutes each. It now runs once after `./build.sh` with coverage of `scripts/`, and two `coverage report` steps apply the same floors. The pre-build run skipped the smoke suites and was a subset of the post-build one. On the same 17 test files, `--cov=scripts` filtered to the two packages gives the same 5,396 statements, 571 missed and 41 files as the per-package flags. `DEVELOPMENT.md` and `docs/ci.md` show the commands.

### Fixed

- **css-what in the pa11y CI tool is 8.1.0** (`.github/ci-tools/pa11y/package.json`): pa11y-ci 4.1.1 pulls css-what 6.2.2 through cheerio 1.0.0 → cheerio-select 2.1.0 and css-select 5.2.2, which no cheerio release yet moves past. It is affected by GHSA-2xp8-p559-r942, GHSA-9j36-46c5-8qff and GHSA-4x64-245j-54h4 (moderate; Dependabot #56, #57, #58), fixed only in 8.1.0. An `overrides` entry pins `^8.1.0`; the lock is written with Node 22 / npm 10.9, as CI runs it. `npm audit` is clean in both CI tool trees, and pa11y-ci passes over the built home and 9 December pages, by `--config` and by `--sitemap` (the path that loads cheerio).

## [0.0.78] - 2026-12-10

### Added

- **The 9 December article**: *Agentic Payments in Wholesale Finance: Delegated Decisions, Not Automated Execution*, on the Deutsche Bank and Ant Digital Technologies white paper of 9 November 2026: an agentic payment is defined by delegated decision authority, not automated execution, independent controls decide whether an agent's proposal proceeds, and the paper's benefits are value hypotheses still to be tested. It ships with 34 translations and joins the Agentic AI in Banking topic cluster.

### Changed

- **Signing key for the CachyOS workstation** (`KEYS.asc`): commits and tags signed there (`SHA256:6ikFVl77+EMgfPWWJIlHX5RFh3JMONgPABu/dT6nir8`, rousseau-cachyos-geekom-a9) now verify against `KEYS.asc`; the file lists its fingerprint beside the original key's.
- **Theme pinned at ssg-themes cee0f05** (`THEME_SHA` in `ci.yml`, `_layouts/` from `make theme-sync`): the home hero clock is hidden on phones, where it held Largest Contentful Paint at 2.7 s and is now never fetched, and the story hero image carries `width`/`height` from `banner_width`/`banner_height`, so those must be pixels (see Fixed).
- **Dependencies (Dependabot #584, #585 and #586)**: cyclonedx-bom 9.0.2 and google-auth 2.63.3 in `requirements-dev.txt` and `requirements-dev.lock`; actions/setup-node 7.2.0 in every workflow; sha2 0.11.3 and blake3 1.8.9 in `labs/hsh-demo`.
- **No glob 7 in the CI tools** (`.github/ci-tools/lighthouse`, `.github/ci-tools/pa11y`): npm audit flagged GHSA-c6wh-w8c3-cv3g (glob 7 through `@lhci/cli`'s chrome-launcher 0.13 and rimraf 3, and through pa11y-ci's globby 6). Overrides move `@lhci/cli` to chrome-launcher 1.2.3 and pa11y-ci to globby 11.1.0, and both trees audit clean.

### Fixed

- **Slugs keep ł, ß and the Devanagari candra vowels** (`scripts/lib/_romanise.py`): NFKD has no decomposition for Polish ł/Ł or German ß, and the Hindi/Marathi table held the vowel signs ॉ ॅ ॊ but not the letters ऑ ऍ ऒ, so the deriver dropped all of them: "Płatności" became `atnosci`, "hasłami" `has-ami` and "ऑडिट" (audit) `dit`. They now romanise to l, ss and o/e/o. The 9 December Polish post is renamed to `platnosci-agentowe-…`. Seventeen published Polish slugs and two Hindi/Marathi ones keep their URLs (ADR-0015) and join `slug-derivable-frozen.json`; one frozen Polish slug now derives and leaves it. Tests in `tests/unit/test_romanise.py`.
- **Banner and image sizes are the images' own pixels**: 259 pages set `banner_width`/`banner_height` (and 49 of them `image_width`/`image_height`) to `100vw`/`100vh` or left them empty, which reached `og:image:width` as `100vw`. Another 1,731 carried pixel sizes of a different image, mostly `1425x571` or `1920x1280` on banners of about `2584x1597`, so social cards and the hero's reserved box had the wrong aspect ratio. Each now holds the size read from the banner file's own header.

## [0.0.77] - 2026-12-05

### Changed

- **Dependencies (Dependabot #576 and #577)**: the devcontainer's Node feature moves to major version 2 (still Node 22). In `labs/hsh-demo`, sha2 0.11 and argon2 0.6; argon2 0.6 removed `SaltString` and the two-argument `hash_password`, so `argon2id_phc` now lets argon2 make the salt from `getrandom` 0.4, which reaches the browser's `crypto.getRandomValues` through its `wasm_js` feature. `rand_core` and getrandom 0.2 are gone. New tests check the SHA-256 and BLAKE3 vectors and that each Argon2id hash is salted and verifies.
- **lang-router reads the site from the site Worker** (`workers/wrangler.toml` `[[services]]`): lang-router has a `SITE` service binding to `sebastienrousseau-site` and reads every page and asset from it instead of the GitHub Pages origin. Deployed with `wrangler deploy` on 4 December (version `5754f4ed`), replacing the dashboard paste of 26 November; pages, the locale not-found pages and the renamed-URL 301s answer as before. Cut-over and rollback steps are in `workers/site/README.md`.

### Fixed

- **Project sites under this domain answer again** (`useOrigin` in `workers/edge-routes.js`): since lang-router read the site from the `SITE` binding (4faf19ff), every path the site Worker does not hold answered 404, including the project sites GitHub Pages serves under this domain (`/pain001-lsp/`, `/pain001-loader-xlsx/api.html`, `/pain001/`, which redirects to pain001.com). A 404 from the site Worker for a GET or HEAD is now read again from GitHub Pages, redirects unfollowed, and the locale not-found page follows only a 404 from both. Writes keep the site Worker's answer (`workers/test_site_origin.mjs`).
- **A missing asset answers the site's not-found page** (`fetchAsset` in `workers/edge-routes.js`): a missing image, script or feed got GitHub Pages' generic 404 document, and through the site Worker would get an empty body. It now gets the not-found page in its locale, else English, with status 404, as a missing page does. A write to a missing path keeps the origin's 404.

## [0.0.76] - 2026-12-02

### Added

- **The 3 December article**: *Nobody Owns Agent Security: Inside a 9,720-Cell MCP Tool-Poisoning Measurement*, on a Dynatrace measurement (AISec '26) that ran 9,720 MCP tool-poisoning test cells across 12 agent frameworks and 18 models: 22.9% succeeded, no framework had a deliberate defence, and the model, not the framework, set the rate. It ships with 34 translations and joins the Agentic AI in Banking topic cluster. The VP ≠ VNP draft queued for 3 December moves to 14 December, the next free day.
- **Workers Logs for the edge Worker** (`workers/wrangler.toml` `[observability]`, `workers/locale.js`): one JSON line per redirect, 4xx, 5xx and exception (`{event, path, lang, status, ms, ray}`), never the IP address or user agent; a 200 page writes nothing. The line format is in `docs/operations/cloudflare-queries.md`. The error-rate alert is not set up yet: it needs a webhook secret.
- **Every lock is audited** (`scripts/security/audit-locks.sh`, in Static analysis): pip-audit on the runtime, dev and fuzz locks, npm audit at high on the three CI-tool locks, and cargo-audit on `labs/hsh-demo` where it is installed. CI used to audit `requirements.txt` and the npm locks only. A fixture lock pinning jinja2 2.10 makes the script fail (`tests/unit/test_audit_locks.py`, network test).
- **A site Worker can serve the pages** (`workers/site/`, `useOrigin()` in `workers/edge-routes.js`): `sebastienrousseau-site` is a Worker whose static assets are the built site, and lang-router reads every page from it through a `SITE` service binding when one exists, else from the GitHub Pages origin as before; removing the binding is the rollback. A `site-worker` job in `ci.yml` deploys the github-pages artifact after checking the Workers file limits, and is skipped until `CLOUDFLARE_API_TOKEN` is set. The cut-over steps are in `workers/site/README.md`.
- **Release notes carry a Checksums section** (`scripts/release/release_checksums.py`, a new `checksums` job in `release.yml`): the SHA-256 of every attached asset, between What's Changed and Full Changelog, as the release standard asks. The job downloads the assets, checks them against `SHA256SUMS` and replaces any earlier section, so a rerun leaves one. `check_releases.py` used to forbid the section; it now requires one, listing every asset, on each release that has assets.
- **Dependabot for every manifest**: the three CI-tool npm folders, `fuzz/`, `labs/hsh-demo` and the devcontainer join GitHub Actions and the root pip requirements; `tests/unit/test_dependabot_coverage.py` fails on a tracked manifest with no entry.

### Fixed

- **Locale redirects reach the translated page**: a reader with `pref-lang=fr` on `/about/` was sent to `/fr/about/`, a 404, because the Worker kept the English path. `scripts/build_worker_assets.py` now writes `worker-assets/slugs/<lang>.json` from each locale's `slugs.json`, the router redirects to `/fr/a-propos/`, and a page the locale does not have stays English instead of redirecting to a 404. Built-site tests check that every target exists and that every locale page of a live English page is mapped.
- **An exception in the Worker answers a logged 500** with the security headers, instead of Cloudflare's 1101 error page.
- **`pin-project-lite` 0.2.17 in `labs/hsh-demo` was yanked**: the lock moves to 0.2.19, found by the new lock audit.

### Changed

- **One check for request-derived locale values**: the `pref-lang` cookie and `?lang` both pass `sanitiseLang()` (a locale-code pattern and the active-locale registry) before reaching a `Location` or `Set-Cookie` header. The two earlier checks already rejected the hostile inputs tested; this puts them in one place.

## [0.0.75] - 2026-12-02

### Added

- **A daily check on the certificate readers are served** (`cert-expiry.yml`, `scripts/seo_and_audit/check_cert_expiry.py`): it connects to the apex and `www` as a browser does and fails when the certificate expires within 21 days. On 2 December the apex served GitHub Pages' certificate, expired since 7 November, for part of the afternoon while the records were DNS-only, and no check looked at it.
- **One plan in the repository**: `docs/IMPLEMENTATION-PLAN.md` is the plan in force, linked from the README and ROADMAP; the three plans of 15 October move to `docs/audits/` with a superseded banner, and a test keeps any other plan out of `docs/`.
- **A dated CHANGELOG section for every merged version**: the Unreleased entries since 0.0.44 are split into 0.0.45 to 0.0.74, one section per pull request, so each version can be tagged and released.

### Changed

- **The home page keywords and tags drop "blockchain technology"** and name payments and ISO 20022, which the site covers.

### Fixed

- **A page that moved at the origin redirects again**: the Worker's edge copy of a page was refreshed with a fetch that followed redirects, so when GitHub Pages started answering `/euxis/` with a 301 to `https://docs.euxis.co/`, the refresh stored the docs page under `/euxis/` and kept serving it; any other non-200 answer left the old copy in place too. Origin fetches now pass redirects through (`redirect: 'manual'`), and a redirect, 404 or 410 from the origin removes the copy, including one from an older build. A 5xx or network error still serves the copy (`workers/test_edge_redirects.mjs`)
- **The newsletter form no longer puts the e-mail address in a URL**: the form on the home page and in the footer of every page sent the address by GET to `/contact/`, so it landed in the URL, browser history and request logs, and nobody was subscribed until a second form was sent. It now posts to the Formspree form the ISO 20022 MCP hub already uses for newsletter sign-ups, and the privacy notice says so. A test fails on any form with an e-mail field that does not POST.

## [0.0.74] - 2026-12-02

### Added

- **The 2 December article on Medium**: published in Banking On AI as *Spot-Checking Cloud AI: Faster Proofs of Inference, Weaker Guarantees* (story `3e6edcffefc5`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

## [0.0.73] - 2026-12-02

### Added

- **The 2 December article**: *Spot-Checking Cloud AI: Faster Proofs of Inference, Weaker Guarantees*, on a sampling-based protocol that commits to a model's inference trace and spot-checks a few random paths, trading some soundness for proving times in milliseconds to catch a provider serving a different model from the one it advertised, with 34 translations. It joins the Generative AI & LLMs and AI Governance & Regulation topic clusters, and its tags gain "AI" so it reaches the homepage.

### Fixed

- **ws advisory in the CI tools (GHSA-37g9-w4hg-h9qr, high)**: ws before 7.5.14 and 8.23.0 can exhaust memory answering unbounded pings, and the npm audit gate failed on main. Overrides in the visual, pa11y and Lighthouse tool manifests now require ws 8.23.0 or later (and 7.5.14 or later where Lighthouse still uses ws 7), and the three lockfiles are regenerated with npm 10.

## [0.0.72] - 2026-12-01

### Added

- **The 1 December article on Medium**: published in Banking On AI as *948 Linux Privilege Escalations for $1.2M: What the AI Pipeline Cost* (story `6ed052711bba`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

## [0.0.71] - 2026-12-01

### Added

- **The 1 December article**: *948 Linux Privilege Escalations for $1.2M: What the AI Pipeline Cost*, on how OpenAI's pipeline turned 2,308 Linux kernel findings into 948 privilege escalation exploits for $1.2 million and why triage, not discovery, was the bottleneck, with 34 translations. It joins the Generative AI & LLMs and Operational Resilience & DORA topic clusters, and its tags gain "cybersecurity" so it reaches the homepage.

### Changed

- **Dependencies**: types-PyYAML 6.0.12.20261122 and google-auth 2.63.1 (Dependabot #567); github/codeql-action 4.39.5 and sigstore/cosign-installer 4.1.4, each pin checked against its release tag (Dependabot #568).

### Fixed

- **A dead PQShield source link**: `pqshield.com/pqc-transition-roadmaps-and-guidance/` returns 404, so the 14 May post-quantum migration article and its 29 translations now cite the Wayback Machine snapshot of 20 October 2026 (link audit issue #569).

## [0.0.70] - 2026-11-30

### Added

- **The 30 November article on Medium**: published in Banking On AI as *Treasury Is Going Corridor by Corridor, Not One Global Model* (story `5f2bd06300c8`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

## [0.0.69] - 2026-11-30

### Added

- **The 30 November article**: *Treasury Is Going Corridor by Corridor, Not One Global Model*, on the DBS and EY survey of 422 finance leaders in 11 markets and why treasury teams now judge liquidity, FX and banking needs corridor by corridor, with 34 translations. It joins the Treasury Automation and Wholesale Payments Rails topic clusters.

### Fixed

- **A passing unit-test run no longer leaves 1.4 GB behind**: the session fixture copies the working tree into pytest's temp directory, and pytest kept the last three runs, so each run left a 1.4 GB copy and parallel or repeated runs piled up 60 GB on one laptop. `tmp_path_retention_policy = "failed"` in `pyproject.toml` now removes the copy when every test passes and keeps it when one fails.

## [0.0.68] - 2026-11-29

### Added

- **Twelve October and November articles on Medium**: the 19 November NIST IR 8547 article is in Banking On Quantum (story `2386f44cb717`) and the 18 November JevAct article in Banking On AI (`295b1a02b925`). Ten more are scheduled in Banking On AI, one a day at 09:00 GMT from 30 November to 9 December: treasury automation (`2f2f7d906991`), the FCA and AI (`b34d36000c5a`), agentic AI and task exposure (`2857e358eaae`), modernisation (`40071e9f3893`), progression-free sets (`84366eece501`), physical AI and workforce governance (`a49b4a59031e`), LeRobot (`d92d2cb968af`), in-memory compute (`aa7fd800f1a1`), humanoid robotics (`9f97163d0db4`) and the machine learning textbook (`f4357ee78f58`). Each canonical link points to the article here, and all twelve are recorded in `_data/medium/publications.json`.
- **Scheduled Medium stories wait for their publish day**: a `publications.json` entry may carry `live_from` (YYYY-MM-DD), and `_medium.py` leaves it out of the "Also published in" line and the publication listings until the build date reaches it, because a scheduled story's URL does not resolve before Medium publishes it. The build date follows `SOURCE_DATE_EPOCH`, so reproducible builds still agree.

### Fixed

- **The progression-free sets banner has a true description**: its alt text described abstract geometric light structures, but the photo shows a white Pepper robot holding a tablet. The English article and its 34 translations now say so.

## [0.0.67] - 2026-11-29

### Added

- **The 29 November article on Medium**: published in Banking On AI as *From Vulnerability Lists to Exposure Management: UK Regulators on AI* (story `454788447f5d`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

## [0.0.66] - 2026-11-29

### Added

- **The 29 November article**: *From Vulnerability Lists to Exposure Management: UK Regulators on AI*, on what the PRA, FCA and Bank of England say AI changes about cyber resilience and why firms should move from vulnerability to exposure management, with 34 translations. It joins the AI Governance & Regulation and Operational Resilience & DORA topic clusters.

### Fixed

- **Heading ids stay unique when a suffix meets a natural slug**: on the Korean 21 November page one card title slugified to `ai-3` and a third `ai` title was suffixed to `ai-3` as well, so pa11y failed on a duplicate id. The anchor pass now records every id it emits and steps past any already on the page.

## [0.0.65] - 2026-11-29

### Changed

- **Re-dated draft**: *Supervising the Chain: Risk-Adjusted Autonomy for Agentic Banking* moved from 28 November to 8 December, the first free day in the queue, since the 28 November slot went to the AlphaProof Code article.

## [0.0.64] - 2026-11-28

### Added

- **The 28 November article on Medium**: published in Banking On AI as *Proving Signal Correct at the Machine-Code Level with AlphaProof Code* (story `bc31ca5d7bbf`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

## [0.0.63] - 2026-11-28

### Added

- **The 28 November article**: *Proving Signal Correct at the Machine-Code Level with AlphaProof Code*, on Google DeepMind's AlphaProof Code and its machine-checked Lean proofs for libsignal's compiled binary, with 34 translations. It joins the Post-Quantum Cryptography and Generative AI & LLMs topic clusters.

## [0.0.62] - 2026-11-28

### Added

- **The 27 November article on Medium**: published in Banking On Quantum as *Quantum Risk Is a Programme, Not an Algorithm Swap, Say UK Regulators* (story `930fcdfd4837`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

## [0.0.61] - 2026-11-27

### Added

- **The 27 November article**: *Quantum Risk Is a Programme, Not an Algorithm Swap, Say UK Regulators*, on the PRA, FCA and Bank of England effective practices for quantum-related cyber risk (19 November 2026), with 34 translations.

### Fixed

- **One github.com 503 no longer turns deploy-drift red**: the hourly check asks github.com for `docs/sigstore.md`, and four runs (25, 26 and twice on 27 November) failed on a single 503 to that request with nothing wrong on the site. Both `curl` calls in the step now retry up to three times.
- **Version references agree again, and CI checks them**: `pyproject.toml` said 0.0.40, `CITATION.cff` 0.0.33, and `docs/releases/v0.0.44.md` did not exist, so `make verify` stopped at its first step. All three now name 0.0.44, the notes match the published release (with its checksums), and the daily release-drift workflow runs `verify-release-versions.sh`.

## [0.0.60] - 2026-11-27

### Fixed

- **The hourly deploy-drift check expects the homepage it is built to show**: from 26 November 2026 it failed every hour because the newest RSS item, the off-pillar celestial holography article, was not on the homepage. The homepage lists only the three newest pillar articles (`regen_homepage.py`), so `check_live_content.py` now expects exactly those three, picked by the same code, and still requires the newest feed item on `/articles/`.

## [0.0.59] - 2026-11-27

### Added

- **The 26 November article on Medium**: published in Banking On Quantum as *Celestial Holography: Can Flat-Space Gravity Be a 2D Theory?* (story `9657ee0de9d9`, canonical link to the article here) and recorded in `_data/medium/publications.json`.

### Changed

- **ssg 0.0.77**: crates.io publishes ssg 0.0.77, and the pin in every workflow, `mise.toml` and the README setup line moves to it from 0.0.76 in one change, as the last bump did. The full build passes with 0.0.77.

## [0.0.58] - 2026-11-26

### Added

- **The 26 November article**: *Celestial Holography: Symmetry Turns Soft Physics into a Dual Theory*, with 34 translations. 24 romanisation-lexicon entries (eight each for ja, zh-hans and zh-hant) let the Japanese and Chinese titles derive their slugs; four more (一个, 一個, 把, 变成/變成) were left out because they would change the derived slugs of three published Chinese pages.

### Changed

- **The homepage clock is the GitHub profile's clock**: the hero showed its own lattice clock, drawn by the theme and `main.js`, while the profile showed the profile repository's, with a variation for each of 58 holidays. The hero now shows the profile's clock-only panel from `/api/clock/clock-<light|dark>.svg`, served by the lang-router Worker from the same calendar and London time as the profile's hero, so the two match on every day of the year. The theme's inline clock, its 167 lines of JavaScript and its styles are gone. Off the edge, and when the Worker cannot reach the profile, the origin serves a stopped copy of the everyday panel (`assets/clock/`, `make clock-sync`).
- **The headline figures are the profile's, live**: the four figures the homepage shares with the GitHub profile (all-time downloads, downloads in the last 30 days, GitHub stars, packages published) came from `profile.json` only when the site deployed, while the profile refreshes them every three hours, so the two drifted apart between deploys. The Worker now rewrites them on every page from the strings the profile's numbers panel prints (`numbers.display`, edge-cached for five minutes, `workers/live-kpi.js`), and the build prints the same strings. The English home description no longer quotes figures ("199 audited packages, 54M+ downloads" had gone stale), as a meta description cannot follow them live.

### Fixed

- **The 26 November article has its tags, pillar link and article navigation**: none of its tags matched a canonical tag, so its 35 pages had no tag badges, no pillar hub link and no related-reading strip. Without the strip, the cluster links landed between the article body and `</main>`, where the prev/next, cite and reuse panels anchor, so those were left out too, and CI failed `test_every_article_links_its_pillar_hub_in_its_locale` and `validate_jsonld`. The article is now tagged `research`; it is the site's first physics article, and no tag covers quantum gravity.
- **Compact figures print like the profile's**: the build printed 2,000,000 as "2.0M" and 10,000 as "10.0K" where the profile prints "2M" and "10K".
- **`/publish-today` no longer rewrites `_layouts/`**: its listings step ran `gen_layouts.py`, which ADR-0014 replaced with `make theme-sync`, and on 26 November it reverted three theme-synced layouts (the playlist hero contrast fixes among them). The routine, `publish-daily.sh` and `make regenerate` drop the generator, and the routine's hand rotation of the homepage grid, which `regen_homepage.py` now does at build time, becomes a note.

## [0.0.57] - 2026-11-26

### Fixed

- **Redirects no longer hand crawlers a new URL**: GitHub Pages copies the query string into its own redirects, so the `?__build=<id>` the Worker adds to a page fetch came back in `Location` (`/static-site-generator/` answered with `...?__build=55a58dbd40...`). The Worker drops the parameter from `Location`, and a request that still carries it gets a 301 to the same URL without it.
- **Search Console's remaining 404s and duplicates have a redirect**: the 26 November 2026 report listed 248 404s, all but 22 of which already redirected. The Worker now sends `/<page>/index.html` to `/<page>/` (Google kept choosing between the two), a Markdown link or a quoted attribute left inside a URL to its page, a URL pattern read as a link (`/*`, `/contact/*`) home, and `/mcp/` to the ISO 20022 MCP Suite page. `_data/redirects/articles.json` gains eight English URLs: four mangled by a translation pass, the Spanish slug of the 27 May article used at the root, and three links to articles that were never published, each sent to the closest published one. Old slugs with non-ASCII letters now match their redirect entry.
- **No more URLs read out of the speculation rules**: Googlebot took the inline rules' `href_matches` patterns (`/*`, `/*.pdf`, `/_csp/*`, `/contact/*`) for links. The rules now exclude the same targets with CSS selectors, so nothing in them looks like a path. `robots.txt` also keeps every crawler out of `/cdn-cgi/`, where Cloudflare's email-obfuscation link was reported as a 404.

## [0.0.56] - 2026-11-26

### Added

- **The 25 November article on Medium**: linked to its copy in Banking On Quantum and recorded in `_data/medium/publications.json`.

## [0.0.55] - 2026-11-25

### Added

- **Twelve pages in the indexed locales**: the glossary, editorial standards, search, the four ISO 20022 MCP Suite pages, three project pages and two checklists, which had no translation, are published in each of the twelve indexed locales with their hreflang clusters and sitemap entries.

## [0.0.54] - 2026-11-25

### Changed

- **Deploy-aware edge copies, the 25 November article and the clicked locales**: the Worker's cached pages follow each deploy and its 404s are real, the 25 November article is published with its 34 translations, the twelve locales that earned clicks before the September drop are indexed again, and the "BA" favicon is replaced by an SR monogram.

## [0.0.53] - 2026-11-24

### Added

- **Six articles queued for 2 to 7 December**: each fact-checked against its source, one a day.

## [0.0.52] - 2026-11-24

### Changed

- **The homepage package count is live**: "Creator of 179 open-source packages" in the home credentials line was plain text in the theme. It is now a `packages_published` KPI span, filled from `metrics.json` like the numbers rail (theme commit on `site-pin/kpi-packages`, THEME_SHA moved to it). A new test fails on the old layout.
- **The homepage description quotes today's figures**: the meta and social descriptions said "179 audited packages, 51M+ downloads", now "199 audited packages, 54M+ downloads", the figures `profile.json` gives on 24 November 2026. The KPI rail's source fallbacks move to the same numbers; the build still fills the rail from `metrics.json`.

## [0.0.51] - 2026-11-24

### Fixed

- **A late artifact listing no longer fails the deploy**: `actions/deploy-pages` asks for the run's artifacts once, seconds after `github-pages` is uploaded in the same job, and twice on 24 November 2026 the listing still left it out ("Found 8 artifact(s)", then "No artifacts named github-pages"): main's run for #545 and both attempts of the run for #546. When that first attempt fails, `ci.yml` now waits 60 seconds and deploys again. The failure comes before a deployment is created, so the second attempt starts clean; `verify_deploy.py` checks whichever attempt deployed.
- **The homepage numbers match the GitHub profile**: `fetch_metrics.py` counted its own downloads (PyPI last-month figures for three pinned packages added to crates.io all-time totals for the first 100 crates, no npm) and kept the higher of each figure and the committed snapshot, so the 30-day downloads stayed at 3.7M and the package count at 179 while the profile, which counts all three registries, read 2.5M and 199. Downloads, stars and packages now come from the profile's `profile.json`, so both pages show the same four numbers; the committed snapshot is kept only when that file cannot be read.

## [0.0.50] - 2026-11-24

### Fixed

- **Scorecard back on 2.5.0**: Dependabot #544 moved `ossf/scorecard-action` to 2.6.0, whose image cannot be pulled (its ghcr.io index names deleted manifests, ossf/scorecard-action#1752), so the Scorecard workflow failed on main after #545. It is pinned to 2.5.0 again, and Dependabot skips exactly 2.6.0.

## [0.0.49] - 2026-11-24

### Added

- **Three articles, 22 to 24 November 2026**: *Firms Buy Their Most Material AI and Govern It Through the Vendor*, *Composite ML-DSA: A Post-Quantum Hybrid as One Atomic Algorithm* and *Super-agents: why one session per task stops scaling*, each with 34 translations. The 24 November article's reference now links the DeepSeek Harness post it cites.
- **A Medium filter on `/articles/`**: a third dropdown, next to Category and Year, opens Banking On AI, Banking On Quantum or Banking On Cloud Native; "All publications" opens a new hub at `/articles/medium/` listing every article the three carry. It replaces the "On Medium:" links row and sits on every English listing page, year archive and publication archive (with that publication selected). The publication archives also gain the Category and Year filters.

### Changed

- **Dependencies (Dependabot #543 and #544)**: CodeQL 4.39.3 to 4.39.4 in the workflows; PyYAML 6.0.4, ruff 0.17.6, google-auth 2.63.0 and cyclonedx-bom 9.0.0 (with cyclonedx-python-lib 11.12.0, the minimum 9.0 needs). #543 bumped the requirement pins but not the hash-pinned locks CI installs, so `test_requirements_locks_agree.py` failed; the locks are regenerated with `scripts/security/lock-deps.sh`. `gen-sbom.sh` still writes a CycloneDX 1.6 SBOM with cyclonedx-bom 9.

### Fixed

- **A dropped connection no longer fails the deploy gate**: `verify_deploy.py` caught `URLError` and timeouts only, so when the origin closed a connection without answering (`http.client.RemoteDisconnected`) the script died with a traceback instead of retrying, and `main`'s build-audit run for #542 went red after a good deploy. Network errors of every kind now become a retryable problem; a new test fails without the change.

## [0.0.48] - 2026-11-23

### Changed

- **Banking On Cloud Native on its own domain**: Medium linked news.bankingoncloudnative.com on 23 November 2026, so the publication's link on the homepage and `/articles/` points there, like the other two.

### Fixed

- **The homepage froze on an old build**: the Worker's stale-while-revalidate copy was stored under the page URL, the same zone-cache key its refresh fetch reads, so every refresh got the old copy back and stored it again. Busy pages never fell out of the cache: the homepage served the 21 November build through two deploys (`deploy-drift` failed on it). The copy now lives under `/__edge-copy/<path>`, and a test that models the shared cache reproduces the loop and passes with the fix.
- **AI governance articles were kept off the homepage**: `regen_homepage.py` matched pillar tags exactly, so `AI governance` missed the `ai-governance` pillar and the 20 and 21 November articles never made the three-card row (the `deploy-drift` live check failed on it). Tags now match regardless of case and of spaces, hyphens or underscores.
- **The Jev article's banner described another detector**: its `banner_alt` (English and Thai) named Binoculars token cross-perplexity, a method the article never mentions. It now describes the image and Jev's calibrated probabilities, matching the Medium copy.
- **The Banking On AI band undercounted its stories**: the five stories recorded on 23 November were not rendered into the homepage and `/articles/` band, which still read 21 articles and showed an older lead image. `gen_articles.py` brings it to 26, led by the 21 November article.

## [0.0.47] - 2026-11-23

### Added

- **The three Medium publications on the site**: `_data/medium/publications.json` maps 60 English articles to their Medium copies in Banking On AI, Banking On Quantum and Banking On Cloud Native (each copy's canonical link points here). Each syndicated article gets an "Also published in <publication> on Medium" line under the byline; `/articles/` links to a new English archive per publication at `/articles/medium/<publication>/`; the homepage and the `articles.md` source gain a three-card publications band generated by `gen_articles.py`. `/publish-today` gains a Medium submission step, so every new article is also submitted to its publication.

### Changed

- **French is indexed again**: `_data/seo/locale-indexing.json` lists `en` and `fr`, on the author's decision (ADR-0015 amendment of 22 November 2026). French pages drop `noindex`, return to the sitemap and join English in every hreflang cluster; the other 33 locales stay `noindex, follow`.

### Fixed

- **Old PDF links of translated articles 301 to a 404**: the first `/api/pdf/<slug>.pdf` form carried no locale, so a translated slug such as `2025-09-01-pagos-resistentes-al-cuantico-epaa` was sent to the root, where it does not exist. `build_worker_assets.py` now emits `worker-assets/article-locales.json` (every dated article slug, built or a redirect stub, mapped to its locale), and the Worker sends the URL to `/<lang>/<slug>/`; a slug that was never an article answers 410 Gone. Search Console listed these among its 679 `/api/pdf/` URLs.
- **Earlier slugs of the localised credit page are 404**: each locale's `made-with-static-site-generator` page was renamed twice (from the `made-with-shokunin` key, then to the `static-site-generator` wording), and only two locales kept a redirect. `_data/redirects/articles.json` now maps all 36 earlier slugs to the current page.

## [0.0.46] - 2026-11-22

### Added

- **The 20 and 21 November articles**: the two articles on the Bank of England and FCA 2026 AI survey, queued in `_drafts` but never promoted, are published in English and 34 languages.

## [0.0.45] - 2026-11-21

Search recovery, second attempt. Search Console shows a site-wide demotion from 11 September 2026 (daily impressions from about 1,000 to about 20, English included) that followed the late-August surge of machine-translated pages and URL renames, and v0.0.30 did not reverse it. See [ADR-0015](docs/adr/0015-url-freeze-and-english-only-index.md).

### Added

- **URL freeze**: `check_url_freeze.py` runs on every pull request and fails when a published `_posts` page is deleted or renamed or a `slugs.json` value changes. Replayed against 26 August to 3 September it reports 5,180 such changes. `translate_post.py --rederive-slugs` now refuses to rename a published locale post.
- **Quantum-safe readiness checklist (free PDF)**: a 20-step first-assessment checklist built on EPAA's November 2026 paper *From Awareness to Action*, at `/resources/quantum-safe-readiness-checklist.pdf`, with a landing page at `/resources-quantum-safe-readiness-checklist/` (direct download, or the same Formspree form as the pacs.008 checklist, tagged with its own `_resource`). The 16 November article links to it. It is my own reading of the paper, checked claim by claim against the paper's text, not a copy: the EPAA papers carry no reuse grant, so they stay links to EPAA's site.

### Changed

- **English is the only indexed locale**: `_data/seo/locale-indexing.json` lists `en` only. All 34 locales stay published and in the language switcher with `noindex, follow`, out of the sitemaps and out of hreflang clusters. A locale returns once its translations are reviewed by a person.
- **Thin listings are noindex**: tag and category term pages and page 2+ of every listing carry `noindex, follow` (`postbuild_lib/thin_listings.py`), which covers most of the 939 "Crawled - currently not indexed" URLs. Hubs, first pages and topics stay indexable.
- **Unique titles run before the indexing policy**: `finalize_seo.py` disambiguates titles before marking locales noindex, so a noindexed locale keeps its own-language title (French `Articles` keeps its locale suffix instead of matching the English page).
- **Pages are served stale-while-revalidate at the edge**: the Worker keeps each 200 page in the Cache API for 7 days, serves it at once and refreshes it in the background after 10 minutes, so a crawler no longer waits on GitHub Pages for rarely visited URLs. Live once the Worker is redeployed.
- **Old PDF links land on their article**: `/api/pdf/<slug>.pdf` and `/api/pdf/<lang>/<slug>.pdf` now answer 301 to `/<slug>/` and `/<lang>/<slug>/`, through the renamed-URL map so a renamed article is still one hop. 0.0.44 answered 410 for the whole prefix, which dropped the value of any inbound link to a PDF and left a reader on an error page. Paths under `/api/pdf/` that were never PDF URLs still answer 410 Gone. The origin is never touched. Live once the lang-router Worker is redeployed.

### Fixed

- **Content links point at final URLs**: 4,651 links in 1,480 source files (mostly translations, plus front-matter `id` and `permalink` values) named retired URLs. `scripts/seo_and_audit/check_stale_links.py --fix` rewrote them to their final targets, and a unit test fails if one is committed again.

---

## [0.0.44] - 2026-11-20

The retired PDF route answers 410 Gone, the 17 to 19 November articles are published, and the article queue is re-dated through 1 December.

### Fixed

- **`/api/pdf/*` answers 410 Gone**: Search Console reported 679 pages as "Server error (5xx)", all under `/api/pdf/`. The route was removed in #515, but requests still fell through to the origin, which answered 503 or 404, and a 503 tells Google to retry. The lang-router Worker now answers the prefix with 410 Gone and `X-Robots-Tag: noindex` before any other routing, so crawlers drop the URLs. A router test covers it. The Worker is published from the Cloudflare dashboard, so the fix is live once that deploy runs.

### Content

- **Published**: 17 November (treasury automation), 18 November (JevAct agent-action verification) and 19 November (NIST IR 8547 signatures), each with 34 locale translations and on the homepage grid.
- **Queued and re-dated**: five drafts for 27 November to 1 December were added; the three Bank of England and FCA survey posts moved to 20, 21 and 22 November, and the drafts that held those dates moved to 28 November, 30 November and 1 December.

---

## [0.0.43] - 2026-11-18

The 2026 EPAA paper on the homepage, a deploy that a pa11y timeout can no longer block, and ssg 0.0.76. Versions 0.0.41 and 0.0.42 were merged without being released; their changes ship here.

### Added

- **The homepage's EPAA card carries the November 2026 paper**: it now introduces EPAA's follow-up, From Awareness to Action, beside the September 2025 white paper, with the new sentence and link label in all 34 locales' `home_patches.json` so no English leaks into translated homepages (#535). The card's two PDF buttons wrap as a row with a 12px gap instead of touching, from ssg-themes `22e1ea2`, which `THEME_SHA` pins (#535).

### Fixed

- **pa11y retries a DevTools protocol timeout instead of failing on it**: main's build-audit run 44256526635 failed when one page hit Puppeteer's `protocolTimeout` (`Runtime.evaluate timed out`). The flake classifier filed it as a real WCAG failure and skipped the retry, so the deploy job never ran and production stayed three content commits behind main. It is now retried like a navigation timeout; a page that times out twice still fails (#536).
- **README demo shows the current site**: `.github/demo.gif` dated from 29 October; it is re-rendered with `make demo` from the current visual baselines (#536).
- **EPAA paper links resolve again**: EPAA moved its September 2025 white paper, so every link to the old address returned 404, including the homepage's working-group credential. The address changes at its sources (the layouts, `gen_papers.py`, the 2025 post and its translations, the locale data and `recognition.yml`), and the theme pin moves to ssg-themes `b0be921` so `_layouts/` still matches the theme (#535).
- **The EPAA readiness post reserves its real banner size**: it and its 34 translations declared 1920x1280 while the image is 2839x1597, so the page shifted as it loaded, and its social card showed the site logo. Both now use the banner (#533).
- **The schema diff builds the PR's base with the base's ssg**: `build.sh` refuses any ssg but the one the checked-out `ci.yml` pins, so the first PR to move the pin between two exact versions failed the base build. The base's pinned ssg now installs to `/tmp/ssg-base` when it differs from HEAD's (#533).
- **Generator goldens may end with a newline**: the end-of-file hook and the golden test disagreed, so updating any golden failed one of them. The test ignores trailing newlines on both sides; a changed render still fails (#535).

### Changed

- **ssg is pinned to 0.0.76**: crates.io publishes 0.0.76 while every workflow, `mise.toml` and the README setup line installed 0.0.75. The pin moves in one change so an upstream release never alters build output in the middle of unrelated PRs, and `./build.sh` passes on 0.0.76 locally (#532, #533).
- **Python dependencies**: markdown-it-py 4.3.0, ruff 0.17.5, types-pyyaml 6.0.12.20261113 and google-auth 2.62.2, across `requirements.txt`, `requirements-dev.txt` and `requirements.lock` (#535).

---

## [0.0.40] - 2026-11-14

A drift check that waits for the deploy in flight, and holiday themes for the GitHub profile clock.

### Added

- **The profile clock serves holiday themes**: `/api/clock/hero-<theme>.svg` now reads `assets/holidays.json` from the profile repository and, on a holiday, serves that holiday's hero (`hero-<key>-<theme>.svg`) with the clock set to London time. Holidays that share a day take turns by the London hour. Any problem with the calendar or the holiday hero falls back to the everyday hero, and the response's `X-Profile-Theme` header names what was served. A key is used only if it matches `[a-z0-9-]{1,40}`, nothing from the request reaches an upstream URL, and a request makes at most three edge-cached fetches.

### Fixed

- **`deploy-drift` passes while main's deploy is in flight**: the hourly check failed whenever production was behind main, but a `build-audit` run takes 1.5 hours or more to deploy, so every content merge turned it red at least once (twice on 13 November, after #528) and its advice to re-run the workflow was wrong. It now passes with a notice while main's own `build-audit` run is queued or running, and still fails on a rollback or once that run ends without deploying.

---

## [0.0.39] - 2026-11-13

Release notes that carry reverts, and two `basic-ftp` advisories closed.

### Fixed

- **Release notes include reverts**: `scripts/release/release_notes.py` took highlights only from the Added, Changed, Fixed, Security, Removed and Deprecated sections, so the v0.0.37 notes would have left out the v0.0.36 revert, the main point of that release. A `### Reverted` section now gives highlights too, listed first.

### Security

- **`basic-ftp` 6.2.6 in the Lighthouse CI tools**: the `@lhci/cli` lockfile in `.github/ci-tools/lighthouse/` resolved `basic-ftp` 6.2.1, open to GHSA-r4jh-29pc-gfqr (a CR/LF in a password or resumed-download path crashes the process) and GHSA-5pm8-86m8-9m6r (a `__proto__` fact in an MLSD listing crashes `Client.list()`). The override is now `^6.2.4`, so no affected version can resolve.

---

## [0.0.38] - 2026-11-13

Renamed-article redirects that answer in one hop.

### Fixed

- **Rebranded article URLs redirect once**: an old `shokunin-` URL for the 2023-10-09 article now answers one 301 to its final URL, where 34 locales took two. The Worker's Shokunin rule stripped `shokunin-` from the 2023-10-09 article and answered at once, without consulting `redirects.json`. In 34 locales the stripped slug had been renamed again, so `/<lang>/2023-10-09-shokunin-…/` took two 301s (stripped, then renamed), which `deploy-drift`'s live redirect check flagged for `/ar/`. The rebrand target now resolves through the map, so each answers one 301 to the final URL. A differential run of the old and new Worker over 37,854 requests (every map entry, its `shokunin-` variant and sample paths, five request shapes each) differs only in those 240 responses.
- **`lang-router.js` within the size ceilings**: `fetch` (82 lines) is split into `tryApiRoutes`, `tryPermanentRedirects` and `routeByLocale` with the same order and responses, and the rebrand helpers move to `edge-routes.js`, keeping the file at 475 lines.

---

## [0.0.37] - 2026-11-13

Back to the v0.0.35 site, rollback in minutes, and release notes that list every merged pull request.

### Reverted

- **v0.0.36 (design v3 and the rest of that release)**: pages rendered incorrectly in production, so this release returns the site, its build scripts, layouts, tests and visual baselines to v0.0.35, the version live since the rollback. Kept from v0.0.36: the `contact@sebastienrousseau.com` address in `security.txt`, `SECURITY.md`, `CODE_OF_CONDUCT.md` and `SUPPORT.md`, and the Dependabot updates to the CodeQL, Scorecard and cosign actions and the dev requirements. Removed with it: `backup.yml`, `docs/runbook-restore.md` and the 30-day build artifacts, except the Pages artifact, which `rollback.yml` needs.

### Added

- **Rollback in minutes**: `.github/workflows/rollback.yml` redeploys the site an earlier successful `main` run deployed, from its kept `github-pages` artifact, with no commit and no rebuild. Rolling back the v0.0.36 design meant re-running the whole v0.0.35 build (about 1h40m), because that run's artifact was kept for only a day. `deploy-drift` now fails while a rollback is live instead of reporting "In sync", since the rollback's deployment records `main`'s commit.

### Fixed

- **Release notes list pull requests merged with a merge commit**: `scripts/release/release_notes.py` read only squash-merge subjects ending `(#N)`, so a release merged as "Merge pull request #N" said "No pull requests merged since the previous release". It now takes the pull request's title from the merge commit's body.
- **Release highlights keep the space after the bold lead**: a lead followed by plain words ran together ("**Person JSON-LD**on every page"), as in the published v0.0.35 notes.

---

## [0.0.36] - 2026-11-12

Design v3, a home page with one idea per section, Work with me pages, and search titles that fit.

### Added

- **Design system v3** (`assets/css/design-system.css` section 0): spacing, section rhythm, three radii, neutral surfaces, hairlines, layered shadows, an accent ramp and motion tokens, all derived from `--ink`, `--paper` and `--accent`. Buttons, cards, the nav, section rhythm and landing headlines (Inter) read them; articles keep Newsreader.
- **Inter on the first view**: preloaded, `font-display: swap` over the metric-matched fallback, Inter 4.1 variable with its `opsz` axis (latin 51 KB).
- **Home page in seven sections** (plan C-3): hero (option A copy, one primary action, "Get in touch"), employer logo row, what I build, proof, recognition and featured work, latest writing, and one closing call to action with the newsletter link. The "Read as..." lens leaves the home page, the live clock moves to Contact and the AI due-diligence links to the foot of About. `design-system.mjs` gates the structure (sections, buttons in the first viewport, CTA labels, H1 length) and now sweeps 375px too.
- **Work with me** (`/work-with-me/`, `/work-with-me/research/`, `/work-with-me/open-source/`) from `_data/services.yml`: an answer paragraph, who it is for, what you get, how it works, proof from `profile.yml` and the metrics, an FAQ, and Service and FAQPage JSON-LD built from the visible text. No advisory page (decision D-4).
- **`/languages/`**: every published locale by its native name. Indexed pages' language menus list only the 11 indexed locales and end with "More languages" (decision D-3); `test_switcher_indexed_only.py` gates it.
- **Footer Contact column** (address, London, typical first response within 48 hours, the newsletter) and a Work with me item in the header and footer, translated in every locale.
- **Three topic hubs** (`/iso-20022/`, `/post-quantum-cryptography/`, `/applied-ai/`, plan G-1) from `_data/hubs.yml`: an answer paragraph, at-a-glance facts each checked on an official page and dated, reading paths for boards, engineers and regulators, a dated roadmap, the latest articles, an FAQ (FAQPage) and the expert block. The build fails when a hub links fewer than 20 articles or a fact is unsourced or older than 120 days. The Insights menu lists them first.
- **Free tools** (`/tools/`, plan G-4): a structured-address checker, an ISO 20022 message identifier and a PQC sizing calculator (FIPS 203 and 204 sizes), all in the browser with nothing sent anywhere; 36 fixtures at 100% coverage.
- **Media kit** (`/about/media-kit/`) and one **expert block** on the hubs and service pages, both from `profile.yml` (plan G-6).
- **One "Share · Cite" menu** on articles in place of the share and action rails, the syndication panel and the byline strap (`_data/article_furniture.yml` switches each, plan C-4).
- **A more useful 404**: a search box filled from the missing path, six key links and the three newest articles (plan F-8).
- **Operations** (plans B-3, B-4, F-9, A-3, G-9): a content-audit sheet and a decisions file applied at build time (noindex or merge), a weekly cadence warning, IndexNow pings for changed URLs after each deploy (needs the `INDEXNOW_KEY` secret), a weekly git-bundle backup (needs `BACKUP_TOKEN` and a private repository), 30-day build artefacts, a restore runbook, translation review sheets with a 60-day review gate, target queries and monthly logs for measuring authority, and an image audit.
- **Gates**: visible breadcrumbs and BreadcrumbList agree on every page (structured names now follow the visible ones), and `llms.txt` lists the services.
- **Search titles that fit**: a postbuild pass puts the post's `seo_title` in `<title>` when the headline is too long (60 characters; 30 for Chinese and Japanese, 35 for Korean). New `seo_title` and `description` values for 136 English pages and their translations in the 10 indexed locales; `test_title_description_lengths.py` reports what is still out of range.

### Fixed

- **Stock images keep their true aspect ratio**: `_data/stock_image_dims.json` records the real size of the 118 stock originals and a postbuild pass corrects every stock `<img>` height (the story banner shipped as 1200x675, 1600x1000 and 800x800; it is 2584x1597).
- **Slug maps pointed at the wrong article** for five same-day pairs in most locales (62 pairs), so hreflang and the language menu led to the other article. Swapped back; `test_slug_maps_match_content.py` compares body links to keep it so.
- **The personal Gmail is off the site**: `security.txt`, `SECURITY.md`, `SUPPORT.md` and `CODE_OF_CONDUCT.md` give `contact@sebastienrousseau.com`, and the profile gate bans the personal address.
- **One newsletter path, no e-mail in URLs**: the footer and hub forms that put an address in the URL (or posted to a second Formspree form) are links to Banking On Quantum; the contact form pre-fills only the subject, shows who processes the message, and redirects to `/thanks/`.
- **ISO 20022 dates**: two articles gave November 2026 for the end of unstructured addresses, which Swift delayed on 27 August 2026; both carry a dated update, and the Fedwire migration date is corrected to July 2025 (corrections log).
- **Translated chrome**: the Contact link and page title in Bengali, Hausa and Yoruba, and the Contact eyebrow and app title in every locale, were English. The leak gate no longer counts a string a locale translates identically ("Contact" in French).
- **Contrast measured on every surface**: neutral `color-mix()` values were mixed in oklch, which Chrome serialises as `oklch(L C none)` for a grey; axe cannot parse that and skipped contrast over the surfaces, nav and hairlines. They are mixed in sRGB (theme `7002bb9`). The measurement it restored found three faults, all fixed: the home hero's credential links (6.71:1 on the gradient, now `--accent-strong`), the Contact clock's glow overflowing a phone viewport and covering the note above it, and the closing newsletter link's target (now 44px).
- **Dependabot #523 and #524** folded in; the dev lock is regenerated (cyclonedx-bom 8 still yields a valid CycloneDX 1.6 SBOM).

---

## [0.0.35] - 2026-11-09

ssg pinned to an exact release; one source for every fact about the author.

### Added

- **`_data/profile.yml`, the one source for profile facts** (job title, years, employer, EPAA role, career, education, languages, memberships, certifications, awards, talks, bios), read through `scripts/lib/_profile.py`, which validates it (a talk marked delivered needs a venue and a date; every career row belongs to a timeline card).
- **About: leadership timeline and credentials**, rendered from the profile at build time (`scripts/generators/build_about_profile.py`): one card per role, HSBC and AKQA each merged with their promotion path, an "Earlier" line for 2000 to 2005, then education, languages, memberships, certifications and awards.
- **Two gates**: `tests/unit/test_profile_consistency.py` fails when a source states a retired wording (it fails on `main` in 20 files), and `tests/validation/test_profile_built.py` checks every built page's Person JSON-LD, About, Speaking and author cards against the profile.

### Added (releases)

- **Releases in the dotfiles format, with deployment artefacts**: every version merged to `main` is released as `vX.Y.Z`, an annotated SSH-signed tag, titled `sebastienrousseau.github.io X.Y.Z`, with notes in the format of the dotfiles releases (Highlights from this changelog, What's Changed from the merged pull requests, Full Changelog) from `scripts/release/release_notes.py`. Publishing a release runs `.github/workflows/release.yml`, which builds the site from the tagged source and attaches it as a deterministic tar.gz and zip, each with a keyless sigstore bundle, plus a CycloneDX SBOM, SHA256SUMS and SLSA provenance. `.github/workflows/release-drift.yml` fails daily while any dated version lacks its signed tag, release, notes or artefacts (`scripts/release/check_releases.py`).
- **Changelog completed for 0.0.26 to 0.0.34**: each section carries its merge date, the compare links run to v0.0.35, and 0.0.29 records the two fixes merged between 0.0.28 and 0.0.30 (#515, #516), so the version series has no gap.

### Added (trust)

- **Footer disclosure and corrections log**: every page's footer says the site is personal and its views do not represent HSBC, linking the conflict-of-interest section, and the policies row starts with the editorial policy (theme `bdf0a88508`; translated in 34 locales). The editorial policy gains stable anchors (`#corrections`, `#ai-use`, `#conflicts`; the `CorrectionsPolicy` JSON-LD already pointed at `#corrections`) and a dated corrections log that records this release's profile and privacy corrections.

### Fixed

- **Person JSON-LD** on every page claimed three credentials "recognised by" HSBC, SWIFT and NIST that none of them issued, listed five employers under `alumniOf` (a property for schools) and said "nearly two decades". A postbuild pass (`postbuild_lib/profile_person.py`) now merges the profile's facts over the `#person` node, the theme carries the same values (theme `5c60a868d7`), and `/api/agents/person.json`, `llms.txt` and `llms-ctx.txt` read the same profile.
- **Author card** under every article, in English and 34 translations, said "nearly two decades" and listed every past employer; it now gives the profile's experience, HSBC role and EPAA working-group membership. English and translated cards share one renderer (`scripts/lib/_author_card.py`). Translations are machine-drafted and marked `_reviewed: false`.
- **Years tile** counted from 2007 and printed 19 beside copy saying 20+; it now prints the profile's figure.
- **Home**: the hero credentials line said "Wholesale Payments & AI Leader" and "Author of the EPAA paper"; the career line said "nearly two decades of in-house leadership" at six employers. Both now state the profile's title, membership and experience, in all 34 translations.
- **Speaking**: every talk read "Delivered" with no venue; talks are "Available to book" unless the profile records a venue and date. Bios and the stats line use the profile's wording.
- **Editorial policy** said the author "held senior positions" at Virgin, where he was a web developer for two months.
- **Privacy notice matches what the site does** (`_posts/privacy.md`). It said the site used Google Analytics and Microsoft Clarity, which it never loads, and that no personal data was collected, while the contact form sends name, e-mail and message to Formspree and loads Google reCAPTCHA. The notice now names the controller, each processor and lawful basis (Formspree, reCAPTCHA on first interaction, GitHub Pages and Cloudflare logs, the `/api/event` counts, Mermaid from jsDelivr on diagram pages, Spotify players on `/playlists/`), the two local-storage keys, retention, international transfers, your rights and the right to complain to the ICO. The 40 Spotify players on `/playlists/` now load only when the reader presses play (theme `333185f7f9`), so nothing reaches the player and no Spotify cookie is set before the reader asks, as PECR requires. The unused `measurementID: "G-169G4ET5HQ"` is gone from all 2,643 posts. The 34 translated notices, which still claimed Google Analytics and Clarity, now translate the new notice (machine-drafted, for native review). `tests/unit/test_privacy_notice_matches_site.py` fails when the site loads a provider the notice (English or any translation) does not name, or the English notice claims a tracker the site does not load.

- **ssg is pinned to 0.0.75 in every workflow and in `mise.toml`**: `SSG_VERSION` was `latest` in `ci.yml` and the four workflows that rebuild the site (Lighthouse, link audit, schema diff, translation summary), so an upstream release could change the output in the middle of a PR, as 0.0.48 (CSP) and 0.0.50 (Linux build) did, and a developer machine still on 0.0.73 built a different site from CI's 0.0.75. 0.0.75 is the first release with both fixes the site relies on: the CSS minifier keeps the space before `+`/`-` inside `clamp()`, and the accessibility gate reads rules inside `@layer` blocks. `tests/unit/test_ssg_pin_single_source.py` now rejects `latest` and fails when any workflow's pin differs from `ci.yml`; `ssg-version-check.yml` files the weekly bump issue again now that there is a pin to compare.
- **`pyproject.toml` version** moves to 0.0.35 (0.0.34 did not bump it).

## [0.0.34] - 2026-11-08

English root feeds, and a live check that keeps them English.

### Fixed

- **The root feeds carry every English article, and only those (`scripts/postbuild/postbuild_lib/en_feeds.py`)**: ssg writes `/rss.xml` and `/atom.xml` from every `_posts/**/*.md`, translations included, and keeps the 50 newest. Each article has 35 language editions on one date, so the live `/rss.xml` held 1 English item among 49 translations, and which edition came first followed ssg's file-walk order: ssg 0.0.73 sorted that walk, a Tamil edition moved to the top, and the hourly `deploy-drift` check failed on the 0.0.33 deploy. Postbuild now rewrites both feeds' items from the English `_posts/*.md` (120 articles), keeping ssg's channel header and the item links and guids readers have already seen. Translations keep their own `/<lang>/` feeds.
- **`/feed.json` lists every English article**: it parsed dates in the `Oct 28, 2026` form only and silently dropped the 61 posts whose date spells the month in full (`October 28, 2026`), including all 42 published after 21 June. It now shares the root feeds' item set, and an unparseable date stops the build instead of dropping the post.
- **The live-content check flags a translated item in `/rss.xml`** (`scripts/seo_and_audit/check_live_content.py`), so a feed that goes multilingual again fails `deploy-drift` with the reason rather than as a stale-page false alarm.
- **Four CodeQL findings**: three `Protocol` methods had a bare `...` body (`py/ineffectual-statement`) and one table header joined two literals implicitly (`py/implicit-string-concatenation-in-list`).

## [0.0.33] - 2026-11-08

Type scale, design system v2, search monitoring, redirect-map gate, translated tag landings, live-content and unique-title gates, first-party conversion and Core Web Vitals telemetry, and the theme back-port (ADR-0014). Folds in the work first opened as 0.0.34.

### Changed

- **One fluid type scale**: every heading, lead, body, card, meta and eyebrow on every template now uses one of 14 `--fs-*` tokens (`clamp()` with rem bounds, plus a large-screen step from 120em) with matching `--lh-*` line heights, set at source in `_layouts/index.html` and `scripts/generators/gen_layouts.py`. At 1440 px the H1 on the eleven key pages goes from seven sizes to two (56 px for page and article titles, 76 px for display heroes). Context rules in `main.content` that outranked role classes no longer set a font size, so card titles, ledes and eyebrows inside `<main>` keep their own size. `.reuse h2` stays a 14 px label, `/projects/` keeps its rotating H1 at the h1 role so it fits 320 px, and `.spk-mono` stays relative to its heading. The visual-regression baselines move on purpose.
- **Layouts follow the theme again**: the column system (0.0.31) and the type scale are back-ported to `themes/sebastienrousseau` in ssg-themes, and layouts render content with `{{!content}}`, so `make theme-sync` reproduces `_layouts/` exactly.
- **Design system v2 comes through the theme**: `_layouts/` is re-flattened from ssg-themes `feat/v0.0.7`, whose `base.html` wraps the shell stylesheet in `@layer legacy` and appends `assets/css/design-system.css` unlayered, so `make theme-sync` output equals `scripts/generators/design_system.apply()` byte for byte and the `layouts-theme` gate holds. The 14 `--fs-*` tokens, their `--lh-*` line heights and `--track-micro` are now defined once, in `design-system.css`; the shell stylesheet no longer repeats them (the values were identical). The theme bump also brings its 320 px nav fit, 44 px targets for standalone links, and a `Search ⌘K` label with `aria-keyshortcuts` on the search button.
- **Proof-rail Updated stamp (`scripts/postbuild/postbuild_lib/seo.py`)**: `inject_kpi_stamp` derives `<span class="kpi-stamp">Updated ...</span>` from `_data/proof/metrics.json` `$generated_at`.
- **Canonical tag pill labels (`scripts/postbuild/postbuild_lib/article_furniture.py`)**: `_tag_label` resolves tag slugs and aliases through `_data/taxonomy.yml` (`Banking` instead of raw `financial-services`).
- **Legal and utility page headings (`_posts/editorial.md`, `_posts/glossary.md`, `_posts/privacy.md`, `_posts/terms.md`, `scripts/generators/build_translations/_pages.py`)**: each page now renders its own topic H1 rather than `"Sebastien Rousseau"`, and translated `/terms/` pages no longer reuse the privacy subtitle.

### Fixed

- **A PR whose pages all hit the pa11y cache can merge**: on a full cache hit the build skipped the whole pa11y matrix, so the seven `pa11y shard N` checks that branch protection requires were never reported and the PR stayed blocked; a commit that changed only the visual baselines hit this on #520. The matrix now always starts and its steps skip on a cache hit, so each shard reports success. In the merge job, the steps that read shard reports and update the cache run only when the shards audited something, exactly as before.
- **Static-page patches hold only what fires**: a traced build showed 5,449 of the 9,860 entries across `_data/i18n/<lang>/static_patches.json` never matched in any locale (stale copies, including French FAQ patterns copied into other locales), so every file is pruned to its live patterns (4,418 entries). Locale-specific patterns over a locale's own curated text stay. `id` and `uk` gain the shared English-source patterns they lacked, which puts the Rust &amp; Open Source heading on `/uk/temy/` into Ukrainian. A rebuild leaves 577 of 578 locale static pages byte-identical. The parity gate now requires every `static_patches` pattern FR and DE share in every locale, in place of a count that locale-specific patterns made meaningless.
- **Every locale's home page is in its own language**: only `fr` and `de` carried the current home-page patch set. The other 32 locales kept an older set of the same length, so the render-data parity gate (which compared counts) passed while each home page served 23 to 29 English strings: hero, "What I build", stats, white paper, newsroom, newsletter and the "Read as" lens. That included 8 of the 10 indexed locales. Every `_data/i18n/<lang>/home_patches.json` now carries FR's 89 patterns; the 51 strings bn, ha, ro and yo lacked and the 30 to 36 the other 28 locales lacked are machine-drafted and pending native review. `sv` served 13 strings in Spanish and `id` one excerpt in French; both are now in their own language.
- **The parity gate compares patterns, not just counts**: `tests/validation/test_i18n_render_data.py` fails when a locale's `home_patches.json` or inline `chrome_patches.json` misses a FR pattern or carries one FR does not (`tests/unit/test_i18n_render_data_patterns.py`). It found an `id` chrome patch that could never match ("Skip to Mein content").
- **Search button label follows the page's language**: the theme names the search button "Search ⌘K" (its visible shortcut, WCAG 2.5.3) where it read "Search (Cmd or Ctrl + K)". Every locale translated the old label through a hand-kept patch, so the new one would have shipped in English in all 34 locales. `nav.aria.searchKbd` in `_data/i18n/<lang>/strings.json` now drives the patch through `_lang_registry.build_chrome_patches` and reads "<Search> ⌘K" in each language; 38 patches that matched only the old label are gone.
- **Tag landings speak the page's language**: in the 10 indexed locales, tag landing pages served the English H1, deck, meta description and `og:description`, because `_data/taxonomy.yml` was the only source. `_data/i18n/<lang>/tags.json` now holds a name and description for all 48 landing tags; `tag_landing_render.localise_taxonomy` uses them field by field, with English as the fallback. The strings are machine-drafted and every entry is `reviewed: false` pending owner review. Standard and product names (ISO 20022, SWIFT, DORA and others) stay as they are and are listed in `_intentionally_english`.
- **Two English tag descriptions read correctly**: a folded line-end hyphen produced "severe-but- plausible" (Operational resilience), and Treasury showed literal `programmable-liquidity` markup.

### Added

- **Weekly Search Console report** (`scripts/seo_and_audit/search_weekly.py`, `.github/workflows/search-weekly.yml`, Mondays 07:17 UTC): impressions, clicks, CTR and position per locale and for the top 20 English pages, as a run summary and a CSV artifact. It opens or updates a `search-alert` issue when English or a kept locale falls 30% or more week on week, and skips cleanly until the `GSC_SERVICE_ACCOUNT_JSON` secret exists. Adds `google-auth` (hash-locked) to the dev requirements.
- **Redirect map matches the build**: `scripts/seo_and_audit/check_redirect_map.py` runs in CI after the build and fails when `worker-assets/redirects.json` drifts from the built redirect stubs, a target does not render or is a stub, a source is a live page, an entry chains or loops, or a kept-locale article redirect is missing. `check_live_redirects.py`, run hourly by `deploy-drift.yml`, checks that 20 sampled redirects answer a single 301 on the live site.
- **Type-scale gates**: `tests/unit/test_type_scale.py` checks the CSS source (tokens per role, operator spacing, rem bounds); `.github/ci-tools/visual/type-scale.mjs` in the visual job checks rendered sizes on 11 pages at 390, 1024, 1440 and 1920 px.
- **`layouts-theme` CI job**: flattens the theme at a pinned commit and fails when `_layouts/` drifts from it.
- **Design system v2 (`assets/css/design-system.css` and `scripts/generators/design_system.py`)**: wraps each layout's shell stylesheet in `@layer legacy { ... }` and appends `assets/css/design-system.css` unlayered after `{{page_css}}`, enforcing one column grid (`--max`, `--measure`, `--max-wide`) and a 14-step `clamp()` fluid type scale (`--fs-micro` through `--fs-stat`) across `390px` to `1920px+` without `!important`.
- **Rendered design-system browser gate (`.github/ci-tools/visual/design-system.mjs`)**: Puppeteer gate verifying H1/H2 column alignment, 14-step type-scale token conformance, and WCAG 1.4.10 reflow across 14 representative routes and 5 viewport widths (`390`, `768`, `1280`, `1440`, `1920`).
- **Live-content drift gate (`scripts/seo_and_audit/check_live_content.py`)**: verifies hub markers, unlayered design-system CSS rules, proof-rail stamp freshness, RSS item presence on `/` and `/articles/`, and distinct legal/utility H1s in `.github/workflows/deploy-drift.yml`.
- **Unique `<title>` gate (`scripts/seo_and_audit/check_unique_titles.py`)**: fails the build if any two non-redirect HTML pages share a `<title>`, wired into `build.sh`.
- **First-party conversion and Core Web Vitals telemetry (`workers/events.js`, `assets/js/vendor/web-vitals.js`, `scripts/seo_and_audit/events_report.py`)**: cookie-free `POST /api/event` endpoint writing to Cloudflare Analytics Engine (`sebastien_pageviews`), client `emitTrack()` helper in `_layouts/main.js`, real-user LCP/INP/CLS collection, and weekly SQL report CLI.

## [0.0.32] - 2026-11-04

Plan items 2.4 (author box and `Person` entity) and 2.5 (internal links), measured on the built site across the 11 indexed locales (1,320 articles) before and after.

### Fixed

- **Every Article entity on an article page is complete**: the `TechArticle` / `ScholarlyArticle` node `schemas.inject_tech_article` adds beside the layout's `BlogPosting` had no `datePublished`, `dateModified` or `image`, on all 1,320 indexed articles. It now takes the three from the page's own `BlogPosting` (new `postbuild_lib/blogposting.py`). Articles with an incomplete Article node: 1,320 to 0.
- **Article image sizes are pixels or absent**: `banner_width: "100vw"` front matter (36 English articles and their translations) reached the `BlogPosting` ImageObject as `"width":"100vw","height":"100vh"`, CSS units rather than pixel counts. `align_article_identity` now drops an image `width` or `height` that is not a whole number on every Article-family node. Indexed articles carrying one: 1,236 to 0.
- **No link lands on a redirect stub**: 39 indexed article pages linked a meta-refresh stub (two retired English article URLs, `/2026-banking-architecture-whitepaper/`, `/papers/`, a locale's old research slug), and on ten locale pages two of those links were English article URLs, so they also crossed locales. After the redirect pages are built, `postbuild_lib/hub_links.repair_stub_links` points every `<a href>` on a non-stub page at the stub's final target, from the same stub map `build_worker_assets.py` publishes, and maps an English article target to the page locale's translation when one exists. 7,784 pages across all locales had at least one such link. Indexed articles linking a stub: 39 to 0; linking another locale's article: 10 to 0.
- **The cluster block no longer sits inside a related card**: dated articles have no outer `<article>`, so `inject_related_cluster` placed "Continue reading in this cluster" before the first `</article>` on the page, which closes the first card of the related-reading grid. It now follows the related-reading strip.

### Added

- **Pillar hub link on every article**: the end of the cluster block now names the article's editorial pillar and links its hub in the page's own locale (`/categories/<pillar>/`, `/<lang>/categories/<pillar>/`), with the label and pillar name from `_data/i18n/<lang>/listings.json`. The pillar is the one the end-of-article CTA already uses. Indexed articles linking their pillar hub: 0 to 1,320.
- **About links its evidence**: the four repositories it names (KyberLib, pain001, BankStatementParser, CloudCDN) link to their GitHub repositories, and the EPAA *Quantum-Safe Payments* paper links to its PDF, in English and all 34 locale bodies. Only URLs already in the repository were used.
- **Build-output gates** (`tests/unit/test_author_links_output.py`): over the indexed locales, every article shows the author box with credentials; every Article-family node has headline, both dates, image and an `author` that is exactly `https://sebastienrousseau.com/#person`, whose node on the page has `name`, `url` and `sameAs`; `sameAs` covers the profiles About links with `rel="me"`; no article is an orphan; every article links at least three same-locale articles and its pillar hub, and no stub, noindex-locale page or other locale's article; every hub lists an article; About links its repositories, the paper and `/speaking/`.

### Unchanged, measured

- Author box with credentials: 1,320 of 1,320 before and after. Article `author` resolving to the one `Person` node with `name`, `url`, `sameAs`, `jobTitle` and `knowsAbout`: 1,320 of 1,320 before and after. Orphan articles: 0. Articles with at least three same-locale related links: 1,320 of 1,320. Hubs listing no article: 0 of 66 pillar, 528 tag and 14 topic hubs.

## [0.0.31] - 2026-11-04

### Changed

- **One column system across every template**: the shared stylesheet in all 12 `_layouts/*.html` now defines three column widths and one fluid gutter: `--col-wide` (75rem, 1200px), `--col-read` (43.25rem, 692px) for long-form text, and `--col-mid` (60rem, 960px) as the single intermediate width, used only for centred display headings and centred hero copy that need more than the reading measure. `--gutter` runs from 20px at a 390px viewport to 60px at 1440px and is 80px from 1920px; `--frame-wide` is the wide column plus both gutters, for containers that pad themselves. `--pad-x`, `--max` and `--max-wide` stay as aliases. Ad-hoc container widths (760px, 1100px, 1120px, 1180px, 1200px, 1400px, 1440px, 640 to 1080px) now resolve to these tokens; component widths (forms, the hero clock stage, `ch` text measures) are unchanged. The nav, the H1 and the main column of every left-aligned template (home, `/iso20022-mcp/`, `/speaking/`, `/trust/`, `/case-studies/`, `/topics/`, `/articles/`, tag landings) now share one content edge: 20px at 390px, 54px at 1280px, 120px at 1440px and 928px at 3056px, where the edges were 22px to 340px apart before. Centred heroes (articles, `/about/`, `/research/`, `/library/`, `/suite/`, `/projects/`, `/contact/`, `/privacy/`, `/playlists/`) stay centred on the same axis. `/about/`, `/contact/`, `/playlists/`, `/articles/` and tag landings move from the 760px column to the wide column; articles and `/privacy/` use the 692px reading column. `/speaking/` and `/iso20022-mcp/` bands now run full width. The page CSS for `/speaking/`, `/iso20022-mcp/`, `/trust/`, `/contact/` and `/playlists/` changed at its source in `scripts/generators/gen_layouts.py`, and the other 11 layouts were regenerated from `_layouts/index.html`, so all 12 carry a byte-identical shared block. No `!important` was added and no colour changed. The visual-regression baselines in `.github/ci-tools/visual/baseline/` were refreshed on purpose.

## [0.0.30] - 2026-11-04

SEO recovery after the 11 Sep 2026 site-wide quality demotion (Google impressions down 98%). Technical fixes plus the locale cut the owner approved.

### Changed

- **10 locales stay indexable, 24 go `noindex`**: `_data/seo/locale-indexing.json` is the one place that lists the locales search engines may index: English plus `zh-hans`, `zh-hant`, `fr`, `ko`, `es`, `ru`, `ja`, `it`, `cs` and `de` (the top ten by Google impressions, 1 Jun to 10 Sep 2026). Every page of the other 24 active locales now carries one merged `<meta name="robots" content="noindex, follow, ...">`, emits no hreflang links, and is gone from `sitemap.xml`; no page anywhere emits an hreflang alternate for them. The pages stay live and the language switcher still links each one to the translation of the current page. New pass: `scripts/postbuild/finalize_seo.py` with `postbuild_lib/locale_indexing.py`, run after `fix_lang_switcher.py`. `sitemap.xml` drops from 7,679 to 2,423 URLs (233 English + 10 x 219).
- **HTML is cached at the Cloudflare edge for 10 minutes**: the lang-router Worker fetches page navigations with `cf.cacheEverything` and `cacheTtlByStatus` (200 for 600 s, every other status not stored), so a crawler burst no longer reaches GitHub Pages, which answered 30 of 40 parallel requests with HTTP 429. 600 s matches GitHub Pages' own `max-age=600`, so no purge-on-deploy step is needed. Locale redirects are decided before any origin fetch and are never cached; browsers still get `max-age=0, must-revalidate`. Code in the new `workers/edge-routes.js`, covered at 100% with `lang-router.js`.

### Fixed

- **Renamed locale URLs answer one 301**: the 3,170 meta-refresh stub pages left by the ADR-0012 slug localisation (Search Console: 3,804 "Page with redirect") are now answered by the Worker with a single-hop 301 to the final URL, from `worker-assets/redirects.json`. `scripts/build_worker_assets.py` derives that map from the built stubs, collapses chains and rejects loops or off-site targets. The stubs are still built as a fallback for when the Worker or its assets binding is unavailable.
- **Real sitemap `<lastmod>`**: 3,795 of 7,679 URLs shared `2026-05-11`. Each URL now carries its source front-matter date (`last_reviewed`, then `last_build_date`, then `date`; a translation shares its English source's date), or for a listing page the newest date among the articles it links to, or no `<lastmod>` at all. Never the pinned build date. The largest single date now covers 14.5% of URLs (352 of 2,423), and every one of them is dated by its own front matter (31 articles reviewed on 2026-05-11, in 11 languages) or by an article it lists. A gate fails if any date covering more than 5% of URLs includes one that has neither source.
- **Unique titles and descriptions**: paginated listings get their localised "Page N of M" label, listing pages get the site name and lead their description with their own title, values shared across locales get the locale's native name, and values shared within a locale get the publication date or slug. Duplicate titles among indexable pages: 85 groups (287 pages) to 0; duplicate descriptions: 74 groups (2,265 pages) to 0.

### Added

- **Build-output gates** (`tests/unit/test_seo_recovery_output.py`): every noindex-locale page is `noindex`, no indexed page is (bar utility pages and stubs), at most one robots meta per page, the sitemap lists exactly the indexed locales, no hreflang targets a noindex locale, titles and descriptions are unique, no lastmod date over 5% of URLs includes an unsourced one, and every stub is in the Worker redirect map with no chains, loops or dead targets.

## [0.0.29] - 2026-11-03

Two fixes merged to `main` between 0.0.28 and 0.0.30, released under this number so the version series has no gap (the `feat/v0.0.29` branch shipped as 0.0.31).

### Fixed

- **Save PDF opens the print dialog at once** ([#515]): the article action rail's "Save PDF" button opens the browser's print dialog, laid out by the existing print stylesheet, instead of a server-rendered download that hung for over 20 seconds. The Fly.io PDF service, its Worker route and its settings are removed.
- **A pa11y page-load timeout is retried once** ([#516]): one slow page on a runner no longer fails a deploy; a WCAG violation, or a second timeout on the same page, still fails the shard and the merge gate.

## [0.0.28] - 2026-11-02

### Security

- **pdf-render outbound URL guard (CodeQL #87, py/partial-ssrf)**: `fly/pdf-render/app.py` builds the article path in a new `_article_path` helper that checks `slug` and `lang` with separate `fullmatch` guards, each dominating every use of its value. The previous combined `or` guard let `lang` reach the URL unchecked on its falsy branch, which CodeQL reported. Valid and invalid inputs give the same URLs and the same 400s as before.

### Fixed

- **pa11y retries a page-load timeout once before failing**: `scripts/seo_and_audit/pa11y_run_shard.py` exited 0 when pages had issues and failed only on a wedged or crashed browser, so the shard step never ran `pa11y_retry_flakes.py` and a single "Navigation timeout" went straight to the merge gate. That is how the post-merge run of #515 on main failed on one Polish article that loads in 0.7 s live. The runner now exits 1 when any page has issues, as `pa11y-ci` does: a timeout is re-audited once and cleared from the shard report if it passes, and a real violation, or a second timeout, still fails the shard.
- **pa11y merge gate checks every shard**: the "Merge pa11y, Lighthouse, deploy" job downloaded the shard reports with `merge-multiple: true`, and every shard writes `pa11y.shard.json`, so the last download overwrote the rest and the gate checked one random shard. It now downloads one directory per shard, sums every report, and prints per-shard and total URL and error counts.
- **`/iso20022-mcp/` simulator fallback contrast in dark mode**: once `<iso20022-simulator>` attaches its shadow root it now removes the light-DOM fallback paragraph. With no `<slot>` the paragraph stopped rendering but kept the initial black text, which the dark-mode pa11y sweep measured at 1.07:1 against the 7:1 WCAG2AAA floor. Without JavaScript the paragraph still shows, at 13.3:1 (dark) and 11.4:1 (light).

### Removed

- **Server-side PDF rendering**: the article "Save PDF" control is now a `data-print` button that opens the browser print dialog, and the `@media print` stylesheet lays the article out for "Save as PDF". It was a link to `/api/pdf/<slug>.pdf`, proxied by `workers/pdf-proxy.js` to a WeasyPrint service on Fly.io that was never deployed under an app this site owns: the live route hung for over 20 s before `main.js` fell back to the same print dialog. Removed `fly/pdf-render/`, `workers/pdf-proxy.js` and their tests, the `/api/pdf/` Worker route and its link-audit exemptions, and the `PDF_RENDER_BASE` and `PDF_ORIGIN_TOKEN` Worker settings. The action rail no longer needs a canonical URL, which it only read to build the PDF link. Old `/api/pdf/` URLs answer 404 once the Worker is redeployed.

### Changed

- **Dependencies (#514)**: `ruff` 0.17.3, `mypy` 2.4.1, `types-PyYAML` 6.0.12.20261030, `cyclonedx-bom` 7.6.0 and `pytest` >=9.2.0 in `requirements-dev.txt`, with `requirements-dev.lock` regenerated so the lock-agreement gate passes.

## [0.0.27] - 2026-11-02

### Fixed

- **External link audit separates bot blocks from link rot (#510)**: `scripts/seo_and_audit/audit_links.py` now classifies each result. A 401, 403 or 429, or a dropped connection (`RemoteDisconnected`, `ConnectionResetError`), is listed as unverifiable under a `  ? [` prefix and no longer counts toward the monthly tracking issue; 404, 410, other 4xx, 5xx, timeouts and DNS failures stay broken. A `URLError` is labelled with its cause (`URLError(gaierror)`) so a DNS failure and a reset can be told apart. The "summarise with AI" prompt links (`chatgpt.com/?q=`, `claude.ai/new?q=`, `perplexity.ai/search/new?q=`) are skipped as share endpoints. Nine of the ten links in #510 were bot blocks; the tenth, the `treasurers.org` 404, was repointed to its Wayback snapshot in 0.0.26.
- **Fly.io app name**: `fly/pdf-render/fly.toml` names `sebastienrousseau-pdf-render`, the app the deploy handover creates, instead of `pdf-render`, which belongs to another account.

## [0.0.26] - 2026-11-01

### Added

- **Four October 2026 articles across 35 languages ([#509])**: published `2026-10-24-an-ai-s-attack-on-progression-free-sets-a-ledger-of-what-stalled`, `2026-10-25-agentic-ai-breaks-the-assumption-behind-every-task-exposure-forecast`, `2026-10-26-mystery-seeds-behind-nist-curves-were-never-hashes-claude`, and `2026-10-28-why-the-fca-is-regulating-ai-without-an-ai-rulebook`, together with all 136 localised editions across 34 non-English locales, updated topic clusters, and romanisation lexicon entries for `ja`, `zh-hans`, and `zh-hant`.
- **ISO 20022 MCP Suite architecture matrix, 2027 FAQ, and structured data ([#509])**: expanded `/iso20022-mcp/` with a 9-server architecture and clearing rail matrix (documenting the 7-meta-tool gateway pattern and ~94% token reduction), a 6-question accordion on 2026-2027 SWIFT CBPR+ structured/hybrid postal addresses (`TwnNm`, `Ctry`, `AdrLine`) and November 2027 E&I (`camt.056`/`camt.029`), and `SoftwareApplication` + `FAQPage` JSON-LD; added OpenAI Codex CLI, `streamable-http`, all 9 server CLI invocations, and the structured address repair recipe across `/suite/`, `/iso20022-mcp-docs/`, and `/iso20022-mcp-recipes/`.

### Changed

- **Dependencies ([#507], [#508])**: `ruff` 0.17.1 to 0.17.2 in `requirements-dev.txt`, with `requirements-dev.lock` regenerated so the lock-agreement gate passes; `actions/setup-python` 7.0.0 to 7.1.0 across seven workflows; and `github/codeql-action` 4.39.0 to 4.39.1 in the CodeQL and Scorecard workflows.

### Fixed

- **Landscape-only article banners ([#509])**: `scripts/editorial/pick_banner.py` now parses `VP8`, `VP8L`, and `VP8X` WebP dimensions and excludes portrait and square assets (`width <= height`) during inventory collection; replaced seven portrait stock banners across English and all 34 locale editions with `2584x1597` landscape photographs.
- **Social card metadata on `story` and `page` layouts ([#509])**: `story.html` now emits `<meta name="banner-src" content="{{banner}}" />` so `/iso20022-mcp-docs/`, `/iso20022-mcp-reference/`, and `/iso20022-mcp-recipes/` publish full-bleed raster `og:image` / `twitter:image` cards instead of share-button icon fallbacks, and `postbuild_lib.seo.clean_meta_description` repairs truncated body scrapes on non-BlogPosting `og:description` and `twitter:description` tags.
- **WeasyPrint PDF subresource SSRF guard, size cap, and asset cache ([#509])**: `fly/pdf-render/app.py` now supplies a custom `safe_url_fetcher` to WeasyPrint that enforces HTTPS-only allowlisted hosts (`sebastienrousseau.com`, `www.sebastienrousseau.com`, `cdn.cloudcdn.pro`), caps subresource payloads at 10 MiB (`MAX_ASSET_BYTES`), caches immutable `/fonts/*` and `/_csp/*` assets in memory, and supports optional `X-Origin-Verify` token authentication, backed by hermetic unit tests in `tests/unit/test_pdf_render.py`.
- **Edge API security headers and ASN denylist cleanup ([#509])**: `workers/lang-router.js` wraps early-return API responses (`tryActivityPub`, `tryMCP`, `tryPDF`, and `tryClock`) with `withApiSecurityHeaders` (`Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, and a sandboxed `Content-Security-Policy`), and `workers/security.js` removes the duplicate `16276` ASN entry.
- **Agent API canonical URLs, provenance digests, and postbuild ordering ([#509])**: `scripts/generators/build_agent_api.py` now emits canonical trailing-slash URLs (`https://sebastienrousseau.com/<stem>/` and `https://sebastienrousseau.com/about/`) instead of `/index.html`, includes deterministic `content_sha256` source digests and `sigstore_bundle` URLs on every post entry, and runs immediately after `postbuild.py` in `build.sh` so `word_count` is populated on clean builds.
- **MCP `server_info` discovery, PDF proxy origin token, and parallel JSON-LD audit ([#509])**: `workers/mcp.js` adds `GET /mcp/v1/server_info` exposing MCP protocol version `2025-06-18`, capabilities, and tool descriptors; `workers/pdf-proxy.js` forwards `X-Origin-Verify` when configured; `scripts/seo_and_audit/validate_jsonld.py` adds `--jobs` (`-j`) parallel validation via `ThreadPoolExecutor`; and `_layouts/main.js` scopes homepage lens title/description overrides to `#home-content` while keeping `#mcp-faq` anchored at the tail of `/iso20022-mcp/`.
- **`/api/pdf/*` no longer hangs into a 502**: Search Console reported 678 PDF URLs as 5xx. The Worker proxied to a hard-coded `https://pdf-render.fly.dev`, which does not run `fly/pdf-render` (it answers `/healthz` with an empty 204 and Node `helmet` headers, and never answers a `/render` GET), so each request waited about 60 s for the edge to give up. `workers/pdf-proxy.js` now reads the renderer from the `PDF_RENDER_BASE` Worker variable (503 at once when unset), aborts the upstream fetch after 10 s with a 504, and sends `X-Robots-Tag: noindex, nofollow` on every PDF response. The Save PDF link is `rel="nofollow"` instead of `rel="alternate"`, and carries the locale (`/api/pdf/<lang>/<slug>.pdf`), which `fly/pdf-render/app.py` now accepts as `lang=`; before, every translated article's PDF would have 404ed because its slug only exists under its locale prefix.
- **Sitemaps list only indexable URLs; utility pages are `noindex`**: the root sitemap listed all 34 locale `/404/` pages and every locale `offline` / `thanks` fork, because the exclusion list only named the EN and FR paths, and ssg stamps every page with a robots meta that lacks `noindex`, so `/404/` and its forks answer 200 as indexable pages (5 Soft 404s in Search Console). New `postbuild_lib/indexability.py` sets `noindex, follow` on the 404, offline and thanks pages of every locale, then prunes every sitemap entry that does not render, is a redirect page, is `noindex`, or canonicalises elsewhere. `tests/validation/test_sitemap_indexable.py` gates it in `build.sh`.
- **Redirects for crawled dead URLs**: the Worker 301s a doubled locale prefix (`/nl/th/<slug>/`, `/zh-hant/zh-hant/<slug>`), left in Google's crawl queue by the rewriter bug fixed in #464, to the second locale with the trailing slash added. `_data/redirects/articles.json` adds `/2018-01-09-undpasanding-the-technology-behind-blockchain/`, `/sv/gjord-med-statisk-sajtgenerator/` and `/id/dibuat-dengan-generator-situs-statis/`. `/2026-05-29-fhe-banking-analytics-confidential-compute-2026` stays a 404: that article was never published. `postbuild_lib.internal_links.canonicalise_absolute_self_links` now adds the trailing slash to locale article links too (`…/he/2026-06-07-<slug>`), which it skipped, so every locale article's related-reading links each cost a 301.
- **Dead citation and CodeQL notes**: the `treasurers.org` May 2026 payments-landscape post (404, issue #510) is repointed to its Internet Archive snapshot in 140 posts, and `tests/unit/test_postbuild_assets.py` no longer imports `postbuild_assets` both ways (CodeQL `py/import-and-import-from`, 4 alerts).
- **Advisories in the CI tooling locks**: `msgpack` 1.2.1 to 1.2.3 in `requirements-dev.lock` (CVE-2026-114613) and `qs` 6.16.0 to 6.17.0 in `.github/ci-tools/lighthouse/package-lock.json` (GHSA-6pq8-jhm2-2vcw, via `overrides`). Both `pip-audit` and `npm audit` report 0 vulnerabilities across all lockfiles.

---

## [0.0.25] - 2026-10-27

### Added

- **`--rederive-slugs` redirects live URLs ([#506])**: the 10 articles published from 2026-09-15 to 2026-10-13 are live in 34 locales with English bodies and titles, so translating them renames 340 locale URLs. ADR-0012 makes each such rename an individually redirected change, so when the old locale post exists on `origin/main` the step now adds `old -> new` to `_data/redirects/articles.json` and retargets any redirect that pointed at the old slug, so no chain forms. A stub that was never published is renamed without a redirect.

### Fixed

- **No layout shift when the "Read as" control appears ([#506])**: the control ships `hidden` and `main.js` reveals it once its buttons are wired, about 300 ms after navigation. On desktop it sits inside the first view, so the reveal moved the content below it by 18 px, a cumulative layout shift of 0.0032 on the home page. With scripting enabled its space is now held, invisible, from the first paint; with JavaScript off it stays hidden as before.
- **The home page headline is measurable at any time of day ([#506])**: each badge on the hero clock held every value as a column of labels (61 for the minutes, 13 for the hours), clipped to the badge. The clip hides the column from view but not from layout, so at some angles the minute hand's box reached over the headline, where axe could not measure its contrast: the page's accessibility check passed or failed by the time of day. Each drum now holds two labels, the value shown and the next, and the clock renders pixel-identical.
- **Numbered lists render as lists in bn, mr and fa ([#506])**: 10 posts had their ordered-list markers converted to native digits (`১.`, `१.`, `۱.`). CommonMark opens a list only on ASCII digits, so each list rendered as one paragraph starting with the marker. The markers are ASCII again, and the pipeline-artefacts gate now fails on a native-digit marker.
- **No links to English articles that never existed ([#506])**: 384 links in 169 posts named five English slugs no post ever had (a guessed `-vs-` slug for the humanoid robotics article, a misspelt Kyber slug, two invented slugs and a Polish slug without its `/pl/` prefix), and each served a 404. They now name the real article, the Polish post's own URL fields carry `/pl/`, and the URL-integrity gate fails on any link to an English article that is neither a post nor a redirected retired slug.

---

## [0.0.24] - 2026-10-24

### Added

- **`translate_post.py <slug> --rederive-slugs` ([#504])**: locale stubs are named from the English title, and translating the title left the file name behind, so `test_slug_derivable` failed every translated copy. The new step derives each locale's slug from its translated title, renames the post, rewrites its `url`, `permalink` and `id`, and updates `slugs.json`. A title that derives no slug is reported, so the romanisation lexicon can be extended; `romanisation-lexicon.json` gains 45 words for Japanese, Chinese, Thai, Arabic and Hebrew titles. `publish-today.md` runs it as step 6c.

### Fixed

- **Furniture labels in locale stubs ([#504])**: `translate_post.py` copied the English body into each stub, so the post-lead and author-card `aria-label`s stayed in English and `test_i18n_labels` failed the build. Stubs now take each locale's `labels.json` values when they are written.
- **`pick_banner.py` follows the live CDN layout ([#504])**: its default inventory pointed at `Code/Public/CDN/cloudcdn.pro`, which no longer exists, and it printed `/api/transform` URLs, which have answered 401 since that endpoint closed on 2026-06-23. The inventory now defaults to the `cloudcdn.pro` checkout beside this one (`CDN_INVENTORY` still overrides it), the picker prints the direct `/stocks/images/` URL, and the `-320`/`-640`/`-1200`/`-1920` size variants are no longer offered as banners. `--width` and `--quality` are gone with the transform URL. `publish-today.md`, `docs/publishing.md` and `docs/i18n.md` now give the same path and URL rule and count 35 languages (34 locales), not 28.
- **`CITATION.cff` release date**: `date-released` still read 2026-10-15 (0.0.21); it now reads 2026-10-24, the date 0.0.22 and 0.0.23 were released.

---

## [0.0.23] - 2026-10-24

### Changed

- **Shared postbuild names made public ([#503])**: `article_furniture.py` defined 19 module-level regexes and helpers that only other `postbuild_lib` modules use, all with a leading underscore. CodeQL's `py/unused-global-variable` reported each one and stayed quiet only through dismissed false positives, so any edit to one of their lines re-raised an alert (as with #286). They are now public names in the definitions and every import (`_csp_tag_re` becomes `CSP_TAG_RE`). No behaviour changes; CodeQL's query on `scripts/postbuild` goes from 19 findings to 0.

### Fixed

- **Advisories in the Python locks ([#503])**: `pip-audit` flagged packages in two hash-pinned locks, each fixed by moving only the affected package to its patched release (`uv pip compile -P`, the command `scripts/security/lock-deps.sh` runs). In `requirements-dev.lock` (CI tooling): `certifi` 2026.6.17 to 2026.10.23 (a revoked eMudhra root, GHSA-6q48-6c7w-9gw2), `filelock` 3.29.4 to 4.2.4 (three lock-file advisories) and `urllib3` 2.7.0 to 2.8.0 (three). In `fly/pdf-render/requirements.lock` (the PDF service): `pillow` 12.3.0 to 13.0.0 (37 decoder and parser advisories; 13.0.0 is the first fixed release), `brotli` 1.2.0 to 1.2.1 (two decoder out-of-bounds writes, CVE-2026-111497 and GHSA-9v8h-qqgm-4m35), `werkzeug` 3.1.8 to 3.1.9 (`safe_join`, GHSA-g6x2-hccm-hh4m), and the same `certifi` and `urllib3`. Both locks install with `--require-hashes` and audit clean; WeasyPrint 70 renders a PDF with an embedded image under Pillow 13.

---

## [0.0.22] - 2026-10-24

### Changed

- **Homepage 10/10 design and editorial overhaul ([#496])**: Replaces the hero lead with a clear executive credential band, restores the six institution brand logos (`HSBC`, `PayPal`, `Barclays`, `Shazam`, `AKQA`, `Virgin`), promotes three flagship production repositories (`Static Site Generator`, `Pain001`, `ISO 20022 Rust Ecosystem`) into proof cards, consolidates the three domain pillars into scannable cards, and translates the updated structure across all 34 non-English locales.
- **Layouts re-synchronised with the `ssg-themes` theme (`make theme-sync`, ADR-0014)**: Brings the theme's gallery-gate work back to the site. A first view paints in the metric-matched system faces and no webfont sits on the path to first paint: `main.js` fetches the webfonts after `load`, and `theme-init.js` switches to them on later views (`font-display: optional`, no swap). Also AAA contrast on the playlist hero (opaque text tints and a scrim), wider reference-table labels, `prose` on page bodies (1.5-line paragraph spacing, WCAG 1.4.8, for running text only: classed component paragraphs such as a card's date line keep their spacing), and explicit dimensions on the story hero image.
- **Webfonts trimmed to their declared weights**: The eight WOFF2 files drop unused variable-axis ranges, 569 KB to 387 KB in total (`newsreader-latin.woff2` 131,848 to 95,032 bytes).
- **Client logos served at display size**: The six homepage and About logos come from `/_csp/logo-*.webp` at 190 x 64 (2 to 8 KB each) instead of the CDN originals (80 to 547 KB each, about 1.5 MB together), and the homepage rail loads them lazily.
- **Dependencies ([#497], [#498])**: `ruff` 0.17.0 to 0.17.1, with `requirements-dev.lock` regenerated by `scripts/security/lock-deps.sh` (the Dependabot PR changed only `requirements-dev.txt`, so the lock-agreement test failed), and `github/codeql-action` 4.38.3 to 4.39.0 in the CodeQL and Scorecard workflows.

### Fixed

- **English on translated pages is marked as English (WCAG 3.1.2)**: Up to `ssg 0.0.68` every Markdown body sat in `<div lang="en">`, which declared every body on 646 locale pages English, translated or not. `ssg 0.0.69` drops that wrapper, which left the parts still in English (the tags page, topic-page article cards and headings, a few homepage strings) declared in the page's language. `scripts/postbuild/mark_untranslated_english.py` now gives `lang="en"` to every text node of three or more words, inside `<main>` of a translated page, that appears verbatim on an English page. On the CI build of the merged branch that is 90,887 text nodes on 5,811 pages; the 2,792 retired-article redirect pages that `postbuild.py` copies from their targets afterwards carry the same marks. Topic-page tag eyebrows ("AI · Research · Innovation") are built from tag names that appear on no English page, so they stay unmarked.
- **Homepage frontmatter ampersand encoding ([#496])**: Uses literal `&` instead of `&amp;` in `_posts/index.md` `item_title` and `apple-mobile-web-app-title` so `ssg 0.0.68` does not emit double-encoded `&amp;amp;` in `<meta name="apple-mobile-web-app-title">` across the 35 homepage editions.
- **First visits loaded the page twice**: The service worker claims the page on its first install, which fires `controllerchange`, and `main.js` reloaded on every such event. It now reloads only when a worker replaces an earlier one. Mobile Lighthouse on the homepage moves from 0.81 to 0.91 to 1.0 in four runs of five.
- **Client logos in dark mode**: The rail took the light surface while each tile stayed dark, so the gaps showed as white bars and dark wordmarks sat on dark tiles. Each tile now takes the light surface, Barclays and Virgin are darkened to match the other wordmarks, and on phones the tiles keep room for the image (a 22 px height under 18 px of padding left none).
- **Multi-line links in grid rows**: Links inside `main.prose` text are inline blocks (so a wrapped link never overlaps the line below), and an inline block's baseline is its last line. In the /trust/ records the title link wraps to three lines, and the row's baseline alignment pushed the organisation, date and role 44 px down to that last line. The links now align to the top of their line, so a row aligns on the title's first line.
- **Card grids squeezed to text width**: `main.content ol, ul` take the article measure (`--measure-article`), which also caught two card grids: the four steps on /iso20022-mcp/ and the migration cards on /iso20022-mcp-docs/ sat in about 665 px of a 1,120 px column, and words broke mid-word ("Submissio n", "co nvert_mt942"). Both grids now take the full width; plain lists keep the measure.
- **Fallback faces matched to the webfonts**: A first view now paints in the fallback faces, so their widths show. `Newsreader Fallback` (Georgia) was set at 104%, which made headings 4 to 6% wider than Newsreader; measured on the site's 192 Newsreader headings it is now 99%. `JetBrains Mono Fallback` named `local('Menlo')`, which Chrome does not resolve, so the face never loaded; it now names `Menlo Regular` and `Menlo-Regular`.
- **Legacy CDN paths for the static site generator**: The brand rename from Shokunin rewrote the project's CDN codename `shokunin` in the postbuild URL fixer to `Static Site Generator`, which no path can match, so `/shokunin/images/...` URLs were no longer moved to `/clients/shokunin/v1/...`. Two unit tests failed whenever the per-process string hash put that entry first in the set.
- **Homepage on phones and against the theme gallery's gates**: The three links that ask an AI assistant about the work were 42 px tall and are now at least 44 px (WCAG 2.5.5); card title links are at least 44 px wide, where a title as short as "QRC" (/projects/) measured 43 px in the fallback face; the three credential links under the headline each stay on one line, where a wrapped link's box overlapped its neighbour on phones; the AI kicker is 12 px (was 11.5 px); and the audience band above the offer cards keeps its buttons clear of the cards' rounded top edge, which is pulled 18 px up over it and covered the bottom of a focused button at 768 and 900 px (WCAG 2.4.12); the "Get in touch" eyebrow over the closing photograph is a lighter cyan (#9adcff, was #5ac8fa) and measures 7.33:1 where it measured 5.77:1, under AAA's 7:1; and revealed sections and cards end on `filter: none` instead of `blur(0)`, which looks the same but no longer leaves a stacking context that made axe read the offer cards as covered by their own container. The theme gallery's AAA, responsive and pa11y gates found them.
- **Homepage under the first TCP window**: The hero clock's 123 background dots and 74 odometer digits are drawn by `main.js` from the same values instead of shipping as SVG markup, so the homepage is 13.8 KB gzipped rather than 15.3 KB and fits the first TCP window (about 14.6 KB), saving a round trip before first paint. The clock is identical once the script has run; without JavaScript it shows its dial and hands.
- **Advisories in the CI tooling lockfiles**: Dependabot flagged three packages in `.github/ci-tools/`. `zod` before 4.6.6 can exhaust memory validating oversized collections (GHSA-mrhx-c7xc-m3w5, all three tools); `undici` before 6.29.1 (pa11y) and `body-parser` before 1.20.9 (Lighthouse) are patched by raising or adding `overrides`. `zod` comes only through `chromium-bidi`, which no stable release moves off zod 3, so the override takes it across a major: `chromium-bidi` loads only for WebDriver BiDi, and the three tools drive Chrome over CDP, where neither package is loaded. Each tool installs from its new lockfile with `npm audit` at 0 and was run end to end against Chrome.

---

## [0.0.21] - 2026-10-15

### Highlights

- **Live profile clock Worker route and cookie resilience ([#488], [#492])**: Adds `GET /api/clock/hero-<light|dark>.svg` on the Cloudflare Worker and handles undecodable `pref-lang` cookies gracefully instead of returning HTTP 500.
- **`ssg-themes` layout synchronisation and three-state theme control ([#492])**: Synchronises all 12 layouts from `ssg-themes.github.io` (`make theme-sync`, ADR-0014) with a three-state colour-scheme control (`system`, `light`, `dark`), 44 px tap targets, and on-demand Spotify embeds.
- **Documentation consolidation and release version gate ([#493])**: Consolidates `project-docs/` into `docs/`, adds `AGENTS.md`, `DEVELOPMENT.md`, `SUPPORT.md`, and `CITATION.cff`, and enforces version agreement via `scripts/security/verify-release-versions.sh`.

---

## [0.0.20] - 2026-09-03

### Highlights

- **`Apache-2.0 OR MIT` dual licensing and DCO governance ([#442], [#476], [#477], [#478])**: Dual-licenses the repository under `Apache-2.0 OR MIT` with SPDX headers on every source file, adds `GOVERNANCE.md`, `ROADMAP.md`, and `CODE_OF_CONDUCT.md`, and enforces DCO sign-off.
- **100% 34-locale body and slug localisation ([#441], [#445], [#449], [#451], [#454], [#474])**: Empties the body-translation and English-title backlogs across all 34 non-English locales, localises every article URL slug, and restores 128 retired URLs as redirect pages.
- **Schema.org `Dataset` distributions and byte-identical builds ([#458], [#462], [#472], [#479])**: Publishes index articles as `Dataset` entities advertised in `llms.txt`, pins the build clock for reproducible builds, and raises `scripts/` test coverage to 95% (94% floor).

---

## [0.0.19] - 2026-08-21

### Highlights

- **Zero Dependabot alerts and 6-shard `pa11y` CI ([#387], [#408], [#411], [#419])**: Clears all open npm and Python Dependabot advisories across CI tooling and fans `pa11y` out across 6 light shards with per-shard timeouts.
- **178 locale re-translations and canonical internal links ([#400], [#407])**: Re-translates 178 articles into their target locales and canonicalises internal links across all templates and posts.
- **`ssg 0.0.50` drift tracking and full site audit closure ([#425], [#430], [#436])**: Enforces the pinned `ssg` version in CI, derives `robots.txt` sitemaps and article counts from build data, and closes 19 findings from the full site audit.

---

## [0.0.18] - 2026-07-18

### Highlights

- **35-locale expansion ([#363], [#364], [#365], [#367])**: Scaffolds and activates Persian (`fa`), Marathi (`mr`), Tamil (`ta`), Telugu (`te`), Malay (`ms`), Greek (`el`), and Hungarian (`hu`) with self-hosted Noto Sans Tamil and Telugu fonts.
- **Enterprise ISO 20022 MCP hub and interactive simulator ([#374], [#377], [#378], [#379])**: Ships `/mcp/` with a multi-client configuration grid, enterprise trust pack, schema viewer, and interactive ISO 20022 message simulator.
- **0.95 Lighthouse performance gate and 35-locale switcher ([#361], [#380], [#384])**: Promotes the Lighthouse performance threshold to 0.95 and resolves audit-driven localisation, SEO, and accessibility gaps across all 35 locales.

---

## [0.0.17] - 2026-07-08

### Highlights

- **Interactive DX tools ([#338], [#339], [#340], [#341])**: Launches the audience path selector (boards, engineers, regulators), client-side on-site search, `/changelog/` and `/status/` endpoints, and interactive self-assessment index scorecards.
- **Institutional brand pivot (`/speaking/` and `/trust/`) ([#351])**: Adds dedicated `/speaking/` and `/trust/` pages with credential graphs, live KPI metrics, and Apple-Newsroom homepage 'What's new' styling.
- **Formal threat model and structured-data CI gate ([#357], [#358], [#359])**: Adds `CONTRIBUTING.md`, a STRIDE threat model, gzipped Lighthouse CI fixtures, and automated JSON-LD validation across all locales.

---

## [0.0.16] - 2026-07-03

### Highlights

- **`make verify` repository-integrity suite ([#291])**: Chains lint, strict typecheck, build, unit tests, JSON-LD validation, internal link audit, and CycloneDX SBOM generation into a single pre-deploy gate.
- **Modular `postbuild_lib` decomposition (<800 LOC per file)**: Extracts `feeds`, `_i18n`, `hreflang`, `citations`, `sharing`, `navigation`, `content_blocks`, `html_passes`, `postbuild_assets`, and `postbuild_transforms` with comprehensive unit test suites.
- **244 backlog translations across 6 locales ([#294])**: Completes full article body translations across Indonesian, Ukrainian, Bengali, Hausa, Romanian, and Yoruba.

---

## [0.0.15] - 2026-06-30

### Highlights

- **Pinned toolchains and one-command `make bootstrap` ([#261], [#278])**: Pins Python, Node, Rust, and `ssg` toolchains via `mise.toml`, hash-pins all Python and npm lockfiles, and SHA-pins every GitHub Actions workflow.
- **Strict `mypy` typecheck gate and operations runbooks ([#262], [#276])**: Enables `mypy --check-untyped-defs` on the type-clean tier and adds rollback, CI-flake triage, and incident-response runbooks.
- **CodeQL and OpenSSF Scorecard remediation ([#281], [#282], [#286])**: Resolves SSRF, regex sentinel, DOM XSS, and tag-filter CodeQL alerts and scopes CI token permissions per job.

---

## [0.0.14] - 2026-06-21

### Highlights

- **Authority playbook and case studies ([#212], [#213])**: Adds `/case-studies/` with independent evaluation benchmarks, tactile Problem-Approach-Outcome project cards across 27 locales, and expanded 14-cluster `/topics/` taxonomy.
- **4-way matrix-sharded `pa11y` CI with semantic cache ([#224], [#230])**: Normalises CSP hashes in the `pa11y` cache and shards accessibility sweeps across 4 CI runners.
- **Cloudflare Worker KV free-tier policy**: Adds write-coalescing, binding audits, and free-tier quota guards for Cloudflare Worker KV storage.

---

## [0.0.13] - 2026-06-15

### Highlights

- **FT-Professional editorial overhaul ([#201])**: Redesigns article typography, executive summaries, and citation blocks across the publication catalogue.
- **End-to-end Mermaid v10 diagram engine ([#198])**: Supports dark and light themes in all Mermaid diagrams with static hex palette initialisation.
- **`build_translations` package at 100% coverage**: Splits `build_translations.py` into a tested package at 100% coverage, makes `scripts/lib/_frontmatter.py` the canonical frontmatter parser, and adds per-locale PR translation summary comments.

---

## [0.0.12] - 2026-06-07

### Highlights

- **Self-hosted variable fonts and CLS-safe metrics ([#169])**: Self-hosts Inter, Newsreader, and JetBrains Mono with size-adjusted fallback metrics and reads actual `og:image` dimensions to keep CLS below 0.1.
- **ActivityPub actor and PQC key-size WASM lab ([#171], [#172])**: Ships WebFinger, actor, inbox, and outbox endpoints on the Cloudflare Worker and launches the interactive `/labs/pqc-key-sizes/` estimator.
- **`ssg v0.0.40` migration and naming convention linter**: Upgrades the build pipeline to `ssg v0.0.40`, unifies the repository structure, and enforces file and script naming conventions in `make lint`.

---

## [0.0.11] - 2026-06-02

### Highlights

- **Google News `NewsArticle` JSON-LD ([#165])**: Reshapes posts within 48 hours of publication into Google-News-compliant `NewsArticle` nodes linked to `#person` and `#organization`.
- **Editorial standards and accountability page ([#163])**: Launches `/editorial/` with `EditorialPolicy` and `CorrectionsPolicy` schemas, a 5-tier primary-source hierarchy, 48-hour corrections clause, and Sigstore verification instructions.
- **Named typography tokens and idempotent TOC injection ([#162], [#166])**: Introduces `--type-display`, `--type-body`, and `--type-mono` CSS custom properties, makes H2 anchor and TOC injection idempotent, and strips duplicate body H1 headings.

---

## [0.0.10] - 2026-06-01

### Highlights

- **INP-aware Core Web Vitals Lighthouse gates ([#159])**: Enforces `total-blocking-time <= 200 ms`, `largest-contentful-paint <= 2500 ms`, and `cumulative-layout-shift <= 0.1` as hard CI assertions under Lighthouse 12.
- **`/llms-ctx.txt` and per-category `robots.txt` ([#160])**: Adds a compact 80-line LLM context file, groups 30+ `User-agent` rules into five crawler categories in `robots.txt`, and documents the CC BY-4.0 bot policy at `/about/#bot-policy`.
- **Per-article inline language switcher ([#161])**: Renders native-script locale links with `lang`, `hreflang`, `rel="alternate"`, and RTL directionality directly below each article hero.

---

## [0.0.9] - 2026-06-01

### Highlights

- **`Person` and `Organization` entity graph ([#158])**: Adds ORCID `0009-0005-1434-284X`, three `EducationalOccupationalCredential` entries, 12 `DefinedTerm` authority nodes, and a standalone `#organization` node exposed at `/api/agents/organization.json`.
- **`TechArticle` and `ScholarlyArticle` auto-promotion ([#158])**: Upgrades dated research posts citing 6 or more primary-source authority domains (NIST, ISO, BIS, IETF, SWIFT, ECB) to `ScholarlyArticle` with native `citation` arrays.
- **Additive daily publishing and localized switcher SSR**: Auto-regenerates slug maps and homepage cards from `_posts/` on every build and server-renders localised article URLs into the language switcher.

---

## [0.0.8] - 2026-05-19

### Highlights

- **Minified assets and dual-digest SRI**: Minifies JS and CSS assets, preloads the homepage LCP portrait, and emits dual SHA-384 Subresource Integrity digests so Cloudflare Pages newline normalisation never breaks integrity checks.
- **Sigstore cryptographic article signing**: Publishes the repository cosign public key and activates per-article `.sigstore.json` bundle signing across all 46 dated research posts.
- **Privacy-first telemetry and contact forms**: Replaces Google Analytics with Cloudflare Web Analytics and routes contact and newsletter submissions through tracker-safe AJAX endpoints.

---

## [0.0.7] - 2026-05-16

### Highlights

- **28-locale internationalisation**: Expands the language-parametric translation pipeline (`build_translations.py`) from 2 to 28 live locales, including German, Arabic, Hebrew (RTL), Spanish, Simplified and Traditional Chinese, Japanese, Korean, Hindi, and Ukrainian.
- **Modular `postbuild_lib` at 100% test coverage**: Splits the postbuild monolith into focused domain modules (`seo`, `article_furniture`, `output`, `github_stats`) gated at 100% unit test coverage and McCabe complexity B or below.
- **Edge security Worker and AI discovery surfaces**: Adds the Cloudflare `lang-router` Worker, `TechArticle` and `SoftwareSourceCode` schemas, OpenPGP WKD, and curated AI discovery files.

---

## [0.0.6] - 2026-05-14

### Highlights

- **Apple Books-style `/papers/` and redesigned `/projects/`**: Introduces the `/papers/` publication showcase with the Enterprise Payment Automation Architecture (EPAA) white paper and a 5-section `/projects/` catalogue.
- **Automated JSON-LD, XML feed, and strict CSP validators**: Wires Schema.org JSON-LD validation, RSS/Atom/sitemap XML validation, and per-page Content Security Policy gates into the build pipeline.
- **Full French (`fr`) edition**: Ships the complete `/fr/` localised site with 42 translated articles, French URL slugs, localised navigation and footer chrome, and French XML feeds.
- **WCAG AAA contrast and self-hosted Skeletonic CSS**: Self-hosts Skeletonic CSS to eliminate cross-origin render blocking and brings light and dark themes to WCAG AAA (7:1+) contrast.

---

## [0.0.5] - 2024-05-12

### Highlights

- **`RustLogs (RLG)` and `Serde YML`**: Adds open-source project showcases and technical articles for `RustLogs (RLG)` and `Serde YML`.
- **Multimodal LLM (`MM1`) research and `TETRA` playlist**: Publishes research on multimodal LLMs (`MM1`) and adds the curated `TETRA` playlist.
- **`ssg v0.0.27` migration and PDF research archive**: Upgrades the static site compiler to `ssg v0.0.27`, repairs sitemap URL generation, and publishes 26 downloadable PDF research briefings.

---

## [0.0.4] - 2024-03-02

### Highlights

- **Audio Analyser and Àkàndé Voice Assistant**: Launches project pages and technical articles for Audio Analyser (`audioanalyser.co`) and the Àkàndé voice assistant.
- **Project index redesign**: Refactors the `/projects/` showcase UI and responsive card layout.
- **RSS validation and `ssg v0.0.26`**: Fixes RSS feed validation issues, cleans up WAVE accessibility attributes, and migrates the site to `ssg v0.0.26`.

---

## [0.0.3] - 2024-01-16

### Highlights

- **Post-quantum cryptography and Rust libraries**: Adds project pages and technical deep dives for `KyberLib`, `CRYSTALS-Kyber`, `DateTime (DTT)`, and the Quantum Fourier Transform.
- **Banking AI and quantum computing research**: Publishes the 2023 review of AI and quantum computing in banking and integrates Google Gemini LLM coverage.
- **WAVE accessibility and `ssg v0.0.23`**: Resolves WAVE web accessibility evaluation findings, integrates Google reCAPTCHA v2 on the contact flow, and upgrades to `ssg v0.0.23`.

---

## [0.0.2] - 2023-11-05

### Highlights

- **Articles hub and product showcase**: Adds the `/articles/` index, contact and thank-you flows, and product pages for Kaishi, AudioTextPro, and Skeletonic.
- **Hash Library (`HSH`) and `ssg v0.0.20`**: Publishes the quantum-resistant Hash Library (`HSH`) showcase and migrates the build pipeline to `ssg v0.0.20`.
- **Feed, canonical URL, and CSP hardening**: Repairs RSS XML generation, normalises W3C datetime metadata and canonical URLs, and removes inline `eval()` script execution under Content Security Policy.

---

## [0.0.1] - 2023-09-27

### Highlights

- **Initial static site foundation**: Establishes the repository structure, Markdown content pipeline, and custom layouts compiled with `ssg` (`v0.0.18`).
- **Core engineering library articles**: Publishes foundational technical articles on the Common (`CMN`) library, `LibMake` code generation, and password security.
- **Structured data and CSS validation**: Adds Schema.org JSON-LD structured data, metadata timestamps, and W3C CSS validation fixes across all templates.

---

[0.0.37]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.36...HEAD
[0.0.36]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.35...v0.0.36
[0.0.35]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.34...v0.0.35
[0.0.34]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.33...v0.0.34
[0.0.33]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.32...v0.0.33
[0.0.32]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.31...v0.0.32
[0.0.31]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.30...v0.0.31
[0.0.30]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.29...v0.0.30
[0.0.29]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.28...v0.0.29
[0.0.28]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.27...v0.0.28
[0.0.27]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.26...v0.0.27
[0.0.26]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.25...v0.0.26
[0.0.25]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.24...v0.0.25
[#515]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/515
[#516]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/516
[0.0.24]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.23...v0.0.24
[0.0.23]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.22...v0.0.23
[0.0.22]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/compare/v0.0.21...v0.0.22
[0.0.21]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.21
[0.0.20]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.20
[0.0.19]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.19
[0.0.18]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.18
[0.0.17]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.17
[0.0.16]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.16
[0.0.15]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.15
[0.0.14]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.14
[0.0.13]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.13
[0.0.12]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.12
[0.0.11]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.11
[0.0.10]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.10
[0.0.9]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.9
[0.0.8]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.8
[0.0.7]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.7
[0.0.6]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.6
[0.0.5]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.5
[0.0.4]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.4
[0.0.3]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.3
[0.0.2]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.2
[0.0.1]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/releases/tag/v0.0.1

[#496]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/496
[#497]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/497
[#498]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/498
[#503]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/503
[#504]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/504
[#506]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/506
[#507]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/507
[#508]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/508
[#509]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/509
[#158]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/158
[#159]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/159
[#160]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/160
[#161]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/161
[#162]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/162
[#163]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/163
[#165]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/165
[#166]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/166
[#169]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/169
[#171]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/171
[#172]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/172
[#198]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/198
[#201]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/201
[#212]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/212
[#213]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/213
[#224]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/224
[#230]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/230
[#261]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/261
[#262]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/262
[#276]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/276
[#278]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/278
[#281]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/281
[#282]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/282
[#286]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/286
[#291]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/291
[#294]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/294
[#338]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/338
[#339]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/339
[#340]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/340
[#341]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/341
[#351]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/351
[#357]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/357
[#358]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/358
[#359]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/359
[#361]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/361
[#363]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/363
[#364]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/364
[#365]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/365
[#367]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/367
[#374]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/374
[#377]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/377
[#378]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/378
[#379]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/379
[#380]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/380
[#384]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/384
[#387]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/387
[#400]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/400
[#407]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/407
[#408]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/408
[#411]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/411
[#419]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/419
[#425]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/425
[#430]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/430
[#436]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/436
[#441]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/441
[#442]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/442
[#445]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/445
[#449]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/449
[#451]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/451
[#454]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/454
[#458]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/458
[#462]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/462
[#472]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/472
[#474]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/474
[#476]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/476
[#477]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/477
[#478]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/478
[#479]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/479
[#488]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/488
[#492]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/492
[#493]: https://github.com/sebastienrousseau/sebastienrousseau.github.io/pull/493
