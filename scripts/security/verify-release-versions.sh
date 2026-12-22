#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau <sebastienrousseau@users.noreply.github.com>
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Fail unless every place that names the release version names the same
# one: the newest CHANGELOG heading, pyproject.toml, CITATION.cff, and the
# release notes under docs/releases/. With --max-untagged-hours N, also fail
# when the newest CHANGELOG heading has been committed for more than N hours
# without a matching git tag v<version>.
#
# Usage:
#   scripts/security/verify-release-versions.sh
#   scripts/security/verify-release-versions.sh v1.2.1
#   scripts/security/verify-release-versions.sh --max-untagged-hours 24
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

max_untagged_hours=""
target_arg=""
while [ $# -gt 0 ]; do
  case "$1" in
    --max-untagged-hours)
      max_untagged_hours="${2:-24}"
      shift 2
      ;;
    *)
      target_arg="$1"
      shift
      ;;
  esac
done

newest=$(sed -nE 's/^## \[([0-9]+\.[0-9]+\.[0-9]+)\].*/\1/p' CHANGELOG.md | head -n1)
tag="${target_arg:-${newest}}"
ver="${tag#v}"
[ -n "${ver}" ] || { echo "verify-release-versions: CHANGELOG.md has no '## [x.y.z]' heading" >&2; exit 2; }
fail=0
bad() { echo "verify-release-versions: $*" >&2; fail=1; }

[ "${newest}" = "${ver}" ] || bad "newest CHANGELOG.md heading is '${newest}', not ${ver}"

pyproject_ver=$(sed -nE 's/^version = "([0-9]+\.[0-9]+\.[0-9]+)"/\1/p' pyproject.toml | head -n1)
[ "${pyproject_ver}" = "${ver}" ] || bad "pyproject.toml version is '${pyproject_ver}', not ${ver}"

citation_ver=$(sed -nE 's/^version: ([0-9]+\.[0-9]+\.[0-9]+)/\1/p' CITATION.cff | head -n1)
[ "${citation_ver}" = "${ver}" ] || bad "CITATION.cff version is '${citation_ver}', not ${ver}"

notes="docs/releases/v${ver}.md"
if [ ! -f "${notes}" ]; then
  bad "${notes} does not exist"
elif ! grep -q '^## Highlights ⭐️$' "${notes}"; then
  bad "${notes} has no '## Highlights ⭐️' section"
fi

if [ -n "${max_untagged_hours}" ]; then
  if ! git rev-parse --verify --quiet "refs/tags/v${ver}" >/dev/null; then
    commit_epoch=$(git log -1 -S "## [${ver}]" --format=%ct -- CHANGELOG.md 2>/dev/null || true)
    now_epoch="${VERIFY_NOW_EPOCH:-$(date -u +%s)}"
    if [ -n "${commit_epoch}" ]; then
      age_sec=$(( now_epoch - commit_epoch ))
      limit_sec=$(( max_untagged_hours * 3600 ))
      if [ "${age_sec}" -gt "${limit_sec}" ]; then
        bad "v${ver} has been in CHANGELOG.md for $(( age_sec / 3600 ))h (> ${max_untagged_hours}h) without git tag v${ver}"
      fi
    fi
  fi
fi

[ "${fail}" -eq 0 ] && echo "verify-release-versions: all version references agree on ${ver}"
exit "${fail}"
