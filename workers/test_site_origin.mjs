#!/usr/bin/env node
// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/**
 * Where lang-router reads the site from: the sebastienrousseau-site Worker
 * (its static assets) when the SITE service binding is present, else the
 * GitHub Pages origin behind the route, as before the binding existed.
 *
 *   node --test workers/test_site_origin.mjs
 */
import { test, beforeEach, after } from 'node:test';
import { strict as assert } from 'node:assert';

import handler from './lang-router.js';
import { EDGE_COPY_PREFIX, _resetBuildIdCache, fetchOrigin, useOrigin } from './edge-routes.js';

const realFetch = globalThis.fetch;
let originHits = [];

function ok(tag) {
  return new Response(`<!doctype html><title>${tag}</title>`, {
    status: 200,
    headers: { 'content-type': 'text/html; charset=utf-8' },
  });
}

beforeEach(() => {
  originHits = [];
  globalThis.fetch = async (input) => {
    originHits.push(typeof input === 'string' ? input : input.url);
    return ok('origin');
  };
});

after(() => {
  globalThis.fetch = realFetch;
});

function siteBinding() {
  const hits = [];
  return {
    hits,
    fetch: async (input) => {
      hits.push(typeof input === 'string' ? input : input.url);
      return ok('site');
    },
  };
}

test('no SITE binding: an asset is fetched from the Pages origin', async () => {
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/styles.css'), {}, {});
  assert.equal(res.status, 200);
  assert.deepEqual(originHits, ['https://sebastienrousseau.com/styles.css']);
});

test('SITE binding: an asset is read from the site Worker, never the origin', async () => {
  const site = siteBinding();
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/styles.css'), { SITE: site }, {});
  assert.equal(res.status, 200);
  assert.match(await res.text(), /site/);
  assert.deepEqual(site.hits, ['https://sebastienrousseau.com/styles.css']);
  assert.deepEqual(originHits, []);
});

test('SITE binding: a non-GET request passes through to the site Worker', async () => {
  const site = siteBinding();
  const req = new Request('https://sebastienrousseau.com/contact/', { method: 'POST', body: 'x' });
  await handler.fetch(req, { SITE: site }, {});
  assert.deepEqual(site.hits, ['https://sebastienrousseau.com/contact/']);
  assert.deepEqual(originHits, []);
});

test('a later request without the binding goes back to the origin', async () => {
  await handler.fetch(new Request('https://sebastienrousseau.com/a.css'), { SITE: siteBinding() }, {});
  originHits = [];
  await handler.fetch(new Request('https://sebastienrousseau.com/b.css'), {}, {});
  assert.deepEqual(originHits, ['https://sebastienrousseau.com/b.css']);
});

test('a SITE binding without fetch is ignored', async () => {
  await handler.fetch(new Request('https://sebastienrousseau.com/c.css'), { SITE: {} }, {});
  assert.deepEqual(originHits, ['https://sebastienrousseau.com/c.css']);
});

// The site Worker answers a missing path with an empty 404
// (workers/site/wrangler.jsonc, not_found_handling "none"); lang-router
// asks GitHub Pages for the same path (project sites, below), and when
// Pages has no page either, fills in the not-found page, read from the
// site Worker.
function siteWithPages(pages) {
  const hits = [];
  return {
    hits,
    fetch: async (input) => {
      const url = new URL(typeof input === 'string' ? input : input.url);
      hits.push(url.pathname);
      const body = pages[url.pathname];
      return body === undefined
        ? new Response(null, { status: 404 })
        : new Response(body, { status: 200, headers: { 'content-type': 'text/html; charset=utf-8' } });
    },
  };
}

const NOT_FOUND = { '/404/': 'EN not found', '/de/404/': 'DE nicht gefunden' };

test('SITE binding: a missing page gets its locale\'s not-found page from the site Worker', async () => {
  const pages = pagesOrigin({});
  const site = siteWithPages(NOT_FOUND);
  const de = await handler.fetch(new Request('https://sebastienrousseau.com/de/gibt-es-nicht/'), { SITE: site }, {});
  assert.equal(de.status, 404);
  assert.equal(await de.text(), 'DE nicht gefunden');
  const en = await handler.fetch(new Request('https://sebastienrousseau.com/no-such-page/'), { SITE: site }, {});
  assert.equal(en.status, 404);
  assert.equal(await en.text(), 'EN not found');
  assert.ok(site.hits.includes('/de/404/') && site.hits.includes('/404/'));
  assert.deepEqual(pages.map((c) => c.path), ['/de/gibt-es-nicht/', '/no-such-page/']);
});

test('SITE binding: a missing asset gets the not-found page, not an empty body', async () => {
  const pages = pagesOrigin({});
  const site = siteWithPages(NOT_FOUND);
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/images/missing.png'), { SITE: site }, {});
  assert.equal(res.status, 404);
  assert.equal(await res.text(), 'EN not found');
  assert.deepEqual(site.hits, ['/images/missing.png', '/404/']);
  assert.deepEqual(pages.map((c) => c.path), ['/images/missing.png']);
});

// GitHub Pages also serves the owner's project sites under this domain
// (/pain001-lsp/, /pain001-loader-xlsx/api.html, /pain001/ -> 301 to
// pain001.com). They are not in the site Worker's assets, so with the SITE
// binding every one of them answered 404 (since 4faf19ff). A SITE 404 for a
// GET or HEAD is now read again from the Pages origin, and only a 404 there
// too gets the not-found page.
const PROJECT = {
  '/pain001-lsp/': () => ok('pain001-lsp'),
  '/pain001-loader-xlsx/api.html': () => ok('api'),
  '/pain001-lsp/style.css': () => new Response('body{}', { status: 200, headers: { 'content-type': 'text/css' } }),
  '/pain001/': () => new Response(null, { status: 301, headers: { location: 'https://pain001.com/' } }),
};

function pagesOrigin(pages = PROJECT) {
  const calls = [];
  globalThis.fetch = async (input, init) => {
    const url = new URL(typeof input === 'string' ? input : input.url);
    calls.push({ path: url.pathname, method: typeof input === 'string' ? 'GET' : input.method, init });
    const page = pages[url.pathname];
    return page ? page() : new Response('GitHub Pages 404', { status: 404 });
  };
  return calls;
}

test('SITE binding: a project page missing from the site Worker is served from Pages', async () => {
  const pages = pagesOrigin();
  const site = siteWithPages(NOT_FOUND);
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/pain001-lsp/'), { SITE: site }, {});
  assert.equal(res.status, 200);
  assert.match(await res.text(), /pain001-lsp/);
  assert.deepEqual(site.hits, ['/pain001-lsp/']);
  assert.deepEqual(pages.map((c) => c.path), ['/pain001-lsp/']);
  assert.equal(pages[0].init.redirect, 'manual');
  const api = await handler.fetch(new Request('https://sebastienrousseau.com/pain001-loader-xlsx/api.html'), { SITE: site }, {});
  assert.equal(api.status, 200);
  assert.match(await api.text(), /api/);
});

test('SITE binding: a project asset missing from the site Worker is served from Pages', async () => {
  const pages = pagesOrigin();
  const site = siteWithPages(NOT_FOUND);
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/pain001-lsp/style.css'), { SITE: site }, {});
  assert.equal(res.status, 200);
  assert.equal(await res.text(), 'body{}');
  assert.deepEqual(site.hits, ['/pain001-lsp/style.css']);
  assert.deepEqual(pages.map((c) => c.path), ['/pain001-lsp/style.css']);
});

test('SITE binding: a HEAD for a project page falls back to Pages too', async () => {
  const pages = pagesOrigin();
  const req = new Request('https://sebastienrousseau.com/pain001-lsp/', { method: 'HEAD' });
  const res = await handler.fetch(req, { SITE: siteWithPages(NOT_FOUND) }, {});
  assert.equal(res.status, 200);
  assert.deepEqual(pages.map((c) => [c.path, c.method]), [['/pain001-lsp/', 'HEAD']]);
});

test('SITE binding: a project redirect from Pages passes through unfollowed', async () => {
  const pages = pagesOrigin();
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/pain001/'), { SITE: siteWithPages(NOT_FOUND) }, {});
  assert.equal(res.status, 301);
  assert.equal(res.headers.get('location'), 'https://pain001.com/');
  assert.deepEqual(pages.map((c) => c.path), ['/pain001/']);
  assert.equal(pages[0].init.redirect, 'manual');
});

test('SITE binding: a path missing from both gets the locale not-found page', async () => {
  const pages = pagesOrigin();
  const site = siteWithPages(NOT_FOUND);
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/de/gibt-es-nicht/'), { SITE: site }, {});
  assert.equal(res.status, 404);
  assert.equal(await res.text(), 'DE nicht gefunden');
  assert.deepEqual(site.hits, ['/de/gibt-es-nicht/', '/de/404/']);
  assert.deepEqual(pages.map((c) => c.path), ['/de/gibt-es-nicht/']);
});

test('SITE binding: a page the site Worker serves never touches Pages', async () => {
  const pages = pagesOrigin();
  const site = siteWithPages({ ...NOT_FOUND, '/about/': 'About' });
  const res = await handler.fetch(new Request('https://sebastienrousseau.com/about/'), { SITE: site }, {});
  assert.equal(res.status, 200);
  assert.equal(await res.text(), 'About');
  assert.deepEqual(pages, []);
});

// A write cannot be replayed: its body is consumed by the first fetch,
// and a static project site has nothing to accept it. It keeps the 404.
test('SITE binding: a non-GET 404 from the site Worker does not fall back', async () => {
  const pages = pagesOrigin();
  const req = new Request('https://sebastienrousseau.com/pain001-lsp/', { method: 'POST', body: 'x' });
  const res = await handler.fetch(req, { SITE: siteWithPages(NOT_FOUND) }, {});
  assert.equal(res.status, 404);
  assert.deepEqual(pages, []);
});

// The edge copy keeps only a 200, and the 200 it keeps for a project page
// is the one Pages served, never the site Worker's empty 404.
test('SITE binding: the edge copy stores the Pages page, never the SITE 404', async () => {
  _resetBuildIdCache();
  const pages = pagesOrigin();
  const site = siteWithPages(NOT_FOUND);
  useOrigin({ SITE: site });
  const cache = fakeCache();
  const ctx = fakeCtx();
  const url = new URL('https://sebastienrousseau.com/pain001-lsp/');
  const res = await fetchOrigin(new Request(url), url, ctx, cache);
  await ctx.settle();
  assert.equal(res.status, 200);
  const copy = cache.store.get(`https://sebastienrousseau.com${EDGE_COPY_PREFIX}/pain001-lsp/`);
  assert.equal(copy.status, 200);
  assert.match(await copy.text(), /pain001-lsp/);
  assert.deepEqual(pages.map((c) => c.path), ['/build-id.txt', '/pain001-lsp/']);
});

function fakeCache() {
  const store = new Map();
  return {
    store,
    async match(req) {
      return store.get(req.url)?.clone();
    },
    async put(req, res) {
      store.set(req.url, res);
    },
    async delete(req) {
      return store.delete(req.url);
    },
  };
}

function fakeCtx() {
  const pending = [];
  return { waitUntil: (p) => pending.push(p), settle: () => Promise.all(pending) };
}
