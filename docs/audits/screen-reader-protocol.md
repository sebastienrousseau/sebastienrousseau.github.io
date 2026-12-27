<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Screen-Reader and Manual WCAG 2.2 Audit Protocol (P1.27)

Use this template to execute the quarterly human accessibility pass. Once completed, copy this file to `docs/audits/screen-reader-YYYY-MM-DD.md` (with the actual audit date) and fill in observed results. `tests/validation/test_wcag_manual_criteria.py` automatically enforces that the latest dated record is `< 90` days old.

## Test Environment

- **Date:** `YYYY-MM-DD`
- **Operator:** Sebastien Rousseau
- **Pass 1 (Desktop Windows / VM):** NVDA `version` + Firefox `version`
- **Pass 2 (Desktop macOS):** VoiceOver (macOS `version`) + Safari `version`
- **Build Commit SHA:** `<git rev-parse HEAD>`
- **Base URL:** `https://sebastienrousseau.com` (or local `http://127.0.0.1:8000`)

## Traversal Checklist

| Surface | URL | Checks | NVDA + Firefox | VoiceOver + Safari | Notes |
| --- | --- | --- | --- | --- | --- |
| Skip link & top navigation | `/` | Skip-to-main focus visible; all 5 top-level links announced cleanly; language switcher menu keyboard-operable (`Enter`, `Escape`, arrow/tab focus) | `[ ] Pass / Fail` | `[ ] Pass / Fail` | |
| Theme toggle | `/` | Announces current state (`aria-pressed` / label); focus stays on toggle; light/dark contrast holds | `[ ] Pass / Fail` | `[ ] Pass / Fail` | |
| On-site search | `/search/` | Input label announced; result count announced in polite live region; results keyboard-navigable | `[ ] Pass / Fail` | `[ ] Pass / Fail` | |
| ISO 20022 MCP Tool Explorer | `/iso20022-mcp-reference/` | Filter input, server pills, `#tool=<name>` deep link, and "copy as MCP call" confirmation announced without focus trap | `[ ] Pass / Fail` | `[ ] Pass / Fail` | |
| QSBS Scorecard widget | `/spec/qsbs-1.0/` or index article | Sliders/inputs announce dimension names, min/max/current values; composite band updates announced in live region | `[ ] Pass / Fail` | `[ ] Pass / Fail` | |
| Contact & Newsletter forms | `/contact/`, `/` | Labels bound to inputs; required/invalid states announced; submit status announced; zero keyboard traps | `[ ] Pass / Fail` | `[ ] Pass / Fail` | |
| Article tables & Mermaid diagrams | `/2026-12-27-payment-consent-can-go-stale-before-a-payment-commits/` | Table headers announced with cells; Mermaid diagram accessible title/prose fallback readable | `[ ] Pass / Fail` | `[ ] Pass / Fail` | |

## Manual WCAG 2.2 Criteria Sign-Off

| Criterion | Outcome | Evidence |
| --- | --- | --- |
| 1.1.1 Non-text Content (meaningful alt quality) | `[ ] Pass / Fail` | |
| 1.3.2 Meaningful Sequence (reading order) | `[ ] Pass / Fail` | |
| 2.1.2 No Keyboard Trap (interactive widgets) | `[ ] Pass / Fail` | |
| 2.4.3 Focus Order (modals, menus, filters) | `[ ] Pass / Fail` | |
| 2.5.7 Dragging Movements (automated + manual) | `[ ] N/A (0 drag interactions)` | Verified by `test_wcag_manual_criteria.py` |
| 3.2.6 Consistent Help (footer contact link) | `[ ] Pass` | Verified by `test_wcag_manual_criteria.py` |
| 3.3.1 / 3.3.3 Error Identification & Suggestion | `[ ] Pass / Fail` | |
| 4.1.3 Status Messages (live regions) | `[ ] Pass / Fail` | |

## Defects Opened

- None / list issue numbers.
