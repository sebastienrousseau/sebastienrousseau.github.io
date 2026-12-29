#!/usr/bin/env node
// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/**
 * A project site answers every path as GitHub Pages did, with lang-router's
 * security headers.
 *
 *   node --test workers/test_project_site.mjs
 */
import { test } from 'node:test';
import { strict as assert } from 'node:assert';

import * as worker from './project-site.js';
import { SECURITY_HEADERS } from './lang-router.js';

const handler = worker.default;
const PRODUCTION_HOST = 'sebastienrousseau.com';
const BUILD_HEADER = 'X-Project-Build';

const FILES = {
  '/demo/index.html': 'home',
  '/demo/api.html': 'api',
  '/demo/guide/index.html': 'guide',
  '/demo/app.js': 'js',
  '/404.html': 'site 404',
};

function env(files = FILES) {
  return {
    SITE: 'demo',
    BUILD: 'abc123',
    ASSETS: {
      fetch: async (request) => {
        const body = files[new URL(request.url).pathname];
        return new Response(body ?? null, { status: body === undefined ? 404 : 200 });
      },
    },
  };
}

function get(path, { files, host = PRODUCTION_HOST, ...init } = {}) {
  return handler.fetch(new Request(`https://${host}${path}`, init), env(files));
}

for (const [path, body] of [
  ['/demo/', 'home'],
  ['/demo/api.html', 'api'],
  ['/demo/api', 'api'],
  ['/demo/guide/', 'guide'],
  ['/demo/app.js', 'js'],
]) {
  test(`${path} answers 200 without a redirect`, async () => {
    const res = await get(path);
    assert.equal(res.status, 200);
    assert.equal(await res.text(), body);
    assert.equal(res.headers.get(BUILD_HEADER), 'abc123');
    assert.equal(res.headers.get('X-Robots-Tag'), null);
  });
}

test('a directory without its slash moves to it and keeps the query', async () => {
  for (const [from, to] of [['/demo', '/demo/'], ['/demo/guide?q=1', '/demo/guide/?q=1']]) {
    const res = await get(from);
    assert.equal(res.status, 301);
    assert.equal(res.headers.get('Location'), to);
  }
});

test('a missing path gets the project 404 page, else the one of this site', async () => {
  const own = { ...FILES, '/demo/404.html': 'own 404' };
  for (const [files, body] of [[FILES, 'site 404'], [own, 'own 404'], [{}, '']]) {
    const res = await get('/demo/none/', { files });
    assert.equal(res.status, 404);
    assert.equal(await res.text(), body);
  }
});

test('every answer carries the security headers of lang-router', async () => {
  for (const [path, init] of [['/demo/', {}], ['/demo', {}], ['/demo/none', {}], ['/demo/', { method: 'POST' }]]) {
    const res = await get(path, init);
    for (const [name, value] of Object.entries(SECURITY_HEADERS)) {
      assert.equal(res.headers.get(name), value, `${name} on ${path}`);
    }
  }
});

test('only GET and HEAD are answered', async () => {
  assert.equal((await get('/demo/', { method: 'HEAD' })).status, 200);
  const res = await get('/demo/', { method: 'POST' });
  assert.equal(res.status, 405);
  assert.equal(res.headers.get('Allow'), 'GET, HEAD');
});

test('the preview address is kept out of search engines', async () => {
  const res = await get('/demo/', { host: 'project-demo.example.workers.dev' });
  assert.equal(res.headers.get('X-Robots-Tag'), 'noindex');
});

test('the module exports only its handler, or the runtime refuses to start', () => {
  assert.deepEqual(Object.keys(worker), ['default']);
});
