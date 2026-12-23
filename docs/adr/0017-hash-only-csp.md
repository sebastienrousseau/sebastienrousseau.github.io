<!-- SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau -->
<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# ADR-0017: Enforce `script-src` without `'unsafe-inline'` at the edge and build

**Site:** sebastienrousseau.com
**Author:** Sebastien Rousseau
**Status:** Accepted
**Date:** 2026-12-21
**Depends on:** [ADR-0016](0016-worker-deployed-from-ci.md)
**Related:** [ADR-0005](0005-security-scanning-suite.md), [Threat model](../threat-model.md)

---

## Context

The site delivers Content-Security-Policy through two channels:

1. Per-page `<meta http-equiv="Content-Security-Policy">` tags in every
   layout, into which `scripts/postbuild/postbuild_assets.py` injects
   `sha256-<base64>` tokens for each inline `application/ld+json` and
   `speculationrules` block.
2. The HTTP `Content-Security-Policy` response header attached at the
   Cloudflare edge by `workers/lang-router.js`.

Browsers enforce the intersection of both policies. Previously,
`scripts/postbuild/postbuild_transforms.py` (`inline_theme_init`) replaced
`<script src="/theme-init.js"></script>` with an inline `<script>` block.
Because the edge Worker is stateless and does not know each page's inline
script hashes, `workers/lang-router.js` kept `'unsafe-inline'` in its
header `script-src` so the header policy would not block inline scripts
permitted by the `<meta>` policy. Keeping `'unsafe-inline'` in the HTTP
header caused external security scanners to flag the header policy and
created a discrepancy between the live header and documentation claiming a
hash-strict script policy.

Meanwhile, the Static Site Generator already emits a fingerprinted
`/theme-init.<hash>.js` file loaded synchronously in `<head>` under
`script-src 'self'`, and the rendered site (`public/`, including `labs/`)
contains zero inline executable `<script>` elements and zero inline `on*`
event handler attributes.

## Decision

1. **Keep `theme-init` external and synchronous:** `inline_theme_init` in
   `scripts/postbuild/postbuild_transforms.py` no longer emits an inline
   `<script>` body. Any un-fingerprinted `<script src="/theme-init.js">`
   tag is rewritten to the synchronous external `/theme-init.<hash>.js`
   asset (falling back to `/theme-init.js` when no fingerprinted copy is
   present), which executes before first paint under `script-src 'self'`
   and receives Subresource Integrity attributes from `fix_sri`.
2. **Build-time inline-JS gate:** `tests/validation/test_no_inline_js.py`
   scans every rendered `.html` file under `public/` and fails the build
   on:
   - any `<script>` without a non-empty `src` attribute unless `type` is
     `application/ld+json` or `speculationrules`;
   - any `<script src>` using a `javascript:` or `data:` scheme;
   - any inline `on*` event handler attribute (`onclick`, `onload`,
     `onerror`, and peers) on any HTML element.
3. **Drop `'unsafe-inline'` from edge `script-src`:** `CSP_DIRECTIVES` in
   `workers/lang-router.js` removes `'unsafe-inline'` from `script-src`,
   retaining `'self'`, `'inline-speculation-rules'`, and the explicit
   allowlisted HTTPS script origins.
4. **Two-phase `style-src` tightening:** the per-page `<meta>` CSP already
   omits `'unsafe-inline'` from `style-src`, so HTML pages carrying the
   `<meta>` tag forbid unhashed inline styles via browser CSP
   intersection. The edge header retains `'unsafe-inline'` in `style-src`
   until the phase-2 inline-style sweep tracked via
   `test_no_inline_js.py --report-inline-styles` completes.
   `docs/threat-model.md` records both directives accurately.

## Consequences

- Neither the edge HTTP header nor the per-page `<meta>` CSP permits
  `'unsafe-inline'` or `'unsafe-eval'` in `script-src`.
- Any future template, post, or lab demo that introduces an inline
  executable `<script>` or inline `on*` attribute fails deterministically
  during local validation and CI before deployment.
- Post-deploy verification (`verify_deploy.py`) asserts the absence of
  `'unsafe-inline'` in `script-src` across both the edge response header
  and the rendered `<meta>` tag.
