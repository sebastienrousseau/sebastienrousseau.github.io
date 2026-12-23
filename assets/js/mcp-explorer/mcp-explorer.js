// SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
// SPDX-License-Identifier: Apache-2.0 OR MIT

// Progressive-enhancement DOM wiring for the ISO 20022 MCP Tool Schema Explorer
// on /iso20022-mcp-reference/. Zero inline scripts, zero inline style=, and
// zero external dependencies. When JS is disabled, the complete static HTML
// tool catalog remains readable and navigable.

import {
  encodeToolHash,
  filterTools,
  findToolByRef,
  formatResultStatus,
  parseToolHash,
  tokenizeJson,
} from "./mcp-explorer-core.js";

function collectDomTools(root) {
  const nodes = Array.from(root.querySelectorAll("details.ref-tool[data-tool-id]"));
  return nodes.map((el) => ({
    el,
    id: el.getAttribute("data-tool-id") || "",
    name: el.getAttribute("data-tool-name") || "",
    qualified_name: el.getAttribute("data-qualified-name") || "",
    server: el.getAttribute("data-server") || "",
    message_family: el.getAttribute("data-family") || "",
    capability: el.getAttribute("data-capability") || "",
    description: el.textContent || "",
  }));
}

function highlightSchemaBlocks(root) {
  const blocks = root.querySelectorAll("code[data-json-schema]");
  for (const codeEl of blocks) {
    if (codeEl.getAttribute("data-highlighted") === "1") continue;
    const tokens = tokenizeJson(codeEl.textContent || "");
    const frag = document.createDocumentFragment();
    for (const tok of tokens) {
      if (tok.kind === "ws") {
        frag.append(document.createTextNode(tok.text));
      } else {
        const span = document.createElement("span");
        span.setAttribute("class", `mcp-tok-${tok.kind}`);
        span.textContent = tok.text;
        frag.append(span);
      }
    }
    codeEl.replaceChildren(frag);
    codeEl.setAttribute("data-highlighted", "1");
  }
}

function bootExplorer() {
  const mount = document.getElementById("mcp-explorer");
  if (!mount) return;
  const main = mount.closest("main") || document;
  const tools = collectDomTools(main);
  if (tools.length === 0) return;

  const qInput = document.getElementById("mcp-exp-q");
  const srvSelect = document.getElementById("mcp-exp-server");
  const famSelect = document.getElementById("mcp-exp-family");
  const capSelect = document.getElementById("mcp-exp-cap");
  const resetBtn = document.getElementById("mcp-exp-reset");
  const statusEl = document.getElementById("mcp-exp-status");
  const serverSections = Array.from(main.querySelectorAll("section.ref-server"));

  const applyFilters = () => {
    const matched = filterTools(tools, {
      query: qInput ? qInput.value : "",
      server: srvSelect ? srvSelect.value : "",
      family: famSelect ? famSelect.value : "",
      capability: capSelect ? capSelect.value : "",
    });
    const matchedIds = new Set(matched.map((t) => t.id));
    const activeServers = new Set();

    for (const item of tools) {
      const visible = matchedIds.has(item.id);
      if (visible) {
        item.el.removeAttribute("hidden");
        activeServers.add(item.server);
      } else {
        item.el.setAttribute("hidden", "");
      }
    }

    for (const sec of serverSections) {
      const anyVisible = sec.querySelector("details.ref-tool:not([hidden])") !== null;
      if (anyVisible) {
        sec.removeAttribute("hidden");
      } else {
        sec.setAttribute("hidden", "");
      }
    }

    if (statusEl) {
      statusEl.textContent = formatResultStatus(
        matched.length,
        tools.length,
        activeServers.size,
      );
    }
  };

  const resetFilters = () => {
    if (qInput) qInput.value = "";
    if (srvSelect) srvSelect.value = "";
    if (famSelect) famSelect.value = "";
    if (capSelect) capSelect.value = "";
    applyFilters();
  };

  const focusFromHash = () => {
    const ref = parseToolHash(window.location.hash);
    if (!ref) return;
    const hit = findToolByRef(tools, ref);
    if (!hit) return;
    if (hit.el.hasAttribute("hidden")) resetFilters();
    hit.el.open = true;
    hit.el.scrollIntoView({ block: "start" });
    const summary = hit.el.querySelector("summary");
    if (summary) summary.focus({ preventScroll: true });
  };

  for (const ctl of [qInput, srvSelect, famSelect, capSelect]) {
    if (!ctl) continue;
    ctl.addEventListener("input", applyFilters);
    ctl.addEventListener("change", applyFilters);
  }
  if (resetBtn) resetBtn.addEventListener("click", resetFilters);

  main.addEventListener("click", (ev) => {
    const target = ev.target;
    if (!target || !target.closest) return;

    const copyBtn = target.closest(".mcp-explorer-copy[data-mcp-call]");
    if (copyBtn) {
      const payload = copyBtn.getAttribute("data-mcp-call") || "";
      if (payload && navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(payload).then(() => {
          copyBtn.setAttribute("data-copied", "1");
          const prev = copyBtn.textContent;
          copyBtn.textContent = "Copied MCP call";
          window.setTimeout(() => {
            copyBtn.removeAttribute("data-copied");
            copyBtn.textContent = prev;
          }, 1600);
        });
      }
      return;
    }

    const link = target.closest("a[data-tool-link]");
    if (link) {
      const id = link.getAttribute("data-tool-link") || "";
      const nextHash = encodeToolHash(id);
      if (nextHash) {
        ev.preventDefault();
        history.replaceState(null, "", nextHash);
        focusFromHash();
      }
    }
  });

  window.addEventListener("hashchange", focusFromHash);
  highlightSchemaBlocks(main);
  applyFilters();
  focusFromHash();
  mount.setAttribute("data-ready", "1");
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bootExplorer, { once: true });
} else {
  bootExplorer();
}
