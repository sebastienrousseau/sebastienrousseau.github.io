// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

/**
 * MCP (Model Context Protocol) server routes for sebastienrousseau.com.
 *
 * Exposes the published research corpus over both:
 *   1. Sessionless MCP JSON-RPC 2.0 over Streamable HTTP at POST /mcp
 *      (protocol versions 2025-06-18, 2025-03-26, 2024-11-05), plus
 *      GET/HEAD discovery and OPTIONS CORS preflight on /mcp and /mcp/.
 *   2. Backwards-compatible read-only REST aliases under GET /mcp/v1/*.
 *
 * Read path: static manifest /api/mcp-resources.json + /feed.jsonl.
 * Zero KV, zero D1, Cloudflare Free Tier-safe.
 */

const MAX_LIMIT = 100;
const DEFAULT_LIMIT = 20;
const LATEST_PROTOCOL = '2025-06-18';
const SUPPORTED_PROTOCOLS = new Set(['2025-06-18', '2025-03-26', '2024-11-05']);
const ORIGIN_BASE = 'https://sebastienrousseau.com';

const CACHE_HEADERS = {
  'Cache-Control': 'public, max-age=86400, immutable',
  'Content-Type': 'application/json; charset=utf-8',
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type',
};

const STREAMABLE_CORS_HEADERS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET, HEAD, POST, OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type, Accept, MCP-Protocol-Version, Mcp-Session-Id',
};

const RPC_HEADERS = {
  ...STREAMABLE_CORS_HEADERS,
  'Cache-Control': 'no-store',
  'Content-Type': 'application/json; charset=utf-8',
};

const MCP_INSTRUCTIONS =
  'Read-only MCP server for sebastienrousseau.com. Use search, list_resources, or read_resource (and resources/list, resources/read) to query published articles under CC-BY-4.0.';

const MCP_TOOLS = [
  {
    name: 'search',
    description: 'Filter articles by query text and taxonomy tag or pillar.',
    inputSchema: {
      type: 'object',
      properties: {
        q: { type: 'string', description: 'Case-insensitive substring matched against title and summary.' },
        tag: { type: 'string', description: 'Taxonomy tag or pillar slug (case-insensitive).' },
        limit: { type: 'integer', minimum: 1, maximum: MAX_LIMIT, default: DEFAULT_LIMIT },
      },
      additionalProperties: false,
    },
  },
  {
    name: 'list_resources',
    description: 'Paginate the research corpus resources with cursor and limit.',
    inputSchema: {
      type: 'object',
      properties: {
        cursor: { type: 'string', description: 'Zero-based numeric offset from nextCursor.' },
        limit: { type: 'integer', minimum: 1, maximum: MAX_LIMIT, default: DEFAULT_LIMIT },
      },
      additionalProperties: false,
    },
  },
  {
    name: 'read_resource',
    description: 'Fetch canonical Markdown and metadata for an article URI or slug.',
    inputSchema: {
      type: 'object',
      properties: {
        uri: { type: 'string', description: 'Article mcp+article:// URI, canonical URL, or bare slug.' },
      },
      required: ['uri'],
      additionalProperties: false,
    },
  },
];

const SERVER_INFO = {
  protocolVersion: LATEST_PROTOCOL,
  serverInfo: {
    name: 'sebastienrousseau-mcp',
    version: '1.1.0',
    homepage: 'https://sebastienrousseau.com/iso20022-mcp/',
    registry: 'https://sebastienrousseau.com/.well-known/mcp/server.json',
  },
  capabilities: {
    resources: { subscribe: false, listChanged: false },
    tools: { listChanged: false },
  },
  tools: [
    { name: 'list_resources', endpoint: '/mcp/v1/list_resources', description: 'Paginate the research corpus resources with cursor and limit.' },
    { name: 'read_resource', endpoint: '/mcp/v1/read_resource', description: 'Fetch canonical Markdown and metadata for an article URI or slug.' },
    { name: 'search', endpoint: '/mcp/v1/search', description: 'Filter articles by query text and taxonomy tag or pillar.' },
  ],
};

function isStreamableEndpoint(pathname) {
  return pathname === '/mcp' || pathname === '/mcp/';
}

export function isMCPRoute(pathname) {
  return isStreamableEndpoint(pathname) || pathname.startsWith('/mcp/v1/');
}

function jsonResponse(body, init = {}) {
  return new Response(JSON.stringify(body), {
    status: init.status || 200,
    headers: { ...CACHE_HEADERS, ...(init.headers || {}) },
  });
}

function errorResponse(status, code, message) {
  return jsonResponse(
    { error: { code, message } },
    { status, headers: { 'Cache-Control': 'no-store' } },
  );
}

function rpcResult(id, result) {
  return { jsonrpc: '2.0', id, result };
}

function rpcError(id, code, message) {
  return { jsonrpc: '2.0', id, error: { code, message } };
}

function parseIntParam(v, def) {
  if (v == null) return def;
  const n = parseInt(String(v), 10);
  return Number.isFinite(n) && n >= 0 ? n : def;
}

function clampLimit(v) {
  return Math.min(MAX_LIMIT, Math.max(1, parseIntParam(v, DEFAULT_LIMIT)));
}

async function fetchManifest(originBase) {
  const res = await fetch(`${originBase}/api/mcp-resources.json`, {
    cf: { cacheTtl: 3600, cacheEverything: true },
  });
  if (!res.ok) throw new Error(`manifest ${res.status}`);
  return await res.json();
}

function resourceToMcp(rec) {
  return {
    uri: `mcp+article://sebastienrousseau.com/${rec.slug}`,
    name: rec.title,
    description: rec.summary,
    mimeType: 'text/markdown',
    canonical: rec.url,
    lang: rec.lang || 'en',
    license: rec.license || 'CC-BY-4.0',
    tags: rec.tags || [],
    pillars: rec.pillars || [],
    published_at: rec.published_at,
    updated_at: rec.updated_at,
  };
}

function listResourcesData(manifest, cursorRaw, limitRaw) {
  const cursor = parseIntParam(cursorRaw, 0);
  const limit = clampLimit(limitRaw);
  const all = manifest.resources || [];
  const slice = all.slice(cursor, cursor + limit);
  const nextCursor = cursor + limit < all.length ? String(cursor + limit) : null;
  return { resources: slice.map(resourceToMcp), nextCursor, total: all.length };
}

function findBySlugOrUri(manifest, key) {
  const all = manifest.resources || [];
  const slug = key.startsWith('mcp+article://sebastienrousseau.com/')
    ? key.replace('mcp+article://sebastienrousseau.com/', '')
    : key.startsWith('https://sebastienrousseau.com/')
      ? key.replace('https://sebastienrousseau.com/', '').replace(/\/$/, '')
      : key.replace(/^\/+|\/+$/g, '');
  return all.find(r => r.slug === slug);
}

async function readResourceData(manifest, uri, originBase) {
  const rec = findBySlugOrUri(manifest, uri);
  if (!rec) return { status: 404, code: 'not-found', message: `no resource for ${uri}` };
  const feedRes = await fetch(`${originBase}/feed.jsonl`, {
    cf: { cacheTtl: 3600, cacheEverything: true },
  });
  if (!feedRes.ok) {
    return { status: 502, code: 'corpus-unavailable', message: `feed ${feedRes.status}` };
  }
  const text = await feedRes.text();
  let body = null;
  for (const line of text.split('\n')) {
    if (!line) continue;
    try {
      const obj = JSON.parse(line);
      if (obj && obj.url && obj.url.includes(`/${rec.slug}/`)) {
        body = obj;
        break;
      }
    } catch {
      // skip malformed line
    }
  }
  if (!body) return { status: 404, code: 'not-found', message: `feed missing ${rec.slug}` };
  return {
    status: 200,
    contents: [
      {
        uri: `mcp+article://sebastienrousseau.com/${rec.slug}`,
        mimeType: 'text/markdown',
        text: body.body_markdown || '',
        metadata: {
          title: body.title,
          summary: body.summary,
          canonical: body.url,
          license: body.license || 'CC-BY-4.0',
          tags: body.tags || [],
          pillars: body.pillars || [],
          published_at: body.published_at,
          updated_at: body.updated_at,
        },
      },
    ],
  };
}

function searchResourcesData(manifest, qRaw, tagRaw, limitRaw) {
  const q = String(qRaw || '').toLowerCase().trim();
  const tag = String(tagRaw || '').toLowerCase().trim();
  const limit = clampLimit(limitRaw);
  const all = manifest.resources || [];
  const matches = all.filter(rec => {
    if (tag) {
      const tags = (rec.tags || []).map(t => t.toLowerCase());
      const pillars = (rec.pillars || []).map(t => t.toLowerCase());
      if (!tags.includes(tag) && !pillars.includes(tag)) return false;
    }
    if (q) {
      const hay = `${rec.title || ''} ${rec.summary || ''}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return Boolean(q || tag);
  });
  return {
    resources: matches.slice(0, limit).map(resourceToMcp),
    total: matches.length,
    query: { q: q || null, tag: tag || null },
  };
}

async function handleReadResource(url, manifest, originBase) {
  const uri = url.searchParams.get('uri');
  if (!uri) return errorResponse(400, 'missing-uri', 'uri query parameter required');
  const data = await readResourceData(manifest, uri, originBase);
  if (data.status !== 200) return errorResponse(data.status, data.code, data.message);
  return jsonResponse({ contents: data.contents });
}

function isPlainObject(v) {
  return Boolean(v) && typeof v === 'object' && !Array.isArray(v);
}

function isValidRpcId(id) {
  return typeof id === 'string' || typeof id === 'number' || id === null;
}

async function dispatchToolCall(id, params, originBase) {
  const name = params.name;
  if (name !== 'search' && name !== 'list_resources' && name !== 'read_resource') {
    return rpcError(id, -32602, 'Invalid params: unknown tool');
  }
  const args = params.arguments === undefined ? {} : params.arguments;
  if (!isPlainObject(args)) {
    return rpcError(id, -32602, 'Invalid params: arguments must be an object');
  }
  if (name === 'read_resource' && (typeof args.uri !== 'string' || !args.uri.trim())) {
    return rpcError(id, -32602, 'Invalid params: uri is required');
  }
  let manifest;
  try {
    manifest = await fetchManifest(originBase);
  } catch (err) {
    return rpcError(id, -32603, `Internal error: ${err.message}`);
  }
  if (name === 'search') {
    const out = searchResourcesData(manifest, args.q, args.tag, args.limit);
    return rpcResult(id, { content: [{ type: 'text', text: JSON.stringify(out) }], isError: false });
  }
  if (name === 'list_resources') {
    const out = listResourcesData(manifest, args.cursor, args.limit);
    return rpcResult(id, { content: [{ type: 'text', text: JSON.stringify(out) }], isError: false });
  }
  const data = await readResourceData(manifest, args.uri.trim(), originBase);
  if (data.status === 404) {
    return rpcResult(id, {
      content: [{ type: 'text', text: JSON.stringify({ error: data.message, uri: args.uri.trim() }) }],
      isError: true,
    });
  }
  if (data.status !== 200) return rpcError(id, -32603, `Internal error: ${data.message}`);
  return rpcResult(id, {
    content: [{ type: 'text', text: JSON.stringify({ contents: data.contents }) }],
    isError: false,
  });
}

async function dispatchRpcMessage(msg, originBase) {
  if (!isPlainObject(msg) || msg.jsonrpc !== '2.0' || typeof msg.method !== 'string' || !msg.method) {
    return rpcError(null, -32600, 'Invalid Request');
  }
  if (msg.params !== undefined && !isPlainObject(msg.params)) {
    const errId = isValidRpcId(msg.id) ? msg.id : null;
    return rpcError(errId, -32602, 'Invalid params: params must be an object');
  }
  if (!('id' in msg)) return null;
  if (!isValidRpcId(msg.id)) return rpcError(null, -32600, 'Invalid Request');
  const id = msg.id;
  const params = msg.params || {};

  if (msg.method === 'initialize') {
    const requested = typeof params.protocolVersion === 'string' ? params.protocolVersion : '';
    const protocolVersion = SUPPORTED_PROTOCOLS.has(requested) ? requested : LATEST_PROTOCOL;
    return rpcResult(id, {
      protocolVersion,
      capabilities: SERVER_INFO.capabilities,
      serverInfo: SERVER_INFO.serverInfo,
      instructions: MCP_INSTRUCTIONS,
    });
  }
  if (msg.method === 'ping') return rpcResult(id, {});
  if (msg.method === 'tools/list') return rpcResult(id, { tools: MCP_TOOLS });
  if (msg.method === 'tools/call') return dispatchToolCall(id, params, originBase);
  if (msg.method === 'resources/list') {
    let manifest;
    try {
      manifest = await fetchManifest(originBase);
    } catch (err) {
      return rpcError(id, -32603, `Internal error: ${err.message}`);
    }
    const page = listResourcesData(manifest, params.cursor, params.limit);
    return rpcResult(id, {
      resources: page.resources,
      ...(page.nextCursor ? { nextCursor: page.nextCursor } : {}),
    });
  }
  if (msg.method === 'resources/read') {
    if (typeof params.uri !== 'string' || !params.uri.trim()) {
      return rpcError(id, -32602, 'Invalid params: uri is required');
    }
    let manifest;
    try {
      manifest = await fetchManifest(originBase);
    } catch (err) {
      return rpcError(id, -32603, `Internal error: ${err.message}`);
    }
    const data = await readResourceData(manifest, params.uri.trim(), originBase);
    if (data.status === 404) return rpcError(id, -32002, `Resource not found: ${params.uri.trim()}`);
    if (data.status !== 200) return rpcError(id, -32603, `Internal error: ${data.message}`);
    const item = data.contents[0];
    return rpcResult(id, { contents: [{ uri: item.uri, mimeType: item.mimeType, text: item.text }] });
  }
  return rpcError(id, -32601, `Method not found: ${msg.method}`);
}

async function handleStreamableEndpoint(request, originBase) {
  if (request.method === 'OPTIONS') {
    return new Response(null, {
      status: 204,
      headers: { ...STREAMABLE_CORS_HEADERS, 'Cache-Control': 'public, max-age=86400' },
    });
  }
  if (request.method === 'GET' || request.method === 'HEAD') {
    const discovery = { ...SERVER_INFO, transport: 'streamable-http', endpoint: `${ORIGIN_BASE}/mcp` };
    const body = request.method === 'HEAD' ? null : JSON.stringify(discovery);
    return new Response(body, { status: 200, headers: { ...CACHE_HEADERS, ...STREAMABLE_CORS_HEADERS } });
  }
  if (request.method !== 'POST') {
    return new Response(JSON.stringify(rpcError(null, -32600, 'Method not allowed')), {
      status: 405,
      headers: { ...RPC_HEADERS, Allow: 'GET, HEAD, POST, OPTIONS' },
    });
  }
  let payload;
  try {
    payload = JSON.parse(await request.text());
  } catch {
    return new Response(JSON.stringify(rpcError(null, -32700, 'Parse error')), { status: 400, headers: RPC_HEADERS });
  }
  if (Array.isArray(payload)) {
    if (payload.length === 0) {
      return new Response(JSON.stringify(rpcError(null, -32600, 'Invalid Request')), { status: 400, headers: RPC_HEADERS });
    }
    const responses = [];
    for (const item of payload) {
      const out = await dispatchRpcMessage(item, originBase);
      if (out !== null) responses.push(out);
    }
    if (responses.length === 0) {
      return new Response(null, { status: 202, headers: { ...STREAMABLE_CORS_HEADERS, 'Cache-Control': 'no-store' } });
    }
    return new Response(JSON.stringify(responses), { status: 200, headers: RPC_HEADERS });
  }
  const single = await dispatchRpcMessage(payload, originBase);
  if (single === null) {
    return new Response(null, { status: 202, headers: { ...STREAMABLE_CORS_HEADERS, 'Cache-Control': 'no-store' } });
  }
  return new Response(JSON.stringify(single), { status: 200, headers: RPC_HEADERS });
}

export async function tryMCP(request, originBase = ORIGIN_BASE) {
  const url = new URL(request.url);
  if (!isMCPRoute(url.pathname)) return null;
  if (isStreamableEndpoint(url.pathname)) return handleStreamableEndpoint(request, originBase);
  if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: CACHE_HEADERS });
  if (request.method !== 'GET' && request.method !== 'HEAD') {
    return errorResponse(405, 'method-not-allowed', 'GET only');
  }
  if (url.pathname === '/mcp/v1/server_info') return jsonResponse(SERVER_INFO);
  let manifest;
  try {
    manifest = await fetchManifest(originBase);
  } catch (err) {
    return errorResponse(503, 'manifest-unavailable', err.message);
  }
  if (url.pathname === '/mcp/v1/list_resources') {
    return jsonResponse(listResourcesData(manifest, url.searchParams.get('cursor'), url.searchParams.get('limit')));
  }
  if (url.pathname === '/mcp/v1/read_resource') return handleReadResource(url, manifest, originBase);
  if (url.pathname === '/mcp/v1/search') {
    return jsonResponse(
      searchResourcesData(manifest, url.searchParams.get('q'), url.searchParams.get('tag'), url.searchParams.get('limit')),
    );
  }
  return errorResponse(404, 'unknown-route', `no handler for ${url.pathname}`);
}
