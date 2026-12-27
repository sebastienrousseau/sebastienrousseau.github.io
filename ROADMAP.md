<!-- SPDX-License-Identifier: Apache-2.0 -->

# Roadmap

What this project intends to do, and deliberately not do, over the next year
(to 2027-08). It is reviewed when a phase completes; the date above each
section is when it was last revised.

The detailed plan behind these headings is
[`docs/IMPLEMENTATION-PLAN.md`](docs/IMPLEMENTATION-PLAN.md). The earlier
plans it replaced are kept in [`docs/audits/`](docs/audits/).

*Last revised: 2026-12-27.*

## What this project is

The static-site pipeline behind <https://sebastienrousseau.com>: long-form
research on applied AI, ISO 20022 payments and post-quantum cryptography for
financial services, published in five active languages (`en`, `fr`, `de`, `es`,
`ja`; thirty retired locales return `410 Gone` under
[ADR-0015](docs/adr/0015-url-freeze-and-english-only-index.md)), plus the
open-source tooling that builds it. Live counts are derived in
[`project-docs/facts.json`](project-docs/facts.json).

## Intended: next 12 months

### Internationalisation

- **Graduate `de`, `es`, and `ja` only after native human review.** English and
  human-reviewed French are indexed; `de`, `es`, and `ja` stay published with
  `noindex, follow` until page-level human review clears the purity and
  indexing gates (`ADR-0015`, D6, D28).
- **Keep the title, body, and language-purity gates at zero.** Every indexable
  page is gated on zero English leaks, localised alt text, and bounded title
  and description lengths.

### Supply chain and security

- **Raise the OpenSSF Scorecard score** where the remaining checks are honestly
  movable. `Code-Review` and `Contributors` are not, while the project has one
  maintainer: see [Governance](GOVERNANCE.md#bus-factor).
- **Keep every dependency hash-pinned** and every GitHub Action SHA-pinned, with
  advisories resolved by bumping the pin and regenerating the lock.
- **Extend coverage-guided fuzzing** beyond the front-matter parser and the slug
  deriver to the other text-transforming passes.

### Quality

- **Widen the `mypy --strict` tier** outward from the strict-clean packages
  until it covers the whole build pipeline.
- **Hold 100.00% statement coverage across `scripts/`** and 100% line, branch,
  and function coverage across every gated Cloudflare Worker and JS core.
- **Retire compensating post-build passes** as upstream `ssg` releases absorb
  native CSP, JSON-LD, and locale generation (`build.sh` under 200 lines).
- **Keep the build byte-identical on rebuild.** The reproducibility gate exists
  and the build clock is pinned; this must not regress.

### Content and reader experience

- Complete human usability and accessibility audits: quarterly NVDA + Firefox
  and VoiceOver + Safari screen-reader passes and five-reader navigation tree
  testing.
- Track Search Console recovery and monthly 20-prompt AI citation share on
  `/trust/`, and submit QSBS v1.0 to FINOS and the KyberLib technical note to
  arXiv / NIST PQC.
- Expand the shipped ISO 20022 MCP Suite surfaces (Tool Schema Explorer,
  Compliance Pack, `/mcp` JSON-RPC 2.0 endpoint, open-data trackers, and 11
  message references) with containerised run-it-anywhere packaging once
  `iso20022-mcp` publishes its `ghcr.io` image.

### Governance

- **Recruit a second maintainer.** This is the single highest-value change
  available to the project and the precondition for a bus factor above 1.

## Explicitly not intended

Saying what a project will *not* do is as useful as saying what it will.

- **No user accounts, authentication, or comments.** The site stores no
  credentials and performs no cryptographic operations at runtime. This is a
  deliberate constraint that keeps a large class of vulnerabilities out of
  scope, and it will not change.
- **No server-side application.** The published output stays a static site. Edge
  routing and the sessionless `/mcp` endpoint are the only exceptions, and they
  stay minimal.
- **No tracking or advertising.** Analytics stay anonymous and aggregate.
- **No bespoke cryptography.** Where cryptography is discussed it is
  NIST-standard primitives in the separately published libraries, never an
  implementation invented here.
- **No new locales** beyond the five active languages (`ADR-0015`). Breadth at
  the cost of human-reviewed quality is not an improvement.
- **No dependency added for convenience.** Every runtime dependency runs on
  every build; the list stays short and hash-pinned.

## How to influence this

Open an issue. The roadmap is not a contract, and an argument backed by a
concrete use case will change it.
