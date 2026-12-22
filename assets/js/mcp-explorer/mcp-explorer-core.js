// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Pure, DOM-free core for the ISO 20022 MCP Tool Schema Explorer.
// Imported unchanged by both the browser progressive-enhancement module
// (mcp-explorer.js) and the Node 100% coverage test suite
// (tests/unit/mcp-explorer/explorer-core.test.mjs).

/**
 * Normalise a value to a trimmed lowercase string.
 * @param {unknown} value
 * @returns {string}
 */
export function normalizeText(value) {
  if (typeof value !== "string") return "";
  return value.trim().toLowerCase();
}

function collectSchemaKeys(schema) {
  if (!schema || typeof schema !== "object") return [];
  const props = schema.properties;
  if (!props || typeof props !== "object") return [];
  const out = [];
  for (const [key, sub] of Object.entries(props)) {
    out.push(key, ...collectSchemaKeys(sub));
  }
  return out;
}

/**
 * Build searchable haystack text for one tool object.
 * @param {object} tool
 * @returns {string}
 */
function searchableText(tool) {
  const props = collectSchemaKeys(tool.input_schema).join(" ");
  return [
    tool.id,
    tool.name,
    tool.qualified_name,
    tool.server,
    tool.message_family,
    tool.capability,
    tool.description,
    props,
  ]
    .filter((part) => typeof part === "string" && part.length > 0)
    .join(" ")
    .toLowerCase();
}

/**
 * Check whether one tool satisfies `{ query, server, family, capability }`.
 * @param {object} tool
 * @param {{query?: string, server?: string, family?: string, capability?: string}} [filters]
 * @returns {boolean}
 */
export function matchesTool(tool, filters = {}) {
  if (!tool || typeof tool !== "object") return false;
  const srv = normalizeText(filters.server);
  if (srv && normalizeText(tool.server) !== srv) return false;

  const fam = normalizeText(filters.family);
  if (fam && normalizeText(tool.message_family) !== fam) return false;

  const cap = normalizeText(filters.capability);
  if (cap && normalizeText(tool.capability) !== cap) return false;

  const q = normalizeText(filters.query);
  if (!q) return true;

  const hay = searchableText(tool);
  const terms = q.split(/\s+/);
  for (const term of terms) {
    if (!hay.includes(term)) return false;
  }
  return true;
}

/**
 * Filter a list of tools by `{ query, server, family, capability }`.
 * @param {Array<object>} tools
 * @param {object} [filters]
 * @returns {Array<object>}
 */
export function filterTools(tools, filters = {}) {
  if (!Array.isArray(tools)) return [];
  return tools.filter((tool) => matchesTool(tool, filters));
}

/**
 * Resolve a deep-link tool reference against `id`, `qualified_name`, or `name`.
 * @param {Array<object>} tools
 * @param {string} ref
 * @returns {object|null}
 */
export function findToolByRef(tools, ref) {
  const target = normalizeText(ref);
  if (!Array.isArray(tools) || !target) return null;
  for (const tool of tools) {
    if (
      normalizeText(tool.id) === target ||
      normalizeText(tool.qualified_name) === target
    ) {
      return tool;
    }
  }
  for (const tool of tools) {
    if (normalizeText(tool.name) === target) return tool;
  }
  return null;
}

/**
 * Parse `#tool=<name>` (or `#a=1&tool=<name>`) from a URL hash string.
 * @param {string} hash
 * @returns {string}
 */
export function parseToolHash(hash) {
  if (typeof hash !== "string" || hash.length === 0) return "";
  const body = hash.startsWith("#") ? hash.slice(1) : hash;
  for (const part of body.split("&")) {
    if (part.startsWith("tool=")) {
      const raw = part.slice(5);
      try {
        return decodeURIComponent(raw).trim();
      } catch {
        return "";
      }
    }
  }
  return "";
}

/**
 * Encode a tool identifier into a canonical `#tool=<encoded>` URL hash.
 * @param {string} toolRef
 * @returns {string}
 */
export function encodeToolHash(toolRef) {
  if (typeof toolRef !== "string") return "";
  const trimmed = toolRef.trim();
  if (!trimmed) return "";
  return `#tool=${encodeURIComponent(trimmed)}`;
}

/**
 * Produce a deterministic sample value for one JSON Schema property definition.
 * @param {string} propName
 * @param {object} spec
 * @returns {unknown}
 */
function sampleValue(propName, spec) {
  if (spec.default !== undefined && spec.default !== null) return spec.default;
  if (Array.isArray(spec.enum) && spec.enum.length > 0) return spec.enum[0];
  if (Array.isArray(spec.anyOf)) {
    const nonNull = spec.anyOf.find((alt) => alt && alt.type !== "null");
    if (nonNull) return sampleValue(propName, nonNull);
    return spec.anyOf.length > 0 ? null : "example";
  }
  switch (spec.type) {
    case "boolean":
      return true;
    case "integer":
      return 1;
    case "number":
      return 0.5;
    case "null":
      return null;
    case "array":
      if (spec.items && typeof spec.items === "object") {
        return [sampleValue(propName, spec.items)];
      }
      return [];
    case "object":
      if (spec.properties && typeof spec.properties === "object") {
        return exampleArgsFromSchema(spec);
      }
      return {};
    case "string":
      if (propName.toLowerCase().includes("xml")) return "<Document/>";
      if (propName === "Ctry") return "CH";
      return "example";
    default:
      return "example";
  }
}

/**
 * Derive deterministic example arguments from an MCP tool `inputSchema`.
 * Uses `required` properties when non-empty, otherwise all declared properties.
 * @param {object} inputSchema
 * @returns {Record<string, unknown>}
 */
export function exampleArgsFromSchema(inputSchema) {
  if (!inputSchema || typeof inputSchema !== "object") return {};
  const props = inputSchema.properties;
  if (!props || typeof props !== "object") return {};
  const keys =
    Array.isArray(inputSchema.required) && inputSchema.required.length > 0
      ? inputSchema.required.filter((k) => Object.hasOwn(props, k))
      : Object.keys(props);
  const out = {};
  for (const key of keys) {
    out[key] = sampleValue(key, props[key]);
  }
  return out;
}

/**
 * Format a deterministic MCP JSON-RPC 2.0 `tools/call` request string.
 * @param {string} toolName
 * @param {Record<string, unknown>} args
 * @param {number} [id=1]
 * @returns {string}
 */
export function formatMcpCall(toolName, args, id = 1) {
  const safeName =
    typeof toolName === "string" && toolName.trim() ? toolName.trim() : "unknown";
  const safeArgs = args && typeof args === "object" ? args : {};
  return JSON.stringify(
    {
      jsonrpc: "2.0",
      id,
      method: "tools/call",
      params: {
        name: safeName,
        arguments: safeArgs,
      },
    },
    null,
    2,
  );
}

const NUMBER_RE = /^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?/;

/**
 * Scan a JSON string literal starting at `start` (where `source[start] === '"'`).
 * @param {string} source
 * @param {number} start
 * @returns {number}
 */
function scanStringEnd(source, start) {
  let i = start + 1;
  while (i < source.length) {
    const ch = source[i];
    if (ch === "\\") {
      i += 2;
      continue;
    }
    if (ch === '"') return i + 1;
    i += 1;
  }
  return source.length;
}

/**
 * Check whether the next non-whitespace character at or after `pos` is `:`.
 * @param {string} source
 * @param {number} pos
 * @returns {boolean}
 */
function followedByColon(source, pos) {
  let i = pos;
  while (i < source.length && /\s/.test(source[i])) i += 1;
  return source[i] === ":";
}

/**
 * Self-hosted, total JSON / JSON-Schema syntax tokenizer.
 * Concatenating `token.text` across the returned array always reproduces `source`.
 * @param {string} source
 * @returns {Array<{kind: string, text: string}>}
 */
export function tokenizeJson(source) {
  if (typeof source !== "string" || source.length === 0) return [];
  const tokens = [];
  let i = 0;
  while (i < source.length) {
    const ch = source[i];
    if (/\s/.test(ch)) {
      let end = i + 1;
      while (end < source.length && /\s/.test(source[end])) end += 1;
      tokens.push({ kind: "ws", text: source.slice(i, end) });
      i = end;
      continue;
    }
    if ("{}[],:".includes(ch)) {
      tokens.push({ kind: "punct", text: ch });
      i += 1;
      continue;
    }
    if (ch === '"') {
      const end = scanStringEnd(source, i);
      const kind = followedByColon(source, end) ? "key" : "string";
      tokens.push({ kind, text: source.slice(i, end) });
      i = end;
      continue;
    }
    if (ch === "-" || (ch >= "0" && ch <= "9")) {
      const m = NUMBER_RE.exec(source.slice(i));
      if (m) {
        tokens.push({ kind: "number", text: m[0] });
        i += m[0].length;
        continue;
      }
    }
    if (/[A-Za-z_]/.test(ch)) {
      let end = i + 1;
      while (end < source.length && /[A-Za-z0-9_]/.test(source[end])) end += 1;
      const word = source.slice(i, end);
      const kind =
        word === "true" || word === "false"
          ? "boolean"
          : word === "null"
            ? "null"
            : "plain";
      tokens.push({ kind, text: word });
      i = end;
      continue;
    }
    tokens.push({ kind: "plain", text: ch });
    i += 1;
  }
  return tokens;
}

/**
 * Format the accessible live-region result count string.
 * @param {number} shownCount
 * @param {number} totalCount
 * @param {number} serverCount
 * @returns {string}
 */
export function formatResultStatus(shownCount, totalCount, serverCount) {
  const toolWord = totalCount === 1 ? "tool" : "tools";
  const serverWord = serverCount === 1 ? "server" : "servers";
  return `Showing ${shownCount} of ${totalCount} ${toolWord} across ${serverCount} ${serverWord}`;
}
