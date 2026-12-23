<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Published JSON Schemas

Machine-readable endpoints published by `sebastienrousseau.com` and checked in CI.

## 1. Build Manifest (`/build-manifest.json`, Plan P1.11)

Emitted by `scripts/build/write_manifest.py` at the end of `build.sh`, validated by `tests/validation/test_build_manifest.py`, and checked live after deployment by `scripts/seo_and_audit/verify_deploy.py --expect-commit <sha>`.

```json
{
  "schema_version": "1.0.0",
  "commit": "40-char git commit SHA",
  "ssg_version": "0.0.77",
  "lock_hash": "64-char SHA-256 of requirements.lock",
  "source_date_epoch": 1750000000,
  "stage_timings_ms": {},
  "page_counts_per_locale": {
    "en": 200,
    "fr": 199,
    "de": 195,
    "es": 195,
    "ja": 195
  },
  "gate_results": {},
  "total_files": 4500,
  "total_bytes": 185000000
}
```

## 2. Quality Scorecard (`/data/quality-scorecard.json`, Plan P1.14)

Emitted by `scripts/seo_and_audit/quality_scorecard.py --json --out public/data/quality-scorecard.json`. Unmeasured metrics report `"value": null, "score": null` and are excluded from category and weighted overall means.

## 3. ISO 20022 MCP Tool Explorer (`/iso20022-mcp/tools.json`, Plan P2.1)

Versioned tool inventory (`schema_version: "1.0.0"`) listing every MCP tool across the ISO 20022 MCP Suite with input schema, output schema, capability, message family, and example JSON-RPC `tools/call` payload.

## 4. ISO 20022 MCP Compliance Pack (`/iso20022-mcp/compliance-pack.json`, Plan P2.2)

Machine-readable companion to `/iso20022-mcp/compliance-pack.pdf` covering suite versions, ISO 20022 message families, CBPR+ and DORA mapping, PQC migration key dates, SBOM/Sigstore posture, and Apache-2.0 OR MIT licensing.

## 5. Quantum-Safe Banking Scorecard v1.0 (`/spec/qsbs-1.0.schema.json`, Plan P2.11)

JSON Schema (Draft 2020-12) for organizational self-assessments under the Quantum-Safe Banking Scorecard v1.0 specification (`spec/qsbs-1.0.md`).
