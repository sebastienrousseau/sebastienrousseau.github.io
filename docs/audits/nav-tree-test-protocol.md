<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Five-Reader First-Click Navigation Tree Test Protocol (P1.26)

Use this protocol to run five 10-minute first-click sessions with target banking, payments, and security engineering readers. Record completed results in `docs/audits/nav-tree-test-YYYY-MM.md`. Pass threshold: `>= 80%` first-click accuracy per top-level navigation label.

## Top-Level Labels Under Test

1. `Topics` (`/topics/`)
2. `Insights` (`/articles/`)
3. `Open source` (`/projects/` or `/iso20022-mcp/`)
4. `About` (`/about/`)
5. `Get in touch` (`/contact/`)

## Five Standard Tasks

| Task ID | Prompt Given to Reader | Expected First Click |
| --- | --- | --- |
| T1 | "Find the structured pillar overview of ISO 20022 or post-quantum cryptography." | `Topics` |
| T2 | "Find the most recent long-form research article published this month." | `Insights` |
| T3 | "Find the open-source Rust libraries or the ISO 20022 MCP Suite tools." | `Open source` |
| T4 | "Check the author's background, career history, and credentials." | `About` |
| T5 | "Request an advisory architecture review or keynote briefing." | `Get in touch` |

## Session Results Table

| Reader (Role) | T1 (Topics) | T2 (Insights) | T3 (Open source) | T4 (About) | T5 (Get in touch) | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| R1 (`<role>`) | | | | | | |
| R2 (`<role>`) | | | | | | |
| R3 (`<role>`) | | | | | | |
| R4 (`<role>`) | | | | | | |
| R5 (`<role>`) | | | | | | |
| **Accuracy (%)** | | | | | | Target `>= 80%` each |
