<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Fintech Monetisation Plan (£0 Stack: Rust SSG + Medium + Kit)

**Status:** Draft strategy plan (commercial complement to `docs/IMPLEMENTATION-PLAN.md` Section 4)
**As of:** 2026-12-28
**Owner:** Sebastien Rousseau
**Jurisdiction:** United Kingdom (UK GDPR, PECR, FCA FSMA 2000 s.21)

---

## 1. Strategic Thesis: Why Fintech Changes the £0 Playbook

Writing on wholesale banking, ISO 20022 payments, post-quantum cryptography, and applied AI governance sits in one of the highest-value B2B publishing niches on the internet. Unlike general consumer blogs that need tens of thousands of readers to generate meaningful income, a few hundred engaged banking and fintech professionals (product managers, enterprise architects, compliance leads, treasury directors, founders, engineers, and investors) support three high-margin revenue streams at **£0/month fixed cost**:

| Stream | Target Price Point | Audience Needed | Fixed Platform Cost |
| --- | --- | --- | --- |
| **B2B Newsletter Sponsorships** | £200 to £1,000+ per issue | 500 to 3,000 segmented B2B readers | £0 (static `/sponsor/` + `/media-kit/`) |
| **Expensable PDF Reference Kits / Toolkits** | £29 to £79 one-time | First 100+ segmented readers | £0/mo via Kit Commerce (3.5% + 30c per sale) |
| **Paid "Pro" Analyst Tier** | £15 to £25 / month | 250+ engaged readers | £0/mo via Kit Paid Newsletters (transaction fees only) |

### Alignment With Repository Principles

This plan preserves every non-negotiable invariant in `docs/IMPLEMENTATION-PLAN.md` Section 4 and `AGENTS.md`:

- **Open-source and public artefacts stay open and ungated**: open-source Rust/Python libraries, CSV/JSON open-data trackers (`/trackers/`), the ISO 20022 MCP Compliance Pack (`/iso20022-mcp/compliance-pack.pdf`), QSBS v1.0 specification (`/spec/qsbs-1.0/`), and CC BY 4.0 articles remain free and publicly accessible.
- **Zero third-party JavaScript and zero tracking cookies**: Kit signup uses a pure static HTML `<form method="post">` with zero Kit JS bundles, preserving `ADR-0017` hash-only CSP (`script-src`), WCAG 2.2 AAA contrast (`>= 7:1`), `44px` minimum tap targets, and cookie-free site operation.
- **Zero new repository dependencies**: no npm/pip packages added; PDF kits compile deterministically via existing stdlib Python tooling (`scripts/generators/build_compliance_pack.py` pattern).

---

## 2. Step-by-Step £0 Execution Plan

### Phase 1: Capture and Segment Readers on Rust `ssg` (Week 1)

1. **Create a free Kit account** (£0/month up to 10,000 subscribers).
   - Create one primary signup Form (double opt-in enabled for UK GDPR / PECR auditability).
   - Create one custom field / tag group `reader_role` with five values:
     - `Engineer`
     - `Product`
     - `Compliance & Risk`
     - `Investor`
     - `Curious Reader`
2. **Swap Formspree newsletter endpoint to pure zero-JS Kit HTML `<form>`**:
   - Keep `POST` submission (enforced by `tests/validation/test_conversion_forms.py`), zero inline JS (enforced by `tests/validation/test_no_inline_js.py`), and `<= 1` `.ap-newsletter` form per page with zero duplicate footer form when `<main>` already has an email form (`strip_duplicate_footer_newsletter`).
   - Add an accessible `<fieldset>` / `<select>` role selector (`"What best describes you?"`) using Skeletonic Core tokens so every subscriber is segmented on day one.
3. **Update Content Security Policy (`form-action`)**:
   - Extend `form-action` in `workers/lang-router.js` and `_layouts/*.html` (synced with `ssg-themes` `themes/academic` per `ADR-0014`) from:
     `form-action 'self' https://formspree.io;`
     to:
     `form-action 'self' https://formspree.io https://app.kit.com;`
   - Keep `https://formspree.io` for `/contact/` advisory enquiries and Compliance Pack update notifications.
4. **Update UK GDPR / PECR disclosures**:
   - Add Kit, Inc. as newsletter email processor in `_posts/privacy.md` (and `_data/i18n/fr/static_bodies.json`), stating lawful basis (explicit consent), double opt-in, one-click unsubscribe, and data retention.

### Phase 2: Bridge Medium to the Owned List (Ongoing)

1. **Keep Medium Partner Program active** (UK-eligible passive read-time payouts across *Banking On AI* and *Banking On Quantum*).
2. **Preserve canonical SEO discipline**: continue syndicating via `scripts/editorial/medium_syndicate.py`, recording every story in `_data/medium/publications.json`, and auditing canonicals via `scripts/editorial/medium_canonicals.py` so `sebastienrousseau.com` retains canonical credit.
3. **Monthly owned-list sync**: on the first Monday of each month, export the subscriber CSV from Medium Audience Stats and import consented addresses into Kit tagged `source:medium`.
4. **Lead-magnet CTA footer on every Medium story**: close each syndicated story with one direct link back to a high-utility free resource on `sebastienrousseau.com` (for example, the ISO 20022 `pacs.008` Structured-Address Checklist at `/resources-pacs008-checklist/`, the Quantum-Safe Readiness Checklist at `/resources-quantum-safe-readiness-checklist/`, or a downloadable architecture diagram pack) paired with the zero-JS Kit signup form.

### Phase 3: Launch the First £0 Monetisation Stream (Weeks 2 to 4)

Choose **one** stream first to keep execution focused, then layer the next two as subscriber volume grows:

#### Stream 1 (Fastest £0 Launch, Weeks 2 to 4): Paid Deep-Dive PDF Reference Kits via Kit Commerce
- **Economics:** £29 to £79 one-time (expensable under corporate L&D / engineering budgets); £0/month platform cost (Kit Commerce takes 3.5% + 30c per sale).
- **Candidate Launch Kits** (packaged from existing pillar research plus dedicated architecture diagrams, checklists, and executive tables):
  1. **ISO 20022 CBPR+ & Agentic Payments Architecture Kit (£49)**: end-to-end `pain.001` / `pacs.008` / `camt.053` / `camt.056` flows, structured-address validation patterns, MCP server wiring, and reconciliation checklists.
  2. **2027-2028 Post-Quantum Banking Migration Playbook (£59)**: G7 Cyber Expert Group, FINMA, DORA, and NIST FIPS 203/204/205 roadmap, Cryptographic Bill of Materials (CBOM) template, and QSBS v1.0 board-pack worksheets.
  3. **Multi-Rail Payment & Treasury Automation Cost Breakdown (£39)**: comparative latency, fee, liquidity, and exception-handling reference across RTGS, SEPA Instant, FedNow, FPS, and tokenised deposit rails.
- **Distribution:** dedicated static product landing page(s) on `sebastienrousseau.com` linking directly to Kit Commerce checkout (no third-party checkout JS embedded on site pages).

#### Stream 2 (Recurring Revenue, Weeks 5 to 8): Paid "Pro" Analyst Tier via Kit
- **Economics:** £15 to £25/month (or £150 to £240/year corporate invoice).
- **Structure:** keep the weekly fintech and banking analysis free to drive Google and Medium acquisition; deliver one to two monthly Pro briefings featuring deep architectural teardowns, regulatory deadline diffs (UK FCA, PRA, EBA, DORA, NIST), and payments M&A / funding analysis.

#### Stream 3 (High-Margin B2B, at 500 to 1,000 Segmented Subscribers): Direct Newsletter Sponsorships
- **Economics:** £200 to £1,000+ per issue to fintech SaaS vendors, payments API providers, PQC vendors, and compliance platforms.
- **Site asset:** publish a static `/sponsor/` page (and link it from `/media-kit/` in `scripts/generators/build_research_series.py` and from every Kit email footer) showing:
  - live verified subscriber count and open-rate range (sourced from `_data/proof/metrics-sources.json`);
  - reader role breakdown (`% Engineer`, `% Product`, `% Compliance & Risk`, `% Investor`);
  - sponsorship slot format (one primary B2B sponsor per issue, clearly labelled `Sponsored`, editorial independence preserved under `/editorial/#conflicts`);
  - direct booking enquiry CTA to `/contact/`.

---

## 3. Mandatory UK Compliance and FCA Disclaimer

Because the site operates from the United Kingdom and covers banking infrastructure, payments, digital assets, and financial regulation, every monetised surface MUST carry an explicit informational-only disclaimer before launching paid products or sponsorships:

> **Informational Notice (UK):** All articles, newsletters, diagrams, datasets, and downloadable guides on sebastienrousseau.com are provided strictly for informational and educational purposes. Nothing published here constitutes financial, investment, legal, regulatory, or tax advice, nor a financial promotion or recommendation under the UK Financial Services and Markets Act 2000 (FSMA). Opinions are personal and do not represent any current or former employer. Always consult a qualified FCA-authorised adviser or legal counsel before making financial, compliance, or investment decisions.

### Required Placement Checklist

1. **Site footer**: concise one-line UK informational notice linking to `/editorial/` and `/terms/` across `_layouts/*.html` (synced via `ssg-themes` `ADR-0014`) and localised strings in `_data/i18n/*/strings.json`.
2. **Kit newsletter footer**: full notice + `Sponsored` / conflict disclosure link (`/editorial/#conflicts`) + one-click unsubscribe + physical correspondence address required by PECR / CAN-SPAM.
3. **Paid PDF kits & `/sponsor/` page**: explicit colophon notice + editorial independence policy (`/editorial/#conflicts`).
4. **Employer compliance check**: confirm personal-capacity publishing, paid PDF kits, and sponsorship policies comply with any outside-business-activity (OBA) disclosure obligations before accepting the first paid invoice.

---

## 4. Technical Integration & Verification Gates

Any PR implementing Phase 1, 2, or 3 on `sebastienrousseau.github.io` must satisfy:

| Requirement | Enforcing Gate |
| --- | --- |
| Zero inline JavaScript / zero Kit script embeds | `tests/validation/test_no_inline_js.py` + `ADR-0017` CSP |
| `POST`-only email forms, `<= 1` newsletter form, unique IDs, paired human + dev CTAs | `tests/validation/test_conversion_forms.py` |
| WCAG 2.2 AAA contrast (`>= 7:1` light & dark) + `44px` tap targets on role selector & `/sponsor/` | `pa11y` 7-shard WCAG2AAA gate |
| Verified audience metrics linked to provenance | `tests/validation/test_verified_numbers.py` (`_data/proof/metrics-sources.json`) |
| `form-action` CSP matches live edge headers | `workers.yml` + `verify_deploy.py --edge-headers` |
| Zero em dashes (U+2014) in all copy, templates, and PDFs | `tests/unit/test_no_em_dashes.py` |
| Visual baseline refresh when footer disclaimer or form layout changes | `gh workflow run ci.yml -f refresh-baselines=true` (all 8 Linux PNGs) |

---

## 5. Immediate Next Deliverable Options

Once Kit account creation and OBA sign-off are complete, pick the first implementation PR:

1. **Option A (`/sponsor/` page + upgraded `/media-kit/`)**: add a static `/sponsor/` generator with role-segmentation table, editorial-independence policy, and live metrics provenance, plus link it from `/media-kit/`.
2. **Option B (First Paid PDF Kit outline + deterministic builder)**: draft the full chapter outline, architecture diagrams, and deterministic stdlib PDF build script for the first £49 Kit Commerce guide.
3. **Option C (Zero-JS Kit HTML `<form>` + role tag + UK footer disclaimer)**: build the accessible zero-JS `<form>` snippet with role selector, update `form-action` CSP (`ADR-0014` + `workers/lang-router.js`), update `/privacy/`, and add the UK informational footer notice.
