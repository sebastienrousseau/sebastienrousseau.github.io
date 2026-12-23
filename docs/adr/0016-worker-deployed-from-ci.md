<!-- SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau -->
<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# ADR-0016: Deploy the `lang-router` edge Worker from CI

**Site:** sebastienrousseau.com
**Author:** Sebastien Rousseau
**Status:** Accepted
**Date:** 2026-12-21
**Supersedes:** manual Cloudflare dashboard copy-paste deployment of `workers/lang-router.js`
**Related:** [ADR-0001](0001-kv-free-tier-policy.md), [ADR-0002](0002-pin-build-toolchains.md), [ADR-0017](0017-hash-only-csp.md)

---

## Context

`workers/lang-router.js` owns the production security headers
(`Content-Security-Policy`, `Strict-Transport-Security`,
`Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Referrer-Policy`,
`X-Content-Type-Options`), explicit locale redirects, retired-URL 301/410
responses, and edge API routes (`/mcp`, `/api/clock/*`, `/api/event`,
ActivityPub).

Until now, `.github/workflows/workers.yml` only ran `test`. Deploying the
Worker meant pasting `workers/lang-router.js` into the Cloudflare
dashboard by hand. That had three measurable failure modes:

1. **Header drift:** `workers/lang-router.js` specified two-year HSTS
   (`max-age=63072000; includeSubDomains; preload`), while production
   served one-year HSTS (`max-age=31536000`), and four CHANGELOG entries
   carried caveats saying changes would become live once the Worker was
   redeployed.
2. **Dropped bindings:** pasting a single script into the dashboard drops
   the `[assets]` binding (`worker-assets/`) and service bindings declared
   in `workers/wrangler.toml`.
3. **Unverifiable provenance:** responses carried no marker tying the
   running edge isolate to a repository commit SHA.

## Decision

1. **Automated CI deployment on `main`:** `.github/workflows/workers.yml`
   defines a `deploy` job (`needs: test`, `if: github.ref == 'refs/heads/main'`,
   `environment: production`, `permissions: contents: read`). It deploys
   `workers/wrangler.toml` using pinned `npx wrangler@4.173.1`:

   ```bash
   npx wrangler@4.173.1 deploy --config workers/wrangler.toml --var GIT_SHA:${{ github.sha }}
   ```

   Using pinned `npx wrangler@4.173.1` avoids introducing an additional
   third-party GitHub Action in `workers.yml` while matching the Wrangler
   version pinned in `ci.yml`.
2. **Graceful secret gating:** when `CLOUDFLARE_API_TOKEN` or
   `CLOUDFLARE_ACCOUNT_ID` is not configured in the `production`
   environment, the job emits a `::notice::` annotation and exits 0 so
   `main` and fork runs remain green before credentials are provisioned.
3. **Commit provenance on responses:** when `env.GIT_SHA` is non-empty,
   `lang-router.js` stamps `X-Worker-Version: <sha>` on every response and
   exposes `GET /api/worker-version` returning `{ name: "lang-router", version }`.
4. **Live postcondition:** immediately after `wrangler deploy`, the
   workflow runs `python3 scripts/seo_and_audit/verify_deploy.py --edge-headers --expect-worker-sha "${{ github.sha }}"`
   to verify that the live host serves the expected security headers and
   commit SHA. Any Cloudflare dashboard Transform Rules overriding CSP or
   HSTS are retired so `workers/lang-router.js` is the single writer.

## Consequences

- Every merge to `main` updates the edge Worker automatically after the
  100% line/branch/function coverage gates pass, eliminating manual paste
  drift and preserving `[assets]` and `[[services]]` bindings.
- Live responses advertise their exact git commit via `X-Worker-Version`,
  allowing post-deploy verification and drift monitoring to detect stale
  edge deployments deterministically.
- Emergency rollback is a single audited Wrangler command
  (`npx wrangler@4.173.1 rollback --config workers/wrangler.toml`),
  documented in [`docs/operations/incident-response.md`](../operations/incident-response.md).
