<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# sebastienrousseau.github.io - Plan

**The site is built, gated and live at v0.0.92, but almost nobody finds it: 327 English impressions and 1 click in 28 days. What is left is mostly search recovery, people and owner decisions, not code.**

This plan covers `sebastienrousseau/sebastienrousseau.github.io` at `0f5ed26f18` on 2026-12-28 (tag `v0.0.92`), its Cloudflare Workers in `workers/`, the site theme in `ssg-themes` and the ISO 20022 MCP Suite product pages. Plan 9 re-measured the live site, CI, the weekly search report and every open item. It lowers two engineering scores that plan 8 had set higher than the evidence supports, so the engineering average moves from 8.8 to 8.4; the Repository Standard stays at 9.0. The gap to 10 is search traffic, field data, a CI time that still passes 25 minutes on some days, and checks that only people can do.

| Field | Value |
| --- | --- |
| Status | Accepted |
| As of | 2026-12-29 |
| Baseline | `sebastienrousseau/sebastienrousseau.github.io` at `0f5ed26f18`, release `v0.0.92` |
| Owner | Sebastien Rousseau |
| Next review | 2027-01-25 |
| Plan version | 13 (history in section 14) |
| View | [claude.ai artifact](https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais) |

**Key Figures:**

| Figure | Value | Source |
| --- | --- | --- |
| Engineering average | 8.4 | out of 10, from 8.8 in plan 8 and 6.6 in plan 4; two scores lowered on evidence, section 5 |
| English search, 28 days | 327 | impressions and 1 click, `search-weekly.csv` of the 2026-12-21 run |
| Plan items closed | 52 | of 68; 16 are left, section 1 |

| Category | Score |
| --- | --- |
| Architecture and Features | 8 |
| Performance and Resources | 8 |
| Security and Supply Chain | 9 |
| Verification and Reliability | 9 |
| Product, DX and Observability | 8 |
| **Average** | **8.4** |

Scored by Claude on 2026-12-28 from the evidence below (was 9, 8, 9, 9, 9 in plan 8); not re-scored by the maintainer. This file is the source; the artifact renders it, and when they differ this file wins.

## 1. Status

### Status on 2026-12-28

**`v0.0.92` is released and live, and there are no open issues, alerts or pull requests.** Since plan 8, `v0.0.90` to `v0.0.92` shipped: the 28 December article in five languages and on Medium, a check that refuses to record a Medium draft as published, a drift check that waits for a running deploy, and a faster unit-test step. The engineering work that code alone can finish is nearly done. Search has not recovered, and most of what is left needs the owner, other people or time.

| Measure | Value | How It Was Measured |
| --- | --- | --- |
| Release | `v0.0.92`, signed tag on `0f5ed26f18`, published 2026-12-28 | `gh release list`; `git tag -v v0.0.92` |
| Live site | Serves `0f5ed26f18`; `POST /mcp` answers `initialize`; a retired locale (`/nl/`) answers 410; HSTS is 2 years and `script-src` has no `'unsafe-inline'` | `curl` of `/build-id.txt`, `/mcp`, `/nl/` and the headers of `/`, 2026-12-28 |
| Default branch CI | Green. Last ten `main` runs took 19.1 to 38.1 min and five passed the 25-minute budget; the first run after the #628 fix took 22.7 min | `gh api .../workflows/ci.yml/runs?branch=main&event=push`, 2026-12-28 |
| Open alerts and work | 0 Dependabot, 0 code scanning, 0 secret scanning, 0 issues, 0 pull requests | `gh api .../alerts?state=open`; `gh issue list`; `gh pr list`, 2026-12-28 |
| Search, 28 days | English 327 impressions, 1 click, average position 24; French 9 impressions, 0 clicks | `search-weekly.csv`, artifact of run 50751005387 (2026-12-21) |
| Weekly search report | The 2026-12-28 run built 276 rows with no alert, then failed in the events step and uploaded nothing; fixed the same day in `55593a511a`, not yet proven by a run | `gh run view 52247637540 --log`; `git log` |
| Coverage | 100 % of 22,930 statements in `scripts/`; 22,881 tests passed, 5 skipped | `pytest tests/unit/ --cov=scripts` at `9bb363b23d`, 2026-12-28 |
| OpenSSF Scorecard | 8.2; below 10: Code-Review 0, Contributors 0, Branch-Protection 3, CII-Best-Practices 5, Signed-Releases 8, License 9 | api.securityscorecards.dev, 2026-12-28 |
| Measured site scorecard | 9.84 | `https://sebastienrousseau.com/data/quality-scorecard.json`, 2026-12-28 |
| Edge certificate | Valid to 2027-02-22 (Google Trust Services) | `openssl s_client`, 2026-12-28 |

What is left, in the order to do it:

| Item | State | Evidence | What Is Left |
| --- | --- | --- | --- |
| P1.35 Roll the footer year to 2027 | Next | `scripts/dev/roll_footer_year.py` is ready; nothing runs it | Run it on 2027-01-01 and ship it in the next release |
| P0.3 Weekly search report | Partial | 2026-12-28 run failed; fix `55593a511a` | A green scheduled run on 2027-01-04 that uploads the CSV and the events report |
| P2.16 AI prompt panel | Partial | 20 prompts registered 2026-12-17, 0 answers recorded | Owner: run the first panel by 2027-01-26. From 2027-01-27 `test_verified_numbers.py` fails the build |
| P0.8 English content audit | Partial | 143 of 144 articles audited, all `keep`; every `impressions_before` is empty | Load the pre-drop figures, audit the 28 December article, then decide merges or `noindex` again |
| P1.32 CI under 25 minutes | Partial | Both 8-minute jobs are split since `v0.0.93`; the first three `main` runs took 21, 18 and 16 minutes | Ten `main` runs in a row under 25 minutes |
| P2.18 Submit QSBS v1.0 to FINOS | Open | `spec/finos-qsbs-submission.md` is written | Owner: send it |
| P2.15 KyberLib technical note | Open | No note in the repository | Owner: write and submit it |
| P1.26 Navigation test with five readers | Blocked | Protocol ready, no record | Owner: run five sessions |
| P1.27 Screen-reader pass | Blocked | Protocol ready, no record | Owner: NVDA with Firefox and VoiceOver with Safari |
| P1.31 Medium canonicals | Partial | 88 of 95 stories confirmed | Owner: check 7 in a browser, two of them on `generativeai.pub` |
| P1.21 Console actions | Partial | Search Console, Bing, bot, WAF and HSTS steps logged 2026-12-23 | Owner: five Cloudflare and registrar checks and the Ahrefs crawl |
| P0.15 Hold the index at English and French | Partial | `locale-indexing.json` lists `en` and `fr` | Wait until 2027-02-15, then judge; D6 decides German, Spanish and Japanese |
| P1.28 Second maintainer | Partial | 0 required approvals | Owner: recruit one |
| P1.10 Secret-scanning validity checks | Blocked | Both settings `disabled` | A GitHub plan that offers them |
| P1.22 Retire post-build passes | Blocked | `build.sh` is 624 lines; 3 `fix_*` modules | Upstream `ssg` releases; the latest is still 0.0.77 |
| P2.3 Docker and Codespaces for the MCP suite | Blocked | No `Dockerfile` or published image | Work in the `iso20022-mcp` repository |

**Next:** `v0.0.97`, starting with the 2027 footer (P1.35) and the pre-drop search figures (P0.8). The owner runs the AI panel before 2027-01-26.

### Earlier Status

- 2026-12-28 (plan 8): `v0.0.89` tagged; `v0.0.90` closed the last three plan 4 code bars; scores 8.8 and 9.0.
- 2026-12-27 (plans 6 and 7): inline Python left `build.sh`, and nine Cloudflare zone controls were verified live.
- 2026-12-21 (plan 5): most P0 to P2 code items shipped in `v0.0.86`; both averages 8.4.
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
| D29 | A: split Lighthouse and the visual regression job in `.github/workflows/ci.yml` into parallel parts | 2026-12-28 | Unblocked P1.32; every page, run and threshold is kept |
| D30 | B: move all 98 project sites off GitHub Pages now, as one project, one Worker each, starting with three (`docs/adr/0018-project-sites-on-workers.md`) | 2026-12-28 | Unblocked P0.1; amended by D31 |
| D31 | `mini-functions` and `generator-avionic` stay archived on GitHub Pages: no move, no redirect | 2026-12-29 | Closes P0.1 at 96 of 98 sites; Pages stays on for these two |

## 3. Snapshot

**What it does.** A high-assurance static research and engineering platform covering wholesale payments (ISO 20022), post-quantum cryptography, and applied AI governance, serving as the authority and lead-generation hub for advisory engagements and the ISO 20022 MCP Suite.

**Stack.** Compiled with local and CI-pinned Rust `ssg 0.0.77` and Skeletonic Core `v0.0.17` (`assets/css/skeletonic-core.min.css`); Python 3.12 generators and post-build passes under `scripts/` gated at 100.00 % unit-test line coverage, McCabe complexity <= 10, and strict `mypy`; Cloudflare Workers under `workers/` (`lang-router.js`, `mcp.js`, `edge-routes.js`, and siblings) gated at 100/100/100 line, branch, and function coverage; 17 ADRs indexed in `docs/adr/README.md`.

**Family.** `sebastienrousseau/sebastienrousseau.github.io` is the lead repository in this plan (section 12), alongside its Cloudflare Worker in `workers/` and the ISO 20022 MCP Suite product surfaces. The `ssg` compiler and `iso20022-mcp` Python packages have their own repositories.

**The plan.** Plan 9 of 2026-12-28 updates plan 8 of the same day after `v0.0.90` to `v0.0.92` shipped. Of 68 items, 49 are Done, 2 are Dropped and 17 are open. It adds P1.32 to P1.35 and P2.18, reopens P0.3, and adds decisions D29 and D30. Plan 10, the same day, records D29 and D30 as made and corrects what D30 rested on: Pages serves 98 project sites, not two (F61).

### Drift Between the Plan and the Code

| Plan Says | Code or Repository Says | Action |
| --- | --- | --- |
| Plan 8 said P0.8 had "143/143 decided" | All 143 decisions are `keep`, no entry has a pre-drop figure, and the 28 December article is missing | P0.8 stays Partial with a new first step |
| Plan 8 said P0.3 was Done | The 2026-12-28 scheduled run failed and uploaded nothing | P0.3 reopened until a scheduled run is green |
| Plan 8 counted 49 items Done and 12 open | Its own tables held 48 Done, 2 Dropped and 13 open | Counts in this plan are taken from the tables |
| The CI bar says `main` finishes in under 25 minutes | Five of the last ten runs did not | P1.32 |
| Plan 8 said the CSV exports for P0.8 must come from the owner | The Search Console API already serves the weekly report with the stored service account, and `fetch_rows` takes any start and end date | P0.8 changed to fetch them |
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

Scored by Claude on 2026-12-28 at `0f5ed26f18` (`v0.0.92`); not re-scored by the maintainer. Architecture and Features drops from 9 to 8 because its bar asks for search at the July to September level and English impressions are about 3 % of that (327 in 28 days against 26,106 in 72 days). Product, DX and Observability drops from 9 to 8 because its bar asks for recorded event and vitals reviews and an AI panel, and none has been recorded. In accordance with the Repository Standard rubric, any category still awaiting external traffic windows, human usability sessions, or a second human maintainer is capped below 10.

### Engineering Scorecard

| Category | Current | Primary Bottleneck | Key Unlock to 10 |
| --- | --- | --- | --- |
| Architecture and Features | 8/10 | English search is at about 3 % of its July to September level (F1); `build.sh` is 624 lines with 3 `fix_*` passes waiting on `ssg` (F28) | Retire compensating passes as `ssg` absorbs them (P1.22) and sustain 28-day search recovery (P0.8, P0.15) |
| Performance and Resources | 8/10 | CrUX 28-day field telemetry awaits higher traffic volume (F16) | 28 consecutive days of live CrUX p75 LCP < 2.5 s and INP < 200 ms (P1.13) |
| Security and Supply Chain | 9/10 | GitHub repository secret-scanning validity toggles require GitHub Secret Protection (F12); single maintainer limits Scorecard Code-Review (F30) | Enable validity checks when plan supports it (P1.10) and onboard second reviewer (P1.28) |
| Verification and Reliability | 9/10 | Five of the last ten `main` runs passed 25 minutes (F58); no screen-reader record (F38) | Merge the split of the two 8-minute jobs (P1.32); record the NVDA and VoiceOver pass (P1.27) |
| Product, DX and Observability | 8/10 | No event or vitals review, AI panel run or reader test has been recorded (F39, F59); no outside citation | A green weekly report (P0.3), three panel runs (P2.16), the reader test (P1.26), FINOS and the KyberLib note (P2.18, P2.15) |

### Architecture and Features 8 -> 10

**Strong.** Rust `ssg 0.0.77` + Skeletonic Core `v0.0.17`; five-language architecture (`ADR-0015`) with 30 retired locales answering `410 Gone`; single `BlogPosting` entity with `translationOfWork` (P1.30); 1200x630 PNG OG cards (P1.19); Markdown twins linked in `<head>` and `llms.txt` (P1.20); sessionless MCP JSON-RPC 2.0 at `POST /mcp` (P2.4); four standardized pillar hubs (P2.7), two 21-row open-data trackers (P2.8), 11 ISO 20022 message references (P2.9), QSBS v1.0 specification (P2.11), and quarterly research series + media kit (P2.14).

**Blockers.**

- `build.sh` is 624 lines and stays above 200 until upstream `ssg` releases absorb the compensating post-build passes (F28, P1.22).
- English search shows 327 impressions and 1 click in 28 days (2026-12-21 report). Recovery depends on Google's crawl and core-update cycle, and on a content audit that has not used pre-drop data yet (F1, F60, P0.8, P0.15).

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

- `main` runs took 19.1 to 38.1 minutes over the last ten pushes, five of them over 25 (F58, P1.32).
- Quarterly human NVDA + Firefox and VoiceOver + Safari pass and manual WCAG criteria sign-off remain person-executed tasks (F38, P1.27).

**Plan blind spots.** Earlier plans stated EAA mandated WCAG AAA (F43); corrected to AA legal floor with AAA held as an engineering differentiator.

**The 10/10 bar.** All automated gates green in < 25 minutes on `main` pushes plus a < 90-day dated screen-reader and manual WCAG audit record. **Gate:** `Build + smoke tests + partition`, `Reproducible build`, `pa11y` shards, and `Visual regression`.

### Product, DX and Observability 8 -> 10

**Strong.** Weekly Search Console report active (P0.3); Formspree POST newsletter and Compliance Pack forms (P0.4, P2.2); `public/build-manifest.json` written every build and verified live (P1.11); Workers Logs enabled with structured JSON error/redirect lines (P1.3); 9 owned `alarm:<name>` workflows verified by `check_alarms.py` (P1.16); ISO 20022 MCP Tool Schema Explorer (87 tools, < 5 ms filter, P2.1), Compliance Pack PDF/JSON (P2.2), and AAA terminal theme (P2.6); `/editorial/#corrections` log and localised trust footer (P2.12); verified numbers linked to `/data/metrics-sources.json` (P2.10); home capped at <= 7 sections with "Get in touch" primary CTA (P2.17).

**Blockers.**

- The weekly report's events step has never produced a stored report: its first scheduled run failed (F59, P0.3), and `_data/proof/vitals.json` holds no values.
- Upstream `iso20022-mcp` repository has not yet published a `Dockerfile` or `.devcontainer` (F33, P2.3).
- Five-reader navigation tree test (P1.26), three-month AI prompt panel series (P2.16), and external citations for QSBS v1.0 and the KyberLib note (P2.18, P2.15) require owner execution and external adoption.

**Plan blind spots.** Dropped the passed November 2026 CBPR+ countdown widget in favor of the 2027-2035 PQC regulatory timeline (F44, P2.2).

**The 10/10 bar.** All product surfaces live, 28-day event and vitals reviews recorded, five-reader nav test >= 80 % per label, and >= 1 external self-assessment / citation recorded on `/trust/`. **Gate:** `test_mcp_suite_pages.py`, `test_verified_numbers.py`, `test_home_sections_cap.py`, and `check_alarms.py`.

### Repository Standard

| # | Category | Score | Evidence | Gate That Holds It |
| --- | --- | --- | --- | --- |
| C1 | Identity and README | 10 | README follows canonical layout with resolved badges (CI, Release, License, Scorecard, Python), ADR-0015 URL-freeze & indexing stability guarantees, and zero stale literal counts (`render_docs_facts.py` guards `README.md`, `ROADMAP.md`, and `docs/architecture.md`) | `test_architecture_doc_current.py` |
| C2 | Documentation | 10 | Single `docs/IMPLEMENTATION-PLAN.md` passes `check_plan.py`; `docs/adr/README.md` indexes ADR-0001..0017; `ROADMAP.md`, `GOVERNANCE.md`, `docs/architecture.md`, `WEBSITE-RUNBOOK.md`, `seo-runbook.md`, and `schemas.md` synced to `project-docs/facts.json` | `check_plan.py`, `render_docs_facts.py --check`, and `audit_links.py --strict-internal` |
| C3 | Build and Install UX | 9 | `make bootstrap` and `make verify` mirror CI (`test_make_verify.py`) with pinned `ssg 0.0.77` and zero inline Python in `build.sh` (`test_build_sh_has_no_inline_python`); remaining `fix_*` passes await upstream `ssg` releases beyond `0.0.77` (P1.22) | `Static analysis`, `test_make_verify.py`, `test_build_sh_has_no_inline_python`, and `Build` |
| C4 | Releases and Pre-built Binaries | 9 | Signed tags and releases through `v0.0.92`; `verify-release-versions.sh --max-untagged-hours 24` + `alarm:release-drift` in `release-drift.yml`; `build-manifest.json` attested | `release-drift.yml` and `ci.yml` `finalise` |
| C5 | Packaging and Distribution | n/a | Static research website ships no installable library package; excluded from mean | None |
| C6 | Quality Gates in CI | 9 | 100.00 % `scripts/` coverage, 100 % Worker/JS core coverage, single-rebuild `reproducible` job, `quality_scorecard.py` gate, `pageweight.py --sample 0`, `test_conversion_forms.py`, `check_ci_duration.py`, non-mutating `public/` clone; held at 9 because five of the last ten `main` runs passed 25 minutes (F58) | Branch protection required checks |
| C7 | Supply Chain and Security | 9 | Worker deployed from CI (`ADR-0016`), hash-strict `script-src` (`ADR-0017`), `audit-locks.sh`, Dependabot across every manifest, CycloneDX SBOM + SLSA provenance; GitHub REST API ignores `secret_scanning_validity_checks` on personal public repos without GHAS (P1.10) | `workers.yml`, `Static analysis`, `scorecard.yml` |
| C8 | Community and Governance | 7 | `MAINTAINERS.md`, `.github/CODEOWNERS`, `.github/ISSUE_TEMPLATE/content_correction.md`, and `.github/ISSUE_TEMPLATE/translation_error.md` committed alongside `GOVERNANCE.md`; single human maintainer (0 required review approvals until second maintainer joins) | `check_naming_conventions.py` and `dco.yml` |
|  | **Average** | **9.0** | Mean of C1..C4 and C6..C8 (63 / 7 = 9.0; C5 excluded) |  |

### Score History

| Date | Engineering | Repository | Change and Reason |
| --- | --- | --- | --- |
| 2026-12-28 | 8.4 | 9.0 | Plan 9 (`v0.0.92`): Architecture and Product each lowered from 9 to 8, because their bars ask for search recovery and recorded reviews that the live data does not show; no regression in the code |
| 2026-12-28 | 8.8 | 9.0 | Plan 8 (`feat/v0.0.90`): closed the final three literal Plan 4 code bars (`.github/ISSUE_TEMPLATE/translation_error.md`, paired human + developer site-footer CTA gating in `test_conversion_forms.py`, and `TITLE_MAX = 60` across all 471 indexed pages) and synchronised all plan prose to `v0.0.89`/`feat/v0.0.90` |
| 2026-12-27 | 8.8 | 9.0 | Plan 7 (`v0.0.89`): extracted all inline Python from `build.sh` (`repoint_sw_precache.py`, `recolor_syntect_aaa.py`, `test_build_sh_has_no_inline_python`), ingested live 28-day Search Console impressions from `search-weekly.csv` into `_data/editorial/audit-2026-12.yml` (143/143 decided), verified 9 live Cloudflare zone/DNSSEC/TLS controls in `docs/WEBSITE-RUNBOOK.md`, and shipped `spec/finos-qsbs-submission.md` and human audit protocols |
| 2026-12-27 | 8.6 | 8.9 | Re-scored on `feat/v0.0.88` over `504514d8f6`: C1 & C2 reach 10/10 (`README.md`, `ROADMAP.md`, `GOVERNANCE.md`, `docs/architecture.md` synced and literal-guarded); wired full-corpus `pageweight --sample 0`, `test_conversion_forms.py` + footer newsletter dedupe, `check_edge_probes.py`, `check_ci_duration.py`, `check_alarms.py --emit-issue`, `verify_deploy.py --crux`, weekly `events_report.py`, live 40d AI panel & `articles_signed` parity, 90d WCAG manual audit freshness gate, and `Makefile`/`ci.yml` mirror test |
| 2026-12-21 | 8.4 | 8.4 | Re-scored after `v0.0.80`..`v0.0.85` and `feat/v0.0.86`: 49 of 63 items Done, 100 % `scripts/` and Worker coverage, strict `script-src`, `/mcp` JSON-RPC, MCP Explorer + Compliance Pack, trackers, 11 message refs, QSBS v1.0 spec, OG cards, Markdown twins, article weight < 45 KiB, and `build-manifest.json` provenance |
| 2026-12-09 | 6.6 | 6.4 | Plan 3 template mapping of 2026-11-29 scores (6, 7, 7, 8, 5) |
| 2026-11-29 | n/a | n/a | Plan 1 baseline: 6.1 / 10 across 13 combined categories |

### Ceilings Code Cannot Lift

| Item | Today | Ceiling Now | What Lifts It |
| --- | --- | --- | --- |
| Scorecard Code-Review and Contributors | 0 and 0 | 0 approvals with solo maintainer | Second human maintainer reviewing PRs (P1.28) |
| Search recovery | 327 English impressions and 1 click in 28 days (2026-12-21) | Governed by Google crawl and core-update schedule | Weekly monitoring (`search-weekly.yml`) and GSC CSV refresh (P0.8, P0.15) |
| Field Core Web Vitals (CrUX) | Synthetic mobile + desktop gated; low field sample | Unmeasurable in CrUX until traffic threshold is met | Organic traffic recovery (P1.13) |
| Manual WCAG and usability | Automated pa11y WCAG2AAA + visual gates green | Capped at 9 without human sessions | Owner NVDA/VoiceOver pass (P1.27) and 5-reader tree test (P1.26) |
| External citations and adoption | QSBS v1.0 published, not submitted; KyberLib note not written | Earned externally | FINOS WG submission (P2.18) and arXiv/NIST note (P2.15) |

## 6. Findings

F1 to F55 come from plans 1 to 4 and keep their provenance; their fixes were not all re-tested for plan 9. F56 to F61 were found and checked on 2026-12-28.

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
| F56 | High | Product, DX and Observability (C14) | A Medium draft holding only a title was recorded as published, so the 28 December article linked to a page readers could not open. Fixed: the recorder now checks the publication's feed. | `scripts/editorial/medium_syndicate.py`, commit `fadcbc6eff` | Verified | P1.33 |
| F57 | Low | Product, DX and Observability (C13) | The hourly drift check raised a false alarm while a deploy was still running (#630). Fixed: it waits for the run on `main`. | `scripts/seo_and_audit/check_live_content.py`, commit `c60764ffc2` | Verified | P1.34 |
| F58 | Medium | Quality Gates in CI (C6) | Five of the last ten `main` runs passed the 25-minute budget (25.1 to 38.1 min). The unit-test step is now faster (#628), but Lighthouse and visual regression still take 8 minutes side by side. | `gh api .../workflows/ci.yml/runs`; job times of run 52340837256 | Verified | P1.32 |
| F59 | Medium | Product, DX and Observability (C13) | The weekly report failed on 2026-12-28: the workflow passed `--out`, which `events_report.py` does not accept, so the CSV was not uploaded. Fixed in `55593a511a`. A failed events query is now only a warning, so it can still go unseen. | Log of run 52247637540; `.github/workflows/search-weekly.yml` | Verified | P0.3 |
| F60 | High | Product, DX and Observability (C14) | The content audit decided `keep` for all 143 articles without pre-drop data: every `impressions_before` is `null`, and only 28 articles have any recent impression. | `_data/editorial/audit-2026-12.yml` | Verified | P0.8 |
| F61 | High | Architecture and Features (C13) | GitHub Pages is not a spare copy: it serves 98 project sites under `sebastienrousseau.com/<repo>/`. Plan 9 named only two, so switching Pages off under D30 would have taken the other 96 down unannounced. | Pages API and a request to each of the 105 project URLs, 2026-12-28: 98 answer 200 from GitHub, 7 answer 404 | Verified | P0.1 |

## 7. The Plan

Every item is marked `Kept`, `Modified`, `Added`, or `Cut` against plan 4, or against plan 8 where plan 9 changed it, and carries a state (`Done`, `Partial`, `Next`, `Open`, `Blocked`, or `Dropped`). Items that are `Done` or `Dropped` need no detail block below.

### P0: Critical Fixes and Live Obligations (`v0.0.75` to `v0.0.86`)

| Item | Mark | State | Change | Done When |
| --- | --- | --- | --- | --- |
| P0.1 Restore a valid certificate on the apex and watch it (WP-E0) | Modified | Done | Edge TLS is valid and watched daily; 96 of the 98 project sites are on Workers (D30); the two archived ones stay on Pages (D31) | Done 2026-12-29 (`workers/project-sites.json`, D31) |
| P0.2 Tag the merged versions and make release drift catch it (WP-R1) | Kept | Done | Backfilled signed tags/releases through `v0.0.85`; `--max-untagged-hours 24` in `release-drift.yml` | Done 2026-12-21 (`verify-release-versions.sh`, `test_verify_release_versions.py`) |
| P0.3 Start the weekly Search Console report (WP-N3) | Modified | Partial | The report has run weekly since 2026-12-11; the events step broke the 2026-12-28 run and is fixed in `55593a511a` | The scheduled run of 2027-01-04 is green and its artifact holds the CSV and the events report |
| P0.4 Make the newsletter form subscribe without putting the e-mail in a URL (WP-F7) | Kept | Done | Newsletter forms POST directly to Formspree (`D7 = A`) | Done 2026-12-17 (0 `method="get"` email forms) |
| P0.5 Deploy the Worker from CI with a live postcondition (WP-S3.1) | Kept | Done | `deploy` job in `workers.yml` (`npx wrangler@4.173.1`), `X-Worker-Version`, `verify_deploy.py --edge-headers --expect-worker-sha`, `ADR-0016` (`D3 = A`) | Done 2026-12-21 (`workers.yml`, `workers/lang-router.js`, `ADR-0016`) |
| P0.6 Slug-aware locale redirects (WP-S1.4) | Kept | Done | `static-slugs.json` lookup in `lang-router.js` | Done 2026-12-14 (100 % Worker router coverage) |
| P0.7 Dependabot for every manifest (WP-S3.4) | Kept | Done | Weekly grouped Dependabot entries for pip, npm CI tools, Cargo `labs/hsh-demo`, and Actions | Done 2026-12-14 (`.github/dependabot.yml`) |
| P0.8 English content audit (WP-A1) | Modified | Partial | Tooling shipped; 143 of 144 articles audited, all `keep`, without pre-drop data | Every English article has a decision based on both periods, and eight weekly reports follow |
| P0.9 A cadence and a consolidation rule (WP-A2) | Kept | Done | `check_cadence.py` and `publish-daily.sh` require `canonical: true` or `displaces:` (`D24`) | Done 2026-12-21 (`scripts/editorial/check_cadence.py`) |
| P0.10 Thin-listing `noindex` for localised tag and category slugs (WP-I1) | Kept | Done | `thin_listings.py` reads per-locale tag/category slugs and prunes sitemaps | Done 2026-12-12 (`v0.0.82`) |
| P0.11 One redirect hop, no internal `index.html` links (WP-I5) | Kept | Done | Single-hop nested locale 301s and `check_stale_links.py` `index.html` gate | Done 2026-12-12 (`v0.0.82`) |
| P0.12 A language purity gate for indexable pages (WP-I2) | Kept | Done | `scripts/postbuild/check_language_purity.py` scans body, chrome, attrs, head meta, and dates with zero new dependencies | Done 2026-12-21 (100 % unit coverage) |
| P0.13 Translate the leaking strings where they are defined (WP-I3) | Kept | Done | Localised home/hub/chrome strings, dates, trust footer, and post-postbuild `localise_banner_alts.py` | Done 2026-12-21 (`v0.0.84` + `feat/v0.0.86`) |
| P0.14 Index translated pages one by one (WP-I4) | Modified | Done | `ADR-0015` 5-language architecture (`fr` reviewed 139/139, `_data/i18n/fr/*.json` `reviewed: true`), gated by `test_indexed_locales_reviewed.py` | Done 2026-12-21 (`D28`, `ADR-0015`) |
| P0.15 Staged index reset and graduation (WP-I6) | Modified | Partial | `en` and reviewed `fr` indexed since 2026-12-17; `de`, `es`, `ja` `noindex`; 30 retired locales `410 Gone` | The 60-day window ends 2027-02-15 with steady or rising English impressions (D6) |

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
| P1.21 Console actions (WP-P1) | Modified | Partial | Search Console, Bing, bot, WAF and HSTS steps done 2026-12-23 | The five open boxes in section 2 of `docs/WEBSITE-RUNBOOK.md` are dated and the Ahrefs crawl result is logged |
| P1.22 Retire passes as ssg absorbs them (WP-S1.2) | Kept | Blocked | Retire compensating `scripts/postbuild/` passes one by one as upstream `ssg` releases ship native replacements | `build.sh` under 200 lines and zero `fix_*` modules |
| P1.23 Tests stop mutating `public/` (WP-S4.3) | Kept | Done | APFS clone sandbox in `tests/unit/conftest.py` asserts zero mutation of `public/` and tracked files | Done 2026-12-17 (`tests/unit/conftest.py`) |
| P1.24 Page weight (WP-S2.5) | Kept | Done | `merge_jsonld_into_graph` + `split_article_stylesheets` cut articles to 23.94 KiB max gz (< 45 KiB), gated by `pageweight.py` | Done 2026-12-21 (`pageweight.py --max-article-gzip-kb 45 --max-jsonld-blocks 1`) |
| P1.25 Provenance of the deployed tree (WP-S6.4) | Kept | Done | `public/build-manifest.json` added to `attest-build-provenance`, stamped in `status.json`, checked by `verify_deploy.py --attestation` | Done 2026-12-21 (`.github/workflows/ci.yml`) |
| P1.26 Navigation tree test (WP-P2) | Kept | Blocked | First-click test of top navigation with five target human readers | Five reader sessions recorded in `docs/audits/` with >= 80 % per label |
| P1.27 Screen-reader pass and manual WCAG criteria (WP-P3) | Kept | Blocked | Human NVDA + Firefox and VoiceOver + Safari pass over interactive widgets and forms | Dated screen-reader record committed in `docs/audits/` |
| P1.28 A second maintainer (WP-S8.7) | Kept | Partial | `MAINTAINERS.md` and `.github/CODEOWNERS` committed; second human reviewer recruitment open | Two maintainers listed and `required_approving_review_count >= 1` |
| P1.29 Localised static slugs for seven locales (WP-S1.5) | Cut | Dropped | Frozen by `ADR-0015` URL freeze (D18) and retirement of the seven locales in `v0.0.84` | Not applicable (`ADR-0015`) |
| P1.30 One article entity per page, linked to its original (WP-I7) | Kept | Done | Single `BlogPosting` with `translationOfWork` and `workTranslation` | Done 2026-12-18 (`v0.0.85`, `validate_jsonld.py`) |
| P1.31 Medium canonical audit (WP-I8) | Modified | Partial | 87 of 89 stories confirmed on 2026-12-10 and one of the six added since; 95 recorded today | The remaining 7 stories are checked in a browser and 95 of 95 is logged |
| P1.32 CI under 25 minutes on `main` | Modified | Partial | Lighthouse and visual regression split into three parallel parts each (D29) | Ten `main` runs in a row finish in under 25 minutes |
| P1.33 Refuse Medium drafts in the syndication record | Added | Done | `record` looks for the story in its publication's feed and refuses it if absent or unreadable | Done 2026-12-28 (`v0.0.92`, `tests/unit/test_medium_syndicate.py`) |
| P1.34 Drift check waits for a running deploy | Added | Done | A missing homepage article counts as drift only when the run on `main` has finished | Done 2026-12-28 (`v0.0.92`, #630 closed) |
| P1.35 Roll the footer year to 2027 | Added | Next | Run `scripts/dev/roll_footer_year.py` on 2027-01-01 | Every live page shows 2027 in its copyright line |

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
| P2.11 The scorecard as a specification (WP-S8.3) | Modified | Done | `spec/qsbs-1.0.md` (targeting FINOS per `D10 = A`), `spec/qsbs-1.0.schema.json`, and `/spec/qsbs-1.0/` with `scoring.js` parity | Done 2026-12-21 (`build_qsbs_spec.py`, `test_qsbs_spec.py`); submission is P2.18 |
| P2.12 Corrections log and trust footer (WP-S8.4) | Kept | Done | `_data/corrections.yml` rendered at `/editorial/#corrections` + localised `.ap-trust-footer` | Done 2026-12-21 (`corrections_and_trust.py`) |
| P2.13 An artefact per claim (WP-S8.5) | Kept | Done | `_data/proof/snapshots/` manifest and 10 per-index dataset provenance records validated against `_data/datasets.json` | Done 2026-12-21 (`test_verified_numbers.py`) |
| P2.14 Research series and expert block (WP-G5) | Kept | Done | Three quarterly `/series/` hubs and `/media-kit/` preserving frozen article URLs (`ADR-0015`) | Done 2026-12-21 (`build_research_series.py`) |
| P2.15 KyberLib technical note (WP-S8.6) | Kept | Open | Owner-authored short technical note on KyberLib ACVP and KyberSlash mitigations submitted to NIST PQC forum and arXiv | Note submitted and listed on `/research/` with external identifier |
| P2.16 Distribution and the AI prompt panel (WP-G8) | Modified | Partial | 20 prompts registered on 2026-12-17 and shown on `/trust/`; no answer recorded | Three monthly runs recorded, the first by 2027-01-26 |
| P2.17 Home to seven sections (WP-C1) | Kept | Done | Home `<main>` capped at <= 7 `<section>` elements with "Get in touch" primary CTA (`D16`), synced across site and `ssg-themes` `themes/academic` | Done 2026-12-21 (`tests/unit/test_home_sections_cap.py`) |
| P2.18 Submit QSBS v1.0 to FINOS | Added | Open | The package is written in `spec/finos-qsbs-submission.md`; the owner sends it | The submission is public and linked from `/spec/qsbs-1.0/` |

### Item Detail

#### P0.1. Restore a Valid Certificate on the Apex and Watch It (WP-E0)

- **Problem:** F45, F46, F61. The edge certificate is valid to 2027-02-22 and watched daily. GitHub Pages, which stays the origin of two archived project sites under this domain (D31), has no certificate and does not enforce HTTPS; readers reach both through Cloudflare's certificate.
- **Change:** Under D30 option B, `project-sites.yml` deploys each project's own build to its own Worker, in batches from `workers/project-sites.json`, and only once every file matches the live site. The Worker keeps its Pages fallback for the two archived projects (D31).
- **Files:** `.github/workflows/project-sites.yml`, `workers/project-site.js`, `workers/project-sites.json`, `scripts/build/project_sites.py`, `workers/edge-routes.js`, `docs/WEBSITE-RUNBOOK.md`, GitHub Pages settings.
- **Interface:** Every project URL keeps answering 200 or one 301.
- **Test first:** Count the project URLs whose response carries `x-github-request-id`: 98 today.
- **Done when:** That count is 2, the archived projects of D31, and every project URL that works today still works.
- **Gate:** `.github/workflows/cert-expiry.yml`, `tests/unit/test_project_sites.py` and the Worker route tests.
- **Breaking:** None for readers if every project URL keeps working.
- **Rollback:** Per project, delete its Worker and Pages answers again; after the switch-off, turn Pages back on and restore the fallback route.
- **Effort:** L (98 repositories) · **Depends on:** D30 · **Owner:** Sebastien Rousseau

#### P0.3. Start the Weekly Search Console Report (WP-N3)

- **Problem:** F2, F59. The 2026-12-28 run failed after building its search rows, so no CSV was kept for that week.
- **Change:** The option error is fixed. Confirm the next scheduled run, and check that its events section has data: the step now turns a failed query into a warning, so a green run alone does not prove it.
- **Files:** `.github/workflows/search-weekly.yml`, `scripts/seo_and_audit/events_report.py`.
- **Interface:** None.
- **Test first:** `tests/unit/test_events_report.py`; the failed run 52247637540 is the reproducer.
- **Done when:** The 2027-01-04 run is green and its artifact holds `search-weekly.csv` and `events-28d.md`.
- **Gate:** `search-weekly.yml` with `alarm:search-drop`.
- **Breaking:** None.
- **Rollback:** Not needed.
- **Effort:** S (a check on 2027-01-04) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P0.8. English Content Audit (WP-A1)

- **Problem:** F1, F25, F60. Every article was kept without comparing it to its traffic before the September drop, and the 28 December article has no entry.
- **Change:** Fetch the pages report for 2026-06-01 to 2026-09-10 and for the last 28 days from the Search Console API with the service account the weekly report already uses, rerun the audit, then review each article again: keep, refresh, merge or `noindex`. Running it in CI needs a workflow change; the owner can instead export two CSV files by hand.
- **Files:** `scripts/editorial/content_audit.py`, `scripts/seo_and_audit/search_weekly.py`, `_data/editorial/audit-2026-12.yml`.
- **Interface:** `python3 scripts/editorial/content_audit.py --before-csv before.csv --recent-csv recent.csv`
- **Test first:** A check that fails while any `impressions_before` is `null` or a dated English article has no entry; it fails today.
- **Done when:** All English articles have an entry with both figures and a decision, and eight weekly reports follow.
- **Gate:** `tests/validation/test_editorial_audit_sitemap.py`.
- **Breaking:** Articles set to `noindex` leave the sitemap; their URLs stay (ADR-0015).
- **Rollback:** Set `decision: keep`.
- **Effort:** M (1 d, plus the owner's review) · **Depends on:** D2, P0.3 · **Owner:** Sebastien Rousseau

#### P0.15. Staged Index Reset and Graduation (WP-I6)

- **Problem:** F1, F51. Re-indexing unreviewed locales prematurely risks repeating scaled-content demotion.
- **Change:** Hold `_data/seo/locale-indexing.json` at `["en", "fr"]` (with `de`, `es`, `ja` `noindex` and 30 retired locales `410 Gone`) for a 60-day observation window (2026-12-17 to 2027-02-15) via `search-weekly.yml` before graduating any additional human-reviewed locale (D6, D28).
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

- **Problem:** F37. Some settings can only be checked in the owner's Cloudflare, registrar and Ahrefs accounts.
- **Change:** Check and date the open boxes in section 2 of the runbook: redirect-only hostnames, registrar lock and auto-renew, no old Page Rules, the rate limit and its log, and URL Normalization with Browser Integrity Check and Security Level. Log the Ahrefs crawl that was queued for 2026-12-28.
- **Files:** `docs/WEBSITE-RUNBOOK.md`, `docs/seo-runbook.md`.
- **Interface:** None (external consoles).
- **Test first:** The runbook shows five unticked boxes in section 2 today.
- **Done when:** Each box carries a date, and the redirect and 404 counts in Search Console fall from 3,506 and 619 (2026-12-23).
- **Gate:** Weekly `search-weekly.yml` report.
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (0.5 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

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

- **Problem:** F55. Medium answers scripts with 403, so canonical links can only be read in a signed-in browser. 7 of 95 stories are unconfirmed: two on `generativeai.pub` and five added since 2026-12-10.
- **Change:** Open each story's settings, read its canonical link and log the result.
- **Files:** `_data/medium/publications.json`, `docs/seo-runbook.md`.
- **Interface:** `python3 scripts/editorial/medium_canonicals.py --format table`
- **Test first:** `tests/unit/test_medium_canonicals.py` covers the list; the check itself is manual.
- **Done when:** 95 of 95 stories are logged as pointing to `sebastienrousseau.com`.
- **Gate:** Runbook step for each new story.
- **Breaking:** None.
- **Rollback:** Not applicable.
- **Effort:** S (0.1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P1.32. CI Under 25 Minutes on `main`

- **Problem:** F58. The build takes about 12 minutes; then Lighthouse and visual regression each take about 8 minutes side by side before the Worker deploys.
- **Change:** Merged with `v0.0.93`: both are split into three parallel parts, keeping every page, run and threshold. Splitting one alone saves nothing, because the other still sets the pace.
- **Files:** `.github/workflows/ci.yml`, `scripts/seo_and_audit/lighthouse_shard.py`, `tests/unit/test_ci_shards.py`.
- **Interface:** Two jobs become matrix jobs; the two required check names still report, and fail when a part does not pass.
- **Test first:** `scripts/seo_and_audit/check_ci_duration.py` over the last ten runs: five are over budget today.
- **Done when:** Ten `main` runs in a row finish in under 25 minutes.
- **Gate:** `alarm:ci-duration` in `deploy-drift.yml`.
- **Breaking:** None; the required check names are unchanged.
- **Rollback:** Revert the workflow commit.
- **Effort:** M (1 d) · **Depends on:** D29 · **Owner:** Sebastien Rousseau

#### P1.35. Roll the Footer Year to 2027

- **Problem:** The copyright line reads 2026 in five languages and nothing changes it on a schedule.
- **Change:** Run the prepared script on 2027-01-01, rebuild and release.
- **Files:** `scripts/dev/roll_footer_year.py`, `_posts/`, `_data/i18n/`.
- **Interface:** None.
- **Test first:** `tests/unit/test_roll_footer_year.py`.
- **Done when:** No live page shows `2026 Sebastien Rousseau` in its copyright line.
- **Gate:** None; it is a yearly task.
- **Breaking:** None.
- **Rollback:** Revert the commit.
- **Effort:** S (0.1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P2.3. Run It Anywhere: Docker and Codespaces (WP-WS5)

- **Problem:** F33. The `iso20022-mcp` repository (latest release `v0.0.18`, 2026-10-25) has no `Dockerfile`, `.devcontainer/`, or published `ghcr.io` image, and hub rules forbid linking unpublished artefacts.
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

- **Problem:** The panel has 20 prompts and no answers, so nobody knows how often AI search names the site. A test also fails the build once the newest entry is more than 40 days old, which happens on 2027-01-27.
- **Change:** Run the 20 prompts each month in ChatGPT, Claude, Perplexity, Gemini, Copilot and Google AI Overviews, and record whether the site is named, linked and described correctly.
- **Files:** `_data/proof/ai-panel.csv`, `docs/seo-runbook.md`.
- **Interface:** `_data/proof/ai-panel.csv`.
- **Test first:** `tests/validation/test_verified_numbers.py` checks the file and its age.
- **Done when:** Three monthly runs are recorded and shown on `/trust/`.
- **Gate:** `tests/validation/test_verified_numbers.py`.
- **Breaking:** None.
- **Rollback:** Not applicable. Do not raise the 40-day limit to get past it.
- **Effort:** S (0.5 d a month) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### P2.18. Submit QSBS v1.0 to FINOS

- **Problem:** D10 chose FINOS, and the specification is published, but nobody outside has been asked to review it.
- **Change:** Send the prepared proposal to the FINOS working group and link the public thread.
- **Files:** `spec/finos-qsbs-submission.md`, `spec/qsbs-1.0.md`.
- **Interface:** A link on `/spec/qsbs-1.0/`.
- **Test first:** Not applicable (external submission).
- **Done when:** The submission is public and linked.
- **Gate:** External link audit.
- **Breaking:** None.
- **Rollback:** Withdraw the proposal.
- **Effort:** S (0.25 d) · **Depends on:** D10 · **Owner:** Sebastien Rousseau

### Release Map

| Release | Phase | Items | Breaking | Categories Lifted | Target |
| --- | --- | --- | --- | --- | --- |
| `v0.0.75` to `v0.0.85` (shipped) | P0, P1 | P0.2, P0.4, P0.6, P0.7, P0.10, P0.11, P1.1, P1.5, P1.6, P1.8, P1.9, P1.18, P1.23, P1.30 | 30 retired locales answer `410 Gone` (`ADR-0015`) | C4, C6, C7, C11, C12, C13 | Shipped 2026-12-02 to 2026-12-18 |
| `v0.0.86` to `v0.0.89` (shipped) | P0, P1, P2 | P0.5, P0.8, P0.9, P0.12, P0.13, P0.14, P1.2, P1.3, P1.4, P1.7, P1.11, P1.12, P1.13, P1.14, P1.15, P1.16, P1.17, P1.19, P1.20, P1.24, P1.25, P1.28, P1.31, P2.1, P2.2, P2.4, P2.6, P2.7, P2.8, P2.9, P2.10, P2.11, P2.12, P2.13, P2.14, P2.16, P2.17 | No (`script-src` drops `'unsafe-inline'`, proven safe by `test_no_inline_js.py`) | C1, C2, C3, C4, C6, C7, C8, C9, C11, C12, C13, C14 | Shipped 2026-12-21 to 2026-12-28 |
| `v0.0.90` to `v0.0.92` (shipped) | P1 | 60-character titles, translation-error template, paired CTA gate, the 28 December article, P1.33, P1.34 and a faster unit-test step | No | C6, C8, C11, C12, C13 | Shipped 2026-12-28 |
| `v0.0.93` (merged, untagged) | P0, P1 | P1.32, first three sites of P0.1 | No | C13, C14 | Merged 2026-12-29 |
| `v0.0.94` to `v0.0.96` (merged, untagged) | P0 | P0.1, 93 more sites | None: every project URL answers | C6, C7 | Merged 2026-12-29 |
| `v0.0.97` and after | P0, P1 | P1.35, P0.8, P0.3 | None if every project URL keeps working | C6, C7, C11, C13, C14 | 2027-01 |
| Owner operations, no release | P0, P1, P2 | P0.15, P1.10, P1.21, P1.26, P1.27, P1.28, P1.31, P2.15, P2.16, P2.18 | No | C7, C8, C10, C12, C14 | 2027-01 to 2027-03 |
| Waiting on other repositories | P1, P2 | P1.22 (`ssg`), P2.3 (`iso20022-mcp`) | No | C3, C12 | With those releases |

**This week:** roll the footer to 2027 (P1.35), and load the pre-drop search figures (P0.8). Check the weekly report on 2027-01-04 (P0.3).

## 8. Risks and Trade-offs

| Risk or Trade-off | Likelihood | Impact | Mitigation | Trigger to Act |
| --- | --- | --- | --- | --- |
| Google search recovery lags until the next core update | High | High | Keep index strictly limited to `en` + human-reviewed `fr` (`ADR-0015`), complete GSC CSV audit (P0.8), monitor weekly via `search-weekly.yml` | No English impression uptrend after first core update post-audit |
| Dropping `'unsafe-inline'` from `script-src` blocks a future inline script | Low | Medium | `tests/validation/test_no_inline_js.py` rejects inline executable JS at build time before deploy; `wrangler rollback` documented in `incident-response.md` | Any CSP violation in browser smoke or `verify_deploy.py` |
| Daily publishing re-introduces topic overlap | Medium | Medium | `scripts/editorial/check_cadence.py` requires `canonical: true` or `displaces:` on every draft and post from 2026-12-21 onward | `check_cadence.py` failure in CI Static analysis |
| Upstream `ssg` bump alters HTML/CSS structure | Low | Medium | Exact `SSG_VERSION: "0.0.77"` pin across CI, `Makefile`, and `mise.toml` (`test_ssg_pin_single_source.py`) | `ssg-version-check.yml` opens bump issue |
| Solo maintainer availability bottlenecks PR review | Medium | Medium | Small atomic releases, 100 % automated coverage gates, and `MAINTAINERS.md` / `CODEOWNERS` ready for second reviewer (P1.28) | 30 days without a release |
| The AI panel test turns every build red from 2027-01-27 | High | Medium | Run the first panel in January (P2.16); do not raise the limit | No new entry by 2027-01-20 |
| CI passes 25 minutes again on a slow runner | Medium | Low | The two 8-minute jobs run in parallel parts (P1.32) | `alarm:ci-duration` opens an issue |

## 9. Not to Build

- **Cut** `pain.001` browser Playground (P2.5, `D9 = B`): deferred until 28 days of Tool Schema Explorer and Compliance Pack hub usage justify the bundle and maintenance cost.
- **Cut** Localised static slugs for retired locales (P1.29): frozen by `ADR-0015` and mooted by the 30-locale retirement (`410 Gone`) in `v0.0.84`.
- **Cut** Third-party language-detection dependencies (`fasttext`, `lingua-py`): prohibited by the zero-new-dependency policy (`~/Code/AGENTS.md` section 11); `check_language_purity.py` uses the built English site as an exact reference with stdlib `HTMLParser`.
- **Cut** External PDF or image libraries (`reportlab`, `Pillow`, `cairosvg`) for Compliance Pack PDFs and 1200x630 PNG OG cards: implemented deterministically in 100 % Python stdlib (`build_compliance_pack.py` and `og_cards.py`).
- **Cut** CBPR+ November 2026 countdown widget (F44): deadline passed on 2026-11-14; replaced by the PQC regulatory key-dates table.
- **Cut** `ai-plugin.json`, client testimonials (D16), Google Search Console Removals tool usage for retired locales, and git history rewriting.

**Unchanged and still out of scope:** `ssg` compiler internals (governed by the `ssg` Implementation Plan) and `iso20022-mcp` Python package internals (governed by the `iso20022-mcp` repository).

## 10. Definition of Done

The plan is complete when:

- every Engineering Scorecard and Repository Standard category meets its 10/10 bar on `main`;
- every automated bar's gate runs as a required status check in CI;
- the last two releases hold every gated threshold with zero waivers or allowlist additions;
- every quantitative claim in `README.md`, `docs/`, and `/trust/` resolves to `project-docs/facts.json`, `public/build-manifest.json`, or `/data/metrics-sources.json`;
- the non-code ceilings in section 5 are either lifted (second maintainer, human accessibility/usability records, search traffic recovery) or explicitly recorded with current dates.

## 11. Method and Evidence

**Read:** `docs/IMPLEMENTATION-PLAN.md` (plan 8) and the plan 4 artifact; `docs/WEBSITE-RUNBOOK.md`, `docs/seo-runbook.md`, `MAINTAINERS.md`, `spec/finos-qsbs-submission.md`, `_data/editorial/audit-2026-12.yml`, `_data/proof/`, `.github/workflows/search-weekly.yml`, and the logs of the runs named below, at `0f5ed26f18` on 2026-12-28. **Not done:** Done items were not each re-tested, only the live checks listed here; no owner console was opened; competitors and outside regulatory dates were not re-checked; the 28-day search figures are a week old because the 2026-12-28 run kept no file.

| Command | Result | Date |
| --- | --- | --- |
| `gh api .../{dependabot,code-scanning,secret-scanning}/alerts?state=open`, `gh issue list`, `gh pr list` | 0 in each | 2026-12-28 |
| `gh api .../actions/workflows/ci.yml/runs?branch=main&event=push&per_page=10` | 22.7, 25.1, 26.2, 22.5, 38.1, 27.1, 19.5, 23.0, 31.8 and 19.1 min, newest first | 2026-12-28 |
| `pytest tests/unit/ --cov=scripts` in three parts, coverage combined | 22,881 passed, 5 skipped; 100 % of 22,930 statements | 2026-12-28 |
| `gh run download 50751005387 -n search-weekly` | English 327 impressions, 1 click, position 24.13; French 9 and 0 | 2026-12-28 |
| `check_live_content.py`, `check_ci_duration.py` | Live content current; latest run within budget | 2026-12-28 |
| `ssg --version` and `shasum -a 256 assets/css/skeletonic-core.min.css` | `ssg 0.0.77`; Skeletonic Core matches `skeletonic-stylus v0.0.17` release (`cab5b7bd...`) | 2026-12-28 |
| `ruff check scripts/ tests/`, `bash scripts/typecheck.sh`, `bash scripts/dev/check-complexity.sh` | Ruff check/format clean; Radon complexity allowlist empty (0 functions >= C); strict `mypy` clean | 2026-12-28 |
| `node --test --experimental-test-coverage` across `workers/*.js` and `assets/js/mcp-explorer/mcp-explorer-core.js` | 100.00 % line, 100.00 % branch, 100.00 % function coverage across all Worker and JS core suites | 2026-12-28 |
| `python3 scripts/dev/check_plan.py docs/IMPLEMENTATION-PLAN.md` | `follows the template` (exit 0) | 2026-12-28 |

## 12. Family Members

| Repository | Role | Latest Release | Plan Coverage |
| --- | --- | --- | --- |
| `sebastienrousseau/sebastienrousseau.github.io` | Lead (static research platform, Cloudflare Workers in `workers/`, and ISO 20022 MCP Suite product surfaces) | `v0.0.92` (2026-12-28) | This plan |

Related repositories outside this plan's release cadence: `sebastienrousseau/static-site-generator` (`ssg 0.0.77`, governed by the `ssg` Implementation Plan), `sebastienrousseau/skeletonic-stylus` (`v0.0.17`), `sebastienrousseau/ssg-themes.github.io` (`ADR-0014`), and `sebastienrousseau/iso20022-mcp` (blocks P2.3 container strip).

## 13. Sources

Repository facts read on 2026-12-28 at `0f5ed26f18` (`v0.0.92`).

- **Verified** Plan 4 canonical Claude artifact, [https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais](https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais) (read 2026-12-28; replaced by plans 9 and 10 the same day).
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
| 9 | 2026-12-28 | Re-measured at `0f5ed26f18` (`v0.0.92`): added F56 to F60, D29, D30, P1.32 to P1.35 and P2.18; reopened P0.3; corrected the P0.8 claim and the item counts; Engineering lowered from 8.8 to 8.4 on live evidence, Repository Standard unchanged at 9.0; artifact brought from plan 4 to plan 9 |
| 10 | 2026-12-28 | D29 decided and P1.32 built on `feat/v0.0.93`; F61 corrects D30 and P0.1, which had named two project sites on GitHub Pages where there are 98; scores unchanged; the owner then chose D30 option B, built on the same branch |
| 11 | 2026-12-29 | First three project sites moved and checked live (P0.1); 93 more listed on `feat/v0.0.94`, two of them published from release tags. The move also repairs them: the site's policy blocked MkDocs search and the Pumkin Raid game, and each page may now run the scripts of its own build. `generator-avionic` and `mini-functions` stay on GitHub Pages: both repositories are archived, so they cannot build; scores unchanged |
| 12 | 2026-12-29 | 96 of 98 project sites live on Cloudflare (P0.1), in `v0.0.94` to `v0.0.96`. The first pass moved only 10 of 93: a new Cloudflare address answers 404 in places for a minute or two, so the check now retries. `libmake` and `nalufx` needed the Worker to accept `%21` for `!`; Pumkin Raid's 45 MiB file is sent compressed. A dead search button was removed from 38 config sites; scores unchanged |
| 13 | 2026-12-29 | The owner decided that `mini-functions` and `generator-avionic` stay archived on GitHub Pages (D31), which closes P0.1 with 96 of 98 sites moved; 52 of 68 items closed; scores unchanged |
