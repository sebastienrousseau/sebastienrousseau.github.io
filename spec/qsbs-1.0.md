<!-- SPDX-License-Identifier: CC-BY-4.0 AND (Apache-2.0 OR MIT) -->

# Quantum-Safe Banking Scorecard Specification v1.0 (QSBS-1.0)

- **Version:** `1.0`
- **Status:** Published Specification (v1.0.0, 2026-12-21)
- **Canonical URL:** `https://sebastienrousseau.com/spec/qsbs-1.0/`
- **JSON Schema (`$id`):** `https://sebastienrousseau.com/spec/qsbs-1.0.schema.json`
- **Reference Implementation:** `assets/js/index-scorecard/scoring.js` (`<index-scorecard>` Web Component, ADR-0011)
- **Issue & Feedback Label:** `qsbs-spec`
- **Licence:** Specification prose under CC BY 4.0; JSON Schema and reference scoring code under Apache-2.0 OR MIT.

## 1. Purpose and Scope

The Quantum-Safe Banking Scorecard Specification v1.0 (`QSBS-1.0`) defines four operational percentages, a deterministic composite scoring formula, and a machine-readable JSON Schema for evaluating cryptographic agility and post-quantum readiness across banking and payment infrastructures.

While regulatory timelines (NIST IR 8547, UK NCSC three-phase PQC migration guidance, EU DORA Article 5, and the G7 Cyber Expert Group statement) require boards and supervisors to track post-quantum transition progress, institutions lack a uniform, auditable self-assessment format. `QSBS-1.0` separates measurement mechanics from editorial commentary so an internal audit team, regulator, or industry working group can verify a reported score directly from an institution's Cryptographic Bill of Materials (CBOM).

## 2. Operational Definitions of the Four Dimensions

Every self-assessment measures four operational percentages bounded to `[0, 100]`:

### 2.1 Inventory Completeness Percentage (`icp`, weight `0.30`)

- **Formula:** `ICP = (Identified_Crypto_Assets / Total_Estimated_Assets) * 100`
- **Numerator (`Identified_Crypto_Assets`):** Production services, TLS endpoints, HSM key slots, signing pipelines, and third-party API integrations with an automated, machine-readable CycloneDX v1.6 CBOM entry updated within the preceding 90 days.
- **Denominator (`Total_Estimated_Assets`):** Total production services and external connectivity endpoints recorded in the institution's configuration management database or DORA Article 8 Register of Information.
- **Readiness Dimension Score (`s_0`):** `s_0 = clamp(ICP, 0, 100)`
- **Board-Approved Tolerance Target:** `> 98%`

### 2.2 Harvest-Now-Decrypt-Later Exposure Rate (`her`, weight `0.30`)

- **Formula:** `HER = (Long_Lived_Data_On_Legacy_Crypto / Total_Long_Lived_Data) * 100`
- **Numerator (`Long_Lived_Data_On_Legacy_Crypto`):** Data flows or archives whose required confidentiality horizon exceeds five years and that traverse or rest solely on quantum-vulnerable asymmetric primitives (RSA, DH, ECDH, ECDSA) without a hybrid or post-quantum key-encapsulation layer.
- **Denominator (`Total_Long_Lived_Data`):** All classified data flows and archives whose statutory, contractual, or fiduciary confidentiality lifetime exceeds five years (such as wholesale settlement ledgers, sovereign debt records, and identity KYC archives).
- **Readiness Dimension Score (`s_1`):** Because lower exposure represents higher readiness, `HER` maps onto the `[0, 100]` readiness scale as **HNDL Protection Score**: `s_1 = clamp(100 - HER, 0, 100)`.
- **Board-Approved Tolerance Target:** `HER < 5%` (equivalently `s_1 > 95%`).

### 2.3 NIST Migration Progress Rate (`mpr`, weight `0.20`)

- **Formula:** `MPR = (Critical_Systems_Running_FIPS_203_Or_204 / Total_Critical_Systems) * 100`
- **Numerator (`Critical_Systems_Running_FIPS_203_Or_204`):** Critical or important functions (CIFs) operating NIST FIPS 203 (ML-KEM), NIST FIPS 204 (ML-DSA), or NIST FIPS 205 (SLH-DSA) in production (including hybrid X25519MLKEM768 transport or composite signature profiles).
- **Denominator (`Total_Critical_Systems`):** All critical or important functions relying on public-key cryptography.
- **Readiness Dimension Score (`s_2`):** `s_2 = clamp(MPR, 0, 100)`
- **Board-Approved Tolerance Target:** `> 60%`

### 2.4 Crypto-Agility Readiness Index (`cari`, weight `0.20`)

- **Formula:** `CARI = (Apps_With_Abstracted_Crypto_Interfaces / Total_Core_Apps) * 100`
- **Numerator (`Apps_With_Abstracted_Crypto_Interfaces`):** Core applications that invoke cryptographic primitives exclusively through a policy-configured provider or abstraction boundary verified by automated rotation tests, with zero hard-coded algorithm identifiers in business logic.
- **Denominator (`Total_Core_Apps`):** Total core banking, treasury, and payment applications in production.
- **Readiness Dimension Score (`s_3`):** `s_3 = clamp(CARI, 0, 100)`
- **Board-Approved Tolerance Target:** `> 85%`

## 3. Exact Composite Scoring Formula (`scoring.js` Equivalence)

`QSBS-1.0` uses the exact pure computation defined in `assets/js/index-scorecard/scoring.js`:

1. **Scale Parameters:** `scale = { min: 0, max: 100, step: 1, round: 0 }`.
2. **Clamping (`clampScore`):** Non-finite values collapse to `0`; finite inputs are clamped to `[0, 100]`.
3. **Positional Dimension Vector:** `scores = [icp, 100 - her, mpr, cari]` with weights `weights = [0.30, 0.30, 0.20, 0.20]`.
4. **Weight-Normalised Average (`compositeScore`):**
   `raw_composite = (0.30 * s_0 + 0.30 * s_1 + 0.20 * s_2 + 0.20 * s_3) / (0.30 + 0.30 + 0.20 + 0.20)`
5. **Deterministic Half-Up Rounding (`roundTo`):**
   `composite_score = Math.round((raw_composite + Number.EPSILON) * 1) / 1` (integer on `[0, 100]`).
6. **Maturity Bands (`bandFor`, inclusive bounds):**
   - `exposed`: `0` to `49` (Unmitigated HNDL exposure and incomplete cryptographic inventory)
   - `transitional`: `50` to `74` (Inventory underway; partial hybrid pilots; manual rotation dependencies)
   - `operational`: `75` to `88` (Substantial CBOM coverage and hybrid PQC deployment; nearing board tolerances)
   - `governed`: `89` to `100` (Fiduciary-grade crypto-agility meeting or approaching all four board tolerances)
7. **Shareable URL-State Token (`encodeState`):**
   `1:<round(s_0)>,<round(s_1)>,<round(s_2)>,<round(s_3)>` encoded with unpadded RFC 4648 section 5 `base64url` in `?s=<token>`.

## 4. JSON Self-Assessment Format

A valid self-assessment document conforms to `https://sebastienrousseau.com/spec/qsbs-1.0.schema.json` (JSON Schema Draft 2020-12):

```json
{
  "spec_version": "1.0",
  "organisation": "Example Tier-1 Bank",
  "assessed_at": "2026-12-15",
  "scope": "Wholesale payments clearing and corporate treasury APIs",
  "metrics": {
    "icp": 98.5,
    "her": 4.0,
    "mpr": 65.0,
    "cari": 88.0
  },
  "dimension_scores": [98.5, 96.0, 65.0, 88.0],
  "composite_score": 89,
  "band": "governed"
}
```

## 5. FINOS Working-Group Submission Readiness Note (Decision D10 = A)

Per repository Decision D10 (Option A), `QSBS-1.0` is structured for neutral industry governance submission to the **FINOS (Fintech Open Source Foundation)** financial-services security and quantum-safe working groups prior to the 2027-2028 G7 cryptographic inventory window:

- **Vendor-neutral definitions:** No metric requires a proprietary scanner, HSM vendor, or cloud provider; CBOM inputs reference OWASP CycloneDX v1.6.
- **Open licensing:** Dual permissive licensing (`Apache-2.0 OR MIT` for schemas and code; `CC-BY-4.0` for specification text) satisfies FINOS contribution and Community Specification requirements.
- **Zero-backend reference implementation:** The `<index-scorecard>` component and pure ES module `scoring.js` compute and verify assessments client-side or in CI without transmitting institutional metrics to any external server.

## 6. Governance and Issue Label

Proposed errata, dimension weight revisions, and working-group review notes are tracked publicly in the repository issue tracker under the `qsbs-spec` issue label. Breaking changes to dimension semantics, weights, or band thresholds increment the major version (`2.0`); editorial clarifications increment a patch note in the changelog below.

## 7. Changelog

- **v1.0.0 (2026-12-21):** Initial published specification defining `icp`, `her` (`100 - her` readiness mapping), `mpr`, and `cari` dimensions, `[0.30, 0.30, 0.20, 0.20]` weights, Draft 2020-12 JSON Schema, `scoring.js` equivalence rules, `qsbs-spec` governance label, and FINOS working-group submission readiness package.
