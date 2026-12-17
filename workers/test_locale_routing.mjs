// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Locale redirects through the whole handler (plan WP-S1.4, WP-S3.7, WP-S7.1).
//
// F4: the router built `/<lang>/<path>` from the English path, so a reader
// with `pref-lang=fr` on /about/ was sent to /fr/about/, which is a 404: the
// French page is /fr/a-propos/. The router now maps the first segment
// through worker-assets/slugs/<lang>.json and serves the English page when
// the locale has no page for it.

import { test, beforeEach, afterEach } from 'node:test';
import { strict as assert } from 'node:assert';

import handler, { _resetActiveLangsCache, _resetRedirectMapCache } from './lang-router.js';

const SLUGS = {
  'slugs/fr.json': { version: 1, slugs: { about: 'a-propos', research: 'recherche', '2026-01-02-an-article': '2026-01-02-un-article' } },
  'slugs/de.json': { version: 1, slugs: { about: 'uber-mich', research: 'forschung' } },
  'slugs/ja.json': { version: 1, slugs: { about: 'nitsuite' } },
};

function assets(files) {
  return {
    fetch: async (req) => {
      const name = new URL(req.url).pathname.slice(1);
      return name in files ? Response.json(files[name]) : new Response('', { status: 404 });
    },
  };
}

const realFetch = globalThis.fetch;
const realLog = console.log;
let logged = [];

beforeEach(() => {
  _resetActiveLangsCache();
  _resetRedirectMapCache();
  logged = [];
  console.log = (line) => logged.push(line);
  globalThis.fetch = async () => new Response('<!doctype html><title>ok</title>', {
    status: 200,
    headers: { 'content-type': 'text/html; charset=utf-8' },
  });
});

afterEach(() => {
  globalThis.fetch = realFetch;
  console.log = realLog;
});

function call(path, { cookie, env } = {}) {
  const headers = new Headers(cookie ? { Cookie: cookie } : {});
  const request = new Request(`https://sebastienrousseau.com${path}`, { headers });
  return handler.fetch(request, env || { ASSETS: assets(SLUGS) }, {});
}

test('pref-lang=fr on /about/ redirects to the French page /fr/a-propos/', async () => {
  const res = await call('/about/', { cookie: 'pref-lang=fr' });
  assert.equal(res.status, 302);
  assert.equal(new URL(res.headers.get('Location')).pathname, '/fr/a-propos/');
});

test('pref-lang=de on /research/ redirects to /de/forschung/', async () => {
  const res = await call('/research/', { cookie: 'pref-lang=de' });
  assert.equal(new URL(res.headers.get('Location')).pathname, '/de/forschung/');
});

test('an article is mapped to its translated slug, keeping the rest of the path', async () => {
  const res = await call('/2026-01-02-an-article/', { cookie: 'pref-lang=fr' });
  assert.equal(new URL(res.headers.get('Location')).pathname, '/fr/2026-01-02-un-article/');
});

test('?lang=de maps the slug, sets the cookie and drops the parameter', async () => {
  const res = await call('/about/?lang=de&x=1');
  const loc = new URL(res.headers.get('Location'));
  assert.equal(loc.pathname, '/de/uber-mich/');
  assert.equal(loc.search, '?x=1');
  assert.match(res.headers.get('Set-Cookie'), /^pref-lang=de; /);
});

test('the home page redirects to the locale root', async () => {
  const res = await call('/', { cookie: 'pref-lang=de' });
  assert.equal(new URL(res.headers.get('Location')).pathname, '/de/');
});

test('a page the locale does not have serves the English page, no redirect', async () => {
  const res = await call('/glossary/', { cookie: 'pref-lang=de' });
  assert.equal(res.status, 200);
  assert.equal(res.headers.get('Location'), null);
});

test('without the slug asset the router keeps the English path, as before', async () => {
  const res = await call('/about/', { cookie: 'pref-lang=fr', env: {} });
  assert.equal(new URL(res.headers.get('Location')).pathname, '/fr/about/');
});

// WP-S3.7: request-derived locale values never reach a header raw.
const HOSTILE = ['%', '../', 'fr%0d%0a', 'fr\r\nX-Evil: 1', 'zz', 'FR"', 'fr;', ' fr', '<script>'];

for (const raw of HOSTILE) {
  for (const where of ['cookie', 'query']) {
    test(`a hostile ${where} value ${JSON.stringify(raw)} never reaches a header`, async () => {
      const res = where === 'cookie'
        ? await call('/about/', { cookie: `pref-lang=${encodeURIComponent(raw)}` })
        : await call(`/about/?lang=${encodeURIComponent(raw)}`);
      for (const [name, value] of res.headers) {
        if (name === 'content-security-policy') continue;
        assert.ok(!value.includes(raw.trim()) || raw.trim() === 'fr', `${name}: ${value}`);
      }
      assert.ok(res.status === 200 || res.status === 302);
    });
  }
}

test('mixed case is normalised: ?lang=JA redirects to /ja/ and sets ja', async () => {
  const res = await call('/about/?lang=JA');
  assert.equal(new URL(res.headers.get('Location')).pathname, '/ja/nitsuite/');
  assert.match(res.headers.get('Set-Cookie'), /^pref-lang=ja; /);
});

test('pref-lang=en serves English even with ?lang=fr', async () => {
  const res = await call('/about/?lang=fr', { cookie: 'pref-lang=en' });
  assert.equal(res.status, 200);
});

// WP-S7.1: one structured line per redirect and per error.
test('a redirect logs one JSON line without IP or user agent', async () => {
  await call('/about/', { cookie: 'pref-lang=fr' });
  assert.equal(logged.length, 1);
  const line = JSON.parse(logged[0]);
  assert.deepEqual(Object.keys(line).sort(), ['event', 'lang', 'ms', 'path', 'ray', 'status']);
  assert.equal(line.event, 'redirect');
  assert.equal(line.status, 302);
  assert.equal(line.lang, 'fr');
  assert.equal(line.path, '/about/');
});

test('a 200 page logs nothing', async () => {
  await call('/about/');
  assert.equal(logged.length, 0);
});

test('an origin 404 logs a client_error line', async () => {
  globalThis.fetch = async () => new Response('gone', { status: 404, headers: { 'content-type': 'text/html' } });
  await call('/nope/');
  assert.equal(JSON.parse(logged[0]).event, 'client_error');
});

test('an exception inside the handler is logged once and answered with a 500', async () => {
  globalThis.fetch = async () => { throw new TypeError('origin unreachable'); };
  const res = await call('/about/');
  assert.equal(res.status, 500);
  assert.equal(res.headers.get('Strict-Transport-Security') !== null, true);
  assert.equal(logged.length, 1);
  const line = JSON.parse(logged[0]);
  assert.equal(line.event, 'error');
  assert.equal(line.status, 500);
  assert.equal(line.error, 'TypeError');
});

// Unit cases for the branches the handler tests do not reach.
import { sanitiseLang, localisedPath, eventFor, eventLang, logEvent } from './locale.js';

test('sanitiseLang: only en or an active locale passes', () => {
  const active = new Set(['fr', 'fil', 'zh-hant']);
  assert.equal(sanitiseLang(null, active), null);
  assert.equal(sanitiseLang('EN', active), 'en');
  assert.equal(sanitiseLang('Fil', active), 'fil');
  assert.equal(sanitiseLang('zh-Hant', active), 'zh-hant');
  assert.equal(sanitiseLang('de', active), null);
  assert.equal(sanitiseLang('fr\r\n', active), null);
  assert.equal(sanitiseLang('constructor', active), null);
});

test('localisedPath: index.html, an unmapped segment, an empty segment', () => {
  const slugs = new Map([['about', 'a-propos']]);
  assert.equal(localisedPath('fr', '/index.html', slugs), '/fr/');
  assert.equal(localisedPath('fr', '/research/', slugs), null);
  assert.equal(localisedPath('fr', '//about/', slugs), null);
  assert.equal(localisedPath('fr', '/constructor/', slugs), null);
  assert.equal(localisedPath('fr', '/about/team/', slugs), '/fr/a-propos/team/');
});

test('eventFor: 5xx, 4xx, the four redirects, and nothing for 200 or 304', () => {
  assert.equal(eventFor(503), 'server_error');
  assert.equal(eventFor(410), 'client_error');
  for (const s of [301, 302, 307, 308]) assert.equal(eventFor(s), 'redirect');
  assert.equal(eventFor(200), null);
  assert.equal(eventFor(304), null);
});

test('eventLang: only an active locale is reported', () => {
  const active = new Set(['fr']);
  assert.equal(eventLang(null, active), null);
  assert.equal(eventLang('https://sebastienrousseau.com/fr/a-propos/', active), 'fr');
  assert.equal(eventLang('/api/x', active), null);
});

test('logEvent: carries the cf-ray id when present', () => {
  logEvent(new Request('https://x/', { headers: { 'cf-ray': 'abc-LHR' } }), { event: 'redirect' });
  assert.equal(JSON.parse(logged.at(-1)).ray, 'abc-LHR');
});

test('an origin 503 logs a server_error line', async () => {
  globalThis.fetch = async () => new Response('down', { status: 503, headers: { 'content-type': 'text/html' } });
  await call('/nope/');
  assert.equal(JSON.parse(logged.at(-1)).event, 'server_error');
});

// ADR-0015, amendment of 17 December 2026: thirty locales are retired.
test('a retired locale answers 410 Gone, noindex, without touching origin', async () => {
  let hits = 0;
  globalThis.fetch = async () => { hits += 1; return new Response('x'); };
  for (const path of ['/nl/', '/zh-hant/2026-01-02-x/', '/PT-BR/about/index.html', '/mr/rss.xml']) {
    const res = await call(path);
    assert.equal(res.status, 410, path);
    assert.equal(res.headers.get('X-Robots-Tag'), 'noindex', path);
    assert.ok(res.headers.get('Content-Security-Policy'), `${path} keeps the security headers`);
  }
  assert.equal(hits, 0);
});

test('a retired locale cookie or ?lang= is ignored: the English page is served', async () => {
  for (const req of [{ path: '/about/', cookie: 'pref-lang=nl' }, { path: '/about/?lang=ko' }]) {
    const res = await call(req.path, { cookie: req.cookie });
    assert.equal(res.status, 200, req.path);
    assert.equal(res.headers.get('Location'), null);
  }
});

test('a kept locale and a lookalike first segment are not gone', async () => {
  for (const path of ['/fr/', '/ja/about/', '/nlp-notes/', '/arch/']) {
    const res = await call(path);
    assert.notEqual(res.status, 410, path);
  }
});
