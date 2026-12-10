<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# sebastienrousseau.com Implementation Plan

`sebastienrousseau/sebastienrousseau.github.io` at `f600495`, latest tag v0.0.75, v0.0.79 merged, as of 2026-12-10, plan 4.

| Status | Scope | Owner | Next review |
|----|----|----|----|
| Accepted | The site repository, its Cloudflare Worker (`workers/`), the site theme in ssg-themes (`themes/sebastienrousseau`) and the ISO 20022 MCP Suite product pages on the site. The ssg compiler is governed by its own plan. | Sebastien Rousseau | 2027-01-07, or when D28 is decided if sooner |

This file is the one plan for this repository (WP-D1). Its rendered copy with the same content is kept at <https://claude.ai/artifact/YFrCa2ME1v7A5boyrs5ais>; when they differ, this file wins.

## 1. Status

### Status on 2026-12-10

**Google still holds the site down, and the plan now works on what the index contains, not only on what is published.** Search Console shows 17 clicks and 5.5k impressions from 2026-09-11 to 12-08, against 191 clicks and 21.9k impressions in the four weeks before. From 11-01 to 12-08 it is 9 clicks and 763 impressions at an average position of 15. Indexing 12 more locales on 2026-11-25 brought no recovery. A live audit today (section 5) found three problems. The sitemap Google reads is 93 % machine translation (2,832 of 3,031 URLs). Every indexed locale home carries 20 to 21 untranslated English fragments. 49 French tag pages escape the thin-listing `noindex` that ADR-0015 applies in English (F47 to F55).

The owner proposed keeping every translation published but indexing translated pages one at a time, only once a person has reviewed them. I checked that proposal claim by claim (section 5). Its structure holds, so it becomes decision D28 and milestone M5. Three of its explanations did not hold: what causes the "Alternate page" exclusions, crawl budget, and the figures it said differ between the English and French homes. The language-detection libraries it names would be new dependencies (section 13). Hygiene is clear, and PR \#588 (v0.0.80) is the one open PR.

| Measure | Value | How it was measured |
|----|----|----|
| Search performance | 191 clicks, 21.9k impressions (2026-08-14 to 09-10); 17 clicks, 5.5k impressions (09-11 to 12-08); 9 clicks, 763 impressions, average position 15 (11-01 to 12-08) | Search Console Performance, web search, read in the owner's session on 2026-12-10 |
| Indexing | 4.49k indexed, 11k not indexed: 3,758 page with redirect, 2,882 excluded by `noindex`, 1,474 alternate page with proper canonical, 1,443 crawled not indexed, 679 server error (5xx, validation started 2026-11-23), 216 not found (404, validation failed), 98 Google chose a different canonical | Search Console Page indexing, data of 2026-12-07 |
| Manual actions and security issues | None | Search Console, 2026-12-10 |
| Sitemap | 3,031 URLs: 199 English; 2,832 in 12 locales (1,668 articles, 1,164 other pages, of which 49 are French tag pages) | `curl /sitemap.xml`, parsed 2026-12-10; Search Console Sitemaps: read 2026-12-07, success, 3,018 discovered |
| Top English page before the drop | `/2026-05-12-iso-20022-pacs008-structured-address-deadline/` is indexed, Google's canonical matches the site's, last crawl 2026-11-28; Googlebot gets 200 with no `noindex` | URL Inspection; `curl -A Googlebot`, 2026-12-10 |
| Search Console weekly report | Still skipped on 2026-12-07: "GSC_SERVICE_ACCOUNT_JSON is not set" | `gh run view --log` of `search-weekly.yml` |
| Releases | Latest tag v0.0.75 (2026-12-02); v0.0.76 to v0.0.79 merged without a tag; v0.0.80 open as \#588 | `gh release list -L 3`; `git log origin/main` |
| HEAD of `main` | `f600495`, 2026-12-10 (PR \#587, v0.0.79) | `git log -1 origin/main` |
| Open alerts and work | 0 Dependabot alerts, 0 open issues, 1 open PR (\#588) | `gh api .../dependabot/alerts?state=open`; `gh issue list`; `gh pr list`, 2026-12-10 |
| CI on `main` | Green; on the \#587 push the Build job took 48 min and the run 57 min, after the unit suite went to one run (`2cb3a27`) | `gh run view` |

| Milestone or work item | State | Evidence | What is left |
|----|----|----|----|
| WP-S2.1: one unit pytest run per push | **DONE** | `2cb3a27f66` in \#587; coverage gates passed on the single run | Nothing |
| WP-S3.1: Worker deployed from CI | **PARTIAL** | `6e51454915` serves pages from a site Worker; the "Deploy the site Worker" job passed on `main` (run 48599730187) | Done-when not re-checked against live headers |
| WP-S3.4, WP-S3.5: Dependabot and audit for every lock | **PARTIAL** | `b960608747` and `25443f55d9` on `main` | Done-when not re-checked |
| WP-R1: a release per merged label | **PARTIAL** | Tags reach v0.0.75 | v0.0.76 to v0.0.79 have no tag |
| WP-N3: weekly Search Console report | **BLOCKED** | Secret still unset | The owner adds `GSC_SERVICE_ACCOUNT_JSON`; every exit gate in M5 depends on it |
| M5: search recovery | **NEXT** | D28 open; WP-I1 and WP-I5 need no decision | WP-I1 first |

**Next:** WP-I1 (it applies ADR-0015 decision 3 as written, so it needs no decision) and WP-I5. Then the owner decides D28 and adds the Search Console secret (WP-N3), because the M5 exit gates are read from that weekly report.

### Earlier status

- 2026-12-02 (plan v2): the apex served an expired certificate while its records were DNS-only, and re-proxying fixed it (WP-E0 partial); milestones renumbered to start at v0.0.75; hygiene clear after \#572.
- 2026-11-29 (plan v1): UX, conversion and design-system work shipped; Google demotion since 2026-09-11 unresolved; average 6.1 / 10 over 13 categories; next was M1, tagging the 22 merged versions and starting the Search Console report.
- 2026-11-08: all code work in the UX, CRO and WCAG plan shipped at `dc42458d` (v0.0.31 to 0.0.34); profile facts, GSC secret and native review were the open items.
- 2026-11-01: Phases 1 to 3 on `main` (#509, `25f031e`); live hub stale at the edge; average 7.8 to about 8.4 on the UX rubric.
- 2026-10-08: release PR \#492 (v1.2.1 under the old numbering) open with 13 signed commits; four production defects reproduced (cookie 500, slug 404s, stale Worker, CSP mismatch).
- 2026-08-19: examination report closed 19 of 21 findings; weighted 7.1 to 9.0 on a 13-category rubric.

## 2. Decisions

### Open

| ID | Question | Options | Recommendation | Blocks |
|----|----|----|----|----|
| D28 | How do translations get into Google's index? | A: in stages. Index English only now; every locale stays published with `noindex, follow`. Fix the English leaks and the thin hubs. After English recovers, index translated pages one at a time once a person has reviewed them, one locale at a time, French first. B: keep the 13 indexed locales, fix the leaks and the thin hubs first, and judge after the December core update. C: keep today's state | A. ADR-0015's own rule is that the newest locales go first if English does not recover, and it has not after two weeks (section 1). Indexing page by page keeps every translation for readers. A or B needs ADR-0015 amended, because it replaces decision 1 and the 2026-11-25 amendment | WP-I4, WP-I6 |
| D2 | Run the English content audit now? | A: yes, export Search Console Pages CSVs for 2026-06-01 to 09-10 and the last 28 days; B: wait for a Google core update first | A: the audit is the one recovery step that is not technical, and it needs only two CSV exports from you | WP-A1 |
| D3 | Deploy the Worker from CI? | A: `wrangler deploy` in `workers.yml` with a Workers-scoped token in a `production` environment; B: keep the dashboard paste | A: the repo then becomes the source of truth for headers; today live HSTS and code disagree | WP-S3.1, WP-S3.2, WP-S7.1 |
| D4 | Drop `'unsafe-inline'` from the header CSP? | A: yes, after a build gate proves no page has an inline executable script; B: keep it and document the reason | A, after D3: the homepage already has zero inline executable scripts | WP-S3.2 |
| D5 | Keep 13 locales indexed? (superseded by D28 once D28 is decided) | A: hold, with a dated check on 2027-01-15; B: revert to en and fr now; C: revert to en only | A, with the rule already in ADR-0015: if English impressions fall further, the newly indexed locales go first | WP-A1, WP-N5 |
| D6 | Who reviews the 12 indexed locales? (under D28 A or B, review is per page: WP-I4) | A: name a reviewer per locale; B: review fr and de only and noindex the rest on 2027-01-15; C: leave machine-drafted | B if no reviewers are found: unreviewed indexed translations are the main scaled-content risk | WP-N5 |
| D7 | What does the newsletter form do? | A: POST to Formspree tagged `newsletter` (already in `form-action`); B: a hosted list provider (needs a CSP change and privacy review); C: remove the form until a list exists | A: no new origin, and the e-mail stops travelling in a URL | WP-F7 |
| D9 | Build the ISO 20022 browser Playground (WS1)? | A: build it now (L effort); B: build the Schema Explorer and Compliance Pack first and decide the Playground on 28 days of hub event data | B: pillar 4; the simulator already covers the guided demo | WP-WS1 |
| D10 | Submit the Quantum-Safe Banking Scorecard as a specification? | A: FINOS working group; B: UK Finance; C: neither | A or B before the G7 inventory window (2027 to 2028); both need the spec first (WP-S8.3) | WP-S8.3 |
| D11 | Replace the three stale in-repo plans with `docs/IMPLEMENTATION-PLAN.md`? | A: yes, move them to `docs/audits/` with a superseded banner; B: keep them | A: one plan, one place (AGENTS.md section 13) | WP-D1 |

### Made

| ID | Decision | Date | Effect on the plan |
|----|----|----|----|
| D12 | Site generator is ssg; canonical domain is the apex `https://sebastienrousseau.com/`; host is Cloudflare in front of GitHub Pages | 2026-10-15 | IndexNow comes from Cloudflare Crawler Hints, not a build step |
| D13 | AI retrieval and training crawlers are both allowed | 2026-10-15 | `robots.txt` keeps both groups; WP-P1 checks Cloudflare bot settings do not override it |
| D14 | Former clients appear as text names under "Worked with", not logos; no disclosure constraints on case studies | 2026-10-15 | Folded into the trust and authority work (M7) |
| D15 | Profile facts: "more than 20 years" from 2000; title "Senior Product Manager, Wholesale Payments & API"; EPAA contributor; all five talks "Available to book" | 2026-11-09 | Done in `_data/profile.yml` |
| D16 | Visual direction: Inter headlines, 7 home sections, no testimonials, "Get in touch" as the one primary CTA, hero option A | 2026-11-08 | WP-C1 (home has 9 sections live) |
| D17 | Locales: en plus 10 (2026-11-03); en only (2026-11-21); en and fr (2026-11-22); en plus 12 by a 10-click threshold (2026-11-25) | 2026-11-25 | ADR-0015 is the record; D5 sets the next check |
| D18 | Published URLs are frozen; changing one needs ADR-0015 amended first | 2026-11-21 | Drops localised static slugs for the seven remaining locales (S1.5) and any dated-URL migration (ADR-0013) |
| D19 | Every locale stays in the language switcher (ADR-0015 decision 1), replacing the Plan v4 idea of a "More languages" page | 2026-11-21 | No switcher rework in this plan |
| D20 | ssg moves by exact pin, every reference in one change | 2026-11-18 | Done; `ssg-version-check.yml` opens the bump issue |
| D21 | Theme is the source of layouts (ADR-0014) | 2026-10-08 | `gen_layouts.py` retired from `/publish-today` |
| D23 | Apex and `www` records served DNS-only from Cloudflare, so GitHub Pages answered directly (owner's choice, confirmed in session); by 16:38 UTC the records were proxied again | 2026-12-02 | While DNS-only, GitHub Pages needed a valid certificate (WP-E0) and the Worker was out of the path (F46); D22 records which state is meant to last |
| D24 | D1: keep publishing one article a day (option A) | 2026-12-02 | WP-A2 keeps the daily cadence and adds the consolidation rule only; F24 stays open as a risk (section 12) |
| D25 | D8: every merged PR keeps its version label, and every label gets its own signed tag and release (option A) | 2026-12-02 | WP-R1 backfills v0.0.45 to v0.0.74 one release each and makes `check_releases.py` fail on a merged label without a release; milestones are no longer tied to a version number, they ship in whichever release carries them |
| D26 | D22: stay proxied through Cloudflare; the Worker stays (option A) | 2026-12-02 | M2 proceeds as planned; WP-E0 keeps a served-certificate check and still needs a working origin certificate as a fallback |
| D27 | `cloudflare/wrangler-action` (pinned by commit, v4.1.3) is approved as a CI dependency, for the `site-worker` deploy job only (owner approval in session, per ~/Code/AGENTS.md section 11) | 2026-12-03 | The job stays skipped until the `CLOUDFLARE_API_TOKEN` secret is set; any other use needs its own approval |

## 3. Summary

- **What:** a multilingual research and publishing site that is the authority and lead-generation asset for payments, post-quantum and AI advisory work and for the ISO 20022 MCP Suite. It is well engineered (19 required checks, AAA pa11y gate, reproducible build) but Google demoted it on 2026-09-11 and the edge it serves through is deployed by hand.
- **Where it stands:** 6.1 / 10 across 13 scored categories against a target of 10, held back most by releases (4), operations and observability (4), and SEO and AI search, conversion and content authority (5 each).
- **What changes:** measurement first (Search Console report, build manifest, field vitals), edge fidelity (Worker from CI, slug-aware redirects, hash-only CSP), then content consolidation and a sustainable cadence, which is the step that can move rankings.
- **Why now:** English impressions are about 5 % of their July to September level; every week of daily publishing into a demoted site adds pages that may be judged at scale. The PQC calendar (G7 inventory 2027 to 2028, FINMA mid-2027) is the next demand window.
- **Cost:** eight milestones, v0.0.75 to v0.0.82, about 70 engineer-days of agent-implementable work plus owner actions (two CSV exports, one secret, console clicks, reviewers, two people tests).

## 4. Commercial lens

| Pillar | Answer |
|----|----|
| What | The site turns open-source payments and PQC work into inbound demand: readers find research and tools, then book an architecture review, a board briefing or a talk, or adopt the ISO 20022 MCP Suite. The open part is everything published (CC BY 4.0 content, the libraries, the datasets); paid work begins at advisory engagements and briefings. A Compliance Pack and Schema Explorer stay free as lead magnets. |
| Why us | More than 20 years in payments and digital technology, leading wholesale payments API products at HSBC (`_data/profile.yml`); 199 published packages and 54M+ downloads (profile.json, 2026-11-24, **READ**); KyberLib FIPS 203 with ACVP 180 of 180 (**CLAIMED** in the 2026-10-08 plan); EPAA working-group contributor; signed releases and Sigstore bundles per article, which commentators such as Finextra and Celent do not publish. |
| Why now | Google demotion since 2026-09-11 with no recovery by 2026-11-25 (ADR-0015); CBPR+ stopped accepting unstructured addresses on 2026-11-14, so the next window is PQC: the G7 Cyber Expert Group roadmap puts inventory in 2027 to 2028, FINMA wants board-approved PQC strategies by mid-2027 and SwiftNet 8.0 is expected PQC-enabled by 2027 (**CLAIMED**, sources in the 2026-10-08 audit). The European Accessibility Act has applied since 2025-06-28. |
| Why this investment | A site nobody finds generates no leads, so restoring discovery and measuring it beats new features. This plan defers the Playground (D9), new locales, the Fediverse inbox and further CI gates until search and conversion are measured, and halves CI before adding anything that costs build time. |
| Expected returns | Measured monthly: English impressions back to the July to September run rate (26,106 per 72 days), contact submissions with `topic=iso20022-mcp` or a briefing topic, newsletter sign-ups, and an AI prompt-panel mention rate of at least 50 % within six months (target proposed 2026-10-15, reset once WP-N3 records a baseline). |

**Not in scope commercially:** analytics or session recording that sets cookies or identifies readers (the privacy page promises none), paid links or link schemes, gating the libraries or datasets, selling reader data, and self-promotional Wikipedia content.

## 5. Method and evidence

- **Read:** all eight source artifacts (section 15) in full; at `f1c52ed` on 2026-11-29: `README.md`, `CHANGELOG.md` (Unreleased, 0.0.44, 0.0.43, 0.0.40), ADR-0015, `_data/profile.yml`, `_data/seo/locale-indexing.json`, `workers/wrangler.toml`, `workers/lang-router.js`, `.github/workflows/{ci,workers,search-weekly}.yml`, `.github/dependabot.yml`, `lighthouserc.json`, `mise.toml`, `pyproject.toml`, `CITATION.cff`, `docs/architecture.md`, the three plans in `docs/`; the ISO 20022 MCP repository root and `server.json`.
- **Run:** the commands below against GitHub, the live site and the MCP registry.

| Command | Result | Date |
|----|----|----|
| `gh release list -R sebastienrousseau/sebastienrousseau.github.io -L 6`; `gh api repos/.../tags` | Latest v0.0.44 (2026-11-21); no tag after it | 2026-11-29 |
| `gh pr list --state merged -L 25` | \#538 to \#562 merged 2026-11-21 to 11-29, titled v0.0.44 to v0.0.66 | 2026-11-29 |
| `gh api .../dependabot/alerts?state=open` (and code-scanning, secret-scanning) | 0, 0, 0 | 2026-11-29 |
| `gh api repos/.../branches/main/protection` | 19 required checks, signatures required, admins enforced, 0 approvals | 2026-11-29 |
| `gh run view` (last green `ci.yml` on `main`) | 2 h 05 min; Build 90 min; pa11y shards 26 min; reproducible job 25 min | 2026-11-29 |
| `gh run view --log` (`search-weekly.yml`, 2026-11-23) | "Search Console report skipped: GSC_SERVICE_ACCOUNT_JSON is not set" | 2026-11-29 |
| `curl https://api.securityscorecards.dev/projects/github.com/sebastienrousseau/sebastienrousseau.github.io` | 8.2 | 2026-11-29 |
| `curl -D - https://sebastienrousseau.com/` | 200 in 0.20 s, `cf-cache-status: HIT`; HSTS `max-age=31536000`; CSP `script-src 'self' 'unsafe-inline' ...` | 2026-11-29 |
| `curl -H 'Cookie: pref-lang=fr' https://sebastienrousseau.com/about/` | 302 to `/fr/about/`, which answers 404 (the page is `/fr/a-propos/`) | 2026-11-29 |
| `curl .../sitemap.xml | grep -c '<loc>'` | 2,953 | 2026-11-29 |
| `curl .../build-manifest.json`; `.../about/index.md` | 404; 404 | 2026-11-29 |
| Python parse of live `/`, `/privacy/`, `/iso20022-mcp/`, `/iso20022-mcp-reference/` | Home: title 57 chars, 1 JSON-LD block, 9 sections, 0 inline executable scripts, meta keywords present, newsletter form `method="get"` to `/contact/`; hub: 15 sections, 0 "Compliance Pack", 0 "codespaces"; reference: 14 `h2`, no filter | 2026-11-29 |
| `curl https://registry.modelcontextprotocol.io/v0/servers?search=sebastienrousseau` | Suite servers listed under `io.github.sebastienrousseau/*` | 2026-11-29 |

- **Not done:** no local build, no `make verify`, no Lighthouse or axe run, no `quality_scorecard.py` run (it needs a fresh `public/`); no Search Console, Bing or Cloudflare dashboard access, so the console steps and Crawler Hints are unverified; the `/mcp/v1` POST probe was refused by Cloudflare (403), so the REST-not-MCP finding rests on the source.
The owner's proposal of 2026-12-10, keep every translation published and index page by page, checked claim by claim on 2026-12-10:

| Claim in the proposal | Result | Evidence | Provenance |
|----|----|----|----|
| `/fr/` mixes English into French (EPAA block with "novembre 2026", Medium cards, hero line, status strip, colour-scheme label, newsletter, footer bar) | Holds | F48; the strings are in the live `/fr/` HTML | **VERIFIED** |
| `/fr/etiquettes/` intro and pillar text are English | Holds | 56 English blocks | **VERIFIED** |
| English `alt` text on French cards | Holds | F49 | **VERIFIED** |
| `/fr/` shows 55.7M downloads and 768 stars against 56M and 772 in English | Does not hold: both pages render 56M and 772 | `grep` of both live pages | **VERIFIED** |
| English month in "Mis à jour le" | Holds | F50 | **VERIFIED** |
| The 1,474 "Alternate page" exclusions come from mixed-language pages | Does not hold: the samples are `/index.html` and `?__build=` variants | F52 | **VERIFIED** |
| About 5,890 pages indexed | Does not hold: 4.49k | Search Console | **VERIFIED** |
| Every page links all 34 locales, a crawl-budget leak | Links hold (34 locale links per page); the crawl-budget effect does not apply: Google's crawl-budget guide is for sites of 1M+ pages, or 10k+ pages that change daily | Live pages; Google crawl-budget guide | **VERIFIED** (links), **READ** (guide summary) |
| Canonical, `hreflang`, `x-default`, `og:locale`, `dir="rtl"`, `inLanguage` need fixing | Already correct: self canonicals, 14 `hreflang` links of indexed locales only plus `x-default`, none on a `noindex` locale (`/pl/` has 0), `dir="rtl"` on `/fa/`, `inLanguage` set | Live pages; `test_hreflang_reciprocity.py`, `test_sitemap_indexable.py` exist | **VERIFIED** |
| `translationOfWork` missing | Holds | F54 | **VERIFIED** |
| The Worker redirects by `Accept-Language` or GeoIP | Does not hold: `Accept-Language: fr` on `/about/` answers 200; `request.cf.country` is used only for analytics | `curl`; `workers/lang-router.js:377` | **VERIFIED** |
| `X-Robots-Tag` conflicts with the meta robots tag | Does not hold: the header is sent only on the 410 for retired `/api/pdf/` paths | `workers/edge-routes.js:204` | **VERIFIED** |
| Medium canonicals may point at Medium | Does not hold: 87 of 89 stories declare a page of this site; 2 on `generativeai.pub` not checked | F55 | **VERIFIED** (87) |
| Mixed-language pages trigger the scaled-content classifier | Plausible, not provable from outside Google | ADR-0015 Context | **INFERRED** |
| Detect English with `fasttext` or `lingua-py` | Not adopted: new dependencies; WP-I2 uses the English site as its reference | ~/Code/AGENTS.md section 11 | **READ** |

- **Provenance:** each finding carries VERIFIED, READ, CLAIMED or INFERRED.

## 6. Findings

Source IDs in brackets: VocX (UX, CRO and WCAG plan), SEO (its recovery table), RX5P (Path to 10/10), PC9X (pipeline audit), EX (examination report), MS (measured scorecard), 9bL4 (SEO and AI search plan), WS (MCP product-page plan).

| ID | Severity | Category | Finding | Evidence | Provenance | Fixed by |
|----|----|----|----|----|----|----|
| F1 | **HIGH** | C11 | Site-wide Google demotion since 2026-09-11: English impressions fell from 26,106 (07-01 to 09-10) to 1,342 (09-11 to 11-18) at the same position; no recovery reported by 2026-11-25. | ADR-0015 Context and amendments | **READ** | WP-A1 |
| F2 | **HIGH** | C13 | The Search Console weekly report has never produced data, so a further drop would again go unnoticed \[VocX N3, SEO 3.1\]. | `search-weekly.yml` logs 2026-11-09 to 12-07 (five runs): secret not set | **VERIFIED** | WP-N3 |
| F3 | **HIGH** | C7 | The edge Worker is pasted into the Cloudflare dashboard by hand, so the repo is not the source of truth for headers or routes; live HSTS is 1 year against 2 years in code \[PC9X, RX5P S3.1\]. | `workers/wrangler.toml:4`; `workers.yml` has only a `test` job; `lang-router.js:153` `max-age=63072000` against live `31536000`; four CHANGELOG entries say "live once the Worker is redeployed" | **VERIFIED** | WP-S3.1 |
| F4 | **HIGH** | C11 | The `pref-lang` cookie redirect targets unlocalised slugs, so a reader who chose a language gets a 404 on every localised static page \[PC9X, RX5P S1.4\]. | `pref-lang=fr` on `/about/` gives 302 to `/fr/about/`, 404; no `static-slugs` in `scripts/` or `workers/` | **VERIFIED** | WP-S1.4 |
| F5 | **MEDIUM** | C7 | The live header CSP keeps `'unsafe-inline'` in `script-src` and `style-src`, while README and the threat model describe a hash-strict policy \[EX F-16, PC9X\]. | Live header; `lang-router.js:122-138`; homepage has 0 inline executable scripts | **VERIFIED** | WP-S3.2 |
| F6 | **HIGH** | C4 | 30 version labels merged without a tag or release (22 on 2026-11-29): PRs \#538 to \#573 are titled v0.0.45 to v0.0.74, eight of them taking the numbers plan v1 reserved for M1 to M8, the last tag is v0.0.44, `pyproject.toml` and `CITATION.cff` say 0.0.44, and `release-drift` stays green. | `gh api .../tags`; `pyproject.toml`; release-drift run 2026-11-29 06:26 success | **VERIFIED** | WP-R1 |
| F7 | **MEDIUM** | C6 | Unit pytest runs three times per push (pre-build 100 % gate, post-build 100 % gate, whole-tree 94 % gate) \[PC9X, RX5P S2.1\]. | `ci.yml:269`, `:294`, `:318` | **VERIFIED** | WP-S2.1 |
| F8 | **MEDIUM** | C6 | The reproducible job builds the site from scratch in parallel with Build (25 min) and installs toolchains again \[RX5P S2.2\]. | Job timings 01:42:48 to 02:07:56; `cargo install wasm-pack` at `ci.yml:235` and `:573` | **VERIFIED** | WP-S2.2 |
| F9 | **MEDIUM** | C6 | pa11y sweeps every page on every push: six shards take 26 min after a 90 min build \[RX5P S2.3\]. | Shard timings 03:13 to 03:39 | **VERIFIED** | WP-S2.3 |
| F10 | **MEDIUM** | C7 | Dependabot covers only root pip and GitHub Actions; the npm CI tools, `fuzz/`, `labs/` and the Worker get no updates, which is how the Lighthouse tool rotted in October \[PC9X, RX5P S3.4\]. | `.github/dependabot.yml` has two ecosystems; on 2026-12-01 the `ws` advisory GHSA-37g9-w4hg-h9qr reached the CI tool locks with no Dependabot PR and turned `main` red until \#572 | **VERIFIED** | WP-S3.4 |
| F11 | **MEDIUM** | C7 | `pip-audit` scans `requirements.txt` (4 packages), not the dev, fuzz and Fly locks \[PC9X, RX5P S3.5\]. | Audit of 2026-10-08; not re-checked | **CLAIMED** | WP-S3.5 |
| F12 | **LOW** | C7 | Secret-scanning validity checks and non-provider patterns are off \[PC9X, RX5P S3.6\]. | Audit of 2026-10-08; not re-checked | **CLAIMED** | WP-S3.6 |
| F13 | **HIGH** | C13 | No Workers Logs and no structured events, so an edge exception (like the 2026-10-06 cookie 500) leaves no log line \[PC9X, RX5P S7.1\]. | No `[observability]` in `workers/wrangler.toml` | **READ** | WP-S7.1 |
| F14 | **MEDIUM** | C13 | No build manifest: nothing records commit, ssg version, stage timings and page counts per build \[RX5P S7.2\]. | `/build-manifest.json` 404 live; no writer in `build.sh` | **VERIFIED** | WP-S7.2 |
| F15 | **MEDIUM** | C9 | Lighthouse CI runs the desktop preset only \[PC9X, 9bL4 Phase 10\]. | `lighthouserc.json:20` `"preset": "desktop"` | **READ** | WP-S4.7 |
| F16 | **MEDIUM** | C9 | No field Core Web Vitals gate: the `web-vitals.js` beacon to `/api/event` shipped (VocX 3.6) but no 28-day review or CrUX check exists \[RX5P S2.6\]. | `lang-router.js:313`, `:405`; no CrUX call found | **READ** | WP-S2.6 |
| F17 | **MEDIUM** | C2 | Documentation numbers drift: `docs/architecture.md` says 1,850 pages while the live sitemap lists 2,953 URLs \[PC9X, RX5P S5.1\]. | `git show origin/main:docs/architecture.md`; live sitemap | **VERIFIED** | WP-S5.1 |
| F18 | **MEDIUM** | C12 | The newsletter form sends the reader's e-mail by GET to `/contact/`, so the address lands in a URL and request logs and no one is subscribed until a second form is sent \[Plan v4\]. | Live home: `<form class="ap-newsletter" action="/contact/" method="get">` | **VERIFIED** | WP-F7 |
| F19 | **LOW** | C11 | Home still carries `meta keywords` listing "blockchain technology" \[9bL4 Phase 2\]. | Live home head | **VERIFIED** | WP-F8 |
| F20 | **MEDIUM** | C11 | The home social card is a stock WebP (1425 by 571) on a third-party CDN, not a generated 1200 by 630 PNG card \[9bL4 Phase 2\]. | Live `og:image` `cloudcdn.pro/stocks/...webp` | **VERIFIED** | WP-SEO2 |
| F21 | **LOW** | C11 | No Markdown twins and no `rel="alternate" type="text/markdown"` \[9bL4 Phase 4\]. | `/about/index.md` 404; no such link in the home head | **VERIFIED** | WP-SEO3 |
| F22 | **MEDIUM** | C11 | `/mcp/v1/` is plain REST, not MCP JSON-RPC over Streamable HTTP, so a real MCP client cannot connect \[PC9X, RX5P S1.4\]. | No `jsonrpc` in `workers/` at `f1c52ed`; live probe refused (403) | **READ** | WP-MCP1 |
| F23 | **MEDIUM** | C14 | Twelve locales are indexed but no translation is marked reviewed: 12 `_data` files carry `reviewed: false`, none `reviewed: true` \[VocX N5\]. | `git grep -c 'reviewed: false' origin/main -- _data` | **VERIFIED** | WP-N5 |
| F24 | **HIGH** | C14 | Publishing is daily again: 15 English posts dated November 2026, 2 in December by the 2nd, and drafts queued daily to 2026-12-08, against the sources' advice of one or two deep pieces a week \[SEO 2.3, PC9X\]. | `git ls-tree origin/main _posts/ | grep -c 2026-11`; `_drafts/` | **VERIFIED** | WP-A2 |
| F25 | **MEDIUM** | C14 | The English corpus is not consolidated: 68 of 134 articles were published in 2026 with overlapping pieces (five on PQC readiness indices) \[PC9X, SEO 2.2\]. | Audit of 2026-10-08 | **CLAIMED** | WP-A1 |
| F26 | **MEDIUM** | C6 | The measured scorecard (`quality_scorecard.py`, 35 metrics, "unmeasured is excluded") is not run in CI, so its 9.17 of 2026-08-20 is stale and nothing holds it \[MS\]. | No call in `.github/workflows/` | **READ** | WP-SC1 |
| F27 | **MEDIUM** | C2 | Three plans from 2026-10-15 sit in `docs/` and there is no `docs/IMPLEMENTATION-PLAN.md`. | `git log -1 origin/main -- docs/*plan*` | **VERIFIED** | WP-D1 |
| F28 | **MEDIUM** | C3 | `build.sh` is 673 lines and three compensating passes remain (`fix_cdn_urls`, `fix_escaped_ssg_html`, `fix_lang_switcher`) \[PC9X, RX5P S1.2\]. | `wc -l build.sh`; `scripts/postbuild/fix_*.py` | **VERIFIED** | WP-S1.2 |
| F29 | **LOW** | C12 | Home renders 9 sections against the 7 decided on 2026-11-08 (D16). | Live home: 9 `<section>` elements | **VERIFIED** | WP-C1 |
| F30 | **MEDIUM** | C8 | Required reviews are 0 and every change is self-merged: Scorecard Branch-Protection 3, Code-Review 0, Contributors 0 \[RX5P S8.7\]. | Branch protection API; Scorecard 2026-11-29 | **VERIFIED** | WP-S8.7 |
| F31 | **MEDIUM** | C12 | The MCP hub offers no Compliance Pack a risk officer can forward \[WS3\]. | Live hub: 0 matches | **VERIFIED** | WP-WS3 |
| F32 | **LOW** | C12 | The MCP reference page now has 14 `h2` headings (0 in July) but no filter or deep links per tool \[WS2\]. | Live `/iso20022-mcp-reference/` | **VERIFIED** | WP-WS2 |
| F33 | **LOW** | C12 | No Docker or Codespaces path from the hub \[WS5\]. | Live hub: 0 "codespaces", 0 Docker commands | **VERIFIED** | WP-WS5 |
| F34 | **MEDIUM** | C14 | The corrections policy exists but no corrections log has entries \[PC9X, RX5P S8.4\]. | `/editorial/` names the policy; no `_data/corrections.yml` | **READ** | WP-S8.4 |
| F35 | **MEDIUM** | C14 | Rendered figures do not link to the registry queries behind them; they now come from the profile's `profile.json` through `workers/live-kpi.js` \[PC9X, RX5P S8.2\]. | CHANGELOG Unreleased "headline figures are the profile's, live" | **READ** | WP-S8.2 |
| F36 | **LOW** | C11 | 78 of 148 titles exceed 60 characters (the `<title>` ignores `seo_title`) and 81 of 149 descriptions exceed 160 \[Plan v4\]. | Plan v4 checklist of 2026-11-08; not re-measured | **CLAIMED** | WP-SEO1 |
| F37 | **MEDIUM** | C11 | Noindex locales are still mostly indexed: 410 of a 501-URL sample on 2026-11-25. | ADR-0015 amendment of 2026-11-25 | **READ** | WP-P1 |
| F38 | **LOW** | C10 | Eight WCAG criteria need manual or runtime review and no screen-reader pass is recorded \[MS, VocX 4.2\]. | `wcag-compliance.json` as measured 2026-08-20 | **READ** | WP-P3 |
| F39 | **LOW** | C12 | The navigation was never tested with target readers \[VocX 2.7, 4.1\]. | No result recorded | **READ** | WP-P2 |
| F40 | **MEDIUM** | C9 | An article was 86 KB of HTML with 16.8 KB of JSON-LD across five blocks and 36 hreflang links (2026-10-06); hreflang is now 14 per page and home has one JSON-LD block, articles not re-measured \[PC9X, RX5P S2.5\]. | Audit of 2026-10-06; live home 2026-11-29 | **CLAIMED** | WP-S2.5 |
| F41 | **LOW** | C11 | Internal linking reached 2.9 % of dated pages (English only) on 2026-08-20; \#519 later added a pillar-hub link on all 1,320 articles, but no one has re-measured \[MS\]. | Measured scorecard; VocX SEO 2.5 | **INFERRED** | WP-SC1 |
| F42 | **MEDIUM** | C11 | Topic hubs exist as `/topics/<slug>/` (14 hubs) but none follows the pillar template (answer-first summary, key-dates table, FAQ, sources, updated date) \[9bL4 Phase 8, Plan v5 G-1\]. | Live `/topics/`; template not checked page by page | **INFERRED** | WP-G1 |
| F43 | **LOW** | C10 | **WRONG-PREMISE**: "the EAA and FCA Consumer Duty mandate WCAG AAA". EN 301 549 points to WCAG 2.1 AA (2.2 in the 2026 revision); AAA is a differentiator, not a legal gate. | VocX verification table | **READ** | WP-P3 |
| F44 | **LOW** | C12 | **WRONG-PREMISE**: a CBPR+ 2026 countdown widget \[WS3\]. The deadline passed on 2026-11-14, so the widget is dropped; the PQC calendar replaces it as the urgency device. | Swift CBPR+ date | **READ** | WP-WS3 |
| F45 | **HIGH** | C13 | The apex serves an expired certificate: GitHub Pages' Let's Encrypt certificate ended 2026-11-07 and its renewal is stuck in `bad_authz`, which went unseen while Cloudflare terminated TLS; with the records DNS-only, every HTTPS visit fails certificate validation. No check watches the certificate the site actually serves. | `openssl s_client` `notAfter=Nov 7 23:45:30 2026 GMT`; `gh api .../pages` `https_certificate.state: bad_authz`, 2026-12-02 15:48 UTC | **VERIFIED** | WP-E0 |
| F46 | **HIGH** | C7 | With DNS-only records the Worker no longer runs: responses come from `Server: GitHub.com` with no HSTS or CSP header, and `/api/pdf/x.pdf` answers 404 instead of the 410 from the SEO recovery steps. F3, F4, F5 and F13 describe a Worker that is currently not in the path. | `curl -skI https://sebastienrousseau.com/` and `/api/pdf/x.pdf`, 2026-12-02 | **VERIFIED** | D22 |
| F47 | **HIGH** | C11 | Translated tag pages escape the thin-listing `noindex`. `thin_listings._TERM_RE` matches only the literal `tags/` and `categories/`, so the 49 French tag pages under `/fr/etiquettes/<term>/` are indexable and in the sitemap, while the English `/tags/<term>/` pages are `noindex` (ADR-0015 decision 3). | `scripts/postbuild/postbuild_lib/thin_listings.py:26`; live `/fr/etiquettes/agentic-ai/` robots without `noindex`; `/tags/ai/` with it; sitemap parse, 2026-12-10 | **VERIFIED** | WP-I1 |
| F48 | **HIGH** | C14 | Indexed locale homes and hubs are partly English. Each of the 12 indexed locale homes carries 20 or 21 `lang="en"` fragments, which `mark_untranslated_english.py` adds to text it finds verbatim on English pages. On `/fr/`, 141 of 836 visible words read as English: the EPAA block ("Its novembre 2026 follow-up, From Awareness to Action, sets out..."), the three Medium cards and the newsletter blurb. `/fr/etiquettes/` has 56 English blocks: the intro and every tag description. Article bodies are clean: 1 fragment (the newsletter blurb) on each locale's 2026-12-09 article. | Live pages; stop-word heuristic and `lang="en"` count, 2026-12-10 | **VERIFIED** | WP-I2, WP-I3 |
| F49 | **MEDIUM** | C10 | Image `alt` text stays English on translated pages: 5 of 19 images on `/fr/` and 3 of 10 on the French 2026-12-09 article (the related-article cards). `mark_untranslated_english.py` covers text nodes only, so these are neither translated nor marked. | Live `/fr/` and article, 2026-12-10 | **VERIFIED** | WP-I2, WP-I3 |
| F50 | **LOW** | C14 | Localised dates use English month abbreviations: `/fr/` reads "Mis à jour le 10 Dec 2026". | Live `/fr/`, 2026-12-10 | **VERIFIED** | WP-I3 |
| F51 | **HIGH** | C11 | 2,832 of the 3,031 sitemap URLs (93 %) are machine translations: 1,668 locale articles and 1,164 other locale pages, against 139 English articles, the English home and 59 other English pages. No translated page records whether a person reviewed it, and none tells the reader it is machine-translated. Google's scaled-content policy names translation among the automated transformations it acts against when the result adds little value. | Sitemap parse; `git grep` for a review or disclosure key in `_posts/` and the theme (none), 2026-12-10; spam-policy wording as reported by Search Engine Journal | **VERIFIED** (counts), **CLAIMED** (policy wording) | WP-I4, WP-I6 |
| F52 | **LOW** | C11 | Every sample in the 1,474 "Alternate page with proper canonical tag" is an `/index.html` variant or a `?__build=` URL, and both already answer a 301. The cause is not mixed languages. Two `/about/index.html` links remain on the English home, and the locale chrome patches carry more (`_data/i18n/el/chrome_patches.json:73`). | Search Console examples; `curl` 301s, 2026-12-10 | **VERIFIED** | WP-I5 |
| F53 | **LOW** | C11 | A path with a nested locale takes two 301s: `/nl/th/2026-06-07-autonomous-treasury-...-2026/` goes to `/th/<English slug>/` and then to `/th/2026-06-07-datchani-khlang-itsara-2026/`. The 216 404s Search Console still reports now answer 301. | `curl` without following redirects, 2026-12-10 | **VERIFIED** | WP-I5 |
| F54 | **LOW** | C11 | Each article page declares the same article three times (`BlogPosting`, `TechArticle`, `NewsArticle`), and translations carry no `translationOfWork` link to the English original. The ranking effect is not documented. | JSON-LD of the French 2026-12-09 article, 2026-12-10 | **VERIFIED** (markup), **INFERRED** (effect) | WP-I7 |
| F55 | **LOW** | C11 | 87 of the 89 Medium stories declare a page of this site as canonical, each answering 200 or one 301. 18 of them (2023-09-29 to 2024-03-12) name the old `/<slug>/index.html` form, which redirects once to `/<slug>/`. Story `aa9df79969d2` was recorded against the 2026-07-01 index article but declares, and is, the 2026-06-03 one; the record is corrected. The 2 stories on `generativeai.pub` (`1ab42818cabb`, `253478d614bb`) sit behind a human check and are not checked. | `link[rel=canonical]` read on each story page in the owner's Chrome; `curl` of each target without following redirects, 2026-12-10 | **VERIFIED** (87), **UNVERIFIED** (2) | WP-I8 |

## 7. Scorecard and the 10/10 bar

Scores use the REPO-STANDARD.md rubric. Method kept from the measured scorecard of 2026-08-20: every metric names its command, a metric that cannot be measured is excluded, never a 10, and a 10 is a state a gate proves on every change (rule kept from the Path to 10/10 plan). A score resting on trust caps at 8.

| \# | Category | Score | Evidence for the score | Gate that holds it |
|----|----|----|----|----|
| C1 | Identity and README | **7** | README follows the family shape (Contents, Install, Quick Start, When not to use, Security, Documentation, Stability, License); no check ties its numbers to the build | `docs_accuracy` style test: none yet |
| C2 | Documentation | **6** | `docs/` root, DEVELOPMENT.md, 15 ADRs, runbooks; stale numbers (F17) and three stale plans (F27) | `link-audit.yml` only |
| C3 | Build and install UX | **7** | `make bootstrap` and `make verify` mirror CI; `build.sh` is 673 lines with three compensating passes (F28); man pages and install targets do not apply to a site | `Static analysis` job |
| C4 | Releases | **4** | Signed tags and shared release format up to v0.0.44; 22 merged versions untagged (F6); `release-drift` misses it | `release-drift.yml` (does not cover F6) |
| C5 | Packaging and distribution | Excluded | Does not apply: a website ships no packages (Scorecard Packaging -1) | None |
| C6 | Quality gates in CI | **8** | 19 required checks, AAA pa11y in light and dark, reproducible build, visual regression, fuzz, 100 % and 94 % coverage, URL freeze; CI costs 2 h 05 min (F7 to F9); measured scorecard not gated (F26) | Branch protection |
| C7 | Supply chain and security | **7** | Scorecard 8.2, 0 alerts, hash-pinned locks, SBOM, signed commits; Worker deployed by hand (F3), `'unsafe-inline'` live (F5), Dependabot gaps (F10) | `scorecard.yml`, CodeQL |
| C8 | Community and governance | **6** | CoC, CONTRIBUTING, GOVERNANCE, SUPPORT, AGENTS, CITATION, issue and PR templates, devcontainer, pre-commit; one maintainer, 0 reviews (F30) | `dco.yml` |
| C9 | Performance | **7** | Edge HIT in 0.20 s on home; Lighthouse CI green on desktop; mobile and field data unmeasured (F15, F16), so capped | `lighthouse.yml` (desktop) |
| C10 | Accessibility | **8** | pa11y WCAG2AAA required in seven shards incl. dark; manual criteria and screen-reader pass outstanding (F38), so capped at 8 | pa11y shards 1 to 6 and dark |
| C11 | SEO and AI search | **5** | Unique-title, redirect-map and URL-freeze gates; `llms.txt` live; 14 hreflang links per page; outcome is a 95 % impression loss (F1), unmonitored (F2), with F4, F20, F21, F22 open | `check_unique_titles.py`, `check_redirect_map.py`, `check_url_freeze.py` |
| C12 | Conversion | **5** | Advisory CTA on the hub, end-of-article CTA, one form per page, event beacon; the form does not subscribe (F18), no 28-day review, no pack (F31) | Section and CTA caps in the hub generator |
| C13 | Operations and observability | **4** | Hourly `deploy-drift` with content checks, daily `release-drift`; no Workers Logs (F13), no build manifest (F14), Search Console report silent (F2) | `deploy-drift.yml` |
| C14 | Content and authority | **5** | Profile facts single-sourced, ORCID, editorial policy, case studies; daily cadence (F24), no consolidation (F25), unreviewed indexed translations (F23), no corrections log (F34) | `test_localised_titles.py`; none for authority |

Average: 6.1 over 13 scored categories (C5 excluded).

### C1. Identity and README: the 10/10 bar

1.  Every count in README (locales, pages, gates, tests) is rendered from `project-docs/facts.json` or the build manifest, and a test fails on a literal.
2.  The badge row includes build, Scorecard, licence and the site version, each resolving.
3.  "When not to use" and "Stability guarantees" name the URL freeze (ADR-0015) and the indexing policy.

**Gate:** `test_architecture_doc_current.py` (new, WP-S5.1) as a required check.

### C2. Documentation: the 10/10 bar

1.  `docs/IMPLEMENTATION-PLAN.md` is the only plan; superseded plans carry the banner or live in `docs/audits/`.
2.  No literal count in `docs/architecture.md`, `ROADMAP.md`, `GOVERNANCE.md` or README (fact tokens only).
3.  Every ADR from 0001 to the latest is present and linked from `docs/adr/README.md`; ADRs exist for the Worker deploy, hash-only CSP and the ssg pin procedure.

**Gate:** `test_architecture_doc_current.py` plus `link-audit.yml --strict-internal`, required.

### C3. Build and install UX: the 10/10 bar

1.  `build.sh` under 200 lines, no inline Python, no `fix_*` module in `scripts/postbuild/`.
2.  `make verify` runs a superset of the required checks; a test diffs Makefile targets against `ci.yml` step names.
3.  A fresh clone reaches a green `make verify` through `make bootstrap` in a project venv.

**Gate:** `Static analysis` job asserting the line and module counts; the Makefile/CI diff test.

### C4. Releases: the 10/10 bar

1.  Every version label on `main` has a signed annotated tag `v<version>` and a release titled `sebastienrousseau.github.io <version>` in the shared format (Highlights, What's Changed, Checksums, Full Changelog).
2.  `pyproject.toml`, `CITATION.cff`, the CHANGELOG's first released heading and the latest tag agree.
3.  The release attests the `public/` tarball and `build-manifest.json`; `verify_deploy.py` checks the live manifest against the attestation.

**Gate:** `release-drift.yml` extended to fail when a merged version label has no tag (WP-R1), required on release PRs.

### C5. Packaging and distribution: the 10/10 bar

This category does not apply: the site ships no installable artefact. It returns if the theme or a site tool is packaged.

**Gate:** none.

### C6. Quality gates in CI: the 10/10 bar

1.  One unit pytest run per push; all coverage gates read one data file.
2.  A `main` push completes in under 25 minutes on the last ten pushes.
3.  `quality_scorecard.py --fail-under` runs on every build with 0 unmeasured metrics silently scored.
4.  Tests never mutate `public/` (`diff -r` before and after the suite is empty).

**Gate:** branch protection with the scorecard job required; job timings checked by `deploy-drift`.

### C7. Supply chain and security: the 10/10 bar

1.  The Worker deploys only from CI; `verify_deploy.py` reads the live headers back and equals `lang-router.js`.
2.  No `'unsafe-inline'` in the live `script-src`; a build gate proves no inline executable script.
3.  Dependabot covers every manifest directory; every lock is audited in CI.
4.  Scorecard 10 on every check except Code-Review and Contributors (section 8).

**Gate:** post-deploy `verify_deploy.py` without `--skip-csp`; `audit-locks.sh` in Static analysis; Scorecard weekly.

### C8. Community and governance: the 10/10 bar

1.  `MAINTAINERS.md` names two people; required reviews are on from the second maintainer's first merge.
2.  `CODEOWNERS` lists the owner so the review gap shows on every PR until then.
3.  Issue templates cover corrections and translation errors (content_correction exists).

**Gate:** branch protection `required_approving_review_count >= 1`; Scorecard Code-Review.

### C9. Performance: the 10/10 bar

1.  Lighthouse CI mobile preset at Performance 0.90 or above on ten URLs; desktop at 0.98.
2.  CrUX p75 LCP under 2.5 s and INP under 200 ms (stretch from the UX plan: LCP 1.8 s, INP 150 ms, CLS 0.02) for 28 days, read after every deploy.
3.  An article under 45 KB gzipped with its CSS.

**Gate:** `lighthouse.yml` mobile assertions; `verify_deploy.py` CrUX check.

### C10. Accessibility: the 10/10 bar

1.  pa11y WCAG2AAA and axe report 0 errors on every template in light and dark.
2.  The eight manual criteria are recorded as passed in `wcag-compliance.json` with a date under 90 days old.
3.  A quarterly NVDA plus Firefox and VoiceOver plus Safari script (tabs, lens, simulator, forms) is recorded as passed.

**Gate:** pa11y shards (required); a data-file age check on the manual record.

### C11. SEO and AI search: the 10/10 bar

1.  English impressions at or above the July to September 2026 run rate for 28 days, reported weekly by `search-weekly.yml`.
2.  0 duplicate titles or descriptions, titles at most 60 characters and descriptions at most 160 on indexed pages, valid JSON-LD on every page.
3.  Every indexed page has a generated OG card, a Markdown twin and correct hreflang; a real MCP endpoint answers `initialize`.
4.  Monthly AI prompt panel mentions the site in at least 50 % of answers.

**Gate:** `check_unique_titles.py` extended with lengths; `validate_jsonld.py`; `search-weekly.yml` alert on a 30 % drop.

### C12. Conversion: the 10/10 bar

1.  Every template ends with one human CTA and one developer CTA; one e-mail form per page, and it subscribes.
2.  Copy, subscribe, contact and advisory-CTA events tracked cookie-free and reviewed every 28 days.
3.  The hub offers the Compliance Pack and a deep-linkable tool explorer.

**Gate:** DOM assertion over `public/` for CTAs and forms; `events_report.py` monthly.

### C13. Operations and observability: the 10/10 bar

1.  Workers Logs on with a 5xx alert; one structured JSON line per redirect and error.
2.  `build-manifest.json` on every build, read back live by `verify_deploy.py`.
3.  Every alarm (drift, Worker errors, CI over 25 min, CrUX breach, Search Console drop) opens or updates one labelled issue.

**Gate:** Cloudflare alert plus `verify_deploy.py`; alarm table in `docs/operations/README.md`.

### C14. Content and authority: the 10/10 bar

1.  A cadence in the repo that the queue follows, and a consolidation rule enforced by `/publish-today`.
2.  Every indexed locale reviewed by a person (`reviewed: true`), or noindex.
3.  Every rendered metric links its source; a corrections log with at least one entry a year; the scorecard published as a versioned spec with one external self-assessment; one external citation of a technical note.

**Gate:** validators for the first two; URLs recorded on `/trust/` for the rest.

### Score history

| Date | Average | Change and reason |
|----|----|----|
| 2026-11-29 | 6.1 | First scoring on the REPO-STANDARD categories plus five product categories; not comparable with earlier rubrics |
| 2026-11-08 | 5 to 9 per category | Plan v5 estimates on its own 10-category rubric (authority 5, accessibility 9) |
| 2026-10-29 | 7.8 | UX, CRO and WCAG plan, 8 categories, judged against Stripe Press, Anthropic Research, FT, Trail of Bits |
| 2026-10-08 | about 7 | Path to 10/10, 8 categories, site column |
| 2026-08-20 | 9.17 | Measured scorecard, 35 metrics, weighted; stale since (F26) |
| 2026-08-19 | 9.0 | Examination report, 13 categories, weighted (was 7.1) |

## 8. Ceilings code cannot lift

| Item | Today | Ceiling now | What lifts it |
|----|----|----|----|
| Scorecard Code-Review and Contributors | 0 and 0 | 0 with one maintainer | A second maintainer who reviews (WP-S8.7) |
| Scorecard Branch-Protection | 3 | About 3 without required reviews | Required reviews, which need the second maintainer |
| Scorecard CII-Best-Practices | 5 | Passing tier | Silver needs a second reviewer |
| Search recovery | 1,342 English impressions in 69 days | Set by Google's next core or spam update | Content consolidation (WP-A1) then time; Google does not name the trigger |
| Field Core Web Vitals | No CrUX data at today's traffic | Unmeasurable until traffic returns | Traffic; until then lab mobile is the proxy |
| Manual accessibility | Not recorded | 8 without people | A screen-reader pass by a person (WP-P3) |
| Translation quality | 0 reviewed | Machine-draft quality | Native reviewers (D6) |
| Authority | No external citation recorded | Earned, not built | Submissions (D10, WP-S8.6) and other people's choices |

## 9. Market and alternatives

| Alternative | Adoption | Best at | Where sebastienrousseau.com differs or loses |
|----|----|----|----|
| Finextra (EBAday guides, ISO 20022 long reads) | Not measured | Industry news volume and events | It publishes no runnable artefacts or signed content; it wins on reach and survey access |
| Celent (210-bank cross-border study, "The Race to ISO 20022") | Not measured | Survey data the site cannot match alone | The site wins on reproducibility and tooling; loses on sample size |
| Swift ISO 20022 programme pages | Not measured | The canonical source for CBPR+ dates | The site can only interpret and link; it should cite Swift, not compete |
| EY ISO 20022 payments services | Not measured | Enterprise delivery capacity | The site offers an individual's first-hand engineering, not a delivery team |
| Open Banking regulated-providers directory | Not measured | A canonical reference people cite | It has no dates or downloads; the planned trackers (WP-G2) go further |
| Airwallex, ANNA, Harrington Starr (benchmarks used on 2026-11-08) | Not measured | Clear service framing and a publishing cadence | The site has the facts and tools but lacks the reference pages and cadence |

**Gap we can own:** dated, sourced, reproducible references for ISO 20022 and payments PQC, each backed by open code and signed content, plus an MCP suite that lets agents use them.

## 10. Work packages

### Now: WP-E0, before M1

#### WP-E0. Restore a valid certificate on the apex and watch it

- **State:** **NOW** (F45: expired certificate served; custom domain re-added 2026-12-02 15:50 UTC to restart issuance)
- **Problem:** F45. With the records DNS-only (D23), GitHub Pages terminates TLS, and its certificate expired on 2026-11-07 because the earlier renewal failed while Cloudflare sat in front.
- **Change:** let GitHub issue a new certificate for `sebastienrousseau.com` and `www` (if the state stays `bad_authz`, remove the custom domain, wait a few minutes, add it back); then enforce HTTPS in the Pages settings. Add a daily check that fails when the served certificate expires within 21 days, from the certificate the public sees rather than the Pages API.
- **Files:** Pages settings (`cname`, `https_enforced`); `.github/workflows/deploy-drift.yml` or a new daily job, with a test over a fixture certificate.
- **Test first:** the new check fails today (served `notAfter` 2026-11-07).
- **Done when:** `openssl s_client` shows a certificate valid past 2027-01, `gh api .../pages --jq .https_enforced` prints `true`, and the daily check is green.
- **Breaking:** none; it ends the outage.
- **Effort:** S (0.5 d) · Depends on: none · Owner: agent for the check; Sebastien Rousseau if issuance needs a DNS change

### Milestone M1 (v0.0.75): release and measurement hygiene

Small, independent changes that make the version honest and start the data the rest of the plan is judged on. Nothing here breaks readers or URLs.

#### WP-R1. Tag the merged versions and make release drift catch it

- **State:** **NEXT** (F6: last tag v0.0.44; PRs to v0.0.66 merged)
- **Problem:** F6. PR titles carry versions that never reach a tag, `pyproject.toml` or `CITATION.cff`, and `release-drift.yml` (`verify-release-versions.sh`) only compares files with each other, not with merged labels.
- **Change:** per D25, give each merged label from v0.0.45 to v0.0.74 a dated CHANGELOG section, notes in `docs/releases/v0.0.N.md`, a signed tag on its merge commit and a release; then do the same for every merged PR from v0.0.75 on. Extend `verify-release-versions.sh` to read the newest `## [x.y.z]` CHANGELOG heading and fail when it is newer than the latest tag for more than 24 hours.
- **Files:** `CHANGELOG.md`, `pyproject.toml`, `CITATION.cff`, `docs/releases/v0.0.75.md`, `scripts/release/verify-release-versions.sh`, `.github/workflows/release-drift.yml`.
- **Interface:** release title and tag

```text
tag v0.0.75 (signed, annotated "sebastienrousseau.github.io v0.0.75")
release "sebastienrousseau.github.io 0.0.75"
```

- **Test first:** a fixture repo where CHANGELOG names 0.0.75 and the latest tag is v0.0.44: the script exits non-zero (today it exits 0).
- **Done when:** `gh release view v0.0.75 --json name` prints the title above and `release-drift` is green with versions in agreement.
- **Gate:** `release-drift.yml` (daily) and the release workflow's preflight.
- **Breaking:** none.
- **Rollback:** delete the release (the tag stays; tags are not rewritten); revert the script change.
- **Effort:** S (1 d) · **Depends on:** D8 · **Owner:** Sebastien Rousseau (tag signing needs your key; agent prepares the script and notes)

#### WP-N3. Start the weekly Search Console report

- **State:** **BLOCKED** (F2: secret `GSC_SERVICE_ACCOUNT_JSON` not set)
- **Problem:** F2. `search-weekly.yml` is built and green but skips every run, so the plan has no weekly measure of F1.
- **Change:** create a Google Cloud service account with Search Console read access on the Domain property, add its JSON as the repository secret, set `GSC_SITE_URL` to `sc-domain:sebastienrousseau.com`; the workflow then writes `search-weekly.csv` and opens an issue on a 30 % weekly drop by locale or page.
- **Files:** repository secrets; `.github/workflows/search-weekly.yml` (only if `GSC_SITE_URL` is not yet wired).
- **Interface:** secrets `GSC_SERVICE_ACCOUNT_JSON`, variable `GSC_SITE_URL`.
- **Test first:** the next scheduled run uploads a `search-weekly` artifact (today it logs "skipped").
- **Done when:** two consecutive Monday runs upload the CSV and the first report is linked from section 1.
- **Gate:** `search-weekly.yml` fails if the secret is present but the query returns nothing.
- **Breaking:** none.
- **Rollback:** remove the secret; the job returns to skipping.
- **Effort:** S (0.5 d) · **Depends on:** none · **Owner:** Sebastien Rousseau (account and secret)

#### WP-F7. Make the newsletter form subscribe without putting the e-mail in a URL

- **State:** **OPEN** (F18)
- **Problem:** F18: `method="get"` to `/contact/` in the theme's newsletter partial.
- **Change:** per D7 option A, POST to Formspree with `_subject=newsletter` and a `_resource=newsletter` tag, the same pattern the readiness checklist uses; success message in a polite live region; no-JS posts and returns to `/thanks/`.
- **Files:** `themes/sebastienrousseau/` newsletter partial in ssg-themes, `_layouts/` via `make theme-sync`, `tests/unit/test_forms.py` (new).
- **Interface:** form `action="https://formspree.io/f/<id>" method="post"`.
- **Test first:** a DOM test over `public/` that fails on any `<form>` with an `input[type=email]` and `method="get"` (fails today on home).
- **Done when:** the test passes, a live submission reaches the Formspree inbox, and CSP `form-action` needs no change.
- **Gate:** the DOM test in the post-build suite.
- **Breaking:** none for readers.
- **Rollback:** revert the theme commit and THEME_SHA.
- **Effort:** S (0.5 d) · **Depends on:** D7 · **Owner:** Sebastien Rousseau

#### WP-F8. Remove meta keywords

- **State:** **OPEN** (F19)
- **Problem:** F19.
- **Change:** stop emitting `<meta name="keywords">` in the theme head; keep keywords in front matter for search and JSON-LD `keywords` only.
- **Files:** theme head partial; `tests/validation/test_seo_head.py` (new or extended).
- **Interface:** none.
- **Test first:** a validation test that fails when any page has `name="keywords"`.
- **Done when:** 0 pages carry it.
- **Gate:** post-build validation suite.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (0.25 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-D1. One plan in the repository

- **State:** **OPEN** (F27; D11)
- **Problem:** F27.
- **Change:** add this plan as `docs/IMPLEMENTATION-PLAN.md`; move the three 2026-10-15 plans to `docs/audits/` with the superseded banner pointing here.
- **Files:** `docs/IMPLEMENTATION-PLAN.md`, `docs/audits/*-plan-2026.md`, README Documentation section.
- **Interface:** none.
- **Test first:** a docs test that fails when a file matching `docs/*plan*.md` other than `IMPLEMENTATION-PLAN.md` exists.
- **Done when:** the test passes and README links the plan.
- **Gate:** unit test in Static analysis.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (0.25 d) · **Depends on:** D11 · **Owner:** Sebastien Rousseau

### Milestone M2 (v0.0.76): edge fidelity

The Worker becomes deployable from a commit, then correct, then observable, then tightened. Order matters: the header must be deployable before it is tightened (RX5P dependency S3.1 before S3.2). No reader-visible change except that localised redirects stop returning 404.

#### WP-S3.1. Deploy the Worker from CI with a live postcondition

- **State:** **OPEN** (F3; D3)
- **Problem:** F3: `workers/wrangler.toml:4`; `workers.yml` has only `test`; live HSTS differs from `lang-router.js:153`.
- **Change:** a `deploy` job in `workers.yml` on `main` after `test`, running `wrangler deploy --config workers/wrangler.toml` with `CLOUDFLARE_API_TOKEN` (Workers Scripts: Edit, one account) and `CLOUDFLARE_ACCOUNT_ID` in a `production` environment restricted to `main`; tag the Worker version with the commit sha. Postcondition step: curl the live host for `Strict-Transport-Security`, `Permissions-Policy`, `Content-Security-Policy` and the newest route and compare with the values exported by `lang-router.js`. Remove dashboard Transform Rules and the HSTS override so the Worker is the only writer. Record it as ADR-0016. Add `wrangler rollback` to `docs/operations/incident-response.md`.
- **Files:** `.github/workflows/workers.yml`, `workers/wrangler.toml`, `scripts/seo_and_audit/verify_deploy.py`, `docs/adr/0016-worker-deployed-from-ci.md`, `docs/operations/incident-response.md`.
- **Interface:** new environment `production`; secrets above.

``` yaml
deploy:
  needs: test
  if: github.ref == 'refs/heads/main'
  environment: production
  steps:
    - run: npx wrangler@<pinned> deploy --config workers/wrangler.toml --var GIT_SHA:${{ github.sha }}
    - run: python3 scripts/seo_and_audit/verify_deploy.py --edge-headers --expect-worker-sha ${{ github.sha }}
```

- **Test first:** `verify_deploy.py --edge-headers` against production today fails on HSTS (`31536000` against `63072000`).
- **Done when:** a merge to `main` that changes `lang-router.js` is live within 5 minutes and the postcondition passes; `deploy-drift` compares the deployed Worker version with `main`.
- **Gate:** `workers.yml` deploy job and hourly `deploy-drift.yml`.
- **Breaking:** none for readers; dashboard edits stop being authoritative.
- **Rollback:** `wrangler rollback` to the previous version; disable the job.
- **Effort:** S (1 d) · **Depends on:** D3 · **Owner:** Sebastien Rousseau (token creation); agent writes the job

#### WP-S1.4. Slug-aware locale redirects

- **State:** **OPEN** (F4)
- **Problem:** F4: the router builds `/<lang>/<path>` without consulting `_data/i18n/<lang>/slugs.json` `static` maps.
- **Change:** `scripts/build_worker_assets.py` emits `worker-assets/static-slugs.json` (`{lang: {en_segment: localised_segment}}`); the router maps the first path segment through it before redirecting, and falls back to the English URL (no redirect) when the locale has no page. Under ADR-0015 no slug changes; this only reads the existing maps.
- **Files:** `scripts/build_worker_assets.py`, `workers/lang-router.js`, `workers/test_lang_router.mjs`, `worker-assets/static-slugs.json`.
- **Interface:** new Worker asset `static-slugs.json`.
- **Test first:** a router test: cookie `pref-lang=fr` on `/about/` must give `Location: /fr/a-propos/`, and `pref-lang=nl` on `/research/` `Location: /nl/onderzoek/`; both fail today.
- **Done when:** the tests pass and, after WP-S3.1, the live curl above returns 302 to a 200 page.
- **Gate:** `Worker tests` (required) and a `deploy-drift` probe per indexed locale.
- **Breaking:** none.
- **Rollback:** redeploy the previous Worker version.
- **Effort:** S (1 d) · **Depends on:** WP-S3.1 for live effect · **Owner:** Sebastien Rousseau

#### WP-S7.1. Workers Logs and structured events

- **State:** **OPEN** (F13)
- **Problem:** F13.
- **Change:** `[observability] enabled = true` in `wrangler.toml`; one JSON line per redirect, 4xx, 5xx and route (`{event, path, lang, status, ms, ray}`), no IP or user agent stored; exceptions caught at the top of `fetch` and logged before the 500. A Cloudflare alert on a Worker error rate above 0.1 % over 10 minutes opens a GitHub issue through a webhook.
- **Files:** `workers/wrangler.toml`, `workers/lang-router.js`, `workers/test_lang_router.mjs`, `docs/operations/README.md`.
- **Interface:** log line schema above.
- **Test first:** a router test that throws inside a handler and asserts one structured `error` line and a 500 (no line is produced today).
- **Done when:** the Cloudflare dashboard shows log lines for production traffic and a test alert opens an issue.
- **Gate:** `Worker tests`; the alert.
- **Breaking:** none.
- **Rollback:** set `enabled = false`.
- **Effort:** S (1 d) · **Depends on:** WP-S3.1 · **Owner:** Sebastien Rousseau

#### WP-S3.2. Hash-only CSP

- **State:** **OPEN** (F5; D4)
- **Problem:** F5: header `script-src` and `style-src` include `'unsafe-inline'` (`lang-router.js:130`, `:138`); the comment cites the theme bootstrap, speculation rules and mermaid, but the homepage has 0 inline executable scripts.
- **Change:** build gate `tests/validation/test_no_inline_js.py`: no `<script>` without `src` other than `application/ld+json` and `speculationrules`, and no `style=` attributes or `<style>` blocks unless hashed. Then drop `'unsafe-inline'` from header `script-src` (keep `'inline-speculation-rules'`), keep mermaid by its CDN origin or self-host it, and run `verify_deploy.py` against the public host with `?v=<sha>` instead of `--skip-csp`. `style-src 'unsafe-inline'` goes in a second step after the style sweep. Record as ADR-0017; reword README and `docs/threat-model.md` to the verified state.
- **Files:** `tests/validation/test_no_inline_js.py`, `workers/lang-router.js`, `scripts/seo_and_audit/verify_deploy.py`, `.github/workflows/ci.yml`, `docs/adr/0017-hash-only-csp.md`, `docs/threat-model.md`, `README.md`.
- **Interface:** CSP header

```text
script-src 'self' 'inline-speculation-rules' https://cdn.jsdelivr.net https://www.google.com https://www.gstatic.com https://open.spotify.com https://static.cloudflareinsights.com https://challenges.cloudflare.com
```

- **Test first:** `verify_deploy.py` without `--skip-csp` fails today on `'unsafe-inline'`; the inline-JS gate is run against the current build to list any page it fails.
- **Done when:** the live header has no `'unsafe-inline'` in `script-src`, pa11y and visual regression stay green, and the simulator, search, labs and mermaid pages work (Playwright smoke on each).
- **Gate:** `test_no_inline_js.py` in post-build; `verify_deploy.py` post-deploy.
- **Breaking:** any inline script a future post adds is rejected at build time.
- **Rollback:** redeploy the previous Worker version (one command).
- **Effort:** M (2 d) · **Depends on:** WP-S3.1, D4 · **Owner:** Sebastien Rousseau

#### WP-S3.7. One sanitiser for request-derived locale values

- **State:** **OPEN** (RX5P S3.7; no finding beyond F4's surface)
- **Problem:** `?lang`, cookie and path segments reach `Set-Cookie` and `Location` through separate code paths; the 2026-10-06 cookie 500 came from one of them.
- **Change:** one `sanitiseLang()` with the allow-list `^[a-z]{2}(-[a-z]+)?$` plus membership in the locale registry, used before any header write; 100 % branch tests.
- **Files:** `workers/lang-router.js`, `workers/test_lang_router.mjs`.
- **Interface:** none.
- **Test first:** table test with `%`, `../`, `fr%0d%0a`, `zz`, `zh-hant` asserting no header contains the raw value (one case fails if any path skips the check; verify on today's code).
- **Done when:** branch coverage 100 % for the sanitiser.
- **Gate:** `Worker tests` coverage threshold.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

### Milestone M3 (v0.0.77): CI cost and supply chain

Halves CI before any new gate is added, then closes the dependency gaps. No reader-visible change.

#### WP-S2.1. One unit pytest run per push

- **State:** **OPEN** (F7)
- **Problem:** F7: three runs at `ci.yml:269`, `:294`, `:318`.
- **Change:** run `pytest tests/unit/ --cov=scripts` once after the build, then derive the three gates from one `.coverage` file with `coverage report --include=scripts/postbuild/postbuild_lib/* --fail-under=100`, `--include=scripts/generators/build_translations/* --fail-under=100` and whole-tree `--fail-under=94`.
- **Files:** `.github/workflows/ci.yml`, `Makefile` (`coverage`, `verify`).
- **Interface:** none.
- **Test first:** run the new single step on the current tree and confirm the three thresholds report the same numbers as the three runs (record both).
- **Done when:** the Build job is at least 20 minutes shorter on two consecutive `main` pushes, with all three thresholds enforced.
- **Gate:** `Build + smoke tests + partition` (required).
- **Breaking:** none.
- **Rollback:** revert the workflow change.
- **Effort:** S (0.5 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S2.2. The reproducible job reuses the Build artifact

- **State:** **OPEN** (F8)
- **Problem:** F8.
- **Change:** the reproducible job downloads Build's `public/` artifact as build one, builds once more and diffs; ssg and wasm-pack come from cached release binaries (`cargo-binstall` at a pinned sha) instead of `cargo install`.
- **Files:** `.github/workflows/ci.yml`.
- **Interface:** none.
- **Test first:** inject a non-deterministic byte (a timestamp) into one page in a test branch: the reworked job must fail, as the current one does.
- **Done when:** the job takes under 15 minutes and still fails on the injected difference.
- **Gate:** `Reproducible build (byte-identical rebuild)` (required).
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S2.3. pa11y on changed pages, full sweep nightly

- **State:** **OPEN** (F9)
- **Problem:** F9.
- **Change:** the shard partition skips pages whose content hash matches the last green sweep (the hash cache exists, ADR-0008); a nightly job sweeps every page; any template or CSS change forces a full sweep.
- **Files:** `.github/workflows/ci.yml`, `.github/ci-tools/pa11y/`, `docs/adr/0008-pa11y-sharding-and-cache.md` (amendment).
- **Interface:** none.
- **Test first:** a content-only commit that changes one article must sweep only its 35 locale pages; a CSS commit must sweep all (assert in a partition unit test).
- **Done when:** a content push spends under 5 minutes in pa11y; the nightly sweep is green.
- **Gate:** pa11y shards (required) and the nightly job.
- **Breaking:** none.
- **Rollback:** revert to full sweeps.
- **Effort:** M (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S3.4. Dependabot for every manifest

- **State:** **OPEN** (F10)
- **Problem:** F10.
- **Change:** add npm for `.github/ci-tools/{lighthouse,pa11y,visual}` and `tests/visual`, pip for `fuzz/`, cargo for `labs/hsh-demo`, npm for `workers/` if it has a manifest; group weekly.
- **Files:** `.github/dependabot.yml`.
- **Interface:** none.
- **Test first:** a unit test listing every manifest in the tree and failing when one has no Dependabot entry (fails today).
- **Done when:** the next weekly run opens grouped PRs for each directory.
- **Gate:** the unit test.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (0.5 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S3.5. Audit every lock

- **State:** **OPEN** (F11, CLAIMED; re-check first)
- **Problem:** F11.
- **Change:** `scripts/security/audit-locks.sh`: export each uv lock to a hashed requirements file and `pip-audit --strict -r` it; `npm audit --audit-level=high` per npm tool; `cargo audit` in `labs/hsh-demo`; wired into Static analysis.
- **Files:** `scripts/security/audit-locks.sh`, `.github/workflows/ci.yml`, `Makefile` (`verify`).
- **Interface:** none.
- **Test first:** a fixture lock with a known-vulnerable pin makes the script exit non-zero.
- **Done when:** the script runs in CI on every push and passes.
- **Gate:** Static analysis (required).
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S3.6. Secret-scanning validity checks

- **State:** **OPEN** (F12, CLAIMED)
- **Problem:** F12.
- **Change:** turn on validity checks and non-provider patterns in repository settings.
- **Files:** none (settings).
- **Interface:** none.
- **Test first:** `gh api repos/.../ --jq .security_and_analysis` shows them disabled.
- **Done when:** the same call shows them enabled.
- **Gate:** Scorecard and a monthly settings check in `docs/operations/`.
- **Breaking:** none.
- **Rollback:** turn off.
- **Effort:** S (0.1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau (settings)

### Milestone M4 (v0.0.78): measurement and observability

Every later claim in this plan needs these numbers. Adds gates only after M3 has cut CI time.

#### WP-S7.2. Build manifest

- **State:** **OPEN** (F14)
- **Problem:** F14.
- **Change:** `build.sh` writes `public/build-manifest.json`: commit, ssg version, lock hash, `SOURCE_DATE_EPOCH`, per-stage wall time, page counts per locale, gate results, total files and bytes. The job summary renders it; `verify_deploy.py` reads the live copy and compares the commit with `main`.
- **Files:** `build.sh`, `scripts/build/write_manifest.py` (new), `tests/validation/test_build_output.py`, `scripts/seo_and_audit/verify_deploy.py`.
- **Interface:** `https://sebastienrousseau.com/build-manifest.json` (schema in `docs/schemas.md`).
- **Test first:** `test_build_output.py` asserting the manifest's shape fails today (no file).
- **Done when:** the live manifest's commit equals `main` after each deploy.
- **Gate:** post-build validation and `verify_deploy.py`.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S4.7. Lighthouse mobile

- **State:** **OPEN** (F15)
- **Problem:** F15.
- **Change:** a second Lighthouse CI collect with the mobile preset on the same ten URLs, asserting performance 0.90 or above, accessibility, best practices and SEO 1.0; budgets from the SEO plan (HTML 30 KB, CSS 25 KB, JS 50 KB, fonts 100 KB, above-fold images 60 KB compressed; TBT 100 ms).
- **Files:** `lighthouserc.json` (or `lighthouserc.mobile.json`), `.github/workflows/lighthouse.yml`.
- **Interface:** none.
- **Test first:** run the mobile collect once and record the scores; any assertion it fails becomes a dated finding before the gate turns on.
- **Done when:** mobile assertions pass on `main` for a week.
- **Gate:** `lighthouse.yml`.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S2.6. Field vitals after deploy

- **State:** **PARTIAL** (beacon shipped; no check; F16)
- **Problem:** F16.
- **Change:** `verify_deploy.py` queries the CrUX API for the origin and fails if p75 INP is above 200 ms or LCP above 2.5 s on two consecutive days (skips with a notice when CrUX has no data); a weekly summary from the `/api/event` beacon into `_data/proof/vitals.json`, rendered on `/trust/`.
- **Files:** `scripts/seo_and_audit/verify_deploy.py`, `scripts/seo_and_audit/events_report.py`, `_data/proof/vitals.json`, `/trust/` generator.
- **Interface:** secret `CRUX_API_KEY`.
- **Test first:** unit test with a recorded CrUX response above threshold fails the check.
- **Done when:** the weekly summary lands for four weeks.
- **Gate:** post-deploy check.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-SC1. The measured scorecard as a gate

- **State:** **OPEN** (F26, F41)
- **Problem:** F26: `quality_scorecard.py` exists but nothing runs it; F41 is unmeasured since \#519.
- **Change:** run `python3 scripts/seo_and_audit/quality_scorecard.py --json --fail-under <current>` after the build; publish the JSON in the job summary and as `public/data/quality-scorecard.json`; split per-locale internal-link reach so a single median cannot hide the shape; keep "unmeasured is excluded"; ratchet `--fail-under` up when the measure sits 0.2 above it.
- **Files:** `.github/workflows/ci.yml`, `scripts/seo_and_audit/quality_scorecard.py`, `tests/unit/test_quality_scorecard.py`.
- **Interface:** `--fail-under` value recorded in `ci.yml`.
- **Test first:** a unit test where one metric's command fails: the score must report it `unmeasured` and exclude it, not score 10.
- **Done when:** the job runs on every push and section 7's evidence cites its output.
- **Gate:** post-build step (required through the Build job).
- **Breaking:** none.
- **Rollback:** revert the step.
- **Effort:** S (1 d) · **Depends on:** WP-S2.1 (CI time) · **Owner:** Sebastien Rousseau

#### WP-S5.1. Derived numbers in documents

- **State:** **OPEN** (F17)
- **Problem:** F17.
- **Change:** `scripts/dev/render_docs_facts.py` writes `project-docs/facts.json` from the locale registry, `_posts`, the last build manifest and `pyproject.toml`; README, `architecture.md`, `ROADMAP.md`, `GOVERNANCE.md` use fact tokens; `test_architecture_doc_current.py` fails on a literal count.
- **Files:** `scripts/dev/render_docs_facts.py`, `docs/architecture.md`, `README.md`, `ROADMAP.md`, `tests/unit/test_architecture_doc_current.py`.
- **Interface:** `{{facts.<name>}}` tokens.
- **Test first:** the new test fails today on "1,850 pages".
- **Done when:** the test passes.
- **Gate:** Static analysis.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** WP-S7.2 · **Owner:** Sebastien Rousseau

#### WP-S7.5. Alarms with owners

- **State:** **PARTIAL** (`deploy-drift` and `release-drift` exist)
- **Problem:** F2, F13, F16 show failure modes with no alarm.
- **Change:** one table in `docs/operations/README.md` and one labelled issue per alarm: deploy drift, Worker error rate, CI over 25 minutes, Lighthouse regression, CrUX breach for two days, Search Console 30 % drop, external-link growth.
- **Files:** `docs/operations/README.md`, workflows that open issues.
- **Interface:** labels `alarm:<name>`.
- **Test first:** simulate each alarm once (dry-run flag) and confirm one issue opens or updates.
- **Done when:** every row has a test run recorded.
- **Gate:** the workflows themselves.
- **Breaking:** none.
- **Rollback:** close the issues; disable the step.
- **Effort:** S (0.5 d) · **Depends on:** WP-N3, WP-S7.1, WP-S2.6 · **Owner:** Sebastien Rousseau

### Milestone M5 (next release after \#588): search recovery: index hygiene, language purity, then content

Modified in plan 4. Before any content work, the index Google judges gets clean: thin pages out (WP-I1), redirects in one hop (WP-I5), no English inside an indexable translated page (WP-I2, WP-I3), and a translation enters the index only once a person has reviewed it (WP-I4, WP-I6, decision D28). The content steps from plan v2 follow. No URL changes (ADR-0015). Every exit gate is read from the weekly report (WP-N3), so the Search Console secret comes first.

#### WP-I1 (P0.10). Thin-listing `noindex` for localised tag and category slugs

- **Mark:** Added · **State:** **NEXT** (F47; no decision needed, it applies ADR-0015 decision 3 as written)
- **Problem:** F47.
- **Change:** `is_thin_listing` takes each locale's tag and category slugs from `_data/i18n/<lang>/slugs.json` (`fr` → `etiquettes`, `de` → `etiketten`, `ja` → `tagu`), the source the generators already use, instead of the literal `tags|categories`; `prune_sitemaps` then drops the pages.
- **Files:** `scripts/postbuild/postbuild_lib/thin_listings.py`, `tests/unit/test_thin_listings.py`.
- **Interface:** `is_thin_listing(rel, codes)` unchanged; the slug map is loaded once.
- **Test first:** `is_thin_listing("fr/etiquettes/agentic-ai/index.html", CODES)` is true; it is false today.
- **Done when:** the live sitemap has 0 localised tag or category term pages, and each one carries `noindex, follow`.
- **Gate:** the unit test; `test_seo_recovery_output.py` and `test_sitemap_indexable.py` in the Build job.
- **Breaking:** 49 French tag pages leave the index; they stay published.
- **Rollback:** revert.
- **Effort:** S (0.5 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-I5 (P0.11). One redirect hop, and no internal `index.html` links

- **Mark:** Added · **State:** **OPEN** (F52, F53)
- **Problem:** F52, F53.
- **Change:** the Worker resolves a nested locale prefix (`/<a>/<b>/<slug>/`) to the final localised URL through the renamed-URL map in one 301. The theme and the `chrome_patches.json` and `home_patches.json` files link directory paths, not `index.html`. `check_stale_links.py` also fails on an internal link ending in `index.html`.
- **Files:** `workers/edge-routes.js` and its tests, theme partials, `_data/i18n/*/chrome_patches.json`, `_data/i18n/*/home_patches.json`, `scripts/seo_and_audit/check_stale_links.py`.
- **Interface:** none.
- **Test first:** a Worker test that `/nl/th/<English slug>/` answers one 301 to `/th/<Thai slug>/` (two hops today); `check_stale_links.py` over today's build reports the `index.html` links.
- **Done when:** both pass; then the owner clicks Validate fix on the 404 report (WP-P1).
- **Gate:** the Worker tests (100 % gate) and `check_stale_links.py` in CI.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-I2 (P0.12). A language purity gate for indexable pages

- **Mark:** Added · **State:** **OPEN** (F48, F49, F50)
- **Problem:** F48 to F50: a translated page that is part English is what a language classifier and a reader both see as low quality.
- **Change:** a post-build check that uses the same reference as `mark_untranslated_english.py`: a text fragment of three or more words that appears verbatim on an English page. It reads that reference across all of `<body>`, header and footer included, plus `alt`, `aria-label`, `placeholder`, `<title>` and the meta description, and it flags English month abbreviations in localised dates. It fails when a non-English page without `noindex` has one such fragment, and only reports on `noindex` pages. A proper name or a title that stays English is marked `translate="no"` in the source, the HTML attribute for content that must not be translated, which the check honours. No language-detection library: the English site is the reference, so nothing is added to the lockfile (~/Code/AGENTS.md section 11).
- **Files:** `scripts/postbuild/check_language_purity.py` (new), `tests/unit/test_language_purity.py`, `build.sh`.
- **Interface:** `purity_fragments(html, reference) -> list[Fragment]`.
- **Test first:** a fixture page with an English `alt` and an English paragraph fails, and the same page with `noindex` passes; over today's build the check fails on all 12 indexed locale homes.
- **Done when:** 0 fragments on every indexable non-English page.
- **Gate:** required in the Build job.
- **Breaking:** none for readers; the build fails until WP-I3 lands for every indexable locale, or D28 makes those pages `noindex`.
- **Rollback:** revert.
- **Effort:** M (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-I3 (P0.13). Translate the leaking strings where they are defined

- **Mark:** Added · **State:** **OPEN** (F48, F49, F50)
- **Problem:** the home and hub blocks added since the patch lists were written are not in them, and `build_chrome_patches` silently leaves English where it finds no patch (`scripts/lib/_lang_registry.py:571`).
- **Change:** the blocks WP-I2 lists (EPAA follow-up, the three Medium cards, newsletter blurb, hero line and status strip, footer provenance bar, colour-scheme label, tag and topic descriptions) take their text from keys in `_data/i18n/<lang>/strings.json`, `topics.json` and `tags.json` that the templates read. A missing key fails the build instead of falling back to English. Dates use a per-locale month table. Card `alt` text comes from the translated post's `banner_alt`. The cause of the English card `alt` text is not yet traced: either the card reads the English value, or the locale post left `banner_alt` untranslated. Retiring the regex patches altogether stays in WP-S1.2 (M8), because it needs template i18n in ssg.
- **Files:** `_data/i18n/*/strings.json`, `topics.json`, `tags.json`, the theme templates for the named blocks, `scripts/lib/_lang_registry.py`.
- **Interface:** new `strings.json` keys, one per block.
- **Test first:** WP-I2's report over today's build is the failing list; a unit test that a missing key raises.
- **Done when:** WP-I2 passes for `fr`, then for every locale D28 indexes.
- **Gate:** WP-I2.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** L (4 d, plus review of the new strings) · **Depends on:** WP-I2 · **Owner:** Sebastien Rousseau

#### WP-I4 (P0.14). Index translated pages one by one

- **Mark:** Added (replaces the locale-wide review of WP-N5) · **State:** **BLOCKED** (D28)
- **Problem:** F51: indexing is decided per locale, so one decision adds or removes hundreds of unreviewed pages at once.
- **Change:** every translated post carries `translation: machine | reviewed`, with `reviewed_by` and `reviewed_at` (written as `machine` by `translate_post.py`). Static pages and hubs keep the existing `reviewed` flags in `_data/i18n/<lang>/*.json`. A page is indexable only when its locale is in `_data/seo/locale-indexing.json` and the page is `reviewed`. Every other page keeps `noindex, follow`, stays out of the sitemaps and out of the hreflang clusters; the existing `locale_indexing` and `prune_sitemaps` passes and `test_hreflang_reciprocity.py` already enforce that for any page marked `noindex`. A machine-translated page shows a one-line notice in its language that it is translated from the English original, and the notice names the reviewer once someone has reviewed it.
- **Files:** `scripts/postbuild/postbuild_lib/locale_indexing.py`, `scripts/editorial/translate_post.py`, the theme article layout, `tests/unit/test_seo_recovery_passes.py`.
- **Interface:** front-matter keys `translation`, `reviewed_by`, `reviewed_at`; `is_indexable(lang, page)`.
- **Test first:** a `reviewed` French post in a listed locale is indexable; a `machine` one in the same locale is `noindex`, absent from the sitemap and from every hreflang cluster. Both fail today.
- **Done when:** the sitemap's non-English URLs are exactly the reviewed pages of the listed locales.
- **Gate:** the unit tests plus `test_sitemap_indexable.py`.
- **Breaking:** with D28 A, every translated page leaves the index until it is reviewed; the pages stay published.
- **Rollback:** revert the pass; `locale-indexing.json` alone decides again.
- **Effort:** M (2 d) · **Depends on:** D28 · **Owner:** Sebastien Rousseau

#### WP-I6 (P0.15). Staged index reset and graduation

- **Mark:** Added · **State:** **BLOCKED** (D28, WP-N3)
- **Problem:** F1, F51.
- **Change:** with D28 A: amend ADR-0015, set `locale-indexing.json` to `en`, and record the before counts from the weekly report. Once English impressions recover toward the 2026-07-01 to 09-10 run rate, index French first: its top 15 to 20 articles by pre-demotion clicks, each reviewed, plus the home. Hold that for 60 days. Then add the next locale by its clicks before the demotion (zh-hant, ru, ko, es), each one only if English impressions hold. Do not use the Removals tool (section 13).
- **Files:** `docs/adr/0015-url-freeze-and-english-only-index.md`, `_data/seo/locale-indexing.json`, `tests/unit/test_seo_recovery_passes.py`.
- **Interface:** none.
- **Test first:** not applicable; the weekly report records the counts before and after each step.
- **Done when:** the sitemap holds English plus reviewed pages only, and each graduation has its 60-day result in section 1. A step moves forward only if at least 80 % of its pages are indexed, under 10 % are "Crawled, currently not indexed", and English impressions have not fallen.
- **Gate:** `test_seo_recovery_passes.py` pins the listed locales; WP-N3 report.
- **Breaking:** translated pages leave the index and stay published.
- **Rollback:** list the locale again.
- **Effort:** S (0.5 d per step) · **Depends on:** D28, WP-I4, WP-N3 · **Owner:** Sebastien Rousseau

#### WP-I7 (P1.30). One article entity per page, linked to its original

- **Mark:** Added · **State:** **OPEN** (F54)
- **Problem:** F54.
- **Change:** first find why three types are emitted (the news sitemap may rely on `NewsArticle`), then emit one article entity per page. Translations add `translationOfWork` pointing to the English `#article`, and the English page adds `workTranslation` for indexable translations only. Google documents neither property, so the gain is inferred, and this item comes after WP-I1 to WP-I6.
- **Files:** the JSON-LD generator and its tests.
- **Interface:** none.
- **Test first:** `validate_jsonld.py` over a built article counts one article entity; 3 today.
- **Done when:** that test passes and the Rich Results Test shows no new error.
- **Gate:** `validate_jsonld.py`.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-I8 (P1.31). Medium canonical audit

- **Mark:** Added · **State:** **PARTIAL** (87 of 89 checked on 2026-12-10; the record for `aa9df79969d2` corrected; left to the owner: the 2 `generativeai.pub` stories, and optionally the 18 `index.html` canonicals edited to `/<slug>/` in each story's Advanced settings)
- **Problem:** F55: a Medium copy whose canonical is not the site can rank ahead of the original while the site is held down.
- **Change:** a script lists the 89 story URLs from `_data/medium/publications.json` with the canonical each should declare; the owner opens each story (or its Advanced settings) and records the result; any wrong canonical is corrected in Medium.
- **Files:** `scripts/editorial/medium_canonicals.py` (new), `docs/seo-runbook.md`.
- **Interface:** none.
- **Test first:** the script's output for the fixture record matches the expected URL list.
- **Done when:** 89 of 89 recorded as correct in the runbook. The script is still to write, so the check reruns when a story is added.
- **Gate:** none in CI; checked again whenever a story is added.
- **Breaking:** none.
- **Rollback:** not applicable.
- **Effort:** S (0.5 d plus the owner's check) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-A1. English content audit

- **State:** **BLOCKED** (D2: needs two Search Console CSV exports)
- **Problem:** F1, F25.
- **Change:** a sheet of every English article with a recommendation (keep, refresh, merge into, noindex), built from the two CSVs (2026-06-01 to 09-10, last 28 days) plus tag and title n-gram overlap; your final call goes into `_data/editorial/audit-2026-12.yml`; the top 20 refreshes get first-hand detail, primary sources and a real `last_reviewed`. Off-topic posts (music, consumer AI) leave the pillar hubs and stop being translated. Merges need an ADR-0015 amendment because they change URLs; until then a merged page gets `noindex, follow` and a prominent link to the survivor.
- **Files:** `scripts/editorial/content_audit.py` (new), `_data/editorial/audit-2026-12.yml`, `_posts/*.md`.
- **Interface:** audit file schema `{url, impressions_before, impressions_now, recommendation, decision, survivor}`.
- **Test first:** the script on a fixture CSV pair produces the expected recommendations for a keep, a merge and a noindex case.
- **Done when:** every English article has a decision, the decisions are applied, and the first eight weekly reports (WP-N3) after them are in section 1.
- **Gate:** a validation test that fails when a page marked `noindex` in the audit file is in the sitemap.
- **Breaking:** pages marked noindex leave search; URLs stay.
- **Rollback:** remove the noindex flag per page.
- **Effort:** M (3 d agent, plus your review) · **Depends on:** D2, WP-N3 · **Owner:** Sebastien Rousseau

#### WP-A2. A cadence and a consolidation rule

- **State:** **OPEN** (F24; D1)
- **Problem:** F24.
- **Change:** per D1, write the cadence into `docs/daily-publishing.md` and the `/publish-today` command; the command requires each new post to name the post it displaces or merges, or to declare itself a canonical piece; a translation is generated only after the English page earns 100 impressions in 28 days (SEO 2.3 suggestion), once the i18n gates are reworked to allow it (ADR-0015 decision 5 names that as a separate decision).
- **Files:** `.claude/commands/publish-today.md`, `scripts/editorial/publish-daily.sh`, `docs/daily-publishing.md`, `_drafts/`.
- **Interface:** front-matter key `displaces:` or `canonical: true`.
- **Test first:** a unit test that fails a new post lacking both keys.
- **Done when:** the queue in `_drafts/` matches the cadence for the next four weeks.
- **Gate:** the unit test in Static analysis.
- **Breaking:** none.
- **Rollback:** revert the rule.
- **Effort:** S (1 d) · **Depends on:** D1 · **Owner:** Sebastien Rousseau

#### WP-N5. Review the indexed locales

- **Mark:** Modified (plan 4: the review sheets stay; whether a page is indexed is now decided per page by WP-I4, and the 2027-01-15 deadline holds only under D28 B) · **State:** **BLOCKED** (D6, D28: needs reviewers)
- **Problem:** F23.
- **Change:** per-locale review sheets (`review/<lang>.csv` exist on an older branch) for the home and static patches and the 48 tag descriptions; a reviewer flips `reviewed: true`; a validation test fails when an indexed locale has unreviewed pages after 2027-01-15, at which point the locale goes back to noindex per D6.
- **Files:** `review/<lang>.csv`, `_data/i18n/<lang>/*.json`, `_data/seo/locale-indexing.json`, `tests/validation/test_indexed_locales_reviewed.py`.
- **Interface:** `reviewed` flag per entry.
- **Test first:** the new test fails today for all 12 indexed locales (with the date set to today).
- **Done when:** every indexed locale passes the test or is noindex.
- **Gate:** the validation test.
- **Breaking:** a locale may leave the index.
- **Rollback:** re-add it to `locale-indexing.json`.
- **Effort:** S (1 d agent) plus reviewer time · **Depends on:** D6 · **Owner:** Sebastien Rousseau

#### WP-SEO1. Title and description lengths

- **State:** **OPEN** (F36, CLAIMED)
- **Problem:** F36: the `<title>` element ignores `seo_title`.
- **Change:** the theme head prefers `seo_title`; `check_unique_titles.py` also fails titles over 60 and descriptions over 160 characters on indexed pages; titles get "Topic phrase · Sebastien Rousseau" form.
- **Files:** theme head partial, `scripts/seo_and_audit/check_unique_titles.py`, front matter of the offenders.
- **Interface:** none.
- **Test first:** the extended check over today's build reports the current offender counts.
- **Done when:** 0 offenders on indexed pages.
- **Gate:** `check_unique_titles.py` in CI.
- **Breaking:** none; titles change, URLs do not.
- **Rollback:** revert.
- **Effort:** M (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-SEO2. Generated social cards

- **State:** **OPEN** (F20)
- **Problem:** F20.
- **Change:** rasterise ssg's 1200 by 630 SVG `og_image` cards to PNG at build time (title, pillar, name, locale), self-hosted under `/_og/`; `og:image:alt` and dimensions set. If ssg does not ship rasterising, a site post-build step does until the ssg plan absorbs it.
- **Files:** `scripts/postbuild/og_cards.py` (new) or ssg config, theme head.
- **Interface:** `/_og/<slug>.png`.
- **Test first:** a validation test failing when an indexed page's `og:image` is not a same-origin PNG of 1200 by 630 (fails on home today).
- **Done when:** the test passes; LinkedIn post inspector shows the card.
- **Gate:** post-build validation.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** M (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-SEO3. Markdown twins

- **State:** **OPEN** (F21)
- **Problem:** F21.
- **Change:** write the source Markdown (front matter stripped) beside each English article and paper as `index.md`, linked by `<link rel="alternate" type="text/markdown">`; `llms.txt` links them.
- **Files:** `scripts/postbuild/markdown_twins.py` (new), theme head.
- **Interface:** `/<slug>/index.md`.
- **Test first:** a validation test failing when an article lacks its twin.
- **Done when:** every English article has one and the test passes.
- **Gate:** post-build validation.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-P1. Console actions

- **Mark:** Modified (plan 4: adds the 404 validation after WP-I5) · **State:** **BLOCKED** (needs your Google, Bing and Cloudflare logins; F37)
- **Problem:** F37 and the recovery steps that only a console can do.
- **Change:** in order: Cloudflare Crawler Hints on, and bot settings checked so they do not override `robots.txt` (`curl -A "OAI-SearchBot" -I` returns 200); Search Console sitemap resubmit (expect about 2,953 URLs) and removal of any dropped-locale sitemap; Validate fix on "Server error (5xx)" (retired `/api/pdf/` URLs, now 301; validation started 2026-11-23) and "Page with redirect", and on "Not found (404)" once WP-I5 ships; URL inspection for the top 10 English pages, at most 10 a day; Bing sitemap resubmit and a new Site Scan; never the Removals tool for dropped locales.
- **Files:** none; record dates in `docs/seo-runbook.md`.
- **Interface:** none.
- **Test first:** not applicable: record the Search Console counts before each action.
- **Done when:** each action has a date in the runbook and the "Page with redirect" count is falling in the weekly report.
- **Gate:** WP-N3 report.
- **Breaking:** none.
- **Rollback:** not applicable.
- **Effort:** S (0.5 d) · **Depends on:** WP-N3 · **Owner:** Sebastien Rousseau (owner only)

### Milestone M6 (v0.0.80): ISO 20022 MCP Suite pages

The product pages this site carries for the suite. Every surface lands inside the site's constraints: CSP `default-src 'self'`, JS extracted to `/_csp/` with SRI, pa11y AAA on both themes, no backend, progressive enhancement, generators own the structure (`build_iso20022_mcp.py`), outbound links only once live.

#### WP-WS2. Tool Schema Explorer

- **State:** **PARTIAL** (F32: reference has 14 `h2`, no filter)
- **Problem:** F32.
- **Change:** `build_iso20022_mcp.py` emits `/iso20022-mcp/tools.json` (every tool of the nine servers with input and output schema and an example call); a client-side explorer filters by server, message type and capability in under 50 ms, deep-links `#tool=<name>`, highlights schemas with a self-hosted tokenizer and offers "copy as MCP call"; the long reference stays as the no-JS and SEO surface; the JSON is linked as the agent-readable contract.
- **Files:** `scripts/generators/build_iso20022_mcp.py`, `scripts/generators/render_mcp_reference.py`, `assets/js/mcp-explorer.js`, `tests/unit/test_build_iso20022_mcp.py`.
- **Interface:** `/iso20022-mcp/tools.json` (versioned schema).
- **Test first:** a generator test asserting the JSON lists every tool the servers register (fails today: no file).
- **Done when:** all tools indexed, filter under 50 ms on the full set, AAA green, JS-off page complete; added `/_csp` JS under 120 KB gzipped for WS1 and WS2 together.
- **Gate:** generator unit test; pa11y; bundle-size check in post-build.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** M (3 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-WS3. Compliance Pack

- **State:** **OPEN** (F31; F44 drops the countdown)
- **Problem:** F31.
- **Change:** a build-generated PDF and JSON pack: standards coverage (ISO 20022 message families, CBPR+, DORA mapping), SBOM and Sigstore provenance, security posture, licence, generated from the same sources as the tests so it cannot overstate coverage; build-time status chips (not live-fetched badges) from CI and Sigstore state; offered after the "safe by design" section with an optional Formspree e-mail for updates. The CBPR+ countdown is DROPPED (deadline passed); a PQC key-dates table replaces it.
- **Files:** `scripts/generators/build_compliance_pack.py` (new), `assets/`, `build_iso20022_mcp.py`.
- **Interface:** `/iso20022-mcp/compliance-pack.pdf`, `/iso20022-mcp/compliance-pack.json`.
- **Test first:** a test that the JSON's server count and versions equal the suite's `server.json` versions.
- **Done when:** both files download, agree with each other and with the suite's latest release, and add no external request.
- **Gate:** generator test; link audit.
- **Breaking:** none.
- **Rollback:** remove the files and CTA.
- **Effort:** M (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-WS5. Run it anywhere: Docker and Codespaces

- **State:** **PARTIAL** (F33; registry listings exist under `io.github.sebastienrousseau/*`)
- **Problem:** F33.
- **Change:** in the iso20022-mcp repository: a container image with attestation and a `.devcontainer`; on the hub, a "Run it anywhere" strip with the Docker one-liner and a Codespaces button, added only once both work; mcp.so listing.
- **Files:** iso20022-mcp: `Dockerfile`, `.devcontainer/`; site: `build_iso20022_mcp.py`.
- **Interface:** `docker run ghcr.io/sebastienrousseau/iso20022-mcp:<version>`.
- **Test first:** the link audit fails on the strip's links until the image and devcontainer exist.
- **Done when:** the one-liner starts the suite on a clean runner and Codespaces boots it.
- **Gate:** link audit; the suite's CI.
- **Breaking:** none.
- **Rollback:** remove the strip.
- **Effort:** M (2 d, mostly in the suite repository) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-MCP1. A real MCP endpoint over the site corpus

- **State:** **OPEN** (F22)
- **Problem:** F22.
- **Change:** `workers/mcp.js` answers JSON-RPC over Streamable HTTP (sessionless, per the 2026-07-28 MCP revision): `initialize`, `resources/list`, `resources/read` and a `search` tool over the search index; the REST routes under `/mcp/v1/` stay as aliases; Cloudflare bot rules allow POST from MCP clients to `/mcp`.
- **Files:** `workers/mcp.js`, `workers/test_mcp.mjs`, `workers/wrangler.toml`, `/.well-known/` discovery file.
- **Interface:** `POST https://sebastienrousseau.com/mcp`.
- **Test first:** a Worker test sending `initialize` expects a JSON-RPC result (fails today: REST only).
- **Done when:** an MCP client (passmcp or the official inspector) connects and searches the live corpus.
- **Gate:** `Worker tests`; a `deploy-drift` probe sending `initialize`.
- **Breaking:** none.
- **Rollback:** redeploy the previous Worker version.
- **Effort:** M (3 d) · **Depends on:** WP-S3.1 · **Owner:** Sebastien Rousseau

#### WP-WS1. The pain.001 Playground

- **State:** **BLOCKED** (D9)
- **Problem:** the simulator is a guided demo (`iso20022-simulator.js`, about 41 KB), not a builder.
- **Change:** if D9 says build: extend the simulator into a form-driven `pain.001.001.09` builder with live XML, structural validation (mandatory tags, IBAN checksum, ISO 4217, amount scale), three error classes inline, `Blob` download and copy; sample data only, labelled "not for production submission"; one message type, done well.
- **Files:** `assets/js/iso20022-simulator*.js`, `tests/unit/mcp-simulator/`.
- **Interface:** none outside the page.
- **Test first:** golden tests for the happy path and the three error classes.
- **Done when:** schema-valid output for the happy path, AAA on the form, bundle under 60 KB gzipped, SRI intact.
- **Gate:** simulator unit tests; pa11y; bundle check.
- **Breaking:** none.
- **Rollback:** revert to the scenario simulator.
- **Effort:** L (5 d) · **Depends on:** D9, WP-WS2 · **Owner:** Sebastien Rousseau

#### WP-WS6. Product identity to the AAA gate

- **State:** **OPEN** (WS6)
- **Problem:** the hub uses site tokens; the "terminal" identity proposed in WS6 is a contrast trap.
- **Change:** a scoped page theme on design-system v2 tokens: a terminal component for commands, schemas and tool calls, tabular numerals, the brand blue as the single accent; every text and background pair at 7:1 in light and dark, checked by computed colours.
- **Files:** theme CSS for the hub, `design-system.mjs` checks.
- **Interface:** none.
- **Test first:** the computed-colour audit run on a prototype lists any pair under 7:1.
- **Done when:** the audit is clean on both themes and visual regression baselines are refreshed.
- **Gate:** pa11y; `design-system.mjs`; visual regression.
- **Breaking:** none.
- **Rollback:** revert the theme commit.
- **Effort:** M (2 d) · **Depends on:** WP-WS2 · **Owner:** Sebastien Rousseau

### Milestone M7 (v0.0.81): authority

Makes every claim verifiable and every artefact citable; the external half is earned. Starts after M5 so the corpus being promoted is the consolidated one.

#### WP-G1. Pillar hubs to the template

- **State:** **PARTIAL** (F42: 14 `/topics/<slug>/` hubs exist)
- **Problem:** F42.
- **Change:** the ISO 20022, post-quantum, AI governance and open-source hubs follow one template: H1 and a 40 to 60 word answer-first summary, a key-dates table, self-contained explainer sections, FAQ (visible HTML, no FAQ rich-result markup), auto-generated cluster list, primary sources and an updated date, pillar newsletter CTA; every cluster article links its hub in the first 150 words.
- **Files:** topic-hub generator, `_data/taxonomy.yml`, `tests/validation/test_hub_template.py` (new).
- **Interface:** existing `/topics/<slug>/` URLs (frozen).
- **Test first:** the template test fails on today's hubs.
- **Done when:** the four pillar hubs pass.
- **Gate:** post-build validation.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** M (3 d plus your first-hand detail) · **Depends on:** WP-A1 · **Owner:** Sebastien Rousseau

#### WP-G2. Open-data trackers

- **State:** **OPEN** (Plan v5 G-2)
- **Problem:** the site lacks the canonical, dated references the cited benchmark sites have.
- **Change:** an ISO 20022 market-infrastructure tracker and a payments PQC-readiness tracker: one page per row, dates and primary sources, CSV and JSON downloads, Dataset schema, charts rendered only from committed CSV.
- **Files:** `_data/trackers/*.csv`, tracker generator, `tests/validation/`.
- **Interface:** `/data/trackers/<name>.{csv,json}` and page URLs fixed at first publish.
- **Test first:** a validation test that fails a tracker row without `source_url` and date.
- **Done when:** both trackers live with at least 20 sourced rows each.
- **Gate:** validation test; `validate_jsonld.py` requires a Dataset node.
- **Breaking:** none.
- **Rollback:** unpublish (noindex) the pages; URLs stay under the freeze.
- **Effort:** L (5 d) · **Depends on:** WP-G1 · **Owner:** Sebastien Rousseau

#### WP-G3. ISO 20022 message references

- **State:** **OPEN** (Plan v5 G-3)
- **Problem:** definitional pages are what answer engines quote; the glossary has no per-message references.
- **Change:** 11 plain-English references (pacs.008, pain.001, camt.053 and others), each with fields, examples generated by the suite, and a copyright gate that fails on copied ISO text.
- **Files:** `_data/references/`, generator, copyright-gate test.
- **Interface:** reference URLs fixed at first publish.
- **Test first:** the copyright gate fails on a fixture containing a verbatim ISO definition.
- **Done when:** 11 references live and gated.
- **Gate:** the copyright gate.
- **Breaking:** none.
- **Rollback:** noindex.
- **Effort:** M (3 d) · **Depends on:** WP-WS2 · **Owner:** Sebastien Rousseau

#### WP-S8.2. Verified numbers

- **State:** **OPEN** (F35)
- **Problem:** F35.
- **Change:** the profile's metrics job publishes the queries and raw registry responses with a timestamp as `metrics-sources.json`; every rendered figure links to it and to the registry page; speaking entries require a `programme_url`.
- **Files:** `workers/live-kpi.js`, `_data/proof/speaking.yml`, validator, profile repository `tools/metrics.py`.
- **Interface:** `/data/metrics-sources.json`.
- **Test first:** a validator that fails a rendered figure without a source link (fails today).
- **Done when:** the validator passes on home and `/trust/`.
- **Gate:** post-build validation.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S8.3. The scorecard as a specification

- **State:** **OPEN** (D10)
- **Problem:** the Quantum-Safe Banking Scorecard is self-asserted; a working group can adopt a spec, not an article.
- **Change:** `spec/qsbs-1.0.md` with the four percentages defined operationally, a JSON schema for a self-assessment, the `index-scorecard` component as the reference implementation, a changelog and an issue label; then the submission chosen in D10.
- **Files:** `spec/qsbs-1.0.md`, `spec/qsbs-1.0.schema.json`, scorecard page generator.
- **Interface:** spec URL and schema `$id`.
- **Test first:** the reference implementation validates a fixture self-assessment against the schema.
- **Done when:** v1.0 published; measure: one organisation publishes a self-assessment.
- **Gate:** schema test in CI.
- **Breaking:** none.
- **Rollback:** mark the version withdrawn.
- **Effort:** M (5 d) · **Depends on:** D10 · **Owner:** Sebastien Rousseau

#### WP-S8.4. Corrections log and trust footer

- **State:** **OPEN** (F34; Plan v5 G-7)
- **Problem:** F34.
- **Change:** `_data/corrections.yml` rendered on `/editorial/#corrections` and linked from a trust footer with the views disclosure, the Sigstore and OpenSSF signals; one annual calibration piece against the site's own earlier claims.
- **Files:** `_data/corrections.yml`, editorial generator, theme footer.
- **Interface:** `/editorial/#corrections`.
- **Test first:** a validation test that fails when the log is empty in a calendar year after 2026.
- **Done when:** the log has its first dated entry.
- **Gate:** validation test.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S8.5. An artefact per claim

- **State:** **OPEN** (RX5P S8.5)
- **Problem:** index articles cite numbers without a committed dataset or archived source.
- **Change:** every index article declares `dataset_table`; every deadline carries `source_url` and an archived snapshot under `_data/proof/snapshots/`; `validate_jsonld.py` fails an index page without a Dataset node.
- **Files:** `_posts/` index articles, `validate_jsonld.py`.
- **Interface:** front-matter `dataset_table`, `source_url`.
- **Test first:** the extended validator fails today's index pages that lack a Dataset node.
- **Done when:** it passes.
- **Gate:** `validate_jsonld.py`.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-G5. Research series and expert block

- **State:** **OPEN** (Plan v5 G-5, G-6)
- **Problem:** nine indices are separate pieces; there is no media kit.
- **Change:** consolidate the nine indices into three quarterly series with a January flagship report; an expert block (topics, quotes on file, availability) and a media kit page.
- **Files:** `_posts/`, `_data/proof/`, new pages.
- **Interface:** URLs fixed at first publish.
- **Test first:** not applicable for prose; a link test for the media kit assets.
- **Done when:** series pages and the media kit live.
- **Gate:** link audit.
- **Breaking:** none (old index posts keep URLs, ADR-0015).
- **Rollback:** noindex.
- **Effort:** M (3 d plus writing) · **Depends on:** WP-A1, D1 · **Owner:** Sebastien Rousseau

#### WP-S8.6. KyberLib technical note

- **State:** **OPEN** (RX5P S8.6)
- **Problem:** "maintainer of popular crates" is not "standards contributor".
- **Change:** a short note on KyberLib's ACVP results and KyberSlash mitigations, submitted to the NIST PQC forum and arXiv (cs.CR); listed on `/papers/` with its identifier.
- **Files:** `/papers/` data.
- **Interface:** none.
- **Test first:** not applicable.
- **Done when:** submitted; measure: one citation outside your own properties.
- **Gate:** none (external).
- **Breaking:** none.
- **Rollback:** not applicable.
- **Effort:** S (2 d writing) · **Depends on:** none · **Owner:** Sebastien Rousseau (owner only; submissions are yours to send)

#### WP-G8. Distribution and the AI prompt panel

- **State:** **OPEN** (Plan v5 G-8, G-9; SEO plan Phases 9 and 10)
- **Problem:** no recorded baseline of AI answers that cite the site.
- **Change:** a monthly panel of 20 prompts (five per pillar plus "Who is Sebastien Rousseau?") across ChatGPT with search, Claude, Perplexity, Gemini, Copilot and Google AI Overviews, logged in `_data/proof/ai-panel.csv` (mentioned, cited with link, accurate); per-release outreach checklist; package homepages on crates.io, PyPI and npm point to the site's package pages.
- **Files:** `_data/proof/ai-panel.csv`, `docs/seo-runbook.md`.
- **Interface:** none.
- **Test first:** not applicable; record month one as the baseline.
- **Done when:** three months recorded and the mention rate charted on `/trust/`.
- **Gate:** a data-file age check (fails when the last row is over 40 days old).
- **Breaking:** none.
- **Rollback:** not applicable.
- **Effort:** S (0.5 d a month) · **Depends on:** WP-N3 · **Owner:** Sebastien Rousseau (owner only)

#### WP-C1. Home to seven sections

- **State:** **OPEN** (F29; D16)
- **Problem:** F29.
- **Change:** apply the 2026-11-08 visual direction: seven sections, "Get in touch" as the only primary CTA, hero option A; a build assertion caps home sections at 7 and CTA labels at the agreed set.
- **Files:** theme home layout, `regen_homepage.py`, `tests/unit/` cap test.
- **Interface:** none.
- **Test first:** the cap test fails on today's 9 sections.
- **Done when:** the cap test passes and baselines are refreshed.
- **Gate:** the cap test; visual regression.
- **Breaking:** none.
- **Rollback:** revert the theme commit.
- **Effort:** M (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S8.7. A second maintainer

- **State:** **OPEN** (F30)
- **Problem:** F30.
- **Change:** `MAINTAINERS.md` with the role; `CODEOWNERS` with the owner so the gap shows; a quarterly release cut end to end by the second person; required reviews on from their first merged PR.
- **Files:** `MAINTAINERS.md`, `.github/CODEOWNERS`, branch protection.
- **Interface:** none.
- **Test first:** Scorecard Code-Review 0 today.
- **Done when:** two names in `MAINTAINERS.md` and `required_approving_review_count` is 1.
- **Gate:** branch protection; Scorecard.
- **Breaking:** merges need a review.
- **Rollback:** lower the review count.
- **Effort:** S (0.5 d) plus finding the person · **Depends on:** none · **Owner:** Sebastien Rousseau (owner only)

### Milestone M8 (v0.0.82 and later): retire the compensating layer

Each retirement waits on an ssg release from the ssg Implementation Plan and ships as one PR whose gate is the byte-identical rebuild plus the full validation suite (ADR-0003: never mutate committed source).

#### WP-S1.2. Retire passes as ssg absorbs them

- **State:** **BLOCKED** (on ssg releases; F28)
- **Problem:** F28.
- **Change:** in order: `postbuild_assets.py` and `csp.py` (after ssg's per-page CSP), `schemas.py` and most of `seo.py` (after layout-keyed JSON-LD), `build_lang_feeds.py` (after the site index), `fix_escaped_ssg_html.py`, `fix_cdn_urls.py`, `fix_lang_switcher.py` (after ssg's in-tree compile stage), `build_translations/` (after locale subtrees from data), `redirects.py` (after aliases), the TOC code (after StaticWeaver TOC).
- **Files:** `scripts/postbuild/`, `build.sh`.
- **Interface:** none.
- **Test first:** for each pass, a differential test: build with the pass and with ssg's native output, byte-identical.
- **Done when:** no `fix_*` module remains and `build.sh` is under 200 lines.
- **Gate:** Reproducible build and the validation suite.
- **Breaking:** none if the differential holds.
- **Rollback:** restore the pass (one revert each).
- **Effort:** L (1 d per pass, about 10 d) · **Depends on:** ssg plan WP-G1.5 (CSP), WP-G1.6 (JSON-LD), WP-G1.7 (locale subtrees), WP-G1.4 (compile stage), WP-G1.3 (site index), [ssg Implementation Plan](https://claude.ai/artifact/XsMrhSeH9Y7MiRPhw6knmg) · **Owner:** Sebastien Rousseau

#### WP-S4.3. Tests stop mutating `public/`

- **State:** **OPEN** (RX5P S4.3; CLAIMED 2026-10-08)
- **Problem:** the translations smoke re-renders pages and re-stamps CSP hashes inside `public/`.
- **Change:** those tests work on a `tmp_path` copy of a sampled `public/` subset.
- **Files:** `tests/conftest.py`, the affected tests.
- **Interface:** none.
- **Test first:** `./build.sh; cp -r public public.before; pytest; diff -r public public.before` is non-empty today.
- **Done when:** the diff is empty, asserted in CI.
- **Gate:** a CI step running the diff.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (2 d) · **Depends on:** none · **Owner:** Sebastien Rousseau

#### WP-S2.5. Page weight

- **State:** **OPEN** (F40, CLAIMED)
- **Problem:** F40.
- **Change:** re-measure an article; merge JSON-LD into one `@graph`; split the 184 KB stylesheet into a critical shell and per-layout extras (the articles layout carried 50 KB of speaking and MCP rules on 2026-10-06).
- **Files:** theme CSS, JSON-LD generators.
- **Interface:** none.
- **Test first:** `pageweight.py` with an article budget of 45 KB gzipped fails today (record the figure).
- **Done when:** an article is under 45 KB gzipped and Lighthouse mobile performance is 0.90 or above.
- **Gate:** `pageweight.py` in post-build; Lighthouse mobile.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** M (3 d) · **Depends on:** WP-S4.7 · **Owner:** Sebastien Rousseau

#### WP-S6.4. Provenance of the deployed tree

- **State:** **OPEN** (RX5P S6.4)
- **Problem:** a reader cannot prove which commit produced the page they see.
- **Change:** add the `public/` tarball and `build-manifest.json` as subjects of `attest-build-provenance`; publish the attestation id in `status.json`; `verify_deploy.py` checks the live manifest against it; `cosign sign-blob` over the manifest.
- **Files:** `.github/workflows/ci.yml`, `verify_deploy.py`.
- **Interface:** `/status.json` field `attestation`.
- **Test first:** `verify_deploy.py --attestation` fails today (no manifest, no subject).
- **Done when:** the check passes after deploy.
- **Gate:** post-deploy check.
- **Breaking:** none.
- **Rollback:** revert.
- **Effort:** S (1 d) · **Depends on:** WP-S7.2 · **Owner:** Sebastien Rousseau

#### WP-P2. Navigation tree test

- **State:** **OPEN** (F39)
- **Problem:** F39.
- **Change:** a first-click test of the five-item navigation (Insights, Open source, Speaking, About, Get in touch) with five target readers; at least 80 % success per label.
- **Files:** result recorded in `docs/audits/nav-tree-test-<date>.md`.
- **Interface:** none.
- **Test first:** not applicable.
- **Done when:** five sessions recorded with per-label success.
- **Gate:** none (people test); repeated after any nav change.
- **Breaking:** none.
- **Rollback:** not applicable.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau (owner only: needs readers)

#### WP-P3. Screen-reader pass and manual WCAG criteria

- **State:** **OPEN** (F38, F43)
- **Problem:** F38; F43 records that AAA is a differentiator, not the legal floor.
- **Change:** a script for NVDA plus Firefox and VoiceOver plus Safari over the role tabs, the lens, the simulator, the client picker and forms; the eight manual criteria recorded in `wcag-compliance.json` with dates; the Accessibility page states the target (WCAG 2.2 AAA where testable, AA as the legal floor), test date and known issues.
- **Files:** `docs/audits/screen-reader-<date>.md`, `wcag-compliance.json` source, accessibility page.
- **Interface:** none.
- **Test first:** a data-file age check that fails today (no record).
- **Done when:** both screen readers pass and the record is dated.
- **Gate:** the age check (90 days).
- **Breaking:** none.
- **Rollback:** not applicable.
- **Effort:** S (1 d) · **Depends on:** none · **Owner:** Sebastien Rousseau (owner only: needs a person)

#### WP-S1.5. Localised static slugs for seven locales

- **State:** **DROPPED** (ADR-0015 decision 2 froze published URLs on 2026-11-21)
- **Problem:** fa, mr, ta, te, ms, el, hu use English static slugs.
- **Change:** none while the freeze holds.
- **Files:** none.
- **Interface:** none.
- **Test first:** not applicable.
- **Done when:** not applicable.
- **Gate:** `check_url_freeze.py` blocks it.
- **Breaking:** not applicable.
- **Rollback:** not applicable.
- **Effort:** none · **Depends on:** an ADR-0015 amendment · **Owner:** Sebastien Rousseau

## 11. Release map

| Release | Milestone | Work packages | Breaking | Categories lifted | Target |
|----|----|----|----|----|----|
| none (settings and a CI check, rides the next PR) | WP-E0 | WP-E0 | No | C7, C13 | 2026-12-02, now |
| 0.0.75 | M1 | WP-R1, WP-N3, WP-F7, WP-F8, WP-D1 | No | C2, C4, C11, C12, C13 | 2026-12 (first week) |
| 0.0.76 | M2 | WP-S3.1, WP-S1.4, WP-S7.1, WP-S3.2, WP-S3.7 | No | C7, C11, C13 | 2026-12 |
| 0.0.77 | M3 | WP-S2.1, WP-S2.2, WP-S2.3, WP-S3.4, WP-S3.5, WP-S3.6 | No | C6, C7 | 2026-12 |
| 0.0.78 | M4 | WP-S7.2, WP-S4.7, WP-S2.6, WP-SC1, WP-S5.1, WP-S7.5 | No | C1, C2, C6, C9, C13 | 2027-01 |
| next after \#588 | M5 | WP-I1, WP-I5, WP-I2, WP-I3, WP-I4, WP-I6, WP-I7, WP-I8, then WP-A1, WP-A2, WP-N5, WP-SEO1, WP-SEO2, WP-SEO3, WP-P1 | Translated pages leave the index and stay published (WP-I1; WP-I4 and WP-I6 under D28) | C10, C11, C14 | 2026-12 to 2027-01 |
| 0.0.80 | M6 | WP-WS2, WP-WS3, WP-WS5, WP-MCP1, WP-WS6, WP-WS1 (if D9) | No | C11, C12 | 2027-02 |
| 0.0.81 | M7 | WP-G1, WP-G2, WP-G3, WP-S8.2, WP-S8.3, WP-S8.4, WP-S8.5, WP-G5, WP-S8.6, WP-G8, WP-C1, WP-S8.7 | No | C8, C11, C12, C14 | 2027-03 |
| 0.0.82+ | M8 | WP-S1.2, WP-S4.3, WP-S2.5, WP-S6.4, WP-P2, WP-P3 | No | C3, C4, C6, C9, C10 | Follows the ssg plan |

**This week (2026-12-10):** WP-I1 and WP-I5, which need no decision; the owner decides D28 and adds the Search Console secret (WP-N3); tag v0.0.76 to v0.0.79 (WP-R1). Version numbers in the map above are no longer reserved (D25): each milestone ships in whichever release carries it.

## 12. Risks

| Risk | Likelihood | Impact | Mitigation | Trigger to act |
|----|----|----|----|----|
| Google does not lift the demotion for months | High | High | Consolidate (WP-A1), slow the cadence (WP-A2), measure weekly (WP-N3); judge on locale and page trends, not days | No English recovery by the first core update after WP-A1 lands |
| The 12 re-indexed machine-translated locales deepen the demotion | Medium | High | ADR-0015 rule: they go first; WP-N5 deadline 2027-01-15 | English impressions fall in two consecutive weekly reports |
| Daily publishing continues to add scaled-content signals | High | Medium | D1 and the consolidation rule | Queue in `_drafts/` stays daily after D1 |
| A CI-held Cloudflare token is misused | Low | High | Token scoped to Workers Scripts on one account, `production` environment limited to `main`, rotation in the runbook | Any Worker deploy not from a `main` commit in `deploy-drift` |
| Tightening CSP breaks a page (search, labs, simulator, mermaid) | Medium | Medium | Inline-JS gate first, Playwright smoke per page type, one-command rollback | Any console CSP violation in the smoke |
| An ssg release changes output mid-plan | Low | Medium | Exact pin, bump in one change, nightly site-corpus job in the ssg plan | `ssg-version-check.yml` issue |
| The purity gate (WP-I2) blocks the daily build | Medium | Medium | It fails only on indexable non-English pages; under D28 A that set is empty until a page is reviewed | A red Build caused by WP-I2 on a content PR |
| An English-only index loses the locale clicks that remain | High | Low | 63 of 489 clicks came from the 22 locales already `noindex`, and the 12 others brought almost none since 2026-09-11; graduation (WP-I6) brings reviewed pages back | Locale clicks above 10 a week in the weekly report |
| Single maintainer: plan stalls when attention moves | High | Medium | Small milestones, each independently mergeable | No release for 30 days |
| Cloudflare bot settings block AI crawlers despite `robots.txt` | Medium | Medium | WP-P1 curl checks per user agent | A non-200 for any allowed bot |
| The measured scorecard is driven to its maximum and stops finding problems | Medium | Low | Retire a metric when it stops finding defects; keep each metric visible, never only the average | Two quarters with no metric change and no new finding |

## 13. Not in this plan

- New locales, a Fediverse inbox with HTTP-signature verification, and further CI gates before CI is halved: none drives acquisition or de-risking as much as the items above, and each adds build time (pipeline audit, 2026-10-08).
- `ai-plugin.json` and more `llms-ctx.txt` variants: AI crawlers request `llms.txt` in about 0.1 % of visits; effort goes to clean HTML, JSON-LD and a real MCP endpoint.
- Localised static slugs and any dated-URL migration: frozen by ADR-0015 (WP-S1.5 DROPPED).
- Testimonials: decided against on 2026-11-08 (D16); awards and real results instead.
- Google Business Profile and LocalBusiness schema: they suit businesses with premises; Person and Service schema are used instead.
- The Removals tool for dropped locales: it hides URLs for about six months and changes nothing about how the site is judged.
- Wikidata or Wikipedia entries unless independent sources establish notability.
- ssg compiler internals (single-pass pipeline, site index, in-tree compile stage, incremental builds): the ssg Implementation Plan.
- History rewriting of the 942 MB repository: shallow clones instead.
- Language-detection libraries (`fasttext`, `lingua-py`) for the purity gate: each is a new dependency (~/Code/AGENTS.md section 11), and the English site is a better reference for "left untranslated" than a statistical model (WP-I2).
- A switcher that hides the noindex locales from crawlers behind a script or a `<select>`: D19 keeps every locale in the switcher, Google's crawl-budget guidance concerns sites of a million pages or ten thousand that change daily (this site has about 15.5k known URLs), and a crawler that follows a link to a `noindex` page simply drops it.
- Reworking canonical, `hreflang`, `x-default`, `og:locale`, `dir` or `inLanguage`: already correct on live pages and held by `test_hreflang_reciprocity.py` and `test_sitemap_indexable.py` (section 5).

## 14. Definition of done

The plan is complete when:

- every category in section 7 meets its 10/10 bar on the default branch;
- every bar's gate is a required status check;
- the last two releases kept every category (no waivers);
- every claim in the README and docs points to the test or benchmark that proves it;
- the section 8 ceilings are lifted or still recorded with their reason.

## 15. Sources and plan history

- sebastienrousseau.com 10/10 UX, CRO and WCAG 2.2 Implementation Plan (primary; status checks of 2026-11-01 and 11-08, Plans v3 to v5, SEO recovery, design system v2, verification and new findings N1 to N10, Phases 1 to 3, quality gates): <https://claude.ai/artifact/VocXKZacvJYYrkUS2LTy7A> (read 2026-11-29).
- Homepage 10/10: SEO and AI Search Implementation Plan (2026-10-15; ssg capability table, live-site audit, Phases 0 to 10, decisions): <https://claude.ai/artifact/9bL4sqWZDfJgvEZdDBQbTg> (read 2026-11-29).
- Homepage Review and 10/10 Plan (2026-10-14; positioning, section order, "Read as", proof): <https://claude.ai/artifact/68PfQfn3NRPAMCXSaJw5gp> (read 2026-11-29).
- sebastienrousseau.com Pipeline Audit (2026-10-08; production defects, CI cost, supply chain, theme, 2027 landscape, brand and authority, roadmap): <https://claude.ai/artifact/PC9X5QMG8fSWEcGn4DwDP6> (read 2026-11-29).
- Measured Scorecard (2026-08-20; 35 metrics, "every metric names its command; unmeasured is excluded"): <https://claude.ai/artifact/FufecZdtS4ym2AWoUc78vi> (read 2026-11-29).
- Examination Report (2026-08-19; 21 findings, 19 fixed, gates added, corrections): <https://claude.ai/artifact/WZ5bZUxdWEz1rXvjvPmyMv> (read 2026-11-29).
- ISO 20022 MCP Suite Product-Page 10/10 Plan (validation, WS0 to WS6, constraints, risks): <https://claude.ai/artifact/8QhA7P3uEs7Q8fQqfKBFmC> (read 2026-11-29).
- Path to 10/10: Site and ssg Implementation Plan, site half (2026-10-08; categories 1 to 8, sequencing, definition of 10/10): <https://claude.ai/artifact/RX5PetmQvzfs4wnwU5eG7y> (read 2026-11-29).
- The owner's proposal for page-level indexing of translations, pasted in session on 2026-12-10 (claims checked in section 5).
- In-repository at `f1c52ed`: ADR-0015, CHANGELOG, `_data/profile.yml`, `docs/improvement-plan-2026.md`, `docs/institutional-brand-pivot-plan-2026.md`, `docs/developer-experience-plan-2026.md` (read 2026-11-29).

| Plan version | Date | Change |
|----|----|----|
| 1 | 2026-11-29 | First plan to the standard template, merging the eight sources above and re-verified against `f1c52ed`, the live site and GitHub on 2026-11-29 |
| 2 | 2026-12-02 | Status re-measured at `6defb0e`: expired certificate on the apex after the owner made the records DNS-only (F45, F46, D22, D23, WP-E0); milestones renumbered v0.0.75 to v0.0.82 because v0.0.67 to v0.0.74 went to content PRs \#563 to \#573; F6, F10 and F24 updated; the `ws` advisory fix (#572) recorded. Scores in section 7 not re-scored. |
| 3 | 2026-12-09 | Rendered copy only: the artifact was reformatted to the template (P0.1 to P2.17 numbering, five engineering categories); this file kept the plan 2 layout. |
| 4 | 2026-12-10 | Status re-measured at `f600495` with Search Console read in the owner's session; the owner's page-level indexing proposal checked claim by claim (section 5); F47 to F55 added; D28 added (D5 and D6 superseded by it once decided); M5 rebuilt around index hygiene and language purity (WP-I1 to WP-I8 added, WP-N5 and WP-P1 modified); WP-S2.1 done. Scores in section 7 not re-scored. |
