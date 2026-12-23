#!/usr/bin/env node
// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/**
 * Tests for workers/lang-router.js: pure-logic + integrated fetch handler.
 *
 * Run from repo root:
 *   node --test --experimental-test-coverage \
 *        --test-coverage-functions=100 --test-coverage-lines=100 \
 *        --test-coverage-branches=100 workers/test_lang_router.mjs
 *
 * The Cloudflare runtime isn't installed here, so we use Node's native
 * Response/Headers/URL globals (Node 18+) and override globalThis.fetch
 * to capture pass-through scenarios without touching the network.
 */
import { test, before, after } from 'node:test';
import { strict as assert } from 'node:assert';

import handler, {
  isPageNavigation,
  getCookie,
  ACTIVE_LANGS,
  ACTIVE_LANGS_FALLBACK,
  getActiveLangs,
  _resetActiveLangsCache,
  recordRedirect,
  buildCspHeader,
  withSecurityHeaders,
  withApiSecurityHeaders,
  CSP_DIRECTIVES,
  SECURITY_HEADERS,
  API_SECURITY_HEADERS,
  WORKER_VERSION_HEADER,
  trySlugRedirects,
  tryDoubledLocaleRedirect,
  _resetRedirectMapCache,
} from './lang-router.js';

// ---------------------------------------------------------------------------
// fetch stub: capture pass-through requests and return a canned 200 body.
// ---------------------------------------------------------------------------

const realFetch = globalThis.fetch;
let passThroughLog = [];

before(() => {
  globalThis.fetch = async (input) => {
    const url = typeof input === 'string' ? input : input.url;
    passThroughLog.push(url);
    return new Response('<!doctype html><title>ok</title>', {
      status: 200,
      headers: { 'content-type': 'text/html; charset=utf-8' },
    });
  };
});

after(() => {
  globalThis.fetch = realFetch;
});

function resetLog() {
  passThroughLog = [];
}

function makeRequest(url, opts = {}) {
  // The Worker only reads .method, .url, .headers: Node's Request honours
  // GET-with-Body restrictions, so build manually when we need POST with
  // a header-only payload.
  const headers = new Headers(opts.headers || {});
  return new Request(url, { method: opts.method || 'GET', headers });
}

async function callHandler(request) {
  return handler.fetch(request, {}, {});
}

// ---------------------------------------------------------------------------
// MCP route fall-through: when tryMCP returns a Response, lang-router
// returns it directly (locale routing doesn't apply to API endpoints).
// ---------------------------------------------------------------------------

test('MCP /mcp/v1/list_resources short-circuits locale routing', async () => {
  const realF = globalThis.fetch;
  globalThis.fetch = async (input) => {
    const url = typeof input === 'string' ? input : input.url;
    if (url.endsWith('/api/mcp-resources.json')) {
      return new Response(JSON.stringify({ version: '1.0', total: 0, resources: [] }), { status: 200 });
    }
    return new Response('', { status: 502 });
  };
  try {
    const res = await callHandler(new Request('https://sebastienrousseau.com/mcp/v1/list_resources'));
    assert.equal(res.status, 200);
    assert.match(res.headers.get('Content-Type'), /application\/json/);
    assert.equal(res.headers.get('X-Content-Type-Options'), 'nosniff');
    assert.equal(res.headers.get('Content-Security-Policy'), API_SECURITY_HEADERS['Content-Security-Policy']);
    assert.equal(res.headers.get('Cache-Control'), 'public, max-age=86400, immutable');
    const body = await res.json();
    assert.deepEqual(body.resources, []);
  } finally {
    globalThis.fetch = realF;
  }
});

test('Clock /api/clock/hero-<theme>.svg short-circuits locale routing', async () => {
  const realF = globalThis.fetch;
  globalThis.fetch = async (input) => {
    const url = typeof input === 'string' ? input : input.url;
    if (url.endsWith('/assets/hero-light.svg')) {
      return new Response('<svg><style>/*clock*/</style></svg>', { status: 200 });
    }
    return new Response('', { status: 502 });
  };
  try {
    const res = await callHandler(new Request('https://sebastienrousseau.com/api/clock/hero-light.svg'));
    assert.equal(res.status, 200);
    assert.equal(res.headers.get('Content-Type'), 'image/svg+xml; charset=utf-8');
    assert.match(await res.text(), /animation-play-state:running/);
  } finally {
    globalThis.fetch = realF;
  }
});

test('Retired /api/pdf/* never touches the origin: 301 to the article, 410 when malformed', async () => {
  const realF = globalThis.fetch;
  let originHit = false;
  globalThis.fetch = async () => {
    originHit = true;
    return new Response('', { status: 503 });
  };
  try {
    const moved = await callHandler(new Request('https://sebastienrousseau.com/api/pdf/2026-06-05-index-2026-de-la-banque-cloud.pdf?x=1'));
    assert.equal(moved.status, 301);
    assert.equal(moved.headers.get('location'), 'https://sebastienrousseau.com/2026-06-05-index-2026-de-la-banque-cloud/');
    const gone = await callHandler(new Request('https://sebastienrousseau.com/api/pdf/index.html.pdf'));
    assert.equal(gone.status, 410);
    assert.match(gone.headers.get('Cache-Control'), /max-age=86400/);
    assert.match(gone.headers.get('X-Robots-Tag'), /noindex/);
    assert.equal(originHit, false);
  } finally {
    globalThis.fetch = realF;
  }
});

// ---------------------------------------------------------------------------
// isPageNavigation
// ---------------------------------------------------------------------------

test('isPageNavigation: root paths are navigable', () => {
  assert.equal(isPageNavigation('/'), true);
  assert.equal(isPageNavigation('/index.html'), true);
  assert.equal(isPageNavigation('/about/index.html'), true);
});

test('isPageNavigation: asset extensions are not', () => {
  assert.equal(isPageNavigation('/main.js'), false);
  assert.equal(isPageNavigation('/sitemap.xml'), false);
  assert.equal(isPageNavigation('/x.css'), false);
  assert.equal(isPageNavigation('/x.WEBP'), false, 'extension match is case-insensitive');
  assert.equal(isPageNavigation('/x.woff2'), false);
  assert.equal(isPageNavigation('/x.pdf'), false);
  assert.equal(isPageNavigation('/x.wasm'), false);
});

test('isPageNavigation: API + well-known + CSP-internal paths excluded', () => {
  assert.equal(isPageNavigation('/api/agents/posts.json'), false);
  assert.equal(isPageNavigation('/.well-known/ai-plugin.json'), false);
  assert.equal(isPageNavigation('/_csp/main.abcd.css'), false);
  assert.equal(isPageNavigation('/v1/echo'), false);
});

test('isPageNavigation: already-inside-lang subtree excluded', () => {
  assert.equal(isPageNavigation('/fr/'), false);
  assert.equal(isPageNavigation('/ja/about/index.html'), false);
  assert.equal(isPageNavigation('/FR/something'), false, 'lang segment is case-insensitive');
});

test('isPageNavigation: unknown first segment is navigable', () => {
  assert.equal(isPageNavigation('/papers/index.html'), true);
});

// ---------------------------------------------------------------------------
// getCookie
// ---------------------------------------------------------------------------

test('getCookie: returns first match by name', () => {
  assert.equal(getCookie('pref-lang=fr; other=baz', 'pref-lang'), 'fr');
  assert.equal(getCookie('a=b; pref-lang=zh-hans; c=d', 'pref-lang'), 'zh-hans');
});

test('getCookie: null / absent header → null', () => {
  assert.equal(getCookie(null, 'pref-lang'), null);
  assert.equal(getCookie('', 'pref-lang'), null);
});

test('getCookie: missing name → null', () => {
  assert.equal(getCookie('other=value', 'pref-lang'), null);
});

test('getCookie: undecodable percent-escape → null, never throws', () => {
  // Regression: decodeURIComponent('%') throws URIError, which escaped the
  // fetch handler and served HTTP 500 to any visitor carrying such a cookie.
  assert.equal(getCookie('pref-lang=%', 'pref-lang'), null);
  assert.equal(getCookie('pref-lang=%E0%A4%A', 'pref-lang'), null);
  // A well-formed escape on the same code path still decodes.
  assert.equal(getCookie('pref-lang=zh%2Dhans', 'pref-lang'), 'zh-hans');
});

test('fetch: malformed pref-lang cookie serves the EN page, no 500', async () => {
  const realF = globalThis.fetch;
  globalThis.fetch = async () => new Response('ok', { status: 200 });
  try {
    const req = new Request('https://sebastienrousseau.com/about/', {
      headers: { Cookie: 'pref-lang=%' },
    });
    const res = await handler.fetch(req, {}, { waitUntil() {} });
    assert.equal(res.status, 200);
    assert.equal(res.headers.get('Location'), null);
    assert.ok(res.headers.get('Content-Security-Policy'));
  } finally {
    globalThis.fetch = realF;
  }
});

test('getCookie: tolerates "=" inside cookie value', () => {
  assert.equal(getCookie('pref-lang=a=b', 'pref-lang'), 'a=b');
});

// ---------------------------------------------------------------------------
// ACTIVE_LANGS hygiene
// ---------------------------------------------------------------------------

test('ACTIVE_LANGS entries are lowercase', () => {
  for (const l of ACTIVE_LANGS) {
    assert.equal(l, l.toLowerCase(), `ACTIVE_LANGS entry ${l} should be lowercase`);
  }
});

test('ACTIVE_LANGS is the four kept translations', () => {
  // ADR-0015, amendment of 17 December 2026: the other thirty are retired.
  assert.deepEqual([...ACTIVE_LANGS].sort(), ['de', 'es', 'fr', 'ja']);
});

test('ACTIVE_LANGS_FALLBACK is the same Set as ACTIVE_LANGS', () => {
  assert.equal(ACTIVE_LANGS, ACTIVE_LANGS_FALLBACK);
});

// ---------------------------------------------------------------------------
// getActiveLangs: ASSETS-binding-aware lookup with fallback
// ---------------------------------------------------------------------------

test('getActiveLangs: no env → fallback set', async () => {
  _resetActiveLangsCache();
  const set = await getActiveLangs(undefined);
  assert.ok(set.has('fr'));
  assert.ok(set.has('ja'));
  assert.ok(!set.has('zh-hans'), 'retired');
});

test('getActiveLangs: env without ASSETS → fallback set', async () => {
  _resetActiveLangsCache();
  const set = await getActiveLangs({});
  assert.ok(set.has('fr'));
});

test('getActiveLangs: ASSETS returns valid payload → uses loaded set', async () => {
  _resetActiveLangsCache();
  const env = {
    ASSETS: {
      fetch: async () => new Response(JSON.stringify({
        version: 1, active: ['en', 'fr', 'kl'],
      }), { status: 200, headers: { 'content-type': 'application/json' } }),
    },
  };
  const set = await getActiveLangs(env);
  assert.ok(set.has('fr'));
  assert.ok(set.has('kl'), 'loaded set should include the test locale');
  assert.ok(!set.has('en'), 'EN is excluded from active subtrees');
});

test('getActiveLangs: cached after first hydration', async () => {
  _resetActiveLangsCache();
  let calls = 0;
  const env = {
    ASSETS: {
      fetch: async () => {
        calls += 1;
        return new Response(JSON.stringify({ active: ['fr'] }), { status: 200 });
      },
    },
  };
  await getActiveLangs(env);
  await getActiveLangs(env);
  assert.equal(calls, 1);
});

test('getActiveLangs: ASSETS fetch throws → falls back', async () => {
  _resetActiveLangsCache();
  const env = { ASSETS: { fetch: async () => { throw new Error('binding down'); } } };
  const set = await getActiveLangs(env);
  assert.equal(set, ACTIVE_LANGS_FALLBACK);
});

test('getActiveLangs: ASSETS returns non-ok → falls back', async () => {
  _resetActiveLangsCache();
  const env = { ASSETS: { fetch: async () => new Response('not found', { status: 404 }) } };
  const set = await getActiveLangs(env);
  assert.equal(set, ACTIVE_LANGS_FALLBACK);
});

test('getActiveLangs: ASSETS payload missing active array → falls back', async () => {
  _resetActiveLangsCache();
  const env = {
    ASSETS: { fetch: async () => new Response(JSON.stringify({ version: 1 }), { status: 200 }) },
  };
  const set = await getActiveLangs(env);
  assert.equal(set, ACTIVE_LANGS_FALLBACK);
});

test('getActiveLangs: ASSETS payload with empty active → falls back', async () => {
  _resetActiveLangsCache();
  const env = {
    ASSETS: { fetch: async () => new Response(JSON.stringify({ active: [] }), { status: 200 }) },
  };
  const set = await getActiveLangs(env);
  assert.equal(set, ACTIVE_LANGS_FALLBACK);
});

test('getActiveLangs: env.ASSETS.fetch not a function → falls back', async () => {
  _resetActiveLangsCache();
  const env = { ASSETS: { fetch: 'oops' } };
  const set = await getActiveLangs(env);
  assert.equal(set, ACTIVE_LANGS_FALLBACK);
});

test('getActiveLangs: ASSETS.fetch returns falsy → falls back', async () => {
  _resetActiveLangsCache();
  const env = { ASSETS: { fetch: async () => null } };
  const set = await getActiveLangs(env);
  assert.equal(set, ACTIVE_LANGS_FALLBACK);
});

// ---------------------------------------------------------------------------
// recordRedirect: Analytics Engine telemetry, fire-and-forget
// ---------------------------------------------------------------------------

test('recordRedirect: no env.AE → no-op (no throw)', () => {
  assert.doesNotThrow(() => recordRedirect(new Request('https://x/'), {}, { waitUntil: () => {} }, 'en', 'fr'));
});

test('recordRedirect: no ctx.waitUntil → no-op (no throw)', () => {
  const env = { AE: { writeDataPoint: () => { throw new Error('should not be called'); } } };
  assert.doesNotThrow(() => recordRedirect(new Request('https://x/'), env, {}, 'en', 'fr'));
});

test('recordRedirect: AE bound + waitUntil → emits a data point', async () => {
  const captured = [];
  const env = { AE: { writeDataPoint: (dp) => captured.push(dp) } };
  let pending = null;
  const ctx = { waitUntil: (p) => { pending = p; } };
  const req = new Request('https://sebastienrousseau.com/', {
    cf: { country: 'FR' },
  });
  recordRedirect(req, env, ctx, 'en', 'fr');
  if (pending) await pending;
  assert.equal(captured.length, 1);
  assert.equal(captured[0].blobs[0], 'redirect');
  assert.equal(captured[0].blobs[2], 'en');
  assert.equal(captured[0].blobs[3], 'fr');
  assert.equal(captured[0].indexes[0], 'fr');
});

test('recordRedirect: AE writeDataPoint throws → swallowed', () => {
  const env = { AE: { writeDataPoint: () => { throw new Error('boom'); } } };
  const ctx = { waitUntil: () => {} };
  assert.doesNotThrow(() => recordRedirect(new Request('https://x/'), env, ctx, 'en', 'fr'));
});

test('recordRedirect: null request → falls back to ?? country', () => {
  const captured = [];
  const env = { AE: { writeDataPoint: (dp) => captured.push(dp) } };
  const ctx = { waitUntil: () => {} };
  assert.doesNotThrow(() => recordRedirect(null, env, ctx, 'en', 'fr'));
  assert.equal(captured.length, 1);
  assert.equal(captured[0].blobs[1], '??');
});

test('recordRedirect: request.cf present but country missing → ??', () => {
  const captured = [];
  const env = { AE: { writeDataPoint: (dp) => captured.push(dp) } };
  const ctx = { waitUntil: () => {} };
  const req = new Request('https://x/');
  Object.defineProperty(req, 'cf', { value: {} });  // cf present, country undefined
  recordRedirect(req, env, ctx, 'en', 'fr');
  assert.equal(captured[0].blobs[1], '??');
});

// ---------------------------------------------------------------------------
// buildCspHeader / CSP_DIRECTIVES
// ---------------------------------------------------------------------------

test('buildCspHeader: joins directives with "; "', () => {
  const header = buildCspHeader();
  assert.ok(typeof header === 'string');
  assert.ok(!header.includes('\n'), 'CSP header must be a single line');
});

test('CSP header allows formspree submissions (the bug this PR fixes)', () => {
  const header = buildCspHeader();
  assert.match(header, /form-action 'self' https:\/\/formspree\.io/);
});

test('CSP header allows shields.io badges (the /draft/ manual renders them)', () => {
  const header = buildCspHeader();
  assert.match(header, /img-src [^;]*https:\/\/img\.shields\.io/);
});

test('CSP header includes frame-ancestors none', () => {
  const header = buildCspHeader();
  assert.match(header, /frame-ancestors 'none'/);
});

test('CSP header includes upgrade-insecure-requests', () => {
  assert.match(buildCspHeader(), /upgrade-insecure-requests/);
});

test('CSP header has all required directives', () => {
  const header = buildCspHeader();
  for (const directive of [
    'default-src', 'base-uri', 'form-action', 'object-src',
    'frame-ancestors', 'upgrade-insecure-requests', 'script-src',
    'frame-src', 'connect-src', 'img-src', 'style-src', 'font-src',
    'media-src',
  ]) {
    assert.match(header, new RegExp(`\\b${directive}\\b`), `expected ${directive}`);
  }
});

test('CSP header script-src forbids unsafe-inline and unsafe-eval while preserving speculation rules', () => {
  const header = buildCspHeader();
  const scriptClause = header.split(';').map(s => s.trim()).find(s => s.startsWith('script-src '));
  assert.ok(scriptClause, 'script-src directive present');
  assert.ok(!scriptClause.includes("'unsafe-inline'"), 'script-src must not contain unsafe-inline');
  assert.ok(!scriptClause.includes("'unsafe-eval'"), 'script-src must not contain unsafe-eval');
  assert.ok(scriptClause.includes("'self'"));
  assert.ok(scriptClause.includes("'inline-speculation-rules'"));
});

test('CSP_DIRECTIVES is a non-empty array of strings', () => {
  assert.ok(Array.isArray(CSP_DIRECTIVES));
  assert.ok(CSP_DIRECTIVES.length > 0);
  for (const d of CSP_DIRECTIVES) {
    assert.equal(typeof d, 'string');
    assert.ok(d.length > 0);
    assert.ok(!d.endsWith(';'), 'directives must not be pre-terminated');
  }
});

// ---------------------------------------------------------------------------
// SECURITY_HEADERS
// ---------------------------------------------------------------------------

test('SECURITY_HEADERS contains the canonical set', () => {
  for (const name of [
    'Content-Security-Policy',
    'Strict-Transport-Security',
    'X-Content-Type-Options',
    'Referrer-Policy',
    'Permissions-Policy',
    'Cross-Origin-Opener-Policy',
  ]) {
    assert.ok(name in SECURITY_HEADERS, `missing ${name}`);
    assert.equal(typeof SECURITY_HEADERS[name], 'string');
    assert.ok(SECURITY_HEADERS[name].length > 0);
  }
});

test('HSTS is set for 2 years + includeSubDomains + preload', () => {
  assert.match(SECURITY_HEADERS['Strict-Transport-Security'], /max-age=63072000/);
  assert.match(SECURITY_HEADERS['Strict-Transport-Security'], /includeSubDomains/);
  assert.match(SECURITY_HEADERS['Strict-Transport-Security'], /preload/);
});

test('Permissions-Policy disables high-risk surfaces', () => {
  const pp = SECURITY_HEADERS['Permissions-Policy'];
  for (const feature of ['browsing-topics', 'interest-cohort', 'camera', 'microphone', 'geolocation']) {
    assert.match(pp, new RegExp(`${feature}=\\(\\)`), `expected ${feature}=()`);
  }
});

// ---------------------------------------------------------------------------
// withSecurityHeaders
// ---------------------------------------------------------------------------

test('withSecurityHeaders applies all SECURITY_HEADERS', () => {
  const upstream = new Response('hi', {
    status: 200,
    headers: { 'content-type': 'text/html' },
  });
  const wrapped = withSecurityHeaders(upstream);
  for (const name of Object.keys(SECURITY_HEADERS)) {
    assert.equal(wrapped.headers.get(name), SECURITY_HEADERS[name]);
  }
});

test('withApiSecurityHeaders applies API_SECURITY_HEADERS and preserves Cache-Control', () => {
  const upstream = new Response('{"ok":true}', {
    status: 200,
    headers: {
      'content-type': 'application/json',
      'cache-control': 'public, max-age=86400, immutable',
    },
  });
  const wrapped = withApiSecurityHeaders(upstream);
  for (const name of Object.keys(API_SECURITY_HEADERS)) {
    assert.equal(wrapped.headers.get(name), API_SECURITY_HEADERS[name]);
  }
  assert.equal(wrapped.headers.get('cache-control'), 'public, max-age=86400, immutable');
});

test('withSecurityHeaders preserves existing headers', () => {
  const upstream = new Response('hi', {
    status: 200,
    headers: { 'content-type': 'text/html', 'x-trace-id': 'abc' },
  });
  const wrapped = withSecurityHeaders(upstream);
  assert.equal(wrapped.headers.get('content-type'), 'text/html');
  assert.equal(wrapped.headers.get('x-trace-id'), 'abc');
});

test('withSecurityHeaders preserves status + statusText', () => {
  const upstream = new Response('hi', { status: 418, statusText: "I'm a teapot" });
  const wrapped = withSecurityHeaders(upstream);
  assert.equal(wrapped.status, 418);
  assert.equal(wrapped.statusText, "I'm a teapot");
});

test('withSecurityHeaders overrides any upstream CSP', () => {
  const upstream = new Response('hi', {
    headers: { 'content-security-policy': 'default-src none' },
  });
  const wrapped = withSecurityHeaders(upstream);
  assert.equal(
    wrapped.headers.get('content-security-policy'),
    SECURITY_HEADERS['Content-Security-Policy'],
  );
});

test('withSecurityHeaders extraHeaders appends without replacing', () => {
  const upstream = new Response('hi', {
    headers: { 'set-cookie': 'pre=existing' },
  });
  const wrapped = withSecurityHeaders(upstream, { 'Set-Cookie': 'pref-lang=fr; Path=/' });
  // The Headers API exposes Set-Cookie via getSetCookie() (or as a
  // comma-joined string from .get()). Check both pre-existing and new
  // values are present.
  const cookies = typeof wrapped.headers.getSetCookie === 'function'
    ? wrapped.headers.getSetCookie()
    : (wrapped.headers.get('set-cookie') || '').split(',').map(s => s.trim());
  assert.ok(cookies.some(c => c.includes('pre=existing')), 'pre-existing cookie preserved');
  assert.ok(cookies.some(c => c.includes('pref-lang=fr')), 'new cookie appended');
});

test('withSecurityHeaders sets default validation Cache-Control for non-static assets', () => {
  const upstream = new Response('hi');
  const req = new Request('https://example.com/about/index.html');
  const wrapped = withSecurityHeaders(upstream, req);
  assert.equal(wrapped.headers.get('Cache-Control'), 'public, max-age=0, must-revalidate');
});

test('withSecurityHeaders sets immutable Cache-Control for static assets', () => {
  const assets = [
    'https://example.com/fonts/inter.woff2',
    'https://example.com/_csp/styles.css',
    'https://example.com/main.1234abcd.js',
    'https://example.com/theme.5678ef01.css',
    'https://example.com/image.webp',
    'https://example.com/doc.pdf',
    'https://example.com/demo.wasm',
  ];
  for (const url of assets) {
    const upstream = new Response('asset');
    const req = new Request(url);
    const wrapped = withSecurityHeaders(upstream, req);
    assert.equal(
      wrapped.headers.get('Cache-Control'),
      'public, max-age=31536000, immutable',
      `expected immutable cache for ${url}`
    );
  }
});

test('withSecurityHeaders gives fixed-name icons a one-day cache, not immutable', () => {
  // These URLs never change when the file does, so a year-long immutable
  // cache kept the old favicon in browsers after a redesign.
  for (const path of ['/favicon.ico', '/apple-touch-icon.png', '/icon-192.png', '/icon-512.png']) {
    const wrapped = withSecurityHeaders(new Response('icon'), new Request(`https://example.com${path}`));
    assert.equal(wrapped.headers.get('Cache-Control'), 'public, max-age=86400', path);
  }
  // A hashed or nested image keeps the immutable cache.
  const img = withSecurityHeaders(new Response('img'), new Request('https://example.com/assets/img/favicon.ico'));
  assert.equal(img.headers.get('Cache-Control'), 'public, max-age=31536000, immutable');
});

test('withSecurityHeaders overrides Cache-Control to private/no-store when Set-Cookie is present', () => {
  const upstream = new Response('cookie-content', {
    headers: { 'Set-Cookie': 'session=xyz' }
  });
  const wrapped = withSecurityHeaders(upstream);
  assert.equal(wrapped.headers.get('Cache-Control'), 'no-store, private');
});

test('withSecurityHeaders works on a 302 redirect response', () => {
  const upstream = Response.redirect('https://example.com/fr/', 302);
  const wrapped = withSecurityHeaders(upstream);
  assert.equal(wrapped.status, 302);
  assert.equal(wrapped.headers.get('location'), 'https://example.com/fr/');
  assert.equal(
    wrapped.headers.get('content-security-policy'),
    SECURITY_HEADERS['Content-Security-Policy'],
  );
});

// ---------------------------------------------------------------------------
// Integrated handler.fetch: covers every branch of the routing decision tree.
// ---------------------------------------------------------------------------

test('handler: POST request passes through with security headers', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/api/echo', {
    method: 'POST',
    headers: { 'x-test': '1' },
  });
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
  assert.equal(res.headers.get('content-security-policy'),
    SECURITY_HEADERS['Content-Security-Policy']);
});

test('handler: HEAD with pref-lang cookie still redirects', async () => {
  // HEAD requests run through the routing decision tree like GETs.
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/', {
    method: 'HEAD',
    headers: { Cookie: 'pref-lang=fr' },
  });
  const res = await callHandler(req);
  assert.equal(res.status, 302);
  assert.equal(res.headers.get('location'), 'https://sebastienrousseau.com/fr/');
});

test('handler: Cookie present but no pref-lang key → pass-through (no auto-redirect)', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/', {
    headers: { Cookie: 'other=value; theme=dark', 'Accept-Language': 'fr' },
  });
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: asset request bypasses redirect, gets security headers', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/sitemap.xml');
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
  assert.ok(res.headers.get('content-security-policy'));
});

test('handler: cookie pref-lang=en passes through (opt-out)', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/', {
    headers: { Cookie: 'pref-lang=en' },
  });
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: cookie pref-lang=fr redirects to /fr/', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/', {
    headers: { Cookie: 'pref-lang=fr' },
  });
  const res = await callHandler(req);
  assert.equal(res.status, 302);
  assert.equal(res.headers.get('location'), 'https://sebastienrousseau.com/fr/');
  assert.equal(passThroughLog.length, 0, 'no upstream fetch on redirect');
});

test('handler: cookie pref-lang=fr on /papers/ redirects to /fr/papers/', async () => {
  const req = makeRequest('https://sebastienrousseau.com/papers/', {
    headers: { Cookie: 'pref-lang=fr' },
  });
  const res = await callHandler(req);
  assert.equal(res.headers.get('location'),
    'https://sebastienrousseau.com/fr/papers/');
  // The index.html form first becomes the directory URL (crawl-redirects.js).
  const index = await callHandler(makeRequest('https://sebastienrousseau.com/papers/index.html', {
    headers: { Cookie: 'pref-lang=fr' },
  }));
  assert.equal(index.headers.get('location'), 'https://sebastienrousseau.com/papers/');
});

test('handler: cookie set to inactive lang is ignored → pass-through', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/', {
    headers: { Cookie: 'pref-lang=xx', 'Accept-Language': 'de' },
  });
  const res = await callHandler(req);
  // pref-lang=xx isn't ACTIVE → no cookie redirect. Accept-Language is
  // never sniffed, so the visitor lands on the canonical EN homepage.
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: ?lang=en passes through (explicit opt-out)', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/?lang=en');
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: ?lang=fr redirects, sets cookie, drops ?lang param', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/papers/?lang=fr');
  const res = await callHandler(req);
  assert.equal(res.status, 302);
  assert.equal(res.headers.get('location'),
    'https://sebastienrousseau.com/fr/papers/');
  const cookies = typeof res.headers.getSetCookie === 'function'
    ? res.headers.getSetCookie()
    : [res.headers.get('set-cookie') || ''];
  assert.ok(cookies.some(c => c.startsWith('pref-lang=fr')), 'cookie set');
  assert.ok(cookies.some(c => c.includes('SameSite=Lax')));
});

test('handler: ?lang=JA (case mixed) normalises + redirects', async () => {
  const req = makeRequest('https://sebastienrousseau.com/?lang=JA');
  const res = await callHandler(req);
  assert.equal(res.headers.get('location'), 'https://sebastienrousseau.com/ja/');
});

test('handler: ?lang=xx (inactive) falls through to canonical site', async () => {
  const req = makeRequest('https://sebastienrousseau.com/?lang=xx', {
    headers: { 'Accept-Language': 'de' },
  });
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: no cookie / no override → pass-through (canonical EN)', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/');
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: Accept-Language fr-FR no longer triggers a redirect', async () => {
  // Regression test for the bilingual-reader complaint: French-browser
  // visitors used to be 302'd to /fr/ before they could even see the
  // canonical site. Now they stay on / unless they explicitly opt in.
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/', {
    headers: { 'Accept-Language': 'fr-FR,fr;q=0.9,en;q=0.5' },
  });
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: /fr/ request (already in lang subtree) passes through', async () => {
  resetLog();
  const req = makeRequest('https://sebastienrousseau.com/fr/papers/');
  const res = await callHandler(req);
  assert.equal(res.status, 200);
  assert.equal(passThroughLog.length, 1);
});

test('handler: every response (redirect or origin) carries security headers', async () => {
  for (const scenario of [
    { url: 'https://sebastienrousseau.com/', headers: {} },
    { url: 'https://sebastienrousseau.com/', headers: { Cookie: 'pref-lang=fr' } },
    { url: 'https://sebastienrousseau.com/?lang=de', headers: {} },
    { url: 'https://sebastienrousseau.com/', headers: { 'Accept-Language': 'fr' } },
    { url: 'https://sebastienrousseau.com/main.css', headers: {} },
  ]) {
    const res = await callHandler(makeRequest(scenario.url, { headers: scenario.headers }));
    for (const name of Object.keys(SECURITY_HEADERS)) {
      assert.ok(
        res.headers.get(name),
        `missing ${name} for ${scenario.url} (status ${res.status})`,
      );
    }
  }
});

test('handler: formspree.io is allowlisted by every response CSP', async () => {
  for (const url of [
    'https://sebastienrousseau.com/',
    'https://sebastienrousseau.com/contact/',
    'https://sebastienrousseau.com/?lang=fr',
  ]) {
    const res = await callHandler(makeRequest(url));
    const csp = res.headers.get('content-security-policy');
    assert.match(
      csp,
      /form-action 'self' https:\/\/formspree\.io/,
      `formspree missing from CSP on ${url}`,
    );
  }
});

// ---------------------------------------------------------------------------
// ActivityPub delegation: exercised via /actor (the AP route that needs
// no origin fetch, so the lang-router test stays origin-free). The
// activitypub.js module owns its own coverage; this only verifies the
// router's truthy fast-path branch.
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Shokunin → Static Site Generator rebrand: permanent slug redirects.
// ---------------------------------------------------------------------------

test('trySlugRedirects: EN 2023-10-09 article slug → strips shokunin-', () => {
  const res = trySlugRedirects(new URL('https://x.example/2023-10-09-shokunin-the-fastest-rust-based-static-site-generator/'));
  assert.equal(res.status, 301);
  assert.equal(
    new URL(res.headers.get('location')).pathname,
    '/2023-10-09-the-fastest-rust-based-static-site-generator/',
  );
});

test('trySlugRedirects: locale-prefixed 2023-10-09 article redirects', () => {
  const res = trySlugRedirects(new URL('https://x.example/fr/2023-10-09-shokunin-generateur-de-sites-statiques-rust-le-plus-rapide/'));
  assert.equal(res.status, 301);
  assert.equal(
    new URL(res.headers.get('location')).pathname,
    '/fr/2023-10-09-generateur-de-sites-statiques-rust-le-plus-rapide/',
  );
});

test('trySlugRedirects: /made-with-ssg/ → /made-with-static-site-generator/', () => {
  const res = trySlugRedirects(new URL('https://x.example/made-with-ssg/'));
  assert.equal(res.status, 301);
  assert.equal(
    new URL(res.headers.get('location')).pathname,
    '/made-with-static-site-generator/',
  );
});

test('trySlugRedirects: bare /made-with-ssg (no trailing slash) also redirects', () => {
  const res = trySlugRedirects(new URL('https://x.example/made-with-ssg'));
  assert.equal(res.status, 301);
  assert.equal(
    new URL(res.headers.get('location')).pathname,
    '/made-with-static-site-generator/',
  );
});

test('trySlugRedirects: locale credit page (concu-avec-shokunin) redirects', () => {
  const res = trySlugRedirects(new URL('https://x.example/fr/concu-avec-shokunin/'));
  assert.equal(res.status, 301);
  assert.equal(
    new URL(res.headers.get('location')).pathname,
    '/fr/concu-avec-static-site-generator/',
  );
});

test('trySlugRedirects: unrelated paths pass through (null)', () => {
  assert.equal(trySlugRedirects(new URL('https://x.example/')), null);
  assert.equal(trySlugRedirects(new URL('https://x.example/about/')), null);
  assert.equal(trySlugRedirects(new URL('https://x.example/2023-10-09-the-fastest-rust-based-static-site-generator/')), null);
  // No false positive on an article that simply contains the word "shokunin"
  // somewhere downstream of the date.
  assert.equal(trySlugRedirects(new URL('https://x.example/2024-01-01-not-shokunin-related/')), null);
});

test('handler: shokunin URL redirects via the rebrand layer', async () => {
  resetLog();
  const res = await callHandler(makeRequest('https://sebastienrousseau.com/made-with-ssg/'));
  assert.equal(res.status, 301);
  assert.equal(
    new URL(res.headers.get('location')).pathname,
    '/made-with-static-site-generator/',
  );
  assert.equal(passThroughLog.length, 0, 'rebrand redirects must not hit origin');
});

test('handler: /actor delegates to ActivityPub handler, skips locale + CSP path', async () => {
  resetLog();
  const res = await callHandler(makeRequest('https://sebastienrousseau.com/actor'));
  // While PUBLIC_KEY_PEM is the placeholder, activitypub.js short-circuits to
  // 503 + text/plain (see commit e9caa541cd). The router's responsibility (
  // delegate to AP, never pass to origin) is still what we assert. When a
  // real RSA-2048 key replaces the PEM, flip these back to 200 + /activity\+json/.
  assert.equal(res.status, 503);
  assert.match(res.headers.get('content-type'), /text\/plain/);
  assert.equal(passThroughLog.length, 0, 'AP routes must not pass through to origin');
});

// ---------------------------------------------------------------------------
// Doubled locale prefix (/<lang>/<lang>/...) → 301 to the second locale.
// ---------------------------------------------------------------------------

test('tryDoubledLocaleRedirect: /de/es/<slug>/ → /es/<slug>/', () => {
  const res = tryDoubledLocaleRedirect(new URL('https://x.example/de/es/2026-06-07-slug/'));
  assert.equal(res.status, 301);
  assert.equal(new URL(res.headers.get('location')).pathname, '/es/2026-06-07-slug/');
});

test('tryDoubledLocaleRedirect: adds the missing trailing slash in one hop', () => {
  const res = tryDoubledLocaleRedirect(new URL('https://x.example/ja/ja/2026-05-27-slug'));
  assert.equal(new URL(res.headers.get('location')).pathname, '/ja/2026-05-27-slug/');
});

test('tryDoubledLocaleRedirect: keeps file paths and bare doubled roots', () => {
  const file = tryDoubledLocaleRedirect(new URL('https://x.example/fr/de/rss.xml'));
  assert.equal(new URL(file.headers.get('location')).pathname, '/de/rss.xml');
  const root = tryDoubledLocaleRedirect(new URL('https://x.example/fr/de'));
  assert.equal(new URL(root.headers.get('location')).pathname, '/de/');
});

test('tryDoubledLocaleRedirect: leaves single-locale and non-locale paths alone', () => {
  assert.equal(tryDoubledLocaleRedirect(new URL('https://x.example/de/2026-06-07-slug/')), null);
  assert.equal(tryDoubledLocaleRedirect(new URL('https://x.example/de/tags/')), null);
  assert.equal(tryDoubledLocaleRedirect(new URL('https://x.example/about/es/')), null);
  // A retired code is not a locale prefix any more.
  assert.equal(tryDoubledLocaleRedirect(new URL('https://x.example/nl/th/2026-06-07-slug/')), null);
  assert.equal(tryDoubledLocaleRedirect(new URL('https://x.example/')), null);
});

test('handler 301s a doubled locale path before locale routing', async () => {
  const res = await callHandler(new Request('https://sebastienrousseau.com/es/de/2026-06-07-slug/'));
  assert.equal(res.status, 301);
  assert.equal(new URL(res.headers.get('location')).pathname, '/de/2026-06-07-slug/');
});

// ---------------------------------------------------------------------------
// Renamed URLs are permanent: 301, never the 302 the locale preference uses.
// ---------------------------------------------------------------------------
// A visitor with a `pref-lang` cookie (or `?lang=`) gets a 302 to their
// locale on any page navigation. A renamed URL must not take that path: it
// would answer a temporary redirect to `/<lang>/<old-path>/`, a stub or a
// 404, instead of one permanent hop to the page that replaced it, and search
// engines would keep the old URL indexed.

const RENAMED = '/2026-banking-architecture-whitepaper/';
const RENAMED_TARGET = '/2026-06-21-banking-architecture-whitepaper/';

function renamedEnv() {
  return {
    ASSETS: {
      fetch: async (req) => (new URL(req.url).pathname === '/redirects.json'
        ? new Response(JSON.stringify({ version: 1, redirects: { [RENAMED]: RENAMED_TARGET } }))
        : new Response('missing', { status: 404 })),
    },
  };
}

test('handler: renamed URL is a 301, not a 302, even with a locale preference', async () => {
  for (const opts of [
    {},
    { headers: { Cookie: 'pref-lang=fr' } },
    { method: 'HEAD', headers: { Cookie: 'pref-lang=de' } },
  ]) {
    _resetRedirectMapCache();
    resetLog();
    const res = await handler.fetch(
      makeRequest(`https://sebastienrousseau.com${RENAMED}`, opts), renamedEnv(), {},
    );
    assert.equal(res.status, 301, JSON.stringify(opts));
    assert.notEqual(res.status, 302);
    assert.equal(res.headers.get('location'), `https://sebastienrousseau.com${RENAMED_TARGET}`);
    assert.equal(passThroughLog.length, 0, 'a renamed URL never reaches origin');
  }
  const viaQuery = await handler.fetch(
    makeRequest(`https://sebastienrousseau.com${RENAMED}?lang=fr`), renamedEnv(), {},
  );
  assert.equal(viaQuery.status, 301);
  assert.equal(viaQuery.headers.get('location'),
    `https://sebastienrousseau.com${RENAMED_TARGET}?lang=fr`);
  _resetRedirectMapCache();
});

// The Shokunin rebrand strips `shokunin-` from the 2023-10-09 article. Where
// that article was renamed again (the Arabic slug), the stripped path is
// itself a key in redirects.json, and answering it alone made two hops:
// shokunin -> stripped -> renamed. deploy-drift's live check caught it.
const SHOKUNIN_AR = '/de/2023-10-09-shokunin-the-fastest-rust-based-static-site-generator/';
const STRIPPED_AR = '/de/2023-10-09-the-fastest-rust-based-static-site-generator/';
const RENAMED_AR = '/de/2023-10-09-asra-muwallid-lilmawaqi-alsakina-rust/';

function shokuninEnv() {
  return {
    ASSETS: {
      fetch: async (req) => (new URL(req.url).pathname === '/redirects.json'
        ? new Response(JSON.stringify({ version: 1, redirects: { [STRIPPED_AR]: RENAMED_AR } }))
        : new Response('missing', { status: 404 })),
    },
  };
}

// A doubled-locale path whose corrected form was renamed (a Thai article
// that took a Thai slug) answered /nl/th/<en-slug>/ -> /th/<en-slug>/ ->
// /th/<th-slug>/: two hops (F53). It must be one 301 to the final URL.
const DOUBLED_TH = '/fr/es/2026-06-07-autonomous-treasury-index/';
const STRIPPED_TH = '/es/2026-06-07-autonomous-treasury-index/';
const RENAMED_TH = '/es/2026-06-07-dachani-khlang-attanomat/';

function doubledEnv() {
  return {
    ASSETS: {
      fetch: async (req) => (new URL(req.url).pathname === '/redirects.json'
        ? new Response(JSON.stringify({ version: 1, redirects: { [STRIPPED_TH]: RENAMED_TH } }))
        : new Response('missing', { status: 404 })),
    },
  };
}

test('handler: doubled locale whose target was renamed is one 301 to the final URL', async () => {
  for (const method of ['GET', 'HEAD']) {
    _resetRedirectMapCache();
    resetLog();
    const res = await handler.fetch(
      makeRequest(`https://sebastienrousseau.com${DOUBLED_TH}`, { method }), doubledEnv(), {},
    );
    assert.equal(res.status, 301, method);
    assert.equal(res.headers.get('location'), `https://sebastienrousseau.com${RENAMED_TH}`, method);
    assert.equal(passThroughLog.length, 0, 'never reaches origin');
  }
  _resetRedirectMapCache();
});

test('handler: rebranded slug that was renamed again is one 301 to the final URL', async () => {
  for (const method of ['GET', 'HEAD']) {
    _resetRedirectMapCache();
    resetLog();
    const res = await handler.fetch(
      makeRequest(`https://sebastienrousseau.com${SHOKUNIN_AR}?ref=x`, { method }),
      shokuninEnv(), {},
    );
    assert.equal(res.status, 301, method);
    assert.equal(res.headers.get('location'),
      `https://sebastienrousseau.com${RENAMED_AR}?ref=x`, method);
    assert.equal(passThroughLog.length, 0, 'never reaches origin');
  }
  _resetRedirectMapCache();
});

test('handler: rebranded slug not in the map still strips shokunin-', async () => {
  _resetRedirectMapCache();
  const path = '/fr/2023-10-09-shokunin-generateur-de-sites-statiques-rust-le-plus-rapide/';
  const res = await handler.fetch(
    makeRequest(`https://sebastienrousseau.com${path}`), shokuninEnv(), {},
  );
  assert.equal(res.status, 301);
  assert.equal(res.headers.get('location'),
    'https://sebastienrousseau.com/fr/2023-10-09-generateur-de-sites-statiques-rust-le-plus-rapide/');
  _resetRedirectMapCache();
});

test('handler: /api/event delegates to events handler with API security headers', async () => {
  resetLog();
  const res = await callHandler(makeRequest('https://sebastienrousseau.com/api/event'));
  assert.equal(res.status, 405);
  assert.equal(res.headers.get('allow'), 'POST');
  assert.equal(passThroughLog.length, 0, '/api/event must not pass through to origin');
});

// ---------------------------------------------------------------------------
// Live headline figures: a page served through passThrough shows the
// profile's figures from profile.json (live-kpi.js), not the build's.
// ---------------------------------------------------------------------------

test('a page passed through shows the profile figures, not the built ones', async () => {
  const savedFetch = globalThis.fetch;
  globalThis.HTMLRewriter = class {
    on(_selector, handler) {
      this.handler = handler;
      return this;
    }

    transform(response) {
      const handler = this.handler;
      const body = new ReadableStream({
        async start(controller) {
          const html = await response.text();
          let value = null;
          await handler.element({ getAttribute: () => 'packages_published', setInnerContent: (v) => { value = v; } });
          controller.enqueue(new TextEncoder().encode(html.replace('>200<', `>${value}<`)));
          controller.close();
        },
      });
      return new Response(body, { status: response.status, headers: response.headers });
    }
  };
  globalThis.fetch = async (input) => {
    const url = typeof input === 'string' ? input : input.url;
    if (url.endsWith('/profile.json')) {
      const display = { all_time_downloads: '54.9M', recent_downloads: '2.6M', github_stars: '760', packages: '201' };
      return new Response(JSON.stringify({ numbers: { display } }), { status: 200 });
    }
    return new Response('<span data-kpi="packages_published">200</span>', {
      status: 200,
      headers: { 'content-type': 'text/html; charset=utf-8' },
    });
  };
  try {
    const res = await callHandler(makeRequest('https://sebastienrousseau.com/projects/'));
    assert.equal(res.status, 200);
    assert.equal(await res.text(), '<span data-kpi="packages_published">201</span>');
  } finally {
    globalThis.fetch = savedFetch;
    delete globalThis.HTMLRewriter;
  }
});

// ---------------------------------------------------------------------------
// Worker version stamping (X-Worker-Version) and /api/worker-version
// ---------------------------------------------------------------------------

test('handler: stamps X-Worker-Version when env.GIT_SHA is non-empty', async () => {
  assert.equal(WORKER_VERSION_HEADER, 'X-Worker-Version');
  const env = { GIT_SHA: '  deadbeef1234567890  ' };
  const pageRes = await handler.fetch(makeRequest('https://sebastienrousseau.com/'), env, {});
  assert.equal(pageRes.status, 200);
  assert.equal(pageRes.headers.get('X-Worker-Version'), 'deadbeef1234567890');

  const redirRes = await handler.fetch(
    makeRequest('https://sebastienrousseau.com/', { headers: { Cookie: 'pref-lang=fr' } }),
    env,
    {},
  );
  assert.equal(redirRes.status, 302);
  assert.equal(redirRes.headers.get('X-Worker-Version'), 'deadbeef1234567890');
});

test('handler: omits X-Worker-Version when env.GIT_SHA is missing, empty, or non-string', async () => {
  for (const env of [undefined, {}, { GIT_SHA: '' }, { GIT_SHA: '   ' }, { GIT_SHA: 123 }]) {
    const res = await handler.fetch(makeRequest('https://sebastienrousseau.com/'), env, {});
    assert.equal(res.headers.get('X-Worker-Version'), null);
  }
});

test('handler: GET and HEAD /api/worker-version report version with API security headers', async () => {
  const withSha = await handler.fetch(
    makeRequest('https://sebastienrousseau.com/api/worker-version'),
    { GIT_SHA: 'abc1234' },
    {},
  );
  assert.equal(withSha.status, 200);
  assert.equal(withSha.headers.get('Cache-Control'), 'no-store');
  assert.equal(withSha.headers.get('Content-Security-Policy'), API_SECURITY_HEADERS['Content-Security-Policy']);
  assert.equal(withSha.headers.get('X-Worker-Version'), 'abc1234');
  assert.deepEqual(await withSha.json(), { name: 'lang-router', version: 'abc1234' });

  const withoutSha = await handler.fetch(
    makeRequest('https://sebastienrousseau.com/api/worker-version'),
    {},
    {},
  );
  assert.equal(withoutSha.status, 200);
  assert.equal(withoutSha.headers.get('X-Worker-Version'), null);
  assert.deepEqual(await withoutSha.json(), { name: 'lang-router', version: 'unknown' });

  const headRes = await handler.fetch(
    makeRequest('https://sebastienrousseau.com/api/worker-version', { method: 'HEAD' }),
    { GIT_SHA: 'abc1234' },
    {},
  );
  assert.equal(headRes.status, 200);
  assert.equal(await headRes.text(), '');

  const postRes = await handler.fetch(
    makeRequest('https://sebastienrousseau.com/api/worker-version', { method: 'POST' }),
    { GIT_SHA: 'abc1234' },
    {},
  );
  assert.equal(postRes.status, 405);
  assert.equal(postRes.headers.get('Allow'), 'GET, HEAD');
  assert.equal(postRes.headers.get('X-Worker-Version'), 'abc1234');
});

test('handler: POST /mcp reaches MCP JSON-RPC initialize even with curl User-Agent', async () => {
  const req = new Request('https://sebastienrousseau.com/mcp', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'User-Agent': 'curl/8.7.1',
    },
    body: JSON.stringify({
      jsonrpc: '2.0',
      id: 1,
      method: 'initialize',
      params: { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 'test', version: '1.0' } },
    }),
  });
  const res = await handler.fetch(req, { GIT_SHA: 'fedcba9' }, {});
  assert.equal(res.status, 200);
  assert.equal(res.headers.get('Cache-Control'), 'no-store');
  assert.equal(res.headers.get('Content-Security-Policy'), API_SECURITY_HEADERS['Content-Security-Policy']);
  assert.equal(res.headers.get('X-Worker-Version'), 'fedcba9');
  const body = await res.json();
  assert.equal(body.jsonrpc, '2.0');
  assert.equal(body.id, 1);
  assert.equal(body.result.protocolVersion, '2025-06-18');
});
