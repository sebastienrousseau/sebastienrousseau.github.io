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
