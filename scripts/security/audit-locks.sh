#!/usr/bin/env bash
# Audit every dependency lock in the tree against the advisory databases
# (plan WP-S3.5, finding F11). CI audited only requirements.txt with
# pip-audit and the three CI-tool npm locks; the dev lock (which installs
# pytest, ruff and pip-audit itself), the fuzz lock and the hsh-demo Cargo
# lock were never checked.
#
#   scripts/security/audit-locks.sh
#
# Python locks are hash-pinned, so pip-audit reads them as they are
# (--disable-pip --require-hashes) instead of resolving again. npm is gated at
# high, as before (see ci.yml). cargo-audit runs when it is installed;
# without it the Cargo lock is left to Dependabot's cargo entry.
#
# PY_LOCKS and NPM_DIRS override the lists (space-separated), for tests.
set -euo pipefail

cd "$(dirname "$0")/../.."

PY_LOCKS=${PY_LOCKS:-"requirements.lock requirements-dev.lock fuzz/requirements.lock"}
NPM_DIRS=${NPM_DIRS:-".github/ci-tools/visual .github/ci-tools/pa11y .github/ci-tools/lighthouse"}
fail=0

for lock in $PY_LOCKS; do
  echo "::group::pip-audit $lock"
  pip-audit --strict --disable-pip --require-hashes --progress-spinner off -r "$lock" || fail=1
  echo "::endgroup::"
done

for dir in $NPM_DIRS; do
  echo "::group::npm audit $dir"
  npm audit --audit-level=high --prefix "$dir" || fail=1
  echo "::endgroup::"
done

if command -v cargo-audit >/dev/null 2>&1; then
  echo "::group::cargo audit labs/hsh-demo"
  (cd labs/hsh-demo && cargo audit --deny warnings) || fail=1
  echo "::endgroup::"
else
  echo "cargo-audit not installed: labs/hsh-demo/Cargo.lock left to Dependabot"
fi

if [ "$fail" -ne 0 ]; then
  echo "::error::a dependency lock has a known advisory; see the groups above"
  exit 1
fi
echo "audit-locks: every lock is clean"
