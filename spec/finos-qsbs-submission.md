<!-- SPDX-License-Identifier: CC-BY-4.0 AND (Apache-2.0 OR MIT) -->

# FINOS Working-Group Contribution Proposal: QSBS-1.0

- **Target Forum:** FINOS Quantum-Safe Financial Services Working Group / Financial Objects SIG
- **Proposer:** Sebastien Rousseau (`contact@sebastienrousseau.com`, `@sebastienrousseau`)
- **Specification:** Quantum-Safe Banking Scorecard Specification v1.0 (`QSBS-1.0`, published 2026-12-21)
- **Canonical URL:** `https://sebastienrousseau.com/spec/qsbs-1.0/`
- **JSON Schema (`$id`):** `https://sebastienrousseau.com/spec/qsbs-1.0.schema.json`
- **Source Files:** `spec/qsbs-1.0.md`, `spec/qsbs-1.0.schema.json`, `assets/js/index-scorecard/scoring.js`
- **Licence:** Specification text under `CC-BY-4.0`; JSON Schema and reference scoring module under `Apache-2.0 OR MIT`

## 1. Problem Statement

Ahead of the 2027-2028 G7 Cyber Expert Group and FINMA cryptographic inventory and board-strategy deadlines (alongside NIST IR 8547, UK NCSC PQC migration guidance, and EU DORA Article 5), financial institutions lack a compact, vendor-neutral, machine-verifiable self-assessment schema for reporting post-quantum readiness across boards, internal audit teams, and supervisory reviews.

## 2. Proposed Contribution

`QSBS-1.0` contributes three ready-to-adopt artefacts under open, permissive licensing:

1. **Normative Specification (`spec/qsbs-1.0.md`)**: Defines four operational percentages grounded in OWASP CycloneDX v1.6 CBOM inventories:
   - `icp` (Inventory Completeness Percentage, weight `0.30`, board target `> 98%`)
   - `her` (Harvest-Now-Decrypt-Later Exposure Rate, weight `0.30`, mapped as `100 - her`, target `< 5%`)
   - `mpr` (NIST FIPS 203/204/205 Migration Progress Rate, weight `0.20`, target `> 60%`)
   - `cari` (Crypto-Agility Readiness Index, weight `0.20`, target `> 85%`)
2. **Draft 2020-12 JSON Schema (`spec/qsbs-1.0.schema.json`)**: Validates institutional self-assessment payloads, dimension score vectors, deterministic composite scores (`0` to `100`), and maturity bands (`exposed`, `transitional`, `operational`, `governed`).
3. **Zero-Backend Reference Evaluator (`assets/js/index-scorecard/scoring.js`)**: Pure ES module with 100% line/branch/function coverage and CI parity tests (`tests/unit/test_qsbs_spec.py`), executable client-side or in CI without sending institutional metrics to any external server.

## 3. Governance and Next Steps

- **Neutrality:** Zero dependency on proprietary scanners, HSM vendors, or cloud providers.
- **Public errata:** Tracked via the `qsbs-spec` issue label in `sebastienrousseau/sebastienrousseau.github.io` until accepted into a FINOS repository.
- **Requested working-group action:** Review dimension definitions and weights, validate one anonymised institutional self-assessment JSON payload against `qsbs-1.0.schema.json`, and decide whether to incubate `QSBS-1.0` as a FINOS Community Specification.
