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

const SCRIPTS = "script-src 'self' 'inline-speculation-rules'";
const POLICY = 'Content-Security-Policy';
const LISTED = {
  ...FILES,
  '/packed/demo/game.wasm.gz': 'gz bytes',
  '/build.json': JSON.stringify({
    scripts: {
      '/demo/index.html': ["'sha256-aaa='"],
      '/demo/api.html': ["'sha256-bbb='", "'wasm-unsafe-eval'"],
    },
    packed: { '/demo/game.wasm': 'application/wasm' },
  }),
};

test('a page may run its own inline scripts, and only its own', async () => {
  const home = (await get('/demo/', { files: LISTED })).headers.get(POLICY);
  assert.ok(home.includes(SCRIPTS));
  assert.match(home, /script-src [^;]* 'sha256-aaa=';/);
  assert.doesNotMatch(home, /bbb|wasm/);
  const api = (await get('/demo/api', { files: LISTED })).headers.get(POLICY);
  assert.match(api, /script-src [^;]* 'sha256-bbb=' 'wasm-unsafe-eval';/);
  assert.doesNotMatch(api, /aaa/);
});

test('an address with escapes and the project 404 page find their scripts', async () => {
  const files = {
    '/demo/a%20b.html': 'spaced',
    '/demo/404.html': 'own 404',
    '/build.json': JSON.stringify({
      scripts: { '/demo/a b.html': ["'sha256-ccc='"], '/demo/404.html': ["'sha256-ddd='"] },
      packed: {},
    }),
  };
  assert.match((await get('/demo/a%20b', { files })).headers.get(POLICY), /'sha256-ccc='/);
  assert.match((await get('/demo/none', { files })).headers.get(POLICY), /'sha256-ddd='/);
  assert.equal((await get('/demo/%E0%A4%A', { files })).status, 404);
});

test('a malformed address the file store refuses is passed on, not a crash', async () => {
  const refusing = env(LISTED);
  const list = refusing.ASSETS.fetch;
  refusing.ASSETS.fetch = async (request) => (
    request.url.endsWith('/build.json') ? list(request) : new Response(null, { status: 400 })
  );
  const res = await handler.fetch(new Request(`https://${PRODUCTION_HOST}/demo/%E0%A4%A`), refusing);
  assert.equal(res.status, 400);
  assert.equal(res.headers.get(POLICY), SECURITY_HEADERS[POLICY]);
});

test('a packed file is passed on compressed, with its own type', async () => {
  const res = await get('/demo/game.wasm', { files: LISTED });
  assert.equal(res.status, 200);
  assert.equal(await res.text(), 'gz bytes');
  assert.equal(res.headers.get('Content-Type'), 'application/wasm');
  assert.equal(res.headers.get('Content-Encoding'), 'gzip');
  assert.equal(res.headers.get('X-Content-Type-Options'), 'nosniff');
  assert.equal(res.headers.get(BUILD_HEADER), 'abc123');
  assert.equal((await get('/demo/', { files: LISTED })).headers.get('Content-Encoding'), null);
});

test('an address is found however its characters are written', async () => {
  // Cloudflare answers a path that is not in its own spelling with a redirect.
  const strict = env({ '/demo/macro.a!.html': 'macro', '/demo/a%2Bb.html': 'plus' });
  const list = strict.ASSETS.fetch;
  strict.ASSETS.fetch = async (request) => {
    const { pathname } = new URL(request.url);
    const own = pathname.split('/').map((part) => encodeURIComponent(decodeURIComponent(part))).join('/');
    return own === pathname ? list(request) : new Response(null, { status: 307, headers: { Location: own } });
  };
  for (const [path, body] of [
    ['macro.a%21.html', 'macro'], ['macro.a!.html', 'macro'], ['macro.a%21', 'macro'],
    ['a+b.html', 'plus'], ['a%2Bb.html', 'plus'],
  ]) {
    const res = await handler.fetch(new Request(`https://${PRODUCTION_HOST}/demo/${path}`), strict);
    assert.equal(res.status, 200, path);
    assert.equal(await res.text(), body, path);
  }
});

test('only script-src changes', async () => {
  const other = (policy) => policy.split('; ').filter((d) => !d.startsWith('script-src'));
  const home = (await get('/demo/', { files: LISTED })).headers.get(POLICY);
  assert.deepEqual(other(home), other(SECURITY_HEADERS[POLICY]));
});

for (const [what, path, files] of [
  ['a page that is not listed', '/demo/guide/', LISTED],
  ['a missing page', '/demo/none', LISTED],
  ['a build without a list', '/demo/', FILES],
  ['a list that cannot be read', '/demo/', { ...FILES, '/build.json': '<html>' }],
]) {
  test(`${what} keeps the strict policy`, async () => {
    assert.equal((await get(path, { files })).headers.get(POLICY), SECURITY_HEADERS[POLICY]);
  });
}
