<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# SEO, Console, and AI Search Runbook

Operational checklist for console-only actions that require owner authentication in Cloudflare, Google Search Console, Bing Webmaster Tools, Medium, and the monthly AI prompt panel (Plan items P1.21 / WP-P1, P1.31 / WP-I8, and P2.16 / WP-G8).

## 1. Cloudflare Console Actions (P1.21)

1. **Crawler Hints (IndexNow)**:
   - Open Cloudflare Dashboard -> `sebastienrousseau.com` -> **Caching -> Configuration -> Crawler Hints** and confirm **On**.
2. **AI Bot Access (Decision D13)**:
   - Open **Security -> Bots** and confirm **Bot Fight Mode** and **Block AI Scrapers and Crawlers** do not block crawlers allowed in `robots.txt`.
   - Verify from a terminal:
     - `curl -sI -A "OAI-SearchBot" https://sebastienrousseau.com/ | head -n 5` -> `HTTP/2 200`
     - `curl -sI -A "ClaudeBot" https://sebastienrousseau.com/ | head -n 5` -> `HTTP/2 200`
     - `curl -sI -A "PerplexityBot" https://sebastienrousseau.com/ | head -n 5` -> `HTTP/2 200`
3. **MCP Streamable HTTP Endpoint (`POST /mcp`, P2.4)**:
   - In **Security -> WAF -> Custom rules**, ensure `POST` to `/mcp` (and `/api/event`) is permitted alongside `GET`, `HEAD`, and `OPTIONS`.
   - Verify after deploy:
     - `curl -s -X POST https://sebastienrousseau.com/mcp -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"probe","version":"1.0"}}}'`
4. **Header Ownership (ADR-0016)**:
   - Remove legacy dashboard Response Header Transform Rules and HSTS overrides so `workers/lang-router.js` is the single writer of `Strict-Transport-Security` (`max-age=63072000; includeSubDomains; preload`) and `Content-Security-Policy`.

## 2. Google Search Console Actions (P1.21 & P0.8: Post-Sept-11 Drop Recovery)

Never use the Search Console **Removals** tool for retired or `noindex` locales (Decision D17 / ADR-0015).

1. **Sitemaps**:
   - Submit `https://sebastienrousseau.com/sitemap.xml` (now a `<sitemapindex>` listing only non-empty English and French child sitemaps; empty 48-hour `news-sitemap.xml` files are never listed inside `<sitemapindex>` so zero child sitemaps trigger `Empty sitemap` errors).
   - Remove any legacy per-locale sitemap entries (`de/`, `es/`, `ja/`, or retired locales) previously submitted directly in the GSC Sitemaps table.
2. **Validate Fixes (Page Indexing & Hreflang)**:
   - Record baseline counts before clicking **Validate Fix** on:
     - `Server error (5xx)` (retired `/api/pdf/` paths, now `410 Gone`)
     - `Page with redirect` (retired `/index.html`, `www.sebastienrousseau.com`, slashless internal links, and `?__build=` variants, all now single-hop `301` with zero internal links targeting redirects)
     - `Not found (404)` (doubled locale paths and 30 retired locale prefixes, now single-hop `301` or `410 Gone`)
     - `Alternate page with proper canonical tag` / `Excluded by 'noindex' tag` (all 128 `noindex` pages and 211 monolingual pages stripped of stale `hreflang` tags; 100% reciprocal EN+FR clusters only)
3. **URL Inspection (Priority Recrawl Queue)**:
   - Request indexing for the top 10 English authority surfaces on day 1 (`/`, `/iso20022-mcp/`, `/trackers/`, `/iso20022-references/`, `/spec/qsbs-1.0/`, `/series/`, `/trust/`, `/speaking/`, `/research/`, `/case-studies/`), followed by top pre-drop flagship articles (maximum 10 URLs per day).
4. **Content Audit CSV Exports (P0.8 / Decision D2 = A)**:
   - Export **Search results -> Pages** CSV for `2026-06-01` to `2026-09-10` as `gsc-pages-before.csv`.
   - Export **Search results -> Pages** CSV for the last 28 days as `gsc-pages-recent.csv`.
   - Run `python3 scripts/editorial/content_audit.py --before-csv gsc-pages-before.csv --recent-csv gsc-pages-recent.csv --out _data/editorial/audit-2026-12.yml` and review recommendations.

## 3. Bing Webmaster Tools & Ahrefs Site Audit (P1.21)

1. Resubmit `https://sebastienrousseau.com/sitemap.xml` and `https://themes.static-site-generator.com/sitemap.xml` in Bing Webmaster Tools.
2. Confirm Cloudflare **Crawler Hints (IndexNow)** is enabled on both zones so Bingbot receives immediate URL change pings on deploy.
3. Trigger a fresh **Bing Site Scan** and **Ahrefs Site Audit** crawl after `v0.0.86` (`sebastienrousseau.com`) and `v0.0.6` (`themes.static-site-generator.com`) deploy to verify `0` errors and `0` warnings (Health Score `100`).

## 4. Medium Canonical Verification (P1.31)

1. Run `python3 scripts/editorial/medium_canonicals.py` whenever a story is added to `_data/medium/publications.json`.
2. Confirm the 2 stories hosted on `generativeai.pub` (`1ab42818cabb`, `253478d614bb`) declare their `https://sebastienrousseau.com/<slug>/` canonical URL in Medium Story Settings -> Advanced -> Canonical link.

## 5. Monthly AI Prompt Panel (P2.16)

1. Once per month (within a 40-day window enforced by `tests/validation/test_verified_numbers.py`), run the 20 canonical prompts in `_data/proof/ai-panel.csv` across ChatGPT (with search), Claude, Perplexity, Gemini, Microsoft Copilot, and Google AI Overviews.
2. Record `mentioned` (`true`/`false`), `cited_with_link` (`true`/`false`), and `accurate` (`true`/`false`) with the ISO date in `_data/proof/ai-panel.csv`; `/trust/` renders the resulting summary on the next build.

## Action Log

| Date | Action | Baseline / Result |
| --- | --- | --- |
| 2026-12-10 | Medium canonical audit across 89 stories (`_data/medium/publications.json`) | 87/89 verified pointing to `sebastienrousseau.com`; `aa9df79969d2` re-attached to 2026-06-03 article (`v0.0.81`) |
| 2026-12-11 | `GSC_SERVICE_ACCOUNT_JSON` configured for `.github/workflows/search-weekly.yml` | Scheduled weekly reports green on 2026-12-11, 2026-12-14, and 2026-12-21 |
| 2026-12-21 | Runbook created and wired to `medium_canonicals.py`, `content_audit.py`, and `ai-panel.csv` | Ready for post-`v0.0.86` console validation ticks |
| 2026-12-23 | Google Search Console sitemaps, URL Inspection, and Validate Fix (`v0.0.86`) | Resubmitted `/sitemap.xml` (`401` discovered pages); triggered `Validate Fix` on `Page with redirect` (`3,506`) and `Not found (404)` (`619`); requested priority indexing on `/` and `/iso20022-mcp/` |
| 2026-12-23 | Bing Webmaster Tools, Cloudflare Edge, and Ahrefs post-release audit (`v0.0.86` / `v0.0.6`) | Resubmitted Bing sitemaps + started `v0.0.86-post-release` scan; disabled Cloudflare 12-month HSTS & `Permissions-Policy` overrides, permitted `POST /mcp`, disabled `Bot fight mode` on `static-site-generator.com`; started Ahrefs `Static-site-generator` crawl (`sebastienrousseau.com` crawl queued for `28 Dec` credit reset) |
