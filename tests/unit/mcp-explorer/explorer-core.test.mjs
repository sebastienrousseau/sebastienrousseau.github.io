// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Unit, performance, and 100% coverage test suite for mcp-explorer-core.js.

import test from "node:test";
import assert from "node:assert/strict";
import { performance } from "node:perf_hooks";
import { readdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

import {
  normalizeText,
  matchesTool,
  filterTools,
  findToolByRef,
  parseToolHash,
  encodeToolHash,
  exampleArgsFromSchema,
  formatMcpCall,
  tokenizeJson,
  formatResultStatus,
} from "../../../assets/js/mcp-explorer/mcp-explorer-core.js";

const HERE = dirname(fileURLToPath(import.meta.url));
const DATA_DIR = resolve(HERE, "../../../_data/mcp");

function loadRealSnapshots() {
  const files = readdirSync(DATA_DIR)
    .filter((f) => f === "tool_schemas.json" || f.endsWith(".tools.json"))
    .sort();
  const tools = [];
  for (const file of files) {
    const raw = JSON.parse(readFileSync(resolve(DATA_DIR, file), "utf8"));
    const srv = (raw._meta && raw._meta.server && raw._meta.server.name) || file;
    for (const t of raw.tools || []) {
      tools.push({
        id: `${srv}-${t.name}`,
        name: t.name,
        qualified_name: `${srv}-mcp/${t.name}`,
        server: srv === "iso20022" ? "iso20022-mcp" : `${srv}-mcp`,
        message_family: srv === "pacs008" ? "pacs.008" : "pain.001",
        capability: t.name.startsWith("validate") ? "validate" : "inspect",
        description: t.description || "",
        input_schema: t.inputSchema || {},
      });
    }
  }
  return tools;
}

const SAMPLE_TOOLS = [
  {
    id: "pain001-generate_message",
    name: "generate_message",
    qualified_name: "pain001-mcp/generate_message",
    server: "pain001-mcp",
    message_family: "pain.001",
    capability: "generate",
    description: "Generate a validated ISO 20022 pain XML message from records.",
    input_schema: {
      type: "object",
      required: ["message_type", "records"],
      properties: {
        message_type: {
          type: "string",
          enum: ["pain.001.001.03", "pain.001.001.09"],
        },
        records: { type: "array", items: { type: "object" } },
      },
    },
  },
  {
    id: "pacs008-validate_address",
    name: "validate_address",
    qualified_name: "pacs008-mcp/validate_address",
    server: "pacs008-mcp",
    message_family: "cbpr+",
    capability: "validate",
    description: "Validate one postal address against CBPR+ structured address rules.",
    input_schema: {
      type: "object",
      required: ["address"],
      properties: {
        address: {
          type: "object",
          properties: {
            TwnNm: { type: "string", default: "Zurich" },
            Ctry: { type: "string" },
          },
        },
        strict: { type: "boolean" },
      },
    },
  },
  {
    id: "camt053-check_cbpr_readiness",
    name: "check_cbpr_readiness",
    qualified_name: "camt053-mcp/check_cbpr_readiness",
    server: "camt053-mcp",
    message_family: "readiness",
    capability: "audit",
    description: "Audit a camt.053 statement against Nov 2026 CBPR+ readiness gates.",
    input_schema: {
      type: "object",
      properties: {
        xml: { type: "string" },
        limit: { type: "integer" },
        tolerance: { type: "number" },
        options: {
          anyOf: [{ type: "object" }, { type: "null" }],
        },
      },
    },
  },
];

test("normalizeText handles strings and non-strings safely", () => {
  assert.equal(normalizeText("  PAIN.001  "), "pain.001");
  assert.equal(normalizeText(""), "");
  assert.equal(normalizeText(null), "");
  assert.equal(normalizeText(undefined), "");
  assert.equal(normalizeText(42), "");
});

test("matchesTool and filterTools combine query, server, family, and capability", () => {
  assert.equal(filterTools(SAMPLE_TOOLS, {}).length, 3);
  assert.equal(filterTools(SAMPLE_TOOLS).length, 3);
  assert.equal(filterTools(null, {}).length, 0);
  assert.equal(matchesTool(SAMPLE_TOOLS[0]), true);
  assert.equal(matchesTool(null, {}), false);

  const byServer = filterTools(SAMPLE_TOOLS, { server: "pacs008-mcp" });
  assert.deepEqual(
    byServer.map((t) => t.id),
    ["pacs008-validate_address"],
  );

  const byFamily = filterTools(SAMPLE_TOOLS, { family: "readiness" });
  assert.deepEqual(
    byFamily.map((t) => t.id),
    ["camt053-check_cbpr_readiness"],
  );

  const byCap = filterTools(SAMPLE_TOOLS, { capability: "generate" });
  assert.deepEqual(
    byCap.map((t) => t.id),
    ["pain001-generate_message"],
  );

  // Multi-term query matches across name, description, and schema property names.
  const byQuery = filterTools(SAMPLE_TOOLS, { query: "postal address TwnNm" });
  assert.deepEqual(
    byQuery.map((t) => t.id),
    ["pacs008-validate_address"],
  );

  // Missing term rejects match.
  assert.equal(filterTools(SAMPLE_TOOLS, { query: "postal nonexistent" }).length, 0);

  // Tool without input_schema or optional fields still works cleanly.
  const bare = { name: "ping" };
  assert.equal(matchesTool(bare, { query: "ping" }), true);
  assert.equal(matchesTool(bare, { server: "pain001-mcp" }), false);
});

test("filterTools filters the full real 87-tool suite in under 5 ms", () => {
  const realTools = loadRealSnapshots();
  assert.ok(realTools.length >= 87, `expected >=87 tools, got ${realTools.length}`);

  // Warm up JIT once, then measure median / single pass over the full toolset.
  filterTools(realTools, { query: "address" });

  const t0 = performance.now();
  const hits = filterTools(realTools, {
    query: "validate",
    capability: "validate",
  });
  const elapsedMs = performance.now() - t0;

  assert.ok(hits.length > 0);
  assert.ok(
    elapsedMs < 5,
    `expected full-suite filter < 5 ms, measured ${elapsedMs.toFixed(3)} ms`,
  );
});

test("parseToolHash and encodeToolHash round-trip deep-link anchors", () => {
  assert.equal(encodeToolHash("pain001-generate_message"), "#tool=pain001-generate_message");
  assert.equal(encodeToolHash("pacs008-mcp/validate_address"), "#tool=pacs008-mcp%2Fvalidate_address");
  assert.equal(encodeToolHash("   "), "");
  assert.equal(encodeToolHash(null), "");

  assert.equal(parseToolHash("#tool=pain001-generate_message"), "pain001-generate_message");
  assert.equal(parseToolHash("tool=check_cbpr_readiness"), "check_cbpr_readiness");
  assert.equal(
    parseToolHash("#section=ref&tool=pacs008-mcp%2Fvalidate_address&x=1"),
    "pacs008-mcp/validate_address",
  );
  assert.equal(parseToolHash("#gateway"), "");
  assert.equal(parseToolHash(""), "");
  assert.equal(parseToolHash(null), "");
  // Malformed percent encoding does not throw.
  assert.equal(parseToolHash("#tool=%E0%A4%A"), "");
});

test("findToolByRef resolves by id, qualified_name, or bare tool name", () => {
  assert.equal(
    findToolByRef(SAMPLE_TOOLS, "pain001-generate_message").id,
    "pain001-generate_message",
  );
  assert.equal(
    findToolByRef(SAMPLE_TOOLS, "pacs008-mcp/validate_address").id,
    "pacs008-validate_address",
  );
  assert.equal(
    findToolByRef(SAMPLE_TOOLS, "check_cbpr_readiness").id,
    "camt053-check_cbpr_readiness",
  );
  assert.equal(findToolByRef(SAMPLE_TOOLS, "unknown_tool"), null);
  assert.equal(findToolByRef(SAMPLE_TOOLS, ""), null);
  assert.equal(findToolByRef(null, "generate_message"), null);
});

test("exampleArgsFromSchema and formatMcpCall produce valid JSON-RPC 2.0 calls", () => {
  const args0 = exampleArgsFromSchema(SAMPLE_TOOLS[0].input_schema);
  assert.deepEqual(args0, {
    message_type: "pain.001.001.03",
    records: [{}],
  });

  const args1 = exampleArgsFromSchema(SAMPLE_TOOLS[1].input_schema);
  assert.deepEqual(args1, {
    address: {
      TwnNm: "Zurich",
      Ctry: "CH",
    },
  });

  // When no required array is declared, populate all top-level properties.
  const args2 = exampleArgsFromSchema(SAMPLE_TOOLS[2].input_schema);
  assert.deepEqual(args2, {
    xml: "<Document/>",
    limit: 1,
    tolerance: 0.5,
    options: {},
  });

  // Edge schemas: null/empty, boolean, null-only anyOf, primitive array, untyped prop.
  assert.deepEqual(exampleArgsFromSchema(null), {});
  assert.deepEqual(exampleArgsFromSchema({}), {});
  assert.deepEqual(
    exampleArgsFromSchema({
      properties: {
        flag: { type: "boolean" },
        tags: { type: "array", items: { type: "string" } },
        empty_arr: { type: "array" },
        nullable_only: { default: null, anyOf: [null, { type: "null" }] },
        empty_anyof: { anyOf: [] },
        mystery: {},
        nul: { type: "null" },
      },
    }),
    {
      flag: true,
      tags: ["example"],
      empty_arr: [],
      nullable_only: null,
      empty_anyof: "example",
      mystery: "example",
      nul: null,
    },
  );

  const rpcText = formatMcpCall("generate_message", args0, 7);
  const parsed = JSON.parse(rpcText);
  assert.deepEqual(parsed, {
    jsonrpc: "2.0",
    id: 7,
    method: "tools/call",
    params: {
      name: "generate_message",
      arguments: {
        message_type: "pain.001.001.03",
        records: [{}],
      },
    },
  });

  // Default id=1 and fallback arguments/name.
  const rpcDefault = JSON.parse(formatMcpCall("", null));
  assert.equal(rpcDefault.id, 1);
  assert.equal(rpcDefault.params.name, "unknown");
  assert.deepEqual(rpcDefault.params.arguments, {});
});

test("tokenizeJson highlights keys, values, literals, numbers, and preserves exact bytes", () => {
  const sample = JSON.stringify(
    {
      jsonrpc: "2.0",
      id: -12.5e2,
      ok: true,
      err: false,
      meta: null,
      escaped: 'quote " and \\ slash',
      arr: [1, 0],
    },
    null,
    2,
  );
  const tokens = tokenizeJson(sample);
  assert.equal(tokens.map((t) => t.text).join(""), sample);

  const kinds = new Set(tokens.map((t) => t.kind));
  for (const expected of ["key", "string", "number", "boolean", "null", "punct", "ws"]) {
    assert.ok(kinds.has(expected), `missing token kind ${expected}`);
  }

  // Edge cases: non-string, unterminated string, unknown identifier / bare symbol.
  assert.deepEqual(tokenizeJson(""), []);
  assert.deepEqual(tokenizeJson(null), []);
  const weird = '{"a": "unterminated, @bad identifier_token - }';
  const weirdTokens = tokenizeJson(weird);
  assert.equal(weirdTokens.map((t) => t.text).join(""), weird);
  const weird2 = '@foo - bar "eof"   ';
  const weird2Tokens = tokenizeJson(weird2);
  assert.equal(weird2Tokens.map((t) => t.text).join(""), weird2);
  assert.ok(weird2Tokens.some((t) => t.kind === "plain"));
});

test("formatResultStatus handles singular and plural counts cleanly", () => {
  assert.equal(
    formatResultStatus(87, 87, 9),
    "Showing 87 of 87 tools across 9 servers",
  );
  assert.equal(
    formatResultStatus(1, 1, 1),
    "Showing 1 of 1 tool across 1 server",
  );
  assert.equal(
    formatResultStatus(0, 87, 0),
    "Showing 0 of 87 tools across 0 servers",
  );
});
