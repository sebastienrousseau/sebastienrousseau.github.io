<!-- SPDX-License-Identifier: Apache-2.0 OR MIT -->

# Maintainers

This document defines maintainership, review accountability, and the second-maintainer onboarding path for `sebastienrousseau/sebastienrousseau.github.io` (Plan item P1.28 / WP-S8.7).

## Active Maintainers

| Name | GitHub | Role | Scope | Since |
| --- | --- | --- | --- | --- |
| Sebastien Rousseau | `@sebastienrousseau` | Lead Maintainer | Architecture, editorial corpus, edge Workers, security, releases | 2007 |

## Second Maintainer Role (Open Seat)

OpenSSF Scorecard currently caps `Code-Review`, `Contributors`, and `Branch-Protection` because the repository has one human maintainer (`required_approving_review_count = 0`). `.github/CODEOWNERS` names `@sebastienrousseau` across the tree so the single-maintainer review state is explicit on every pull request until a second human maintainer joins.

### Responsibilities of the Second Maintainer

1. Review pull requests targeting `main` (`feat/v<next-version>`) against `AGENTS.md`, `WEBSITE-STANDARD.md`, and the single CI gate (`make verify`).
2. Cut at least one quarterly release (`v0.0.x`) end to end, verifying signed tags, CycloneDX SBOM, SLSA provenance attestation, and `verify_deploy.py`.
3. Co-own incident response and `wrangler rollback` authority under `docs/operations/incident-response.md`.

### Onboarding Gate

Once a second maintainer is added to the table above and merges their first reviewed pull request:

1. Add their GitHub handle to `.github/CODEOWNERS` and `KEYS.asc` (SSH/GPG signing public key).
2. Raise `required_approving_review_count` on `main` from `0` to `1`.
3. Re-run OpenSSF Scorecard to confirm `Branch-Protection` and `Code-Review` lift above the single-maintainer ceiling.
