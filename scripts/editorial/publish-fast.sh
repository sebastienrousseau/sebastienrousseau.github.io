#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
#
# Zero-local-compile article publisher (< 3s locally).
#
# Validates an English article + its 4 active non-English translations
# (`fr`, `de`, `es`, `ja`), exports the Medium syndication bundle (and
# optionally records the 12-hex Medium story ID in the same commit), and
# refreshes all git-tracked derived metadata (`slugs.json`, `articles.md`,
# `project-docs/facts.json`) so GitHub Actions compiles and deploys cleanly
# without running a 15-minute `./build.sh` on your laptop.
set -euo pipefail

cd "$(dirname "$0")/../.."

TARGET=""
USE_TODAY=0
DRY_RUN=0
MEDIUM_ID=""
MEDIUM_PUB=""
MEDIUM_LIVE_FROM=""
EXTRA_PREFLIGHT=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --today)
      USE_TODAY=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --medium-id)
      MEDIUM_ID="${2:-}"
      shift 2
      ;;
    --medium-pub)
      MEDIUM_PUB="${2:-}"
      shift 2
      ;;
    --medium-live-from)
      MEDIUM_LIVE_FROM="${2:-}"
      shift 2
      ;;
    --no-network|--no-date-check|--allow-non-pillar)
      EXTRA_PREFLIGHT+=("$1")
      shift
      ;;
    *)
      TARGET="$1"
      shift
      ;;
  esac
done

TODAY="$(date -u +%F)"
if [[ -z "${TARGET}" && "${USE_TODAY}" -eq 1 ]]; then
  DRAFT="$(find _drafts -maxdepth 1 -type f -name "${TODAY}-*.md" 2>/dev/null | head -1 || true)"
  if [[ -n "${DRAFT}" ]]; then
    python3 scripts/editorial/check_cadence.py "${DRAFT}" --posts-dir _posts
    SLUG="$(basename "${DRAFT}" .md)"
    if [[ "${DRY_RUN}" -eq 0 ]]; then
      echo "publish-fast: promoting ${DRAFT} -> _posts/${SLUG}.md"
      git mv "${DRAFT}" "_posts/${SLUG}.md"
      TARGET="_posts/${SLUG}.md"
    else
      TARGET="${DRAFT}"
    fi
  else
    TARGET="$(find _posts -maxdepth 1 -type f -name "${TODAY}-*.md" 2>/dev/null | head -1 || true)"
  fi
fi

if [[ -z "${TARGET}" ]]; then
  echo "usage: scripts/editorial/publish-fast.sh <path-or-slug> [--today] [--medium-id HEX] [--dry-run]" >&2
  exit 2
fi

if [[ ! -f "${TARGET}" && -f "_posts/${TARGET%.md}.md" ]]; then
  TARGET="_posts/${TARGET%.md}.md"
fi
if [[ ! -f "${TARGET}" ]]; then
  echo "publish-fast: file not found: ${TARGET}" >&2
  exit 1
fi

SLUG="$(basename "${TARGET}" .md)"

# 1. Run 14-point source-only preflight across EN + fr, de, es, ja.
FIX_FLAGS=()
if [[ "${DRY_RUN}" -eq 0 ]]; then
  FIX_FLAGS=(--fix-dashes --fix-slugs)
fi
python3 scripts/editorial/preflight_article.py "${TARGET}" ${FIX_FLAGS[@]+"${FIX_FLAGS[@]}"} ${EXTRA_PREFLIGHT[@]+"${EXTRA_PREFLIGHT[@]}"}

# 2. Export Medium syndication bundle (Mermaid converted to structured callouts).
mkdir -p /tmp/sebastienrousseau.github.io
MEDIUM_OUT="/tmp/sebastienrousseau.github.io/medium-${SLUG}.md"
python3 scripts/editorial/medium_syndicate.py export "${TARGET}" --out "${MEDIUM_OUT}"

if [[ "${DRY_RUN}" -eq 1 ]]; then
  echo "publish-fast: dry-run clean (${SLUG}); Medium bundle at ${MEDIUM_OUT}"
  exit 0
fi

# 3. Record Medium story ID in _data/medium/publications.json when provided.
if [[ -n "${MEDIUM_ID}" ]]; then
  REC_ARGS=("${SLUG}" --id "${MEDIUM_ID}" --no-refresh)
  [[ -n "${MEDIUM_PUB}" ]] && REC_ARGS+=(--publication "${MEDIUM_PUB}")
  [[ -n "${MEDIUM_LIVE_FROM}" ]] && REC_ARGS+=(--live-from "${MEDIUM_LIVE_FROM}")
  python3 scripts/editorial/medium_syndicate.py record "${REC_ARGS[@]}"
fi

# 4. Sync git-tracked derived files required by CI (< 0.4s, zero full build).
python3 scripts/postbuild/regen_slug_maps.py
python3 scripts/generators/gen_articles.py
python3 scripts/dev/render_docs_facts.py
python3 scripts/editorial/medium_canonicals.py > /dev/null

# 5. Ensure we are on an active feat/v* release branch (never direct to main).
CURRENT_BRANCH="$(git rev-parse --abbrev-ref HEAD)"
if [[ "${CURRENT_BRANCH}" == "main" ]]; then
  NEXT_VER="$(python3 -c '
import re
from pathlib import Path
t = Path("pyproject.toml").read_text(encoding="utf-8")
m = re.search(r"^version\s*=\s*\"(\d+)\.(\d+)\.(\d+)\"", t, re.M)
assert m
print(f"{m.group(1)}.{m.group(2)}.{int(m.group(3)) + 1}")
')"
  echo "publish-fast: on main; switching to release branch feat/v${NEXT_VER}"
  git checkout -B "feat/v${NEXT_VER}"
fi

# 6. Stage source-only changes (never public/).
git add \
  _posts/ \
  _data/i18n/fr/slugs.json \
  _data/i18n/de/slugs.json \
  _data/i18n/es/slugs.json \
  _data/i18n/ja/slugs.json \
  _data/medium/publications.json \
  project-docs/facts.json 2>/dev/null || true

echo "publish-fast: ready (${SLUG})"
echo "  Medium import package : ${MEDIUM_OUT}"
echo "  Optional <1s preview  : make preview-post POST=_posts/${SLUG}.md"
