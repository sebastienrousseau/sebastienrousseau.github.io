<!-- SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau -->
<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Architecture Decision Records

Canonical index of Architecture Decision Records (ADRs) for `sebastienrousseau.com`.

| ADR | Title | Status | Date |
|---|---|---|---|
| [ADR-0001](0001-kv-free-tier-policy.md) | Cloudflare KV Free-Tier Optimisation: Implementation Plan | Plan, phased delivery | 2026-06-21 |
| [ADR-0002](0002-pin-build-toolchains.md) | Pin build toolchains for reproducibility | Accepted | 2026-06-26 |
| [ADR-0003](0003-build-copy-pipeline.md) | Generators operate on a build copy, never committed source | Accepted | 2026-06-26 |
| [ADR-0004](0004-sbom-and-build-provenance.md) | CycloneDX SBOM + SLSA build provenance | Accepted | 2026-06-26 |
| [ADR-0005](0005-security-scanning-suite.md) | Security scanning suite (Scorecard, CodeQL, secret scanning, SRI) | Accepted | 2026-06-26 |
| [ADR-0006](0006-ci-performance-and-perf-measurement.md) | CI performance + the Lighthouse measurement caveat | Accepted | 2026-06-27 |
| [ADR-0007](0007-docs-to-public-deploy.md) | Retire the committed `docs/` snapshot; build and deploy `public/` from source | Accepted | 2026-06-26 |
| [ADR-0008](0008-pa11y-sharding-and-cache.md) | pa11y accessibility gate, incremental cache + 4-way sharding | Accepted | 2026-06-26 |
| [ADR-0009](0009-sigstore-content-signing.md) | Sign published articles with Sigstore | Accepted | 2026-06-26 |
| [ADR-0010](0010-client-side-onsite-search.md) | Client-side on-site search engine choice | Accepted | 2026-07-03 |
| [ADR-0011](0011-index-scorecard-architecture.md) | Interactive index scorecard, component architecture and URL-state encoding | Accepted | 2026-07-03 |
| [ADR-0012](0012-locale-slug-policy.md) | One rule for localising article slugs | Accepted | 2026-08-19 |
| [ADR-0013](0013-dated-article-urls.md) | Keep dated article URLs, for now | Accepted | 2026-08-19 |
| [ADR-0014](0014-theme-as-layout-source.md) | The site's layouts come from a theme | Accepted | 2026-10-06 |
| [ADR-0015](0015-url-freeze-and-english-only-index.md) | Freeze published URLs and index English only | Accepted | 2026-11-21 |
| [ADR-0016](0016-worker-deployed-from-ci.md) | Deploy the `lang-router` edge Worker from CI | Accepted | 2026-12-21 |
| [ADR-0017](0017-hash-only-csp.md) | Enforce `script-src` without `'unsafe-inline'` at the edge and build | Accepted | 2026-12-21 |
| [ADR-0018](0018-project-sites-on-workers.md) | Serve each project site from its own Worker | Accepted | 2026-12-28 |
