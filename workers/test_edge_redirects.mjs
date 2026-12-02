#!/usr/bin/env node
// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/**
 * Tests for how workers/edge-routes.js treats an origin redirect or a gone
 * page: never followed, never stored, and never hidden by an older copy.
 * Part of the edge-routes coverage gate in build.sh.
 */

import { test } from 'node:test';
import { strict as assert } from 'node:assert';

import {
  EDGE_HTML_TTL,
  EDGE_COPY_PREFIX,
  EDGE_STORED_AT,
  EDGE_BUILD,
  BUILD_ID_PATH,
  _resetBuildIdCache,
  fetchOrigin,
} from './edge-routes.js';

function fakeCache() {
  const store = new Map();
  return {
    store,
    async match(req) {
      const hit = store.get(req.url);
      return hit ? hit.clone() : undefined;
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
  return { pending, waitUntil: (p) => pending.push(p), settle: () => Promise.all(pending) };
}

async function withOrigin(responses, fn) {
  const calls = [];
  const prev = globalThis.fetch;
  globalThis.fetch = async (input, init) => {
    const url = typeof input === 'string' ? input : input.url;
    if (url.endsWith(BUILD_ID_PATH)) return new Response('', { status: 404 });
    calls.push({ url, init });
    const [status, body] = responses[0];
    return new Response(body, { status });
  };
  try {
    await fn(calls);
  } finally {
    globalThis.fetch = prev;
  }
}

const PAGE = 'https://sebastienrousseau.com/about/';
const COPY = `https://sebastienrousseau.com${EDGE_COPY_PREFIX}/about/`;

// A page that moved at the origin (GitHub Pages answers a project site on
// its own domain with a 301) must reach the visitor as that 301. The
// refresh followed it and stored the target page under the old path, and
// any non-200 left the copy in place, so the old URL served the moved
// page indefinitely instead of redirecting.
function expireCopy(cache) {
  const old = cache.store.get(COPY);
  const headers = new Headers(old.headers);
  headers.set(EDGE_STORED_AT, String(Date.now() - (EDGE_HTML_TTL + 1) * 1000));
  cache.store.set(COPY, new Response('v1', { status: 200, headers }));
}

async function withMovedOrigin(fn) {
  const calls = [];
  const prev = globalThis.fetch;
  globalThis.fetch = async (input, init) => {
    const url = typeof input === 'string' ? input : input.url;
    if (url.endsWith(BUILD_ID_PATH)) return new Response('', { status: 404 });
    calls.push({ url, init });
    if (calls.length === 1) return new Response('v1', { status: 200 });
    return new Response(null, { status: 301, headers: { location: 'https://docs.example.org/' } });
  };
  try {
    await fn(calls);
  } finally {
    globalThis.fetch = prev;
  }
}

test('SWR: a refresh never follows a redirect, and a moved page drops its copy', async () => {
  const cache = fakeCache();
  const ctx = fakeCtx();
  await withMovedOrigin(async (calls) => {
    await fetchOrigin(new Request(PAGE), new URL(PAGE), ctx, cache);
    await ctx.settle();
    expireCopy(cache);
    const stale = await fetchOrigin(new Request(PAGE), new URL(PAGE), ctx, cache);
    assert.equal(await stale.text(), 'v1');
    await ctx.settle();
    assert.equal(calls[1].init.redirect, 'manual');
    assert.equal(cache.store.has(COPY), false);
    const res = await fetchOrigin(new Request(PAGE), new URL(PAGE), ctx, cache);
    assert.equal(res.status, 301);
    assert.equal(res.headers.get('location'), 'https://docs.example.org/');
  });
});

test('SWR: a miss passes a redirect through without storing it', async () => {
  const cache = fakeCache();
  const ctx = fakeCtx();
  await withOrigin([[301, '']], async (calls) => {
    const res = await fetchOrigin(new Request(PAGE), new URL(PAGE), ctx, cache);
    assert.equal(res.status, 301);
    await ctx.settle();
    assert.equal(calls[0].init.redirect, 'manual');
    assert.equal(cache.store.size, 0);
  });
});

test('SWR: a copy from an older build gives way to a redirect or a 410', async () => {
  for (const status of [301, 410]) {
    const cache = fakeCache();
    const ctx = fakeCtx();
    const headers = new Headers({ [EDGE_STORED_AT]: String(Date.now()), [EDGE_BUILD]: 'aaaaaaa' });
    cache.store.set(COPY, new Response('old build', { status: 200, headers }));
    const prev = globalThis.fetch;
    globalThis.fetch = async (input) => {
      const url = typeof input === 'string' ? input : input.url;
      if (url.endsWith(BUILD_ID_PATH)) return new Response('bbbbbbb', { status: 200 });
      return new Response(null, { status, headers: { location: 'https://docs.example.org/' } });
    };
    try {
      _resetBuildIdCache();
      const res = await fetchOrigin(new Request(PAGE), new URL(PAGE), ctx, cache);
      assert.equal(res.status, status);
      await ctx.settle();
      assert.equal(cache.store.has(COPY), false);
    } finally {
      globalThis.fetch = prev;
      _resetBuildIdCache();
    }
  }
});

