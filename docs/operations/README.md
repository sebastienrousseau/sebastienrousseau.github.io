<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Operations Runbooks

Short, do-this-now guides for running `sebastienrousseau.com`. Each is written
to be followed under pressure: triage first, restore the site, investigate
after.

| Runbook | Use when |
|---|---|
| [publishing.md](../publishing.md) · [daily-publishing.md](../daily-publishing.md) | Publishing an article and its active locale translations |
| [WEBSITE-RUNBOOK.md](../WEBSITE-RUNBOOK.md) · [seo-runbook.md](../seo-runbook.md) | Zone, deploy, and Search Console / Bing / Cloudflare audits |
| [rollback.md](rollback.md) | A bad change reached `main`/production and must be reverted |
| [ci-flake-triage.md](ci-flake-triage.md) | A CI check is red and you suspect infrastructure, not your change |
| [incident-response.md](incident-response.md) | The live site is broken or wrong, or a security issue is reported |
| [cloudflare-bindings-setup.md](cloudflare-bindings-setup.md) · [cloudflare-queries.md](cloudflare-queries.md) | Cloudflare edge configuration and queries |

**Two facts that underpin all of these:**

1. **`main` is the deploy.** `ci.yml` builds `public/` fresh from `main`
   and deploys it; there is no separate manual build step. Restoring the site
   means getting `main` good and letting CI redeploy (or running `wrangler rollback`
   for an edge Worker regression).
2. **Cloudflare caches the edge.** The origin updates when `ci.yml` deploys,
   while readers may see a cached copy until TTL expiry or cache purge. A
   cache-busted URL (`?cb=$RANDOM`) returning the right content while a plain
   URL does not indicates a cache issue rather than a deploy failure.

---

## Alarms and Owners

Every operational failure mode maps to one labelled issue (`alarm:<name>`)
owned by the primary maintainer. Validated in CI by
`python3 scripts/dev/check_alarms.py --verify-docs` and simulated with
`python3 scripts/dev/check_alarms.py --dry-run --alarm all`.

| Label | Source / Workflow | Trigger | Owner | Dry-run Verified |
|---|---|---|---|---|
| `alarm:deploy-drift` | `.github/workflows/deploy-drift.yml` | Hourly live probe detects header, redirect, or content drift from `main` | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:release-drift` | `.github/workflows/release-drift.yml` | Daily check finds an untagged version >24h old or missing release artefacts | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:cert-expiry` | `.github/workflows/cert-expiry.yml` | Served TLS certificate on apex or `www` expires within 21 days | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:worker-error-rate` | `workers/wrangler.toml` (Workers Logs alert) | Edge Worker 5xx error rate exceeds 0.1% over a 10-minute window | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:ci-duration` | `.github/workflows/deploy-drift.yml` | Default-branch `ci.yml` run exceeds 25 minutes on consecutive pushes | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:lighthouse-regression` | `.github/workflows/lighthouse.yml` | Desktop (<0.94) or mobile (<0.90) Lighthouse CI assertion fails | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:crux-breach` | `scripts/seo_and_audit/verify_deploy.py --crux` | CrUX p75 LCP >2500 ms or INP >200 ms on two consecutive days | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:search-drop` | `.github/workflows/search-weekly.yml` | Weekly Search Console impressions drop >=30% from >=20 prior impressions | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
| `alarm:link-audit` | `.github/workflows/link-audit.yml` | Scheduled external link audit detects broken outbound references | `@sebastienrousseau` | 2026-12-21 (`check_alarms.py --dry-run`) |
