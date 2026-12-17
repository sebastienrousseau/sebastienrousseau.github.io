#!/usr/bin/env bash
# Re-run the full Python half of build.sh under coverage.py instrumentation
# and emit a combined coverage report covering every CLI in scripts/.
#
# `./build.sh` invokes 20 distinct Python scripts; each runs as its own
# process, so coverage data files have to accumulate via --append and
# then be combined. The data file is written next to the source tree.
#
# This script assumes ./build.sh has already produced public/ at least
# once — the per-script CLIs that mutate public/ need a starting tree.
# Run order matches build.sh so the data lands consistently.
#
# Usage:
#   ./tests/validation/coverage-build.sh            # run all steps under coverage
#   ./tests/validation/coverage-build.sh --report   # combine + print report only
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

# Coverage config lives in pyproject.toml ([tool.coverage.*]), the one
# file CI reads too. A .coveragerc would shadow it entirely (coverage
# reads one config file and does not merge), dropping its exclusions, so
# remove one left by an older version of this script.
rm -f .coveragerc

if [[ "${1:-}" == "--report" ]]; then
  python3 -m coverage combine 2>&1 | tail -1 || true
  python3 -m coverage report
  exit
fi

# --with-pytest: also run the pytest suite under coverage and combine
# its data with the build-script data. Produces the unified per-line
# coverage picture across everything in scripts/.
WITH_PYTEST=0
if [[ "${1:-}" == "--with-pytest" ]]; then
  WITH_PYTEST=1
fi

# Wipe stale data from previous runs.
rm -f .coverage .coverage.*

# Every CLI below may write only under public/. Record a hash of each
# tracked file that differs from HEAD (and of HEAD itself) now, and fail at
# the end if that list changed, so a CLI that rewrites committed files
# cannot pass unnoticed on a branch whose files are already modified.
source_state() {
  git rev-parse HEAD
  git diff HEAD --name-only -- . ':(exclude)public' | while IFS= read -r f; do
    if [[ -f "$f" ]]; then sha256sum "$f"; else echo "deleted  $f"; fi
  done
}
SOURCE_BEFORE="$(source_state)"

# Each CLI gets one --append'd coverage data file. Failures don't stop
# the run — we want the report to include partial data for diagnosis.
run() {
  echo "coverage[$1]:"
  python3 -m coverage run "$@" 2>&1 | tail -3 || true
}

run scripts/generators/build_topics.py
run scripts/generators/build_translations/__main__.py
run scripts/generators/build_lang_feeds.py
run scripts/generators/build_agent_api.py
run scripts/generators/build_lead_magnets.py
run scripts/postbuild/postbuild.py
run scripts/security/sigstore_sign.py
run tests/validation/test_search_indexes.py
run tests/validation/test_i18n_parity.py
run tests/validation/test_i18n_strings.py
run tests/validation/test_i18n_labels.py
run tests/validation/test_i18n_takeaway_labels.py
run tests/validation/test_i18n_render_data.py
run tests/validation/test_i18n_author.py
run tests/validation/test_hreflang_reciprocity.py
run tests/validation/test_jsonld_localized.py
run tests/validation/test_sitemap_completeness.py
run tests/validation/test_lang_no_leakage.py
run tests/validation/test_rtl_safe.py --strict
run tests/validation/test_csp_strict.py

# Also exercise the import-side of the validators that ./build.sh doesn't
# call directly — these are referenced by tests/ or by ad-hoc tooling.
run scripts/seo_and_audit/validate_jsonld.py || true
run scripts/seo_and_audit/jsonld_diff.py || true
run scripts/seo_and_audit/audit_links.py --no-network || true
run scripts/postbuild/fix_cdn_urls.py || true
# Not gen_articles, gen_layouts or gen_papers: they rewrite committed
# source (_posts/articles.md, _posts/index.md, _layouts/, _posts/papers.md)
# from their own templates, which are not what the site ships: _layouts/
# comes from the theme (ADR-0014). Their coverage comes from the unit
# suite, which runs them inside a disposable clone (tests/unit/conftest.py).
# gen_projects refuses to run without --dir (ADR-0003), so it is safe.
run scripts/generators/gen_projects.py || true
run scripts/postbuild/post_enrich.py || true
run scripts/postbuild/topic_link.py || true

echo "---"
if [[ "$WITH_PYTEST" == "1" ]]; then
  echo "pytest (under coverage):"
  python3 -m coverage run -m pytest tests/unit/ -q 2>&1 | tail -3 || true
fi
python3 -m coverage combine 2>&1 | tail -3
python3 -m coverage report

SOURCE_AFTER="$(source_state)"
if [[ "$SOURCE_AFTER" != "$SOURCE_BEFORE" ]]; then
  echo "error: the coverage run changed tracked source outside public/:" >&2
  diff <(echo "$SOURCE_BEFORE") <(echo "$SOURCE_AFTER") | grep '^>' >&2 || true
  exit 1
fi
