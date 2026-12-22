// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/**
 * Cloudflare Worker: explicit locale routing + edge security headers.
 *
 * Wired to `sebastienrousseau.com/*` and `www.sebastienrousseau.com/*`:
 *   1. Explicit locale routing only (`pref-lang` cookie or `?lang=` query
 *      param; `Accept-Language` is not sniffed).
 *   2. Strict security headers on every response (hash/self-strict CSP with
 *      zero `'unsafe-inline'` in `script-src`, HSTS 2y + preload, COOP,
 *      Permissions-Policy, Referrer-Policy, X-Content-Type-Options).
 *
 * Free-tier policy: active languages hydrate from `ASSETS` (`lang-registry.json`)
 * with an in-code fallback; telemetry uses Workers Analytics Engine (`AE`),
 * never KV (docs/adr/0001-kv-free-tier-policy.md).
 *
 * Deployed from CI on pushes to `main` via `.github/workflows/workers.yml`
 * (`npx wrangler@4.173.1 deploy --config workers/wrangler.toml --var GIT_SHA:<sha>`).
 * See `docs/adr/0016-worker-deployed-from-ci.md` and `docs/adr/0017-hash-only-csp.md`.
 */

// Active non-EN languages with rendered subtrees in the deployed site. Keep this list in
// sync with `scripts/lib/_lang_registry.py`'s `active=True` entries. If a
// language ships static pages they get routed here; otherwise the Worker
// falls through to the EN tree.
//
// This is the in-code fallback. The runtime path tries to load
// `worker-assets/lang-registry.json` via the ASSETS binding first; on miss
// or fetch failure it falls back to this set so the Worker keeps routing
// even when the binding is misconfigured. Hydrated once per isolate.
export const ACTIVE_LANGS_FALLBACK = new Set(['de', 'es', 'fr', 'ja']);
// Backwards-compatible export: tests and any external caller import this
// name. Always equals the in-code fallback; the runtime lookup uses
// `getActiveLangs(env)` to consult ASSETS first.
export const ACTIVE_LANGS = ACTIVE_LANGS_FALLBACK;

// Per-isolate cache. Hydrated on first invocation that has env.ASSETS.
// Wrapped in an object so tests can clear it between cases via
// `_resetActiveLangsCache()`. Not part of the supported runtime API.
const _runtimeCache = { activeLangs: null };

export function _resetActiveLangsCache() {
  _runtimeCache.activeLangs = null;
}

/**
 * Return the active-language Set for this request. Tries the ASSETS
 * binding first (deploy-time source of truth, zero KV cost); falls back
 * to ACTIVE_LANGS_FALLBACK on miss. Cached for the isolate lifetime so
 * subsequent requests don't re-fetch.
 */
export async function getActiveLangs(env) {
  if (_runtimeCache.activeLangs) return _runtimeCache.activeLangs;
  if (env && env.ASSETS && typeof env.ASSETS.fetch === 'function') {
    try {
      const res = await env.ASSETS.fetch(new Request('https://assets/lang-registry.json'));
      if (res && res.ok) {
        const payload = await res.json();
        if (Array.isArray(payload.active) && payload.active.length > 0) {
          _runtimeCache.activeLangs = new Set(payload.active.filter(c => c !== 'en'));
          return _runtimeCache.activeLangs;
        }
      }
    } catch {
      // Swallow: fall through to baked-in fallback.
    }
  }
  _runtimeCache.activeLangs = ACTIVE_LANGS_FALLBACK;
  return _runtimeCache.activeLangs;
}

const COOKIE = 'pref-lang';
// 30 days: long enough to be sticky, short enough to honour later changes.
const COOKIE_MAX_AGE = 60 * 60 * 24 * 30;

// CSP directives, mirroring the per-page meta-CSP that postbuild injects.
// The header version intentionally omits per-page script-src/style-src
// sha256 hashes (they live in the meta tag and narrow further via
// intersection) and adds frame-ancestors, which only has effect when
// served as a response header.
export const CSP_DIRECTIVES = [
  "default-src 'self'",
  "base-uri 'self'",
  "form-action 'self' https://formspree.io",
  "object-src 'none'",
  "frame-ancestors 'none'",
  "upgrade-insecure-requests",
  // Header script-src omits 'unsafe-inline' (ADR-0017). Every executable
  // script is loaded from 'self' (including /theme-init.<hash>.js in <head>)
  // or an allowlisted origin such as https://cdn.jsdelivr.net for lazy-loaded
  // Mermaid ESM. Inline JSON-LD is non-executable data narrowed by per-page
  // sha256 hashes in <meta>, and 'inline-speculation-rules' permits the
  // Speculation Rules JSON block.
  "script-src 'self' 'inline-speculation-rules' https://cdn.jsdelivr.net https://www.google.com https://www.gstatic.com https://open.spotify.com https://static.cloudflareinsights.com https://challenges.cloudflare.com https://ajax.cloudflare.com",
  "frame-src 'self' https://www.google.com https://open.spotify.com https://www.youtube.com https://www.youtube-nocookie.com",
  "connect-src 'self' https://cloudcdn.pro https://www.google.com https://open.spotify.com",
  // https://img.shields.io serves the status badges in the README that the
  // /draft/ documentation site renders on its landing page. Without it the
  // markup is correct and the images return 200, but the browser refuses to
  // load them and the badges show as empty space with no server-side error.
  "img-src 'self' data: blob: https://cloudcdn.pro https://pacs008.com https://i.scdn.co https://img.shields.io",
  "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
  "font-src 'self' https://fonts.gstatic.com",
  "media-src 'self' https://cloudcdn.pro https://p.scdn.co https://*.scdn.co",
];

export function buildCspHeader() {
  return CSP_DIRECTIVES.join('; ');
}

// Security headers applied to every response. Keys are spelled in the
// canonical Title-Case form for readability; the Headers API is
// case-insensitive on lookup.
export const SECURITY_HEADERS = {
  'Content-Security-Policy': buildCspHeader(),
  // Two years, all subdomains, preload-eligible.
  'Strict-Transport-Security': 'max-age=63072000; includeSubDomains; preload',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  // Lock down the most-abused legacy feature surfaces. Topics + interest
  // cohort opt-out keeps Chrome's Privacy Sandbox out of the page.
  'Permissions-Policy': 'browsing-topics=(), interest-cohort=(), camera=(), microphone=(), geolocation=()',
  // Defense-in-depth: keep cross-origin window references from poking at
  // the page once it's loaded. Belt-and-braces with frame-ancestors.
  'Cross-Origin-Opener-Policy': 'same-origin',
};

// Strict security header set for non-HTML Worker API routes (/mcp/v1/*,
// /api/clock/*, and ActivityPub endpoints). Applies a locked-down
// default-src 'none' CSP while preserving each route's own Cache-Control,
// CORS, and Content-Disposition headers.
export const API_SECURITY_HEADERS = {
  'Content-Security-Policy': "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
  'Strict-Transport-Security': 'max-age=63072000; includeSubDomains; preload',
  'X-Content-Type-Options': 'nosniff',
  'Referrer-Policy': 'strict-origin-when-cross-origin',
  'Permissions-Policy': 'browsing-topics=(), interest-cohort=(), camera=(), microphone=(), geolocation=()',
  'Cross-Origin-Opener-Policy': 'same-origin',
};

export function withApiSecurityHeaders(response) {
  const headers = new Headers(response.headers);
  for (const name of Object.keys(API_SECURITY_HEADERS)) {
    headers.set(name, API_SECURITY_HEADERS[name]);
  }
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

// Icons at fixed, well-known URLs: the name stays the same when the file
// changes, so they get a one-day cache instead of the immutable year that
// hashed assets get. A year-long immutable favicon outlived a redesign.
const FIXED_NAME_ICONS = new Set([
  '/favicon.ico',
  '/apple-touch-icon.png',
  '/icon-192.png',
  '/icon-512.png',
]);

/**
 * Return a clone of `response` with the strict security headers applied
 * on top of whatever the origin (or `Response.redirect`) produced. Any
 * pre-existing header with the same name is overwritten: the Worker
 * owns these.
 *
 * `extraHeaders` is an optional plain-object map merged in last; used by
 * the redirect path to append `Set-Cookie` without forking the wrapping
 * logic.
 */
export function withSecurityHeaders(response, request, extraHeaders) {
  let req = null;
  let extra = extraHeaders;

  // Gracefully handle legacy two-parameter calls and mock requests
  if (request instanceof Request) {
    req = request;
  } else if (request && typeof request === 'object') {
    extra = request;
  }

  const headers = new Headers(response.headers);
  for (const name of Object.keys(SECURITY_HEADERS)) {
    headers.set(name, SECURITY_HEADERS[name]);
  }

  let cacheControl = 'public, max-age=0, must-revalidate';
  if (req && req.url) {
    const url = new URL(req.url);
    const pathname = url.pathname;
    if (FIXED_NAME_ICONS.has(pathname)) {
      cacheControl = 'public, max-age=86400';
    } else if (
      pathname.startsWith('/fonts/') ||
      pathname.startsWith('/_csp/') ||
      /\.[a-f0-9]{4,32}\.(?:js|css)$/i.test(pathname) ||
      /\.(?:webp|jpg|jpeg|png|gif|svg|ico|mp4|webm|ogg|mp3|wav|flac|aac|wasm|woff2?|eot|ttf|otf|pdf)$/i.test(pathname)
    ) {
      cacheControl = 'public, max-age=31536000, immutable';
    }
  }

  if (extra) {
    for (const name of Object.keys(extra)) {
      headers.append(name, extra[name]);
    }
  }

  // Safe cache control override for any cookies (redirects or standard responses)
  if (headers.has('Set-Cookie')) {
    cacheControl = 'no-store, private';
  }
  headers.set('Cache-Control', cacheControl);

  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

export function getCookie(cookieHeader, name) {
  if (!cookieHeader) return null;
  for (const part of cookieHeader.split(';')) {
    const [k, ...v] = part.trim().split('=');
    if (k !== name) continue;
    // A cookie value is attacker- and accident-controlled input. A bare or
    // truncated percent-escape (`pref-lang=%`, `%E0%A4%A`) makes
    // decodeURIComponent throw URIError, which propagated out of fetch()
    // and turned every page navigation into a Cloudflare 1101 / HTTP 500
    // for as long as the 30-day cookie lived. Treat undecodable as unset:
    // the visitor gets the canonical EN site, never an error page.
    try {
      return decodeURIComponent(v.join('='));
    } catch {
      return null;
    }
  }
  return null;
}

/**
 * Reject paths that obviously aren't human page navigation: assets,
 * feeds, API endpoints, well-known metadata. These are language-neutral
 * by design.
 */
export function isPageNavigation(pathname) {
  if (pathname === '/' || pathname === '/index.html') return true;
  if (!isHtmlPagePath(pathname)) return false;
  // Already inside a known language subtree: leave it alone.
  // pathname always starts with '/' per URL spec, so split('/')[1] is a
  // string (possibly empty); no fallback needed.
  const firstSegment = pathname.split('/')[1];
  if (firstSegment && ACTIVE_LANGS.has(firstSegment.toLowerCase())) return false;
  return true;
}

// WriteCoalescer Durable Object: re-exported so the COALESCER binding
// declared in wrangler.toml resolves to this script. No caller wired yet;
// the export is the contract the DO runtime needs to find the class.
// See docs/adr/0001-kv-free-tier-policy.md §2.3.
export { WriteCoalescer } from './write-coalescer.js';

// ActivityPub routes (webfinger / actor / inbox / outbox) live in a
// sibling module; lang-router checks them first so the Fediverse
// endpoints take precedence over locale routing and CSP rewriting.
import { tryActivityPub } from './activitypub.js';
// MCP (Model Context Protocol) routes: read-only API exposing the
// editorial corpus to AI clients. Static manifest + JSONL feeds drive
// every response; no KV, no D1, Edge-cache immutable.
import { tryMCP } from './mcp.js';
// Live wall clock for the GitHub profile README: /api/clock/hero-<theme>.svg
// returns the profile's hero SVG with its hands set to London time.
import { tryClock } from './clock.js';
// Cookie-free conversion & Core Web Vitals event sink: POST /api/event.
import { tryEvent } from './events.js';

// Doubled locale prefix: `/<lang>/<lang>/<rest>` -> 301 `/<lang2>/<rest>`.
// A former EN-URL rewriter bug (fixed in #464) emitted links such as
// `/nl/th/<slug>/` and `/zh-hant/zh-hant/<slug>`; Search Console still
// crawls them and files each as a 404. The second segment is the locale
// the link meant, so it wins. A missing slash and a renamed slug (via
// resolveRenamed) are fixed in the same hop: one 301. Returns null when the
// first two segments are not both active locales.
export function tryDoubledLocaleRedirect(url) {
  const m = /^\/([^/]+)\/([^/]+)(\/.*)?$/.exec(url.pathname);
  if (!m || !ACTIVE_LANGS.has(m[1]) || !ACTIVE_LANGS.has(m[2])) return null;
  let rest = m[3] || '/';
  if (!rest.endsWith('/') && !/\.[a-z0-9]+$/i.test(rest)) rest += '/';
  const redirected = new URL(url);
  redirected.pathname = `/${m[2]}${rest}`;
  return Response.redirect(redirected.toString(), 301);
}

// Edge HTML cache + renamed-URL 301s live in a sibling module (kept out of
// this file to hold it under the 500-line ceiling); see edge-routes.js.
import {
  isHtmlPagePath,
  fetchOrigin, useOrigin, fetchFromOrigin,
  getRedirectMap,
  tryRenamedUrlRedirect,
  trySlugRedirects,
  resolveRenamed,
  tryRetiredPdf,
  getStaticSlugs,
} from './edge-routes.js';
import { tryCrawlRedirect } from './crawl-redirects.js';
import { tryRetiredLocale } from './retired-locales.js';
import { sanitiseLang, localisedPath, logEvent, eventFor, eventLang } from './locale.js';
import { withLiveFigures } from './live-kpi.js';
export {
  isHtmlPagePath,
  EDGE_HTML_TTL,
  EDGE_HTML_CACHE,
  isEdgeCacheable,
  fetchOrigin,
  getRedirectMap,
  _resetRedirectMapCache,
  tryRenamedUrlRedirect,
  trySlugRedirects,
} from './edge-routes.js';

/** Pass a request through to origin, edge-caching it when it is a page;
 * pages get the profile's live headline figures (live-kpi.js). */
async function passThrough(request, url, ctx) {
  return withSecurityHeaders(withLiveFigures(await fetchOrigin(request, url, ctx)), request);
}

/**
 * Emit a locale-redirect data point to Workers Analytics Engine if the
 * `AE` binding is wired. Fire-and-forget under `ctx.waitUntil()`: never
 * blocks the response. No-op when env.AE or ctx.waitUntil is missing
 * (tests, local dev, unconfigured Worker). Per Free-tier policy this
 * REPLACES any KV-based pageview counter: see
 * docs/adr/0001-kv-free-tier-policy.md.
 */
export function recordRedirect(request, env, ctx, fromLang, toLang) {
  if (!env || !env.AE || typeof env.AE.writeDataPoint !== 'function') return;
  if (!ctx || typeof ctx.waitUntil !== 'function') return;
  const country = (request && request.cf && request.cf.country) || '??';
  try {
    ctx.waitUntil(Promise.resolve(env.AE.writeDataPoint({
      blobs: ['redirect', String(country), String(fromLang), String(toLang)],
      doubles: [1],
      indexes: [String(toLang)],
    })));
  } catch {
    // AE binding is mocked or wrong shape: swallow.
  }
}

export const WORKER_VERSION_HEADER = 'X-Worker-Version';

function stampWorkerVersion(response, env) {
  const sha = typeof env?.GIT_SHA === 'string' ? env.GIT_SHA.trim() : '';
  if (sha) response.headers.set(WORKER_VERSION_HEADER, sha);
  return response;
}

function tryWorkerVersion(request, url, env) {
  if (url.pathname !== '/api/worker-version') return null;
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return new Response(JSON.stringify({ error: 'Method not allowed' }), {
      status: 405,
      headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', Allow: 'GET, HEAD' },
    });
  }
  const version = (typeof env?.GIT_SHA === 'string' && env.GIT_SHA.trim()) || 'unknown';
  const body = request.method === 'HEAD' ? null : JSON.stringify({ name: 'lang-router', version });
  return new Response(body, {
    status: 200,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' },
  });
}

// API endpoints that skip locale routing and carry the API security
// headers. Each try* returns null when the request is not its route.
async function tryApiRoutes(request, env, ctx) {
  const url = new URL(request.url);
  const verResponse = tryWorkerVersion(request, url, env);
  if (verResponse) return withApiSecurityHeaders(verResponse);
  // Retired /api/pdf/ route: 301 to the article, or 410 (edge-routes.js).
  const retired = await tryRetiredPdf(url, env);
  if (retired) return withApiSecurityHeaders(retired);
  // ActivityPub handler: fields the four Fediverse endpoints before
  // the locale + CSP path runs.
  const apResponse = await tryActivityPub(request);
  if (apResponse) return withApiSecurityHeaders(apResponse);
  // MCP handler: Streamable HTTP JSON-RPC at /mcp and REST aliases at /mcp/v1/*.
  const mcpResponse = await tryMCP(request);
  if (mcpResponse) return withApiSecurityHeaders(mcpResponse);
  // Profile clock: /api/clock/<hero|clock>-<theme>.svg, uncached so it keeps time.
  const clockResponse = await tryClock(request);
  if (clockResponse) return withApiSecurityHeaders(clockResponse);
  // Conversion & CWV event beacon: POST /api/event -> Analytics Engine.
  const eventResponse = await tryEvent(request, env, ctx);
  if (eventResponse) return withApiSecurityHeaders(eventResponse);
  return null;
}

// Permanent redirects that apply to every method, ahead of locale routing.
async function tryPermanentRedirects(request, env, url) {
  // Permanent slug redirects from the Shokunin → Static Site
  // Generator rebrand. Runs before locale routing so the redirect
  // target hits the language flow on the new path.
  const renameRedirect = trySlugRedirects(url);
  if (renameRedirect) {
    return withSecurityHeaders(await resolveRenamed(renameRedirect, env), request);
  }
  const doubledRedirect = tryDoubledLocaleRedirect(url);
  if (doubledRedirect) {
    return withSecurityHeaders(await resolveRenamed(doubledRedirect, env), request);
  }
  return null;
}

// Locale choice for an English page navigation: the pref-lang cookie,
// then a one-off ?lang=xx (which also sets the cookie), else the canonical
// EN page. Every value passes sanitiseLang before it reaches a header, and
// the target is the locale's own slug for the page (slugs/<lang>.json);
// a page the locale does not have stays English rather than a 404.
async function routeByLocale(request, env, ctx, url) {
  const activeLangs = await getActiveLangs(env);
  const fromCookie = sanitiseLang(getCookie(request.headers.get('Cookie'), COOKIE), activeLangs);
  const lang = fromCookie || sanitiseLang(url.searchParams.get('lang'), activeLangs);
  const path = lang && lang !== 'en'
    ? localisedPath(lang, url.pathname, await getStaticSlugs(env, lang))
    : null;
  if (!path) return passThrough(request, url, ctx);
  const redirected = new URL(url);
  redirected.pathname = path;
  let extra;
  if (!fromCookie) {
    // ?lang=xx deep link: remember the choice, drop the parameter.
    redirected.searchParams.delete('lang');
    extra = { 'Set-Cookie': `${COOKIE}=${lang}; Path=/; Max-Age=${COOKIE_MAX_AGE}; SameSite=Lax; Secure` };
  }
  recordRedirect(request, env, ctx, 'en', lang);
  return withSecurityHeaders(Response.redirect(redirected.toString(), 302), request, extra);
}

async function route(request, env, ctx) {
  useOrigin(env); // the site Worker when bound, else the Pages origin
  const url = new URL(request.url);
  const apiResponse = await tryApiRoutes(request, env, ctx);
  if (apiResponse) return apiResponse;
  // A retired locale answers 410 Gone, ahead of every redirect.
  const gone = tryRetiredLocale(url);
  if (gone) return withSecurityHeaders(gone, request);
  const permanent = await tryPermanentRedirects(request, env, url);
  if (permanent) return permanent;

  // Only GET / HEAD navigations are routed; the rest pass through, with headers.
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return withSecurityHeaders(await fetchFromOrigin(request), request);
  }
  // Renamed URLs (old meta-refresh stubs) -> one 301 to the final URL.
  if (isHtmlPagePath(url.pathname)) {
    const renamed = tryRenamedUrlRedirect(url, await getRedirectMap(env));
    if (renamed) return withSecurityHeaders(renamed, request);
  }
  const crawl = tryCrawlRedirect(url);
  if (crawl) return withSecurityHeaders(crawl, request);
  if (!isPageNavigation(url.pathname)) {
    return passThrough(request, url, ctx);
  }
  return routeByLocale(request, env, ctx, url);
}

export default {
  // One structured log line per redirect, 4xx and 5xx (locale.js), and an
  // exception becomes a logged 500 with the security headers instead of a
  // Cloudflare 1101 page.
  async fetch(request, env, ctx) {
    const started = Date.now();
    const path = new URL(request.url).pathname;
    let res;
    try {
      res = await route(request, env, ctx);
    } catch (err) {
      logEvent(request, { event: 'error', path, lang: null, status: 500, ms: Date.now() - started, error: err.name });
      return stampWorkerVersion(
        withSecurityHeaders(new Response('Internal error', { status: 500 }), request),
        env,
      );
    }
    const event = eventFor(res.status);
    if (event) {
      const lang = eventLang(res.headers.get('Location'), ACTIVE_LANGS);
      logEvent(request, { event, path, lang, status: res.status, ms: Date.now() - started });
    }
    return stampWorkerVersion(res, env);
  },
};
