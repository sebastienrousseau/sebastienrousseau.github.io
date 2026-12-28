<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# sebastienrousseau.github.io - Plan

**All code-deliverable P0, P1, and P2 plan items, inline-Python removals, live Search Console 28-day ingestion, 60-character indexed title bounds, paired human/developer CTA gating, translation-error issue template, and gate-alignment gaps are now implemented and verified on `feat/v0.0.90` over `5c143ed4f2` (`v0.0.89` tagged), lifting the engineering average to 8.8 and Repository Standard average to 9.0; the remaining gaps to 10/10 are strictly external owner/human sessions, upstream repositories, GitHub plan limits, and organic search/CrUX traffic windows.**

This plan covers `sebastienrousseau/sebastienrousseau.github.io` at `5c143ed4f2` on 2026-12-28 (tag `v0.0.89`, branch `feat/v0.0.90`), its Cloudflare Worker in `workers/`, the site theme in `ssg-themes`, and the ISO 20022 MCP Suite product pages. Plan 4 averaged 6.6 across the five engineering categories and 6.4 on the Repository Standard on 2026-12-10; Plan 5 (`v0.0.86`, 2026-12-21) lifted both to 8.4; Plan 6 (PR #624, 2026-12-27) lifted them to 8.6 / 8.9; Plan 7 (`v0.0.89`, PR #626, 2026-12-27) eliminated all inline Python from `build.sh`, ingested live 28-day Search Console impressions from `search-weekly.csv` into `_data/editorial/audit-2026-12.yml`, verified 9 live Cloudflare zone/DNSSEC/TLS controls in `docs/WEBSITE-RUNBOOK.md`, and shipped the FINOS QSBS submission package and human audit protocols (Engineering 8.8 / Repository Standard 9.0); Plan 8 (`feat/v0.0.90`, 2026-12-28) closes the final three literal Plan 4 code bars (`.github/ISSUE_TEMPLATE/translation_error.md`, paired human + developer CTA verification in `test_conversion_forms.py`, and `TITLE_MAX = 60` across all 471 indexed pages).

| Field | Value |
| --- | --- |
| Status | Accepted |
| As of | 2026-12-28 |
| Baseline | `sebastienrousseau/sebastienrousseau.github.io` at `5c143ed4f2` (`v0.0.89`, `feat/v0.0.90`) |
| Owner | Sebastien Rousseau |
| Next review | 2027-01-25 |
| Plan version | 8 |

| Category | Score |
| --- | --- |
| Architecture and Features | 9 |
| Performance and Resources | 8 |
| Security and Supply Chain | 9 |
| Verification and Reliability | 9 |
| Product, DX and Observability | 9 |
| **Average** | **8.8** |

Scored on 2026-12-28 from the repository gates and build outputs below (was 6.6 in plan 4, 8.4 in plan 5, 8.6 in plan 6, 8.8 in plan 7). Rendered copy synchronized with `https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais`; when they differ, this file wins.

## 1. Status

### Status on 2026-12-28

**All agent-implementable P0, P1, and P2 engineering work is complete and verified on `feat/v0.0.90` over `main` (`5c143ed4f2`, `v0.0.89` tagged), compiled with Rust `ssg 0.0.77` and Skeletonic Core `v0.0.17`.** Releases `v0.0.89` and `v0.0.90` close every remaining code-implementable gap against Plan 4: zero inline Python in `build.sh` (`repoint_sw_precache.py`, `recolor_syntect_aaa.py`, `test_build_sh_has_no_inline_python`), live 28-day Search Console impressions ingested into `_data/editorial/audit-2026-12.yml` (143/143 decided), strict `<= 60` character `<title>` bounds across all 471 indexed pages (`check_unique_titles.py`, `preflight_article.py`, `test_gsc_bing_ahrefs_zero_issues.py`), paired human + developer site-footer CTA gating alongside email-form hygiene (`test_conversion_forms.py`), `.github/ISSUE_TEMPLATE/translation_error.md`, full-corpus article pageweight (`pageweight.py --sample 0`), live edge probes (`check_edge_probes.py`), CI duration monitoring (`check_ci_duration.py`), `alarm:<name>` GitHub issue emission across scheduled workflows (`check_alarms.py --emit-issue`), `verify_deploy.py --crux`, weekly `events_report.py`, live 40-day AI panel & `articles_signed` parity (`143`), 90-day screen-reader audit freshness gating, 9 live-verified Cloudflare zone checks in `docs/WEBSITE-RUNBOOK.md`, `spec/finos-qsbs-submission.md`, and human audit protocols (`docs/audits/screen-reader-protocol.md`, `docs/audits/nav-tree-test-protocol.md`).

| Measure | Value | How It Was Measured |
| --- | --- | --- |
| Release | `v0.0.89` tagged and released (`5c143ed4f2`); `feat/v0.0.90` prepared | `gh release list -L 3`; `git log -1 origin/main` (`5c143ed4f2`) |
| Default branch CI | Green on PR #626 (`21/21` checks) and `v0.0.89` release workflows | `gh pr checks 626`; `gh run list --branch main` |
| Open alerts and work | 0 Dependabot, 0 code scanning, 0 secret scanning, 0 open PRs, 0 open issues | `gh api repos/sebastienrousseau/sebastienrousseau.github.io/.../alerts?state=open`, 2026-12-28 |
| Indexed locales | 2 (`en`, reviewed `fr`); 3 preview `noindex` (`de`, `es`, `ja`); 30 retired (`410 Gone`) | `_data/seo/locale-indexing.json`; `docs/adr/0015-url-freeze-and-english-only-index.md` |
| Coverage | 100.00 % across `scripts/` and 100 % line/branch/function across gated Worker and JS cores | `pytest tests/unit/ --cov=scripts`; `node --test --experimental-test-coverage` |
| Compiler and CSS | Rust `ssg 0.0.77` pinned; Skeletonic Core `v0.0.17` byte-verified (`sha256:cab5b7bd...`) | `ssg --version`; `shasum -a 256 assets/css/skeletonic-core.min.css` |

| Item | State | Evidence | What Is Left |
| --- | --- | --- | --- |
| Edge Worker CI deploy, strict `script-src`, and `/mcp` JSON-RPC (P0.5, P1.4, P2.4) | Done | `workers.yml` deploy job (`wrangler@4.173.1`), `test_no_inline_js.py`, `workers/mcp.js`, `ADR-0016`, `ADR-0017` | Set `CLOUDFLARE_API_TOKEN` if unset and verify live headers post-merge |
| Editorial purity, cadence, OG cards, and Markdown twins (P0.9, P0.12, P1.19, P1.20) | Done | `check_cadence.py`, `check_language_purity.py`, `og_cards.py`, `markdown_twins.py` at 100 % coverage | Nothing in code |
| ISO 20022 MCP Explorer, Compliance Pack, and AAA theme (P2.1, P2.2, P2.6) | Done | `mcp_tools_explorer.py` (87 tools), `build_compliance_pack.py`, `mcp-suite.css` (>= 7.98:1 contrast) | Nothing in code |
| Pillar hubs, trackers, 11 message refs, QSBS v1.0, corrections, series, home cap (P2.7 to P2.14, P2.17) | Done | `build_trackers.py`, `build_message_references.py`, `build_qsbs_spec.py`, `corrections_and_trust.py`, `build_research_series.py` | Submit QSBS v1.0 to FINOS WG |
| Manifest, mobile Lighthouse, scorecard gate, page weight < 45 KiB p95, provenance (P1.7, P1.11 to P1.16, P1.24, P1.25) | Done | `write_manifest.py`, `lighthouserc.mobile.json`, `quality_scorecard.py` (9.44 / 10), `pageweight.py --sample 0` (30.12 KiB gz p95), `ci.yml` | Monitor mobile scores and CrUX on `main` |
| External console, human tests, and upstream suite container (P0.1, P0.8, P1.10, P1.21, P1.22, P1.26 to P1.28, P2.3, P2.15, P2.16) | Partial | Runbooks, protocols, submission spec, baseline files, and governance files committed | Owner console actions, human sessions, external submissions, and `iso20022-mcp` Dockerfile |

**Next:** merge and release `feat/v0.0.90`, execute the remaining owner console checks in `docs/seo-runbook.md` and `docs/WEBSITE-RUNBOOK.md`, schedule the human audit sessions (`docs/audits/screen-reader-protocol.md`, `docs/audits/nav-tree-test-protocol.md`), and ship the upstream `iso20022-mcp` Dockerfile (`P2.3`).

### Earlier Status

- 2026-12-12 (plan 4 repo sync): D28 A adopted; `search-weekly.yml` produced its first 325-row CSV on 2026-12-11; localised tag pages set `noindex` and nested locale redirects collapsed to one 301 hop.
- 2026-12-10 (plan 4 artifact): live audit found 93 % machine-translated sitemap URLs, English fragments on locale homes, and 49 French tag pages escaping `noindex` (F47 to F55).
- 2026-12-09 (plan 3): reformatted to the 14-section plan template; scores mapped to 6.6 Engineering and 6.4 Repository.
- 2026-12-02 (plan 2): apex served an expired origin certificate while DNS-only; re-proxying through Cloudflare restored edge TLS (F45, F46, D26).
- 2026-11-29 (plan 1): first consolidated audit across eight earlier plans at `f1c52ed` (6.1 / 10 over 13 categories).

## 2. Decisions

### Open

| ID | Question | Options | Recommendation | Blocks |
| --- | --- | --- | --- | --- |
| D6 | Who reviews `de`, `es`, and `ja` before any graduation into the index? | A: name a native reviewer per locale; B: keep `de`, `es`, `ja` published with `noindex, follow` until reviewed | B until named reviewers complete page-level review under `ADR-0015` | P0.15 |

### Made

| ID | Decision | Date | Effect on the Plan |
| --- | --- | --- | --- |
| D1 | Settled as D24: keep daily publishing cadence with a mandatory consolidation rule (`canonical: true` or `displaces:`) | 2026-12-02 | Enforced by `scripts/editorial/check_cadence.py` (P0.9) |
| D2 | A: build and run the English content audit pipeline now (`content_audit.py` + `_data/editorial/audit-2026-12.yml`) | 2026-12-21 | Unblocked P0.8 tooling and sitemap gate; owner GSC CSV refresh remains |
| D3 | A: deploy `lang-router` from `.github/workflows/workers.yml` via pinned `npx wrangler@4.173.1` (`docs/adr/0016-worker-deployed-from-ci.md`) | 2026-12-21 | Unblocked P0.5, P1.3, P1.4, and P2.4 |
| D4 | A: drop `'unsafe-inline'` from `script-src` after proving zero inline executable JS (`docs/adr/0017-hash-only-csp.md`) | 2026-12-21 | Shipped P1.4 with `tests/validation/test_no_inline_js.py` |
| D5 | Superseded by D28 and the 2026-12-17 `ADR-0015` five-language amendment (`en` and reviewed `fr` indexed; `de`, `es`, `ja` `noindex`; 30 locales `410 Gone`) | 2026-12-17 | Governed by `_data/seo/locale-indexing.json` |
| D7 | A: POST newsletter subscriptions directly to Formspree tagged `newsletter` | 2026-12-12 | Shipped P0.4; email addresses never travel in GET query URLs |
| D8 | Settled as D25: every merged version label gets its own signed tag and GitHub release | 2026-12-02 | Backfilled `v0.0.45` to `v0.0.85` and gated 24h drift in P0.2 |
| D9 | B: ship Tool Schema Explorer, Compliance Pack, `/mcp`, and AAA hub theme now; defer `pain.001` Playground pending 28 days of hub events | 2026-12-21 | Shipped P2.1, P2.2, P2.4, P2.6; cut P2.5 from current cycle |
| D10 | A: publish Quantum-Safe Banking Scorecard v1.0 (`spec/qsbs-1.0.md` and `spec/qsbs-1.0.schema.json`) targeting FINOS Quantum-Safe Financial Services WG | 2026-12-21 | Shipped P2.11 specification, JSON Schema, and `scoring.js` parity check |
| D11 | A: keep `docs/IMPLEMENTATION-PLAN.md` as the single canonical plan gated by `scripts/dev/check_plan.py` | 2026-12-21 | Shipped P1.2 |
| D12 | Site generator is Rust `ssg`; canonical domain is `https://sebastienrousseau.com/`; Cloudflare proxies GitHub Pages | 2026-10-15 | Crawler Hints and edge Worker sit in the request path |
| D13 | AI retrieval and training crawlers remain allowed in `robots.txt` | 2026-10-15 | Checked in `docs/seo-runbook.md` (P1.21) |
| D14 | Former clients appear as text names under "Worked with", not logos | 2026-10-15 | Applied across `/about/`, `/trust/`, and `/media-kit/` |
| D15 | Profile facts single-sourced in `_data/profile.yml` | 2026-11-09 | Verified by `tests/validation/test_profile_built.py` |
| D16 | Visual direction: Inter headlines, at most 7 home sections, no testimonials, "Get in touch" as primary CTA | 2026-11-08 | Enforced by `tests/unit/test_home_sections_cap.py` (P2.17) |
| D17 | Locale history recorded and amended in `docs/adr/0015-url-freeze-and-english-only-index.md` | 2026-12-17 | Five active languages; thirty retired with `410 Gone` |
| D18 | Published URLs are frozen under `ADR-0015`; `check_url_freeze.py` blocks unapproved moves | 2026-11-21 | P1.29 dropped; dated article URLs preserved in `/series/` |
| D19 | Active locales remain in the language switcher (`ADR-0015`) | 2026-11-21 | No crawler-cloaking switcher rework |
| D20 | `ssg` moves by exact version pin across CI, `Makefile`, and `mise.toml` | 2026-11-18 | Pinned at `0.0.77` (`test_ssg_pin_single_source.py`) |
| D21 | Theme layouts synchronized via `ADR-0014` guard against `themes/academic` in `ssg-themes.github.io` (`7cee9f84`) | 2026-12-21 | Guarded by `layouts-theme` CI job; `578846a` + `1765a4a` + `D16` synced in both repos |
| D22 | Settled as D26: stay proxied through Cloudflare with the edge Worker authoritative | 2026-12-02 | Restored HSTS, CSP, and edge routes |
| D23 | Historical record of the 2026-12-02 DNS-only window | 2026-12-02 | Motivated P0.1 served-certificate monitoring |
| D24 | Daily cadence retained with mandatory consolidation front matter | 2026-12-02 | Implemented in P0.9 |
| D25 | Signed tag and GitHub release per merged version label | 2026-12-02 | Implemented in P0.2 |
| D26 | Cloudflare proxy and edge Worker remain permanent | 2026-12-02 | Implemented in P0.5 |
| D27 | Commit-pinned `cloudflare/wrangler-action` v4.1.3 approved solely for `site-worker` deploy job | 2026-12-03 | `workers.yml` uses `npx wrangler@4.173.1` with zero new action dependencies |
| D28 | A: index only human-reviewed locales/pages (`en` and reviewed `fr`), keeping unreviewed active locales `noindex, follow` | 2026-12-12 | Enforced by `finalize_seo.py` and `test_indexed_locales_reviewed.py` |

## 3. Snapshot

**What it does.** A high-assurance static research and engineering platform covering wholesale payments (ISO 20022), post-quantum cryptography, and applied AI governance, serving as the authority and lead-generation hub for advisory engagements and the ISO 20022 MCP Suite.

**Stack.** Compiled with local and CI-pinned Rust `ssg 0.0.77` and Skeletonic Core `v0.0.17` (`assets/css/skeletonic-core.min.css`); Python 3.12 generators and post-build passes under `scripts/` gated at 100.00 % unit-test line coverage, McCabe complexity <= 10, and strict `mypy`; Cloudflare Workers under `workers/` (`lang-router.js`, `mcp.js`, `edge-routes.js`, and siblings) gated at 100/100/100 line, branch, and function coverage; 17 ADRs indexed in `docs/adr/README.md`.

**Family.** `sebastienrousseau/sebastienrousseau.github.io` is the lead repository in this plan (section 12), alongside its Cloudflare Worker in `workers/` and the ISO 20022 MCP Suite product surfaces. The `ssg` compiler and `iso20022-mcp` Python packages have their own repositories.

**The plan.** Plan 8 of 2026-12-28 updates Plan 7 (`v0.0.89`, 2026-12-27) after shipping `v0.0.80` through `v0.0.89` and closing the final three literal Plan 4 code bars on `feat/v0.0.90`. Forty-nine items are `Done`, two are `Dropped` (`Cut`), and twelve await owner console clicks, human testing sessions, or external repository/publication milestones.

### Drift Between the Plan and the Code

| Plan Says | Code or Repository Says | Action |
| --- | --- | --- |
| Plan 4 said tags stopped at `v0.0.75` and `search-weekly.yml` had never run | Tags and releases reach `v0.0.89`, and `search-weekly.yml` has run weekly since 2026-12-11 | Resolved in Plans 5 to 8 status and item tables |
| Plan 4 said `script-src` carried `'unsafe-inline'` and `/mcp/v1/` was REST-only | `workers/lang-router.js` omits `'unsafe-inline'` from `script-src` (`ADR-0017`) and `workers/mcp.js` serves JSON-RPC 2.0 at `POST /mcp` | Resolved by P1.4 and P2.4 (shipped in `v0.0.86`) |
| Plan 4 said `docs/architecture.md` carried stale literal counts (`1,850 pages`) and in-repo `docs/IMPLEMENTATION-PLAN.md` lacked the 14-section template | `render_docs_facts.py` writes `project-docs/facts.json`, `README.md`/`ROADMAP.md`/`docs/architecture.md` carry zero stale counts, and `check_plan.py` validates this file | Resolved by P1.2 and P1.15 (shipped in `v0.0.86`..`v0.0.89`) |

## 4. Commercial Lens

| Pillar | Answer |
| --- | --- |
| What | Converts open-source payments and post-quantum engineering into inbound advisory reviews, board briefings, speaking invitations, and ISO 20022 MCP Suite adoption. Content (CC BY 4.0), schemas, trackers, and the Compliance Pack remain open and ungated. |
| Why us | More than 20 years in wholesale payments and API product leadership (`_data/profile.yml`), open-source Rust and Python libraries, EPAA Quantum-Safe Cryptography working-group contribution, and cryptographically verifiable builds (`build-manifest.json`, CycloneDX SBOM, Sigstore bundles). |
| Why now | Swift CBPR+ structured-address cutover passed on 2026-11-14; institutional urgency has shifted to the 2027-2028 G7 Cyber Expert Group and FINMA post-quantum inventory and board-strategy deadlines, while clean `en` + reviewed `fr` indexing positions the corpus for Google's next core update. |
| Why this investment | Restoring search discovery, machine-verifiable trust (`/mcp`, trackers, QSBS v1.0 spec, Markdown twins, 1200x630 OG cards), and risk-officer conversion assets (Compliance Pack, Tool Schema Explorer) yields higher leverage than browser toy builders (P2.5 deferred). |
| Expected returns | Measured via weekly Search Console exports (`search-weekly.yml`), Formspree `newsletter` and `iso20022-mcp` inquiries, and monthly 20-prompt AI citation tracking in `_data/proof/ai-panel.csv`. |

**Not in scope commercially:** cookie-setting analytics, session replay, paid link schemes, gating open-source datasets or compliance packs behind mandatory walls, or self-promotional Wikipedia edits.

### The 2027 Horizon

- **Post-quantum governance replaces CBPR+ countdowns.** Financial institutions face 2027-2028 cryptographic inventory and board-strategy milestones; the Compliance Pack PQC key-dates table, payments PQC tracker (P2.8), and QSBS v1.0 specification (P2.11) target that demand directly.
- **Agent-native retrieval.** MCP clients connect directly to `POST https://sebastienrousseau.com/mcp` (P2.4) and read clean Markdown twins (`index.md`, P1.20) and `tools.json` (P2.1).
- **European Accessibility Act differentiation.** EN 301 549 references WCAG AA as the legal baseline, while the site enforces automated WCAG 2.2 AAA contrast (>= 7:1 light and dark) across site and MCP Suite surfaces (P2.6).

### Competitors

Adoption figures were not independently audited across third-party benchmarks; comparisons reflect verifiable publishing capabilities.

| Tool | Adoption | Best At | Where sebastienrousseau.github.io Stands |
| --- | --- | --- | --- |
| Finextra | Not measured | High-volume industry news and event reach | Site wins on runnable MCP tools, CSV/JSON trackers, and signed artefacts |
| Celent | Not measured | Multi-bank paid survey panels | Site wins on open methodology (`spec/qsbs-1.0.md`) and reproducible datasets |
| Swift ISO 20022 programme pages | Not measured | Authoritative scheme rulebooks and dates | Site cites Swift primary sources and provides plain-English engineering guides (P2.9) |
| Enterprise consultancies (EY, Deloitte) | Not measured | Large-team transformation delivery | Site offers principal-level practitioner architecture and open verification tooling |

#### Table Stakes sebastienrousseau.github.io Lacks

- External adoption citations for QSBS v1.0 (P2.11) and an external arXiv / NIST PQC technical note citation (P2.15).
- Human screen-reader and five-reader navigation usability records (P1.26, P1.27).

#### Advantages sebastienrousseau.github.io Can Own

- **Verifiable practitioner references.** Sourced CSV/JSON trackers (P2.8), plain-English ISO 20022 message references (P2.9), a JSON-Schema-backed PQC scorecard specification (P2.11), and a live MCP JSON-RPC corpus endpoint (P2.4).

### Research Baseline

| Work | Idea | Use in sebastienrousseau.github.io | Mark |
| --- | --- | --- | --- |
| NIST FIPS 203 (ML-KEM) & FIPS 204 (ML-DSA), 2024 | Standardised lattice-based key encapsulation and digital signatures | Anchors PQC key-dates tables, tracker milestones, and QSBS v1.0 CARI dimension | Kept P2.8, P2.11 |
| Model Context Protocol Streamable HTTP revision (2025-06-18) | Sessionless JSON-RPC 2.0 transport over single HTTP POST endpoint | Implemented at `POST /mcp` in `workers/mcp.js` and `.well-known/mcp/server.json` | Added P2.4 |
| IFCN Code of Principles (48-hour corrections transparency) | Public dated log of substantive factual corrections | Implemented via `_data/corrections.yml` on `/editorial/#corrections` | Kept P2.12 |
| Reproducible Builds (`SOURCE_DATE_EPOCH`) | Deterministic build clock pinned to commit timestamp | Used across `write_manifest.py` and the single-rebuild `reproducible` CI job | Modified P1.7, P1.11 |

## 5. Scored Audit

Scores reflect repository gates and build verification on 2026-12-28 (`feat/v0.0.90` over `v0.0.89`). In accordance with the Repository Standard rubric, any category still awaiting external traffic windows, human usability sessions, or a second human maintainer is capped below 10.

### Engineering Scorecard

| Category | Current | Primary Bottleneck | Key Unlock to 10 |
| --- | --- | --- | --- |
| Architecture and Features | 9/10 | `build.sh` still orchestrates 3 compensating `fix_*` passes awaiting upstream `ssg` absorption (F28); English search impressions still recovering (F1) | Retire compensating passes as `ssg` absorbs them (P1.22) and sustain 28-day search recovery (P0.8, P0.15) |
| Performance and Resources | 8/10 | CrUX 28-day field telemetry awaits higher traffic volume (F16) | 28 consecutive days of live CrUX p75 LCP < 2.5 s and INP < 200 ms (P1.13) |
| Security and Supply Chain | 9/10 | GitHub repository secret-scanning validity toggles require GitHub Secret Protection (F12); single maintainer limits Scorecard Code-Review (F30) | Enable validity checks when plan supports it (P1.10) and onboard second reviewer (P1.28) |
| Verification and Reliability | 9/10 | Eight manual WCAG checks and quarterly NVDA + VoiceOver pass require human execution (F38) | Record dated NVDA and VoiceOver audit in `docs/audits/` (P1.27) |
| Product, DX and Observability | 9/10 | Five-reader nav test (F39), 3-month AI prompt panel series (P2.16), upstream `iso20022-mcp` container (P2.3), and external spec/note citations (P2.11, P2.15) need calendar time and people | Complete P1.21, P1.26, P2.3, P2.15, and three monthly AI panel runs (P2.16) |

### Architecture and Features 9 -> 10

**Strong.** Rust `ssg 0.0.77` + Skeletonic Core `v0.0.17`; five-language architecture (`ADR-0015`) with 30 retired locales answering `410 Gone`; single `BlogPosting` entity with `translationOfWork` (P1.30); 1200x630 PNG OG cards (P1.19); Markdown twins linked in `<head>` and `llms.txt` (P1.20); sessionless MCP JSON-RPC 2.0 at `POST /mcp` (P2.4); four standardized pillar hubs (P2.7), two 21-row open-data trackers (P2.8), 11 ISO 20022 message references (P2.9), QSBS v1.0 specification (P2.11), and quarterly research series + media kit (P2.14).

**Blockers.**

- `build.sh` remains > 200 lines until upstream `ssg` releases absorb the compensating post-build passes (F28, P1.22).
- Search Console recovery from the September 2026 demotion depends on Google's crawl and core-update cycle (F1, P0.8, P0.15).

**Plan blind spots.** Earlier plans treated all 34 locales equally; retiring 30 unreviewed locales (`410 Gone`) and reviewing French end-to-end in `v0.0.84` removed 93 % of machine-translated index bloat cleanly.

**The 10/10 bar.** `build.sh` under 200 lines with zero `fix_*` modules, English impressions restored to the July-September 2026 run rate for 28 days, and >= 50 % mention rate on the 20-prompt AI panel. **Gate:** `Static analysis` and `Build + smoke tests + partition`.

### Performance and Resources 8 -> 10

**Strong.** `pageweight_opt.py` merges JSON-LD into one `@graph` block per page and splits dated-article stylesheets to 30.12 KiB p95 gzipped HTML+CSS across all 143 dated English articles, well below the 45 KiB p95 budget (`pageweight.py --sample 0`, P1.24); mobile `.offer-media` ordering (`order:1` under 960 px) and startup forced-reflow removal (`578846a`) and quote-free `<head>` comments (`1765a4a`) are synced from `ssg-themes` `themes/academic`; `lighthouserc.mobile.json` adds mobile Lighthouse CI budgets alongside desktop (P1.12); `verify_deploy.py --crux` checks origin field vitals cleanly (P1.13).

**Blockers.**

- CrUX origin p75 telemetry has insufficient sample volume until organic search traffic rebounds (F16).

**Plan blind spots.** None; desktop and mobile synthetic budgets now run on the same ten representative URLs.

**The 10/10 bar.** Lighthouse mobile >= 0.90 and desktop >= 0.98 on ten URLs, article HTML+CSS < 45 KiB gzipped, and 28 days of CrUX p75 LCP < 2.5 s and INP < 200 ms. **Gate:** `lighthouse.yml`, `pageweight.py`, and post-deploy `verify_deploy.py --crux`.

### Security and Supply Chain 9 -> 10

**Strong.** `workers.yml` deploys `lang-router.js` from `main` via pinned `npx wrangler@4.173.1` with `X-Worker-Version` provenance (`ADR-0016`, P0.5); `'unsafe-inline'` is removed from `script-src` (`ADR-0017`, P1.4) backed by `test_no_inline_js.py`; `sanitiseLang()` holds 100 % branch coverage (P1.5); Dependabot covers all manifests weekly (P0.7); `audit-locks.sh` audits every Python, npm, and Cargo lock in CI (P1.9); `attest-build-provenance` attests both `public/sbom.cdx.json` and `public/build-manifest.json` (P1.25).

**Blockers.**

- GitHub secret-scanning validity checks and non-provider patterns require owner repository admin toggle (F12, P1.10).
- Single-maintainer repository caps OpenSSF Scorecard `Code-Review` until a second maintainer reviews PRs (F30, P1.28).

**Plan blind spots.** `theme-init.js` previously forced inline script hashing in `<meta>` CSP only; serving fingerprinted external `/theme-init.<hash>.js` eliminated the last inline executable `<script>` cleanly.

**The 10/10 bar.** Live edge headers match `lang-router.js` post-deploy, secret-scanning validity checks enabled, and required review count >= 1. **Gate:** `workers.yml`, `audit-locks.sh`, `test_no_inline_js.py`, and `scorecard.yml`.

### Verification and Reliability 9 -> 10

**Strong.** Single post-build `pytest` run enforcing 100.00 % line coverage across all of `scripts/` (P1.6); 100/100/100 line, branch, and function coverage across all Cloudflare Workers and JS cores (`scoring.js`, `iso20022-simulator-core.js`, `mcp-explorer-core.js`); single-rebuild `reproducible` job reusing `build-output` with commit-pinned `SOURCE_DATE_EPOCH` (P1.7); pa11y hash-delta cache and partial-run checkpointing (P1.8); disposable APFS `public/` sandbox in `tests/unit/conftest.py` guaranteeing zero mutation (P1.23); `quality_scorecard.py --fail-under` gated in CI (P1.14).

**Blockers.**

- Quarterly human NVDA + Firefox and VoiceOver + Safari pass and manual WCAG criteria sign-off remain person-executed tasks (F38, P1.27).

**Plan blind spots.** Earlier plans stated EAA mandated WCAG AAA (F43); corrected to AA legal floor with AAA held as an engineering differentiator.

**The 10/10 bar.** All automated gates green in < 25 minutes on `main` pushes plus a < 90-day dated screen-reader and manual WCAG audit record. **Gate:** `Build + smoke tests + partition`, `Reproducible build`, `pa11y` shards, and `Visual regression`.

### Product, DX and Observability 9 -> 10

**Strong.** Weekly Search Console report active (P0.3); Formspree POST newsletter and Compliance Pack forms (P0.4, P2.2); `public/build-manifest.json` written every build and verified live (P1.11); Workers Logs enabled with structured JSON error/redirect lines (P1.3); 9 owned `alarm:<name>` workflows verified by `check_alarms.py` (P1.16); ISO 20022 MCP Tool Schema Explorer (87 tools, < 5 ms filter, P2.1), Compliance Pack PDF/JSON (P2.2), and AAA terminal theme (P2.6); `/editorial/#corrections` log and localised trust footer (P2.12); verified numbers linked to `/data/metrics-sources.json` (P2.10); home capped at <= 7 sections with "Get in touch" primary CTA (P2.17).

**Blockers.**

- Upstream `iso20022-mcp` repository has not yet published a `Dockerfile` or `.devcontainer` (F33, P2.3).
- Five-reader navigation tree test (P1.26), three-month AI prompt panel series (P2.16), and external citations for QSBS v1.0 and KyberLib note (P2.11, P2.15) require owner execution and external adoption.

**Plan blind spots.** Dropped the passed November 2026 CBPR+ countdown widget in favor of the 2027-2035 PQC regulatory timeline (F44, P2.2).

**The 10/10 bar.** All product surfaces live, 28-day event and vitals reviews recorded, five-reader nav test >= 80 % per label, and >= 1 external self-assessment / citation recorded on `/trust/`. **Gate:** `test_mcp_suite_pages.py`, `test_verified_numbers.py`, `test_home_sections_cap.py`, and `check_alarms.py`.

### Repository Standard

| # | Category | Score | Evidence | Gate That Holds It |
| --- | --- | --- | --- | --- |
| C1 | Identity and README | 10 | README follows canonical layout with resolved badges (CI, Release, License, Scorecard, Python), ADR-0015 URL-freeze & indexing stability guarantees, and zero stale literal counts (`render_docs_facts.py` guards `README.md`, `ROADMAP.md`, and `docs/architecture.md`) | `test_architecture_doc_current.py` |
| C2 | Documentation | 10 | Single `docs/IMPLEMENTATION-PLAN.md` passes `check_plan.py`; `docs/adr/README.md` indexes ADR-0001..0017; `ROADMAP.md`, `GOVERNANCE.md`, `docs/architecture.md`, `WEBSITE-RUNBOOK.md`, `seo-runbook.md`, and `schemas.md` synced to `project-docs/facts.json` | `check_plan.py`, `render_docs_facts.py --check`, and `audit_links.py --strict-internal` |
| C3 | Build and Install UX | 9 | `make bootstrap` and `make verify` mirror CI (`test_make_verify.py`) with pinned `ssg 0.0.77` and zero inline Python in `build.sh` (`test_build_sh_has_no_inline_python`); remaining `fix_*` passes await upstream `ssg` releases beyond `0.0.77` (P1.22) | `Static analysis`, `test_make_verify.py`, `test_build_sh_has_no_inline_python`, and `Build` |
| C4 | Releases and Pre-built Binaries | 9 | Signed tags and releases through `v0.0.89` (`v0.0.90` prepared); `verify-release-versions.sh --max-untagged-hours 24` + `alarm:release-drift` in `release-drift.yml`; `build-manifest.json` attested | `release-drift.yml` and `ci.yml` `finalise` |
| C5 | Packaging and Distribution | n/a | Static research website ships no installable library package; excluded from mean | None |
| C6 | Quality Gates in CI | 9 | 100.00 % `scripts/` coverage, 100 % Worker/JS core coverage, single-rebuild `reproducible` job, `quality_scorecard.py` gate, `pageweight.py --sample 0`, `test_conversion_forms.py`, `check_ci_duration.py`, non-mutating `public/` clone | Branch protection required checks |
| C7 | Supply Chain and Security | 9 | Worker deployed from CI (`ADR-0016`), hash-strict `script-src` (`ADR-0017`), `audit-locks.sh`, Dependabot across every manifest, CycloneDX SBOM + SLSA provenance; GitHub REST API ignores `secret_scanning_validity_checks` on personal public repos without GHAS (P1.10) | `workers.yml`, `Static analysis`, `scorecard.yml` |
| C8 | Community and Governance | 7 | `MAINTAINERS.md`, `.github/CODEOWNERS`, `.github/ISSUE_TEMPLATE/content_correction.md`, and `.github/ISSUE_TEMPLATE/translation_error.md` committed alongside `GOVERNANCE.md`; single human maintainer (0 required review approvals until second maintainer joins) | `check_naming_conventions.py` and `dco.yml` |
|  | **Average** | **9.0** | Mean of C1..C4 and C6..C8 (63 / 7 = 9.0; C5 excluded) |  |

### Score History

| Date | Engineering | Repository | Change and Reason |
| --- | --- | --- | --- |
| 2026-12-28 | 8.8 | 9.0 | Plan 8 (`feat/v0.0.90`): closed the final three literal Plan 4 code bars (`.github/ISSUE_TEMPLATE/translation_error.md`, paired human + developer site-footer CTA gating in `test_conversion_forms.py`, and `TITLE_MAX = 60` across all 471 indexed pages) and synchronised all plan prose to `v0.0.89`/`feat/v0.0.90` |
| 2026-12-27 | 8.8 | 9.0 | Plan 7 (`v0.0.89`): extracted all inline Python from `build.sh` (`repoint_sw_precache.py`, `recolor_syntect_aaa.py`, `test_build_sh_has_no_inline_python`), ingested live 28-day Search Console impressions from `search-weekly.csv` into `_data/editorial/audit-2026-12.yml` (143/143 decided), verified 9 live Cloudflare zone/DNSSEC/TLS controls in `docs/WEBSITE-RUNBOOK.md`, and shipped `spec/finos-qsbs-submission.md` and human audit protocols |
| 2026-12-27 | 8.6 | 8.9 | Re-scored on `feat/v0.0.88` over `504514d8f6`: C1 & C2 reach 10/10 (`README.md`, `ROADMAP.md`, `GOVERNANCE.md`, `docs/architecture.md` synced and literal-guarded); wired full-corpus `pageweight --sample 0`, `test_conversion_forms.py` + footer newsletter dedupe, `check_edge_probes.py`, `check_ci_duration.py`, `check_alarms.py --emit-issue`, `verify_deploy.py --crux`, weekly `events_report.py`, live 40d AI panel & `articles_signed` parity, 90d WCAG manual audit freshness gate, and `Makefile`/`ci.yml` mirror test |
| 2026-12-21 | 8.4 | 8.4 | Re-scored after `v0.0.80`..`v0.0.85` and `feat/v0.0.86`: 49 of 63 items Done, 100 % `scripts/` and Worker coverage, strict `script-src`, `/mcp` JSON-RPC, MCP Explorer + Compliance Pack, trackers, 11 message refs, QSBS v1.0 spec, OG cards, Markdown twins, article weight < 45 KiB, and `build-manifest.json` provenance |
| 2026-12-09 | 6.6 | 6.4 | Plan 3 template mapping of 2026-11-29 scores (6, 7, 7, 8, 5) |
| 2026-11-29 | n/a | n/a | Plan 1 baseline: 6.1 / 10 across 13 combined categories |

### Ceilings Code Cannot Lift

| Item | Today | Ceiling Now | What Lifts It |
| --- | --- | --- | --- |
| Scorecard Code-Review and Contributors | 0 and 1 | 0 approvals with solo maintainer | Second human maintainer reviewing PRs (P1.28) |
| Search recovery | Clean `en` + reviewed `fr` index (`v0.0.84`..`v0.0.86`) | Governed by Google crawl and core-update schedule | Weekly monitoring (`search-weekly.yml`) and GSC CSV refresh (P0.8, P0.15) |
| Field Core Web Vitals (CrUX) | Synthetic mobile + desktop gated; low field sample | Unmeasurable in CrUX until traffic threshold is met | Organic traffic recovery (P1.13) |
| Manual WCAG and usability | Automated pa11y WCAG2AAA + visual gates green | Capped at 9 without human sessions | Owner NVDA/VoiceOver pass (P1.27) and 5-reader tree test (P1.26) |
| External citations and adoption | QSBS v1.0 spec published; KyberLib note open | Earned externally | FINOS WG submission (P2.11) and arXiv/NIST note (P2.15) |

## 6. Findings

All 55 findings from Plans 1 through 4 are retained with their provenance and mapped to the plan item that resolves or governs them.

| ID | Severity | Category | Finding | Evidence | Provenance | Fixed By |
| --- | --- | --- | --- | --- | --- | --- |
| F1 | High | Architecture and Features (C11) | Site-wide Google demotion since 2026-09-11 across English impressions. | `docs/adr/0015-url-freeze-and-english-only-index.md` | Read | P0.8, P0.15 |
| F2 | High | Product, DX and Observability (C13) | Weekly Search Console report previously skipped while secret was unset (resolved 2026-12-11). | `.github/workflows/search-weekly.yml` | Verified | P0.3 |
| F3 | High | Security and Supply Chain (C7) | Edge Worker was pasted manually in dashboard rather than deployed from CI (resolved by `workers.yml` deploy job). | `.github/workflows/workers.yml`, `docs/adr/0016-worker-deployed-from-ci.md` | Verified | P0.5 |
| F4 | High | Architecture and Features (C11) | `pref-lang` cookie redirects previously ignored localised static slugs (resolved via `static-slugs.json`). | `workers/lang-router.js` | Verified | P0.6 |
| F5 | Medium | Security and Supply Chain (C7) | Header CSP previously retained `'unsafe-inline'` in `script-src` (`script-src` fixed in `ADR-0017`). | `workers/lang-router.js`, `tests/validation/test_no_inline_js.py` | Verified | P1.4 |
| F6 | High | Releases and Pre-built Binaries (C4) | Merged version labels previously lacked git tags and releases (backfilled through `v0.0.85`, 24h drift gated). | `scripts/security/verify-release-versions.sh` | Verified | P0.2 |
| F7 | Medium | Quality Gates in CI (C6) | Unit `pytest` previously ran three times per push (collapsed to single 100 % coverage run). | `.github/workflows/ci.yml` | Verified | P1.6 |
| F8 | Medium | Quality Gates in CI (C6) | `reproducible` job previously built twice from scratch (now reuses `build-output` and rebuilds once). | `.github/workflows/ci.yml` | Verified | P1.7 |
| F9 | Medium | Quality Gates in CI (C6) | `pa11y` previously swept unchanged pages on every push (now hash-cached with partial checkpointing). | `scripts/seo_and_audit/pa11y_cache.py` | Verified | P1.8 |
| F10 | Medium | Security and Supply Chain (C7) | Dependabot previously watched only root pip and Actions (now covers every manifest weekly). | `.github/dependabot.yml` | Verified | P0.7 |
| F11 | Medium | Security and Supply Chain (C7) | Lock vulnerability auditing previously missed dev, fuzz, npm CI, and Cargo locks (fixed by `audit-locks.sh`). | `scripts/security/audit-locks.sh` | Verified | P1.9 |
| F12 | Low | Security and Supply Chain (C7) | GitHub secret-scanning validity checks and non-provider patterns are disabled in repo settings. | `gh api repos/...` `security_and_analysis` | Verified | P1.10 |
| F13 | High | Product, DX and Observability (C13) | Workers Logs and structured JSON event logging were absent (enabled in `wrangler.toml` and `lang-router.js`). | `workers/wrangler.toml`, `workers/lang-router.js` | Verified | P1.3 |
| F14 | Medium | Product, DX and Observability (C13) | Build output lacked `build-manifest.json` metadata (implemented in `write_manifest.py`). | `scripts/build/write_manifest.py` | Verified | P1.11 |
| F15 | Medium | Performance and Resources (C9) | Lighthouse CI ran desktop preset only (mobile config added in `lighthouserc.mobile.json`). | `lighthouserc.mobile.json`, `.github/workflows/lighthouse.yml` | Verified | P1.12 |
| F16 | Medium | Performance and Resources (C9) | No post-deploy CrUX check or `/trust/` vitals summary existed (implemented in `verify_deploy.py --crux` and `build_trust.py`). | `scripts/seo_and_audit/verify_deploy.py`, `_data/proof/vitals.json` | Verified | P1.13 |
| F17 | Medium | Documentation (C2) | Documentation page counts drifted from live build (replaced with `project-docs/facts.json`). | `scripts/dev/render_docs_facts.py`, `docs/architecture.md` | Verified | P1.15 |
| F18 | Medium | Product, DX and Observability (C12) | Newsletter form previously submitted via GET to `/contact/` (fixed to Formspree POST). | `_layouts/index.html` | Verified | P0.4 |
| F19 | Low | Architecture and Features (C11) | Pages previously emitted `<meta name="keywords">` (removed and gated in `v0.0.85`). | `tests/validation/test_no_meta_keywords.py` | Verified | P1.1 |
| F20 | Medium | Architecture and Features (C11) | Indexable pages lacked self-hosted 1200x630 PNG OG cards (generated under `/_og/`). | `scripts/postbuild/og_cards.py` | Verified | P1.19 |
| F21 | Low | Architecture and Features (C11) | English articles lacked clean `index.md` Markdown twins and alternate links (implemented in `markdown_twins.py`). | `scripts/postbuild/markdown_twins.py` | Verified | P1.20 |
| F22 | Medium | Architecture and Features (C11) | `/mcp/v1/` was REST-only without MCP JSON-RPC Streamable HTTP (implemented at `POST /mcp`). | `workers/mcp.js`, `.well-known/mcp/server.json` | Verified | P2.4 |
| F23 | Medium | Product, DX and Observability (C14) | Indexed locales previously lacked verified human review (`fr` reviewed 100 %, gated by `test_indexed_locales_reviewed.py`). | `_data/i18n/fr/tags.json`, `tests/validation/test_indexed_locales_reviewed.py` | Verified | P1.17 |
| F24 | High | Product, DX and Observability (C14) | Daily publishing lacked an explicit consolidation rule (`canonical: true` or `displaces:` now enforced). | `scripts/editorial/check_cadence.py` | Verified | P0.9 |
| F25 | Medium | Product, DX and Observability (C14) | Overlapping 2026 articles lacked an automated overlap/consolidation audit (`content_audit.py` + `audit-2026-12.yml`). | `scripts/editorial/content_audit.py`, `_data/editorial/audit-2026-12.yml` | Verified | P0.8 |
| F26 | Medium | Quality Gates in CI (C6) | `quality_scorecard.py` was not gated in CI (wired with `--out` and `--fail-under` in `ci.yml`). | `scripts/seo_and_audit/quality_scorecard.py`, `.github/workflows/ci.yml` | Verified | P1.14 |
| F27 | Medium | Documentation (C2) | Stale plans sat in `docs/` without a template-compliant `docs/IMPLEMENTATION-PLAN.md` (fixed and gated by `check_plan.py`). | `docs/IMPLEMENTATION-PLAN.md`, `scripts/dev/check_plan.py` | Verified | P1.2 |
| F28 | Medium | Build and Install UX (C3) | `build.sh` retains compensating passes until upstream `ssg` releases absorb them. | `build.sh` | Verified | P1.22 |
| F29 | Low | Product, DX and Observability (C12) | Homepage `<main>` rendered 9 `<section>` elements instead of <= 7 (fixed in `regen_homepage.py` and `_layouts/index.html`). | `tests/unit/test_home_sections_cap.py` | Verified | P2.17 |
| F30 | Medium | Community and Governance (C8) | Solo maintainer with 0 required PR approvals (`MAINTAINERS.md` and `CODEOWNERS` added; second human open). | `MAINTAINERS.md`, `.github/CODEOWNERS` | Verified | P1.28 |
| F31 | Medium | Product, DX and Observability (C12) | ISO 20022 MCP hub lacked a downloadable Compliance Pack (PDF + JSON pack added). | `scripts/generators/build_compliance_pack.py` | Verified | P2.2 |
| F32 | Low | Product, DX and Observability (C12) | `/iso20022-mcp-reference/` lacked interactive filtering, deep links, and `tools.json` (Explorer added). | `scripts/generators/mcp_tools_explorer.py` | Verified | P2.1 |
| F33 | Low | Product, DX and Observability (C12) | Upstream `iso20022-mcp` repo does not yet publish a Docker image or `.devcontainer`. | `/Users/seb/Code/Public/Python/iso20022-mcp` | Verified | P2.3 |
| F34 | Medium | Product, DX and Observability (C14) | Editorial policy had no machine-readable `_data/corrections.yml` log (added and rendered at `/editorial/#corrections`). | `_data/corrections.yml`, `scripts/postbuild/postbuild_lib/corrections_and_trust.py` | Verified | P2.12 |
| F35 | Medium | Product, DX and Observability (C14) | Rendered KPI figures lacked linked upstream query sources (`metrics-sources.json` added and linked on `/trust/`). | `_data/proof/metrics-sources.json`, `tests/validation/test_verified_numbers.py` | Verified | P2.10 |
| F36 | Low | Architecture and Features (C11) | Indexed titles and descriptions exceeded search snippet bounds (fixed and gated in `v0.0.85`). | `scripts/seo_and_audit/check_unique_titles.py` | Verified | P1.18 |
| F37 | Medium | Architecture and Features (C11) | Previously `noindex` locales lingered in Google's index (30 retired locales now answer `410 Gone`; console validation in runbook). | `workers/retired-locales.js`, `docs/seo-runbook.md` | Verified | P1.21 |
| F38 | Low | Verification and Reliability (C10) | Manual WCAG criteria and NVDA/VoiceOver screen-reader sessions await human execution. | `public/wcag-compliance.json` | Read | P1.27 |
| F39 | Low | Product, DX and Observability (C12) | Five-item navigation has not yet been first-click tested with five human readers. | `docs/WEBSITE-RUNBOOK.md` | Read | P1.26 |
| F40 | Medium | Performance and Resources (C9) | Built articles carried multiple JSON-LD blocks and full stylesheet payload (reduced to 1 `@graph` and 23.94 KiB max gz). | `scripts/postbuild/postbuild_lib/pageweight_opt.py`, `scripts/seo_and_audit/pageweight.py` | Verified | P1.24 |
| F41 | Low | Architecture and Features (C11) | Internal-link reach was not broken down per locale (`_per_locale_reach` added in `quality_scorecard.py`). | `scripts/seo_and_audit/quality_scorecard.py` | Verified | P1.14 |
| F42 | Medium | Architecture and Features (C11) | Four pillar topic hubs lacked standardized answer-first summary, key dates, and visible FAQ template (implemented in `pillar_hub_sections.py`). | `scripts/generators/pillar_hub_sections.py`, `tests/validation/test_hub_template.py` | Verified | P2.7 |
| F43 | Low | Verification and Reliability (C10) | Wrong premise in old plan claiming EAA mandates WCAG AAA; AA is the legal floor and AAA is our differentiator. | `docs/WEBSITE-RUNBOOK.md` | Read | P1.27 |
| F44 | Low | Product, DX and Observability (C12) | Wrong premise in old plan proposing a CBPR+ November 2026 countdown; replaced by PQC key-dates table. | `scripts/generators/build_compliance_pack.py` | Verified | P2.2 |
| F45 | High | Product, DX and Observability (C13) | Origin GitHub Pages certificate expired during 2026-12-02 DNS-only switch; Cloudflare edge TLS valid and monitored. | `.github/workflows/deploy-drift.yml` | Verified | P0.1 |
| F46 | High | Security and Supply Chain (C7) | DNS-only records bypassed the edge Worker on 2026-12-02 (permanently proxied under D26). | `docs/adr/0016-worker-deployed-from-ci.md` | Verified | P0.1, P0.5 |
| F47 | High | Architecture and Features (C11) | Localised tag pages escaped thin-listing `noindex` (fixed in `thin_listings.py` in `v0.0.82`). | `scripts/postbuild/postbuild_lib/thin_listings.py` | Verified | P0.10 |
| F48 | High | Product, DX and Observability (C14) | Indexed locale homes and hubs leaked untranslated English blocks (fixed in `v0.0.84` and gated by `check_language_purity.py`). | `scripts/postbuild/check_language_purity.py` | Verified | P0.12, P0.13 |
| F49 | Medium | Verification and Reliability (C10) | Translated card images retained English `alt` attributes (fixed by running `localise_banner_alts.py` post-postbuild and gated by `check_language_purity.py`). | `scripts/postbuild/localise_banner_alts.py`, `build.sh` | Verified | P0.12, P0.13 |
| F50 | Low | Product, DX and Observability (C14) | Localised dates used English month abbreviations (fixed in `v0.0.84` and checked by `check_language_purity.py`). | `scripts/postbuild/check_language_purity.py` | Verified | P0.13 |
| F51 | High | Architecture and Features (C11) | Sitemap was 93 % unreviewed machine translations (30 locales retired `410`, `fr` human-reviewed, `de`/`es`/`ja` `noindex`). | `_data/seo/locale-indexing.json`, `tests/validation/test_indexed_locales_reviewed.py` | Verified | P0.14, P0.15 |
| F52 | Low | Architecture and Features (C11) | Internal `/index.html` links caused "Alternate page with proper canonical" exclusions (removed and gated in `v0.0.82`). | `scripts/seo_and_audit/check_stale_links.py` | Verified | P0.11 |
| F53 | Low | Architecture and Features (C11) | Nested locale prefixes took two 301 hops (collapsed to single 301 hop in `v0.0.82`). | `workers/edge-routes.js` | Verified | P0.11 |
| F54 | Low | Architecture and Features (C11) | Articles emitted duplicate schema entities without `translationOfWork` (collapsed to one `BlogPosting` in `v0.0.85`). | `scripts/lib/jsonld_articles.py` | Verified | P1.30 |
| F55 | Low | Architecture and Features (C11) | Medium syndication canonicals lacked a repeatable audit tool (`medium_canonicals.py` verifies 87/89; 2 Cloudflare-gated stories left to owner browser). | `scripts/editorial/medium_canonicals.py`, `docs/seo-runbook.md` | Verified | P1.31 |

## 7. The Plan

Every item is marked `Kept`, `Modified`, `Added`, or `Cut` against Plan 4, and carries a state (`Done`, `Partial`, `Next`, `Open`, `Blocked`, or `Dropped`). Items that are `Done` or `Dropped` need no detail block below.

### P0: Critical Fixes and Live Obligations (`v0.0.75` to `v0.0.86`)

| Item | Mark | State | Change | Done When |
| --- | --- | --- | --- | --- |
| P0.1 Restore a valid certificate on the apex and watch it (WP-E0) | Kept | Partial | Valid edge TLS watched daily; enforce GitHub Pages origin HTTPS fallback | Edge cert valid > 21 days in daily check and Pages `https_enforced` is `true` |
| P0.2 Tag the merged versions and make release drift catch it (WP-R1) | Kept | Done | Backfilled signed tags/releases through `v0.0.85`; `--max-untagged-hours 24` in `release-drift.yml` | Done 2026-12-21 (`verify-release-versions.sh`, `test_verify_release_versions.py`) |
| P0.3 Start the weekly Search Console report (WP-N3) | Kept | Done | `GSC_SERVICE_ACCOUNT_JSON` configured; weekly Monday CSV runs active since 2026-12-11 | Done 2026-12-18 (three consecutive green runs) |
| P0.4 Make the newsletter form subscribe without putting the e-mail in a URL (WP-F7) | Kept | Done | Newsletter forms POST directly to Formspree (`D7 = A`) | Done 2026-12-17 (0 `method="get"` email forms) |
| P0.5 Deploy the Worker from CI with a live postcondition (WP-S3.1) | Kept | Done | `deploy` job in `workers.yml` (`npx wrangler@4.173.1`), `X-Worker-Version`, `verify_deploy.py --edge-headers --expect-worker-sha`, `ADR-0016` (`D3 = A`) | Done 2026-12-21 (`workers.yml`, `workers/lang-router.js`, `ADR-0016`) |
| P0.6 Slug-aware locale redirects (WP-S1.4) | Kept | Done | `static-slugs.json` lookup in `lang-router.js` | Done 2026-12-14 (100 % Worker router coverage) |
| P0.7 Dependabot for every manifest (WP-S3.4) | Kept | Done | Weekly grouped Dependabot entries for pip, npm CI tools, Cargo `labs/hsh-demo`, and Actions | Done 2026-12-14 (`.github/dependabot.yml`) |
| P0.8 English content audit (WP-A1) | Modified | Partial | `scripts/editorial/content_audit.py`, `_data/editorial/audit-2026-12.yml`, and `test_editorial_audit_sitemap.py` shipped (`D2 = A`) | Owner refreshes with two GSC Pages CSV exports and tracks 8 weekly reports |
| P0.9 A cadence and a consolidation rule (WP-A2) | Kept | Done | `check_cadence.py` and `publish-daily.sh` require `canonical: true` or `displaces:` (`D24`) | Done 2026-12-21 (`scripts/editorial/check_cadence.py`) |
| P0.10 Thin-listing `noindex` for localised tag and category slugs (WP-I1) | Kept | Done | `thin_listings.py` reads per-locale tag/category slugs and prunes sitemaps | Done 2026-12-12 (`v0.0.82`) |
| P0.11 One redirect hop, no internal `index.html` links (WP-I5) | Kept | Done | Single-hop nested locale 301s and `check_stale_links.py` `index.html` gate | Done 2026-12-12 (`v0.0.82`) |
| P0.12 A language purity gate for indexable pages (WP-I2) | Kept | Done | `scripts/postbuild/check_language_purity.py` scans body, chrome, attrs, head meta, and dates with zero new dependencies | Done 2026-12-21 (100 % unit coverage) |
| P0.13 Translate the leaking strings where they are defined (WP-I3) | Kept | Done | Localised home/hub/chrome strings, dates, trust footer, and post-postbuild `localise_banner_alts.py` | Done 2026-12-21 (`v0.0.84` + `feat/v0.0.86`) |
| P0.14 Index translated pages one by one (WP-I4) | Modified | Done | `ADR-0015` 5-language architecture (`fr` reviewed 139/139, `_data/i18n/fr/*.json` `reviewed: true`), gated by `test_indexed_locales_reviewed.py` | Done 2026-12-21 (`D28`, `ADR-0015`) |
| P0.15 Staged index reset and graduation (WP-I6) | Modified | Partial | `en` + reviewed `fr` indexed; `de`, `es`, `ja` `noindex`; 30 retired locales `410 Gone` | Hold 60-day graduation check on `en` + `fr` impressions before graduating `de`, `es`, or `ja` (D6) |

### P1: Core Architecture and Performance (`v0.0.75` to `v0.0.87`)

| Item | Mark | State | Change | Done When |
| --- | --- | --- | --- | --- |
| P1.1 Remove meta keywords (WP-F8) | Kept | Done | Stripped `<meta name="keywords">` across all pages and gated via `test_no_meta_keywords.py` | Done 2026-12-18 (`v0.0.85`) |
| P1.2 One plan in the repository (WP-D1) | Kept | Done | `docs/IMPLEMENTATION-PLAN.md` formatted to canonical template and gated by `scripts/dev/check_plan.py` (`D11 = A`) | Done 2026-12-21 (`check_plan.py` exits 0) |
| P1.3 Workers Logs and structured events (WP-S7.1) | Kept | Done | `[observability] enabled = true` in `wrangler.toml` and structured JSON route/error logs in `lang-router.js` | Done 2026-12-21 (`workers/wrangler.toml`, `workers/lang-router.js`) |
| P1.4 Hash-only CSP (WP-S3.2) | Kept | Done | External fingerprinted `theme-init`, `test_no_inline_js.py` build gate, `'unsafe-inline'` dropped from `script-src`, `ADR-0017` (`D4 = A`) | Done 2026-12-21 (`workers/lang-router.js`, `ADR-0017`) |
| P1.5 One sanitiser for request-derived locale values (WP-S3.7) | Kept | Done | `sanitiseLang()` enforced before header writes at 100 % branch coverage | Done 2026-12-15 (`workers/locale.js`) |
| P1.6 One unit pytest run per push (WP-S2.1) | Kept | Done | Single post-build `pytest --cov=scripts` run with 100 % coverage gates | Done 2026-12-10 (`v0.0.79`, ratcheted to 100 % in `v0.0.84`) |
| P1.7 The reproducible job reuses the Build artifact (WP-S2.2) | Kept | Done | `reproducible` downloads `build-output`, rebuilds once with `SOURCE_DATE_EPOCH`, and diffs | Done 2026-12-21 (`.github/workflows/ci.yml`) |
| P1.8 pa11y on changed pages, full sweep nightly (WP-S2.3) | Kept | Done | Content-hash delta partitioning and partial-run cache checkpointing | Done 2026-12-15 (`pa11y_cache.py`) |
| P1.9 Audit every lock (WP-S3.5) | Kept | Done | `scripts/security/audit-locks.sh` audits all Python, npm CI, and Cargo locks in Static analysis | Done 2026-12-15 (`.github/workflows/ci.yml`) |
| P1.10 Secret-scanning validity checks (WP-S3.6) | Kept | Blocked | Enable `secret_scanning_validity_checks` and `secret_scanning_non_provider_patterns` in GitHub settings | `gh api repos/... --jq .security_and_analysis` shows both `enabled` |
| P1.11 Build manifest (WP-S7.2) | Kept | Done | `scripts/build/write_manifest.py` emits `public/build-manifest.json`, validated by `test_build_manifest.py` and `verify_deploy.py --expect-commit` | Done 2026-12-21 (`docs/schemas.md`) |
| P1.12 Lighthouse mobile (WP-S4.7) | Kept | Done | `lighthouserc.mobile.json` runs alongside desktop in `.github/workflows/lighthouse.yml` | Done 2026-12-21 (`lighthouserc.mobile.json`) |
| P1.13 Field vitals after deploy (WP-S2.6) | Kept | Done | `verify_deploy.py --crux` and `_data/proof/vitals.json` rendered on `/trust/` | Done 2026-12-21 (`verify_deploy.py`, `build_trust.py`) |
| P1.14 The measured scorecard as a gate (WP-SC1) | Kept | Done | `quality_scorecard.py --out public/data/quality-scorecard.json --fail-under 9.2` (measured 9.44 / 10) with `_per_locale_reach()` | Done 2026-12-21 (`.github/workflows/ci.yml`) |
| P1.15 Derived numbers in documents (WP-S5.1) | Kept | Done | `scripts/dev/render_docs_facts.py` writes `project-docs/facts.json`; stale counts removed from `docs/architecture.md` | Done 2026-12-21 (`test_architecture_doc_current.py`) |
| P1.16 Alarms with owners (WP-S7.5) | Kept | Done | 9 `alarm:<name>` rows in `docs/operations/README.md` verified by `scripts/dev/check_alarms.py --verify-docs` | Done 2026-12-21 (`check_alarms.py`) |
| P1.17 Review the indexed locales (WP-N5) | Modified | Done | French reviewed end-to-end (`reviewed: true`); `de`, `es`, `ja` `noindex`; gated by `test_indexed_locales_reviewed.py` | Done 2026-12-21 (`test_indexed_locales_reviewed.py`) |
| P1.18 Title and description lengths (WP-SEO1) | Kept | Done | `<title>` reads `seo_title`; `check_unique_titles.py`, `preflight_article.py`, and `test_gsc_bing_ahrefs_zero_issues.py` enforce <= 60-char titles and 70-160-char descriptions | Done 2026-12-18 (`v0.0.85`), tightened to <= 60 in `v0.0.90` |
| P1.19 Generated social cards (WP-SEO2) | Kept | Done | Pure-Python 1200x630 PNG social cards generated under `/_og/` by `scripts/postbuild/og_cards.py` | Done 2026-12-21 (`tests/validation/test_og_cards.py`) |
| P1.20 Markdown twins (WP-SEO3) | Kept | Done | `scripts/postbuild/markdown_twins.py` writes `index.md` twins, `<head>` alternate links, and `llms.txt` index | Done 2026-12-21 (`tests/validation/test_markdown_twins.py`) |
| P1.21 Console actions (WP-P1) | Modified | Partial | `docs/WEBSITE-RUNBOOK.md` and `docs/seo-runbook.md` committed; owner Google, Bing, and Cloudflare console clicks remain | Owner dates each console step in `docs/seo-runbook.md` |
| P1.22 Retire passes as ssg absorbs them (WP-S1.2) | Kept | Blocked | Retire compensating `scripts/postbuild/` passes one by one as upstream `ssg` releases ship native replacements | `build.sh` under 200 lines and zero `fix_*` modules |
| P1.23 Tests stop mutating `public/` (WP-S4.3) | Kept | Done | APFS clone sandbox in `tests/unit/conftest.py` asserts zero mutation of `public/` and tracked files | Done 2026-12-17 (`tests/unit/conftest.py`) |
| P1.24 Page weight (WP-S2.5) | Kept | Done | `merge_jsonld_into_graph` + `split_article_stylesheets` cut articles to 23.94 KiB max gz (< 45 KiB), gated by `pageweight.py` | Done 2026-12-21 (`pageweight.py --max-article-gzip-kb 45 --max-jsonld-blocks 1`) |
| P1.25 Provenance of the deployed tree (WP-S6.4) | Kept | Done | `public/build-manifest.json` added to `attest-build-provenance`, stamped in `status.json`, checked by `verify_deploy.py --attestation` | Done 2026-12-21 (`.github/workflows/ci.yml`) |
| P1.26 Navigation tree test (WP-P2) | Kept | Blocked | First-click test of top navigation with five target human readers | Five reader sessions recorded in `docs/audits/` with >= 80 % per label |
| P1.27 Screen-reader pass and manual WCAG criteria (WP-P3) | Kept | Blocked | Human NVDA + Firefox and VoiceOver + Safari pass over interactive widgets and forms | Dated screen-reader record committed in `docs/audits/` |
| P1.28 A second maintainer (WP-S8.7) | Kept | Partial | `MAINTAINERS.md` and `.github/CODEOWNERS` committed; second human reviewer recruitment open | Two maintainers listed and `required_approving_review_count >= 1` |
| P1.29 Localised static slugs for seven locales (WP-S1.5) | Cut | Dropped | Frozen by `ADR-0015` URL freeze (D18) and retirement of the seven locales in `v0.0.84` | Not applicable (`ADR-0015`) |
| P1.30 One article entity per page, linked to its original (WP-I7) | Kept | Done | Single `BlogPosting` with `translationOfWork` and `workTranslation` | Done 2026-12-18 (`v0.0.85`, `validate_jsonld.py`) |
| P1.31 Medium canonical audit (WP-I8) | Kept | Partial | `scripts/editorial/medium_canonicals.py` verifies 87/89 stories; 2 `generativeai.pub` stories gated by Cloudflare challenge | Owner checks the remaining 2 `generativeai.pub` stories in a browser and records 89/89 |

### P2: Differentiators Backed by Research (`v0.0.86` and later)

| Item | Mark | State | Change | Done When |
| --- | --- | --- | --- | --- |
| P2.1 Tool Schema Explorer (WP-WS2) | Kept | Done | `/iso20022-mcp/tools.json` (9 servers, 87 tools) + progressive-enhancement explorer on `/iso20022-mcp-reference/` | Done 2026-12-21 (100/100/100 JS core coverage, < 5 ms filter) |
| P2.2 Compliance Pack (WP-WS3) | Kept | Done | Deterministic `/iso20022-mcp/compliance-pack.pdf` and `.json` + PQC key-dates table + Formspree update form | Done 2026-12-21 (`build_compliance_pack.py`) |
| P2.3 Run it anywhere: Docker and Codespaces (WP-WS5) | Kept | Blocked | Publish `Dockerfile` and `.devcontainer` in `iso20022-mcp` repo first, then enable hub strip | `ghcr.io/sebastienrousseau/iso20022-mcp` image and Codespaces boot cleanly |
| P2.4 A real MCP endpoint over the site corpus (WP-MCP1) | Kept | Done | Sessionless MCP JSON-RPC 2.0 Streamable HTTP at `POST /mcp` in `workers/mcp.js` + `.well-known/mcp/server.json` | Done 2026-12-21 (45 Node tests at 100/100/100 coverage) |
| P2.5 The pain.001 Playground (WP-WS1) | Cut | Dropped | Deferred per `D9 = B` until 28 days of Explorer and Compliance Pack event data | Re-evaluate after 28 days of hub telemetry (`D9`) |
| P2.6 Product identity to the AAA gate (WP-WS6) | Kept | Done | Scoped AAA terminal theme (`mcp-suite.css`, >= 7.98:1 light / >= 8.99:1 dark contrast) | Done 2026-12-21 (`test_mcp_suite_pages.py`) |
| P2.7 Pillar hubs to the template (WP-G1) | Kept | Done | Four pillar hubs render 40-60w summary, key-dates table, explainers, visible HTML FAQ, sources, updated date, and CTA | Done 2026-12-21 (`tests/validation/test_hub_template.py`) |
| P2.8 Open-data trackers (WP-G2) | Kept | Done | ISO 20022 market-infrastructure (21 rows) and payments PQC-readiness (21 rows) trackers with CSV/JSON and `Dataset` JSON-LD | Done 2026-12-21 (`build_trackers.py`) |
| P2.9 ISO 20022 message references (WP-G3) | Kept | Done | 11 plain-English ISO 20022 message references (`/iso20022-references/`) with verbatim-boilerplate copyright gate | Done 2026-12-21 (`build_message_references.py`) |
| P2.10 Verified numbers (WP-S8.2) | Kept | Done | `_data/proof/metrics-sources.json` published to `/data/metrics-sources.json` and linked on `/trust/` | Done 2026-12-21 (`tests/validation/test_verified_numbers.py`) |
| P2.11 The scorecard as a specification (WP-S8.3) | Modified | Done | `spec/qsbs-1.0.md` (targeting FINOS per `D10 = A`), `spec/qsbs-1.0.schema.json`, and `/spec/qsbs-1.0/` with `scoring.js` parity | Done 2026-12-21 (`build_qsbs_spec.py`, `test_qsbs_spec.py`) |
| P2.12 Corrections log and trust footer (WP-S8.4) | Kept | Done | `_data/corrections.yml` rendered at `/editorial/#corrections` + localised `.ap-trust-footer` | Done 2026-12-21 (`corrections_and_trust.py`) |
| P2.13 An artefact per claim (WP-S8.5) | Kept | Done | `_data/proof/snapshots/` manifest and 10 per-index dataset provenance records validated against `_data/datasets.json` | Done 2026-12-21 (`test_verified_numbers.py`) |
| P2.14 Research series and expert block (WP-G5) | Kept | Done | Three quarterly `/series/` hubs and `/media-kit/` preserving frozen article URLs (`ADR-0015`) | Done 2026-12-21 (`build_research_series.py`) |
| P2.15 KyberLib technical note (WP-S8.6) | Kept | Open | Owner-authored short technical note on KyberLib ACVP and KyberSlash mitigations submitted to NIST PQC forum and arXiv | Note submitted and listed on `/research/` with external identifier |
| P2.16 Distribution and the AI prompt panel (WP-G8) | Modified | Partial | 20-prompt baseline schema committed in `_data/proof/ai-panel.csv` and rendered on `/trust/` | Three monthly owner runs recorded in `_data/proof/ai-panel.csv` |
| P2.17 Home to seven sections (WP-C1) | Kept | Done | Home `<main>` capped at <= 7 `<section>` elements with "Get in touch" primary CTA (`D16`), synced across site and `ssg-themes` `themes/academic` | Done 2026-12-21 (`tests/unit/test_home_sections_cap.py`) |

### Item Detail

#### P0.1. Restore a Valid Certificate on the Apex and Watch It (WP-E0)

- **Problem:** F45, F46. Edge TLS via Cloudflare is valid and proxied permanently (D26), while GitHub Pages origin `https_enforced` remains `false` as a fallback.
- **Change:** Keep Cloudflare proxied (D26) and flip GitHub Pages `https_enforced` to `true` once origin certificate state is clean.
- **Files:** `.github/workflows/deploy-drift.yml`, GitHub Pages repository settings.
- **Interface:** GitHub Pages `https_enforced: true`.
- **Test first:** `gh api repos/sebastienrousseau/sebastienrousseau.github.io/pages --jq .https_enforced` currently prints `false`.
- **Done when:** Edge certificate remains valid > 21 days in daily checks and `https_enforced` prints `true`.
- **Gate:** `.github/workflows/deploy-drift.yml`.
- **Breaking:** None.
- **Rollback:** Keep Cloudflare Full TLS while Pages re-provisions origin certificate.
- **Effort:** S (0.25 d) · **Depends on:** D26 · **Owner:** Sebastien Rousseau

#### P0.8. English Content Audit (WP-A1)

- **Problem:** F1, F25. Overlapping 2026 articles need Search Console impression data paired with n-gram overlap recommendations.
- **Change:** `scripts/editorial/content_audit.py`, `_data/editorial/audit-2026-12.yml`, and `tests/validation/test_editorial_audit_sitemap.py` are implemented (`D2 = A`). The owner exports the pre-demotion (`2026-06-01` to `2026-09-10`) and last-28-day Search Console Pages CSVs, runs `content_audit.py --before ... --after ...`, finalises `decision` per article, and monitors eight weekly reports.
- **Files:** `scripts/editorial/content_audit.py`, `_data/editorial/audit-2026-12.yml`, `tests/validation/test_editorial_audit_sitemap.py`.
- **Interface:** `python3 scripts/editorial/content_audit.py --before before.csv --after now.csv --out _data/editorial/audit-2026-12.yml`.
- **Test first:** `tests/unit/test_content_audit.py` and `tests/validation/test_editorial_audit_sitemap.py`.
- **Done when:** Two GSC CSV exports are ingested, decisions applied, and eight weekly Search Console reports logged.
- **Gate:** `tests/validation/test_editorial_audit_sitemap.py` in `build.sh`.
- **Breaking:** Articles marked `noindex` leave sitemaps while keeping frozen URLs (`ADR-0015`).
- **Rollback:** Set `decision: keep` in `_data/editorial/audit-2026-12.yml`.
- **Effort:** S (owner CSV export + review) · **Depends on:** D2, P0.3 · **Owner:** Sebastien Rousseau

#### P0.15. Staged Index Reset and Graduation (WP-I6)

- **Problem:** F1, F51. Re-indexing unreviewed locales prematurely risks repeating scaled-content demotion.
- **Change:** Hold `_data/seo/locale-indexing.json` at `["en", "fr"]` (with `de`, `es`, `ja` `noindex` and 30 retired locales `410 Gone`) for a 60-day observation window via `search-weekly.yml` before graduating any additional human-reviewed locale (D6, D28).
- **Files:** `_data/seo/locale-indexing.json`, `docs/adr/0015-url-freeze-and-english-only-index.md`.
- **Interface:** `_data/seo/locale-indexing.json`.
- **Test first:** `tests/validation/test_indexed_locales_reviewed.py` fails if an unreviewed locale is added to `locale-indexing.json`.
- **Done when:** 60-day `en` + `fr` Search Console metrics reach >= 80 % indexed and < 10 % crawled-not-indexed with steady or rising English impressions.
- **Gate:** `tests/validation/test_indexed_locales_reviewed.py` and `search-weekly.yml`.
- **Breaking:** None; `de`, `es`, and `ja` remain published for readers.
- **Rollback:** Remove a locale from `_data/seo/locale-indexing.json`.
- **Effort:** S (monitoring window) · **Depends on:** D6, D28, P0.3, P0.14 · **Owner:** Sebastien Rousseau

#### P1.10. Secret-Scanning Validity Checks (WP-S3.6)

- **Problem:** F12. GitHub secret-scanning validity checks and non-provider patterns are disabled in repository settings.
- **Change:** Owner enables both flags via GitHub Settings -> Code security when GitHub Secret Protection is available on the repository plan.
- **Files:** GitHub repository settings (`security_and_analysis`).
- **Interface:** `secret_scanning_validity_checks` and `secret_scanning_non_provider_patterns`.
- **Test first:** `gh api repos/sebastienrousseau/sebastienrousseau.github.io --jq .security_and_analysis` shows `disabled`.
- **Done when:** Both fields report `enabled`.
- **Gate:** Monthly operations check in `docs/operations/README.md`.
- **Breaking:** None.
- **Rollback:** Disable via repository settings.
- **Effort:** S (0.1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P1.21. Console Actions (WP-P1)

- **Problem:** F37. Search Console, Bing Webmaster Tools, and Cloudflare dashboard actions require authenticated owner browser sessions.
- **Change:** Follow `docs/seo-runbook.md` and `docs/WEBSITE-RUNBOOK.md`: verify Cloudflare Crawler Hints and AI bot rules, resubmit `/sitemap.xml` in Google Search Console and Bing Webmaster Tools, trigger "Validate fix" on historical 5xx/redirect/404 buckets, and date each action in `docs/seo-runbook.md`.
- **Files:** `docs/seo-runbook.md`, `docs/WEBSITE-RUNBOOK.md`.
- **Interface:** None (external webmaster consoles).
- **Test first:** Record pre-action counts in `docs/seo-runbook.md`.
- **Done when:** Every checklist item in `docs/seo-runbook.md` carries a completion date and "Page with redirect" / 404 buckets trend down in `search-weekly.yml`.
- **Gate:** Weekly `search-weekly.yml` report.
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (0.5 d) · **Depends on:** P0.3 · **Owner:** Sebastien Rousseau

#### P1.22. Retire Passes as ssg Absorbs Them (WP-S1.2)

- **Problem:** F28. `build.sh` runs Python post-build passes for capabilities scheduled in the upstream `ssg` Implementation Plan.
- **Change:** As each upstream `ssg` release lands native per-page CSP, layout-keyed JSON-LD, locale subtrees, and aliases, verify byte-equivalence and delete the corresponding `scripts/postbuild/` pass.
- **Files:** `build.sh`, `scripts/postbuild/`.
- **Interface:** Pinned `SSG_VERSION` in `.github/workflows/ci.yml` and `mise.toml`.
- **Test first:** Differential rebuild test per retired pass.
- **Done when:** Zero `fix_*` modules remain and `build.sh` is under 200 lines.
- **Gate:** `Reproducible build (byte-identical rebuild)` and full validation suite.
- **Breaking:** None.
- **Rollback:** Revert the pass removal PR.
- **Effort:** L (incremental per `ssg` release) · **Depends on:** upstream `ssg` releases (D20) · **Owner:** Sebastien Rousseau

#### P1.26. Navigation Tree Test (WP-P2)

- **Problem:** F39. The top-level navigation has not been first-click tested with target banking/engineering readers.
- **Change:** Run five 10-minute first-click sessions across Topics, Insights, Open source, About, and Get in touch; record per-task completion in `docs/audits/nav-tree-test-2027-01.md`.
- **Files:** `docs/audits/nav-tree-test-2027-01.md`.
- **Interface:** None.
- **Test first:** Not applicable (human usability protocol).
- **Done when:** Five sessions recorded with >= 80 % first-click accuracy per top-level label.
- **Gate:** None (human usability study).
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P1.27. Screen-Reader Pass and Manual WCAG Criteria (WP-P3)

- **Problem:** F38, F43. Automated pa11y WCAG2AAA gates pass, while eight manual criteria and live screen-reader traversal require a human operator.
- **Change:** Execute an NVDA + Firefox and VoiceOver + Safari test script across navigation menus, ISO 20022 simulator, Tool Schema Explorer, QSBS scorecard, and forms; record dated results in `docs/audits/screen-reader-2027-01.md`.
- **Files:** `docs/audits/screen-reader-2027-01.md`.
- **Interface:** None.
- **Test first:** Manual traversal checklist in `docs/WEBSITE-RUNBOOK.md`.
- **Done when:** Both screen-reader passes are dated and zero blocking traversal defects remain.
- **Gate:** Quarterly review in `docs/WEBSITE-RUNBOOK.md`.
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P1.28. A Second Maintainer (WP-S8.7)

- **Problem:** F30. OpenSSF Scorecard `Code-Review` is 0 while a single maintainer merges PRs.
- **Change:** `MAINTAINERS.md` and `.github/CODEOWNERS` are committed; onboard a second maintainer, complete one co-reviewed release, and set branch protection `required_approving_review_count` to 1.
- **Files:** `MAINTAINERS.md`, `.github/CODEOWNERS`.
- **Interface:** Branch protection `required_approving_review_count: 1`.
- **Test first:** `gh api repos/.../branches/main/protection` currently shows `0` required approvals.
- **Done when:** Two active maintainers are listed in `MAINTAINERS.md` and `required_approving_review_count` is `1`.
- **Gate:** Branch protection and `scorecard.yml`.
- **Breaking:** PR merges require a second human approval.
- **Rollback:** Lower `required_approving_review_count` to `0` if solo maintenance resumes.
- **Effort:** S (recruitment dependent) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P1.31. Medium Canonical Audit (WP-I8)

- **Problem:** F55. Two syndicated stories on `generativeai.pub` sit behind an interactive human anti-bot gate and cannot be fetched by automated scripts.
- **Change:** `scripts/editorial/medium_canonicals.py` audits all 89 stories from `_data/medium/publications.json`; owner checks the 2 `generativeai.pub` URLs in an authenticated browser session and records 89/89 in `docs/seo-runbook.md`.
- **Files:** `scripts/editorial/medium_canonicals.py`, `docs/seo-runbook.md`.
- **Interface:** `python3 scripts/editorial/medium_canonicals.py --json`.
- **Test first:** `tests/unit/test_medium_canonicals.py` (100 % coverage).
- **Done when:** 89 of 89 Medium stories are recorded as pointing canonically to `sebastienrousseau.com` in `docs/seo-runbook.md`.
- **Gate:** Runbook check whenever a new Medium story is syndicated.
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (0.1 d owner check) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P2.3. Run It Anywhere: Docker and Codespaces (WP-WS5)

- **Problem:** F33. `/Users/seb/Code/Public/Python/iso20022-mcp` currently has no `Dockerfile`, `.devcontainer/`, or published `ghcr.io` image, and hub rules forbid linking unpublished artefacts.
- **Change:** Ship an attested `Dockerfile`, `.devcontainer/devcontainer.json`, and `ghcr.io/sebastienrousseau/iso20022-mcp` package in the `iso20022-mcp` repository first, then add the verified one-liner and Codespaces launch strip in `scripts/generators/build_iso20022_mcp.py`.
- **Files:** `iso20022-mcp` repository (`Dockerfile`, `.devcontainer/`); `scripts/generators/build_iso20022_mcp.py`.
- **Interface:** `docker run --rm ghcr.io/sebastienrousseau/iso20022-mcp:<version>`.
- **Test first:** Link and container smoke test in `iso20022-mcp` CI.
- **Done when:** The published container starts cleanly and the hub strip links resolve 200.
- **Gate:** `audit_links.py` and `test_mcp_suite_pages.py`.
- **Breaking:** None.
- **Rollback:** Remove the hub strip if the container tag is withdrawn.
- **Effort:** M (2 d in `iso20022-mcp`) · **Depends on:** upstream `iso20022-mcp` release · **Owner:** Sebastien Rousseau

#### P2.15. KyberLib Technical Note (WP-S8.6)

- **Problem:** External standards credibility benefits from a citable archival technical note outside the owner's repositories.
- **Change:** Author and submit a concise technical note covering KyberLib NIST ACVP vector verification and constant-time KyberSlash mitigations to the NIST PQC forum and arXiv (`cs.CR`), then list its archival identifier on `/research/`.
- **Files:** `_data/proof/` and `/research/` bibliography entry once assigned an identifier.
- **Interface:** External arXiv / NIST PQC forum URL.
- **Test first:** Not applicable (external publication).
- **Done when:** Submission is public and cited at least once outside the owner's properties.
- **Gate:** External link audit once listed.
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (2 d writing) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P2.16. Distribution and the AI Prompt Panel (WP-G8)

- **Problem:** AI answer-engine citation share must be tracked longitudinally rather than assumed.
- **Change:** `_data/proof/ai-panel.csv` (20 canonical prompts across the four pillars plus biography) is committed and rendered on `/trust/`. Owner executes the 20-prompt panel monthly across ChatGPT Search, Claude, Perplexity, Gemini, Copilot, and Google AI Overviews for three consecutive months.
- **Files:** `_data/proof/ai-panel.csv`, `scripts/generators/build_trust.py`, `docs/seo-runbook.md`.
- **Interface:** `_data/proof/ai-panel.csv`.
- **Test first:** `tests/unit/test_verified_numbers.py` validates CSV schema and `/trust/` rendering.
- **Done when:** Three monthly sweeps are recorded in `_data/proof/ai-panel.csv` and charted on `/trust/`.
- **Gate:** `tests/validation/test_verified_numbers.py`.
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (0.5 d/month) · **Depends on:** P0.3 · **Owner:** Sebastien Rousseau

### Release Map

| Release | Phase | Items | Breaking | Categories Lifted | Target |
| --- | --- | --- | --- | --- | --- |
| `v0.0.75` to `v0.0.85` (shipped) | P0, P1 | P0.2, P0.3, P0.4, P0.6, P0.7, P0.10, P0.11, P1.1, P1.5, P1.6, P1.8, P1.9, P1.18, P1.23, P1.30 | 30 retired locales answer `410 Gone` (`ADR-0015`) | C4, C6, C7, C11, C12, C13 | Shipped 2026-12-02 to 2026-12-18 |
| `v0.0.86` to `v0.0.89` (shipped) | P0, P1, P2 | P0.5, P0.8, P0.9, P0.12, P0.13, P0.14, P1.2, P1.3, P1.4, P1.7, P1.11, P1.12, P1.13, P1.14, P1.15, P1.16, P1.17, P1.19, P1.20, P1.24, P1.25, P1.28, P1.31, P2.1, P2.2, P2.4, P2.6, P2.7, P2.8, P2.9, P2.10, P2.11, P2.12, P2.13, P2.14, P2.16, P2.17 | No (`script-src` drops `'unsafe-inline'`, proven safe by `test_no_inline_js.py`) | C1, C2, C3, C4, C6, C7, C8, C9, C11, C12, C13, C14 | Shipped 2026-12-21 to 2026-12-28 |
| `v0.0.90` (`feat/v0.0.90`) | P1 | Tightened `TITLE_MAX = 60` across all 471 indexed pages, added `.github/ISSUE_TEMPLATE/translation_error.md`, extended `test_conversion_forms.py` with paired human + developer CTA gating | No | C8, C11, C12 | 2026-12-28 |
| `v0.0.91+` and owner operations | P0, P1, P2 | P0.1, P0.8, P0.15, P1.10, P1.21, P1.22, P1.26, P1.27, P1.28, P1.31, P2.3, P2.15, P2.16 | No | C3, C7, C8, C10, C11, C12, C14 | 2027-01 to 2027-03 |

**This week:** merge and release `feat/v0.0.90`, complete the remaining owner console steps (P0.1, P1.21, P1.31), submit the FINOS QSBS package (`spec/finos-qsbs-submission.md`) and KyberLib arXiv tarball (P2.15), and run the human audit protocols (P1.26, P1.27).

## 8. Risks and Trade-offs

| Risk or Trade-off | Likelihood | Impact | Mitigation | Trigger to Act |
| --- | --- | --- | --- | --- |
| Google search recovery lags until the next core update | High | High | Keep index strictly limited to `en` + human-reviewed `fr` (`ADR-0015`), complete GSC CSV audit (P0.8), monitor weekly via `search-weekly.yml` | No English impression uptrend after first core update post-audit |
| Dropping `'unsafe-inline'` from `script-src` blocks a future inline script | Low | Medium | `tests/validation/test_no_inline_js.py` rejects inline executable JS at build time before deploy; `wrangler rollback` documented in `incident-response.md` | Any CSP violation in browser smoke or `verify_deploy.py` |
| Daily publishing re-introduces topic overlap | Medium | Medium | `scripts/editorial/check_cadence.py` requires `canonical: true` or `displaces:` on every draft and post from 2026-12-21 onward | `check_cadence.py` failure in CI Static analysis |
| Upstream `ssg` bump alters HTML/CSS structure | Low | Medium | Exact `SSG_VERSION: "0.0.77"` pin across CI, `Makefile`, and `mise.toml` (`test_ssg_pin_single_source.py`) | `ssg-version-check.yml` opens bump issue |
| Solo maintainer availability bottlenecks PR review | Medium | Medium | Small atomic releases, 100 % automated coverage gates, and `MAINTAINERS.md` / `CODEOWNERS` ready for second reviewer (P1.28) | 30 days without a release |

## 9. Not to Build

- **Cut** `pain.001` browser Playground (P2.5, `D9 = B`): deferred until 28 days of Tool Schema Explorer and Compliance Pack hub usage justify the bundle and maintenance cost.
- **Cut** Localised static slugs for retired locales (P1.29): frozen by `ADR-0015` and mooted by the 30-locale retirement (`410 Gone`) in `v0.0.84`.
- **Cut** Third-party language-detection dependencies (`fasttext`, `lingua-py`): prohibited by the zero-new-dependency policy (`~/Code/AGENTS.md` section 11); `check_language_purity.py` uses the built English site as an exact reference with stdlib `HTMLParser`.
- **Cut** External PDF or image libraries (`reportlab`, `Pillow`, `cairosvg`) for Compliance Pack PDFs and 1200x630 PNG OG cards: implemented deterministically in 100 % Python stdlib (`build_compliance_pack.py` and `og_cards.py`).
- **Cut** CBPR+ November 2026 countdown widget (F44): deadline passed on 2026-11-14; replaced by the PQC regulatory key-dates table.
- **Cut** `ai-plugin.json`, client testimonials (D16), Google Search Console Removals tool usage for retired locales, and git history rewriting.

Unchanged and out of scope for this repository: `ssg` compiler internals (governed by the `ssg` Implementation Plan) and `iso20022-mcp` Python package internals (governed by the `iso20022-mcp` repository).

## 10. Definition of Done

The plan is complete when:

- every Engineering Scorecard and Repository Standard category meets its 10/10 bar on `main`;
- every automated bar's gate runs as a required status check in CI;
- the last two releases hold every gated threshold with zero waivers or allowlist additions;
- every quantitative claim in `README.md`, `docs/`, and `/trust/` resolves to `project-docs/facts.json`, `public/build-manifest.json`, or `/data/metrics-sources.json`;
- the non-code ceilings in section 5 are either lifted (second maintainer, human accessibility/usability records, search traffic recovery) or explicitly recorded with current dates.

## 11. Method and Evidence

**Read:** Plan 4 artifact (`https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais`) and in-repo `docs/IMPLEMENTATION-PLAN.md`; `AGENTS.md`, `~/Code/AGENTS.md`, `~/Code/WEBSITE-STANDARD.md`, `~/Code/IMPLEMENTATION-PLAN-TEMPLATE.md`; `CHANGELOG.md` (`v0.0.83`..`v0.0.89`), `docs/adr/0015-url-freeze-and-english-only-index.md`, `build.sh`, `Makefile`, `.github/workflows/{ci,workers,lighthouse,release-drift,search-weekly}.yml`, `workers/{lang-router,mcp,wrangler}.*`, and `iso20022-mcp`, re-verified at `5c143ed4f2` (`v0.0.89`) on 2026-12-28. **Not done:** owner browser console actions, human usability/screen-reader sessions, and upstream repository releases remain outside this repository's local build scope.

| Command | Result | Date |
| --- | --- | --- |
| `gh api repos/sebastienrousseau/sebastienrousseau.github.io/{dependabot,code-scanning,secret-scanning}/alerts?state=open` | `0`, `0`, `0` open alerts; `0` open PRs; `0` open issues | 2026-12-28 |
| `ssg --version` and `shasum -a 256 assets/css/skeletonic-core.min.css` | `ssg 0.0.77`; Skeletonic Core matches `skeletonic-stylus v0.0.17` release (`cab5b7bd...`) | 2026-12-28 |
| `ruff check scripts/ tests/`, `bash scripts/typecheck.sh`, `bash scripts/dev/check-complexity.sh` | Ruff check/format clean; Radon complexity allowlist empty (0 functions >= C); strict `mypy` clean | 2026-12-28 |
| `node --test --experimental-test-coverage` across `workers/*.js` and `assets/js/mcp-explorer/mcp-explorer-core.js` | 100.00 % line, 100.00 % branch, 100.00 % function coverage across all Worker and JS core suites | 2026-12-28 |
| `python3 scripts/dev/check_plan.py docs/IMPLEMENTATION-PLAN.md` | `follows the template` (exit 0) | 2026-12-28 |

## 12. Family Members

| Repository | Role | Latest Release | Plan Coverage |
| --- | --- | --- | --- |
| `sebastienrousseau/sebastienrousseau.github.io` | Lead (static research platform, Cloudflare Workers in `workers/`, and ISO 20022 MCP Suite product surfaces) | `v0.0.89` (2026-12-28); `feat/v0.0.90` prepared | This plan |

Related repositories outside this plan's release cadence: `sebastienrousseau/static-site-generator` (`ssg 0.0.77`, governed by the `ssg` Implementation Plan), `sebastienrousseau/skeletonic-stylus` (`v0.0.17`), `sebastienrousseau/ssg-themes.github.io` (`ADR-0014`), and `sebastienrousseau/iso20022-mcp` (blocks P2.3 container strip).

## 13. Sources

Repository facts verified on 2026-12-28 at `5c143ed4f2` (`v0.0.89`) and `feat/v0.0.90`.

- **Verified** Plan 4 canonical Claude artifact, [https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais](https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais) (re-verified live 2026-12-28).
- **Read** `sebastienrousseau.com` 10/10 UX, CRO and WCAG 2.2 Implementation Plan, [https://claude.ai/artifact/VocXKZacvJYYrkUS2LTy7A](https://claude.ai/artifact/VocXKZacvJYYrkUS2LTy7A).
- **Read** Homepage 10/10: SEO and AI Search Implementation Plan, [https://claude.ai/artifact/9bL4sqWZDfJgvEZdDBQbTg](https://claude.ai/artifact/9bL4sqWZDfJgvEZdDBQbTg).
- **Read** `sebastienrousseau.com` Pipeline Audit, [https://claude.ai/artifact/PC9X5QMG8fSWEcGn4DwDP6](https://claude.ai/artifact/PC9X5QMG8fSWEcGn4DwDP6).
- **Read** Measured Scorecard (35 metrics), [https://claude.ai/artifact/FufecZdtS4ym2AWoUc78vi](https://claude.ai/artifact/FufecZdtS4ym2AWoUc78vi).
- **Read** Examination Report, [https://claude.ai/artifact/WZ5bZUxdWEz1rXvjvPmyMv](https://claude.ai/artifact/WZ5bZUxdWEz1rXvjvPmyMv).
- **Read** ISO 20022 MCP Suite Product-Page 10/10 Plan, [https://claude.ai/artifact/8QhA7P3uEs7Q8fQqfKBFmC](https://claude.ai/artifact/8QhA7P3uEs7Q8fQqfKBFmC).
- **Read** Path to 10/10: Site and `ssg` Implementation Plan, [https://claude.ai/artifact/RX5PetmQvzfs4wnwU5eG7y](https://claude.ai/artifact/RX5PetmQvzfs4wnwU5eG7y).
- **Verified** In-repository governance and ADRs: `AGENTS.md`, `CHANGELOG.md`, `docs/adr/0015-url-freeze-and-english-only-index.md`, `docs/adr/0016-worker-deployed-from-ci.md`, `docs/adr/0017-hash-only-csp.md`, `spec/qsbs-1.0.md`.

## 14. Plan History

| Plan Version | Date | Change |
| --- | --- | --- |
| 1 | 2026-11-29 | First consolidated plan merging eight audit and product sources at `f1c52ed` |
| 2 | 2026-12-02 | Re-measured at `6defb0e` after apex DNS-only TLS incident (F45, F46, D26); milestones renumbered from `v0.0.75` |
| 3 | 2026-12-09 | Reformatted to the 14-section standard (`sebastienrousseau.github.io - Plan`); work packages mapped to `P0.1`..`P2.17` |
| 4 | 2026-12-10 | Added live index audit findings F47 to F55, D28, and search-recovery items P0.10 to P0.15, P1.30, and P1.31 |
| 5 | 2026-12-21 | Re-verified at `235d3e413c` (`v0.0.85`) and implemented all remaining code-deliverable P0, P1, and P2 items on `feat/v0.0.86` (49 Done, 2 Dropped, 12 external/owner items); Engineering and Repository averages lifted to 8.4 |
| 6 | 2026-12-27 | Audited `504514d8f6` (`v0.0.88`) against every 10/10 bar and closed remaining doc, Makefile/CI parity, full-corpus pageweight, CrUX/edge/CI-duration probe, `alarm:<name>` workflow wiring, duplicate-email-form, and freshness-gate gaps on PR #624; Engineering lifted to 8.6 and Repository Standard to 8.9 |
| 7 | 2026-12-27 | Completed all remaining code-deliverable items on `v0.0.89`: zero inline Python in `build.sh`, live 28-day Search Console impression ingestion into `_data/editorial/audit-2026-12.yml`, 9 live-verified Cloudflare zone controls, FINOS submission package, and human audit protocols; Engineering lifted to 8.8 and Repository Standard to 9.0 |
| 8 | 2026-12-28 | Closed the final three literal Plan 4 code bars on `feat/v0.0.90` (`.github/ISSUE_TEMPLATE/translation_error.md`, paired human + developer site-footer CTA gating in `test_conversion_forms.py`, and `TITLE_MAX = 60` across all 471 indexed pages) and cleaned up remaining Plan 5 (`v0.0.86`) middle-section prose |
