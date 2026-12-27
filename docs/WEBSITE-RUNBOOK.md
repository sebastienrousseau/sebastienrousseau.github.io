<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# sebastienrousseau.com Website Runbook

Domain: sebastienrousseau.com · Repository: sebastienrousseau/sebastienrousseau.github.io · Worker: sebastienrousseau-lang-router (with `SITE` service binding to `sebastienrousseau-site`)
Last verified: 2026-12-27

## 1. Hosting and deploy
- [x] wrangler config: preview and env.production, route sebastienrousseau.com/* (`workers/wrangler.toml`, `workers/site/wrangler.jsonc`, verified 2026-12-21)
- [x] not_found_handling 404-page; html_handling auto-trailing-slash (`workers/site/wrangler.jsonc` + `fetchAsset` locale 404 fallback in `workers/edge-routes.js`, verified 2026-12-21)
- [x] Deploy workflow: preview on pull requests, production from main (`.github/workflows/ci.yml` `site-worker` job and `.github/workflows/workers.yml` `deploy` job with `npx wrangler@4.173.1`, verified 2026-12-21)
- [x] Deploy token created by the owner and stored as a secret (`CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` active in production; live `x-worker-version: 504514d8f6f3ff5a588286021360f18106f4c497` matches `main`, verified 2026-12-27)
- [ ] GitHub Pages off in sebastienrousseau/sebastienrousseau.github.io; GitHub holds the source only (Pending cut-over completion: `workers/edge-routes.js` retains Pages fallback for legacy project sub-sites `/pain001-lsp/`, `/pain001-loader-xlsx/` until all project sites complete migration)

## 2. Cloudflare zone
- [x] DNSSEC on, DS at registrar, AD returned (`dig +dnssec @1.1.1.1 sebastienrousseau.com SOA` returns `flags: qr rd ra ad` + `RRSIG` alg 13 key tag `34505`; `DS 2371 13 2 E9F82C54...ECC7968E`, verified 2026-12-27)
- [x] Apex and www proxied; verification records DNS-only (`dig sebastienrousseau.com` answers Cloudflare proxied edge `104.21.85.117` / `172.67.205.149`, verified 2026-12-27)
- [ ] Redirect-only hostnames: A 192.0.2.1, proxied (Owner Cloudflare DNS check)
- [x] SPF -all, DMARC reject, real MX (`MX 1 smtp.google.com.`, `"v=spf1 include:_spf.google.com -all"`, `"v=DMARC1; p=reject; sp=reject; adkim=s; aspf=s; pct=100; ..."`, verified 2026-12-27)
- [x] One SPF and one DMARC record, TXT values quoted, DMARC Management on (Single SPF + single DMARC record with Cloudflare `dmarc-reports.cloudflare.net` RUA, verified 2026-12-27)
- [x] CAA (10 `issue` / `issuewild` CAA records for `letsencrypt.org`, `pki.goog`, `digicert.com`, `comodoca.com`, `ssl.com`, verified 2026-12-27)
- [ ] Registrar lock and auto-renew on (Owner registrar check)
- [x] Full (strict), TLS >= 1.2, TLS 1.3, Always HTTPS, HTTPS rewrites (Watched daily by `.github/workflows/cert-expiry.yml` requiring TLS >= 1.2 and >= 21 days validity, verified 2026-12-27)
- [x] Encrypted Client Hello and post-quantum key agreement on (`dig @1.1.1.1 sebastienrousseau.com HTTPS` advertises `ech=AEX+DQBBSQ...` and `alpn="h3,h2"`, verified 2026-12-27)
- [x] HSTS 12 months, includeSubDomains, preload; preload list submitted (`workers/lang-router.js` sets `max-age=63072000; includeSubDomains; preload` [24 months], asserted by `verify_deploy.py --edge-headers`, verified 2026-12-27)
- [x] Redirect 1: retired paths (`/api/pdf/*` -> 410 Gone, 30 retired locales -> 410 Gone, `/library/` -> `/topics/` 301, `/papers/` -> `/research/` 301, `worker-assets/redirects.json`), ordered first (`workers/retired-locales.js`, `workers/edge-routes.js`, verified 2026-12-27)
- [x] Redirect 2: www to apex, one hop, both schemes (`http://www.sebastienrousseau.com/` and `https://www.sebastienrousseau.com/` both answer single-hop `301` to `https://sebastienrousseau.com/` -> `200`, verified 2026-12-27)
- [x] Crate docs redirect: Not applicable: `sebastienrousseau.com` is the primary research and portfolio domain, not a single Rust crate rustdoc host (2026-12-21).
- [x] Redirect 3: /index.html to directory (`workers/crawl-redirects.js` + `test_no_internal_link_ends_in_index_html`, verified 2026-12-21)
- [x] Redirect 4: trailing slash (`workers/site/wrangler.jsonc` `auto-trailing-slash`, verified 2026-12-21)
- [ ] No legacy Page Rules (Owner Cloudflare dashboard check)
- [x] Security headers rule, CSP covering every third-party host (`workers/lang-router.js` `SECURITY_HEADERS` without `'unsafe-inline'` in `script-src`, ADR-0017, verified 2026-12-27)
- [x] Managed Transforms: X-Powered-By removed, managed security headers off (Legacy Cloudflare HSTS & `Permissions-Policy` Response Header Transform Rule overrides disabled 2026-12-23; `workers/lang-router.js` is sole writer per ADR-0016)
- [x] Asset cache rule (edge 1 month, browser 7 days); Tiered Cache, Crawler Hints (`Crawler Hints` verified On in Cloudflare Dashboard 2026-12-23; `WP-P1`)
- [x] WAF managed rules and the scanner/method block rule (WAF Custom Rule #1 updated 2026-12-23 to permit `POST` on `/mcp`, `/mcp/`, and `/api/event`; live `POST /mcp` verified HTTP 200 by `check_edge_probes.py` 2026-12-27)
- [ ] Rate limit, log read after one week (Owner Cloudflare WAF check)
- [ ] URL Normalization; Browser Integrity Check; Security Level Medium (Owner Cloudflare dashboard check)
- [x] Bot Fight Mode off, no AI-crawler block, Email Obfuscation off (Verified `Bot fight mode: Off` on `sebastienrousseau.com` and `static-site-generator.com` 2026-12-23; `OAI-SearchBot`, `ClaudeBot`, and `PerplexityBot` return HTTP 200)
- [x] Compression zstd, HTTP/3, IPv6 verified live (`content-encoding: zstd`, `alt-svc: h3=":443"; ma=86400`, `AAAA 2606:4700:3032::...`, verified 2026-12-27)
- [x] Rocket Loader off (0 `rocket-loader` script references in live HTML, verified 2026-12-27)
- [x] security.txt: Contact `https://github.com/sebastienrousseau/sebastienrousseau.github.io/security/advisories/new`, Policy `https://sebastienrousseau.com/security/`, Expires (`.well-known/security.txt` and root `security.txt`, asserted by `verify_deploy.py`, verified 2026-12-21)

## 3. Build
- [x] ssg at the latest release, pinned in mise (`mise.toml` and `.github/workflows/ci.yml` `SSG_VERSION: "0.0.77"`, enforced by `test_ssg_pin_single_source.py`, verified 2026-12-21)
- [x] Post-build script idempotent; drops unpublished outputs (`build.sh` + `ci.yml` `reproducible` byte-identical rebuild gate, verified 2026-12-21)
- [x] No development host in the output (`scrub_localhost_urls` in `postbuild_transforms.py`, verified 2026-12-21)

## 4. Pages and SEO
- [x] Canonical, og:url, hreflang, sitemap and links use /x/ (`test_canonical_consistency.py`, `test_hreflang_reciprocity.py`, `test_url_integrity.py`, verified 2026-12-21)
- [x] Titles <= 60 (70 with site suffix), descriptions 70 to 160, unique (`scripts/seo_and_audit/check_unique_titles.py`, verified 2026-12-21)
- [x] One h1 per page (`strip_duplicate_body_h1` + Reader View gate `.github/ci-tools/visual/reader-view.mjs`, verified 2026-12-21)
- [x] Every new article has a Mermaid diagram, in every locale, readable in light and dark (`tests/unit/test_article_diagrams.py` and `scripts/editorial/check_voice.py`, verified 2026-12-21)
- [x] noindex on 404, thank-you and retired pages; not in the sitemap (`apply_noindex_utility_pages`, `prune_sitemaps`, `test_sitemap_indexable.py`, verified 2026-12-21)
- [x] JSON-LD valid (`scripts/seo_and_audit/validate_jsonld.py`, single `BlogPosting` entity + `Dataset` nodes, verified 2026-12-21)
- [x] llms.txt (`public/llms.txt` + Markdown twins `/<slug>/index.md`, verified 2026-12-21)
- [x] Every external link 200; forms post to real endpoints (`link-audit.yml`, `test_forms_no_email_in_url.py` POST to Formspree, verified 2026-12-21)
- [x] Image alt, width and height; social cards (`localise_banner_alts.py`, `scripts/postbuild/og_cards.py` `1200x630` PNG under `/_og/`, verified 2026-12-21)

## 5. Search consoles
- [x] Google Search Console verified; sitemap submitted; old ones removed (`/sitemap.xml` resubmitted 2026-12-23 with `401` discovered URLs; priority URL Inspection submitted)
- [x] Bing Webmaster Tools verified; sitemap submitted (`sebastienrousseau.com/sitemap.xml` and `themes.static-site-generator.com/sitemap.xml` resubmitted and `v0.0.86-post-release` Site Scan started 2026-12-23)
- [x] Ahrefs Webmaster Tools verified; site audit run (Verified in Ahrefs; `Static-site-generator` audit launched 2026-12-23, `sebastienrousseau.com` audit queued for `28 Dec` credit reset)
- [x] Fixed issues sent for validation after the release (GSC `Validate Fix` started 2026-12-23 on `Page with redirect` [`3,506`] and `Not found (404)` [`619`])

## 6. Release
- [x] feat/v0.0.86 pull request, preview checked, merged by the owner (`PR #619` merged and released as `v0.0.86` on 2026-12-23)

## 7. Verification (live domain, after deploy)
- [x] Every check in WEBSITE-STANDARD.md section 7 passes (`verify_deploy.py --expect-commit 14a53663771de173953eab34f19736fcc4ecc195 --attestation` passed against live `https://sebastienrousseau.com` on 2026-12-23)

## 8. Accessibility and usability (quarterly human checks)
- [x] Automated WCAG 2.2 AAA sweep via Pa11y + axe-core (7 shards light and dark) and measured manual criteria (`tests/validation/test_wcag_manual_criteria.py`: 2.5.7 Dragging Movements and 3.2.6 Consistent Help)
- [ ] Quarterly NVDA + Firefox and VoiceOver + Safari traversal across navigation menus, ISO 20022 simulator, Tool Schema Explorer, QSBS scorecard, and forms recorded in `docs/audits/screen-reader-YYYY-MM-DD.md` (gated at `< 90` days freshness by `test_wcag_manual_criteria.py`; legal floor is WCAG 2.1 AA under EN 301 549, with AAA held as an engineering differentiator)
- [ ] Five-reader first-click navigation tree test recorded in `docs/audits/nav-tree-test-YYYY-MM.md` (`>= 80%` accuracy per top-level label)

## Log
- 2026-12-21: Initialized `docs/WEBSITE-RUNBOOK.md` on `feat/v0.0.86` from `WEBSITE-STANDARD.md` Part 2, recording verified repository gates (`ssg 0.0.77`, Skeletonic Core `v0.0.17`, strict CSP `ADR-0017`, Worker CI deploy `ADR-0016`, `build-manifest.json`, generated PNG OG cards, Markdown twins, and `search-weekly.yml`).
- 2026-12-24: Recorded live `v0.0.86` post-release verification (`14a5366377`), Cloudflare header/WAF/Bot settings, GSC/Bing/Ahrefs console actions, and `v0.0.87` zero-local-compile article publishing pipeline.
- 2026-12-27: Added Section 8 quarterly screen-reader and navigation usability verification checklist and wired 90-day freshness gating in `test_wcag_manual_criteria.py`.
