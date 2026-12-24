#!/usr/bin/env bash
# Daily-publish orchestrator (local-only, no cloud API keys).
#
# The flow:
#   1. Find _drafts/<today>-*.md, git mv it to _posts/.
#   2. Scaffold 4 active non-EN locale stubs (fr, de, es, ja per ADR-0015) + slug-map entries.
#   3. Refresh derived source metadata (gen_articles, facts.json, slug maps).
#   4. Fast mode (--fast, default when SKIP_LOCAL_BUILD=1): run 14-point
#      preflight_article.py + medium_syndicate.py export in < 3s (CI runs
#      build.sh in the cloud). Pass --full-build to run ./build.sh locally.
#   5. STOP for interactive translation when stubs remain.
#
# No ANTHROPIC_API_KEY anywhere. No cloud cron. No CI translation.
# Translation = a human-in-the-loop step in your Claude Code session.
set -euo pipefail

cd "$(dirname "$0")/../.."
TODAY="${PUBLISH_DATE:-$(date -u +%F)}"
FAST_MODE=0
if [[ "${1:-}" == "--fast" || "${1:-}" == "--no-build" || "${SKIP_LOCAL_BUILD:-0}" == "1" ]]; then
  FAST_MODE=1
fi

# 1. Find today's draft and enforce the cadence/consolidation gate before promotion.
DRAFT=$(find _drafts -maxdepth 1 -type f -name "${TODAY}-*.md" | head -1 || true)
if [[ -z "$DRAFT" ]]; then
  # If the draft was already promoted earlier today, jump straight
  # to the scaffold + build step against the existing _posts entry.
  EXISTING=$(find _posts -maxdepth 1 -type f -name "${TODAY}-*.md" | head -1 || true)
  if [[ -z "$EXISTING" ]]; then
    echo "publish_daily: no _drafts/${TODAY}-*.md and no _posts/${TODAY}-*.md: nothing to publish"
    exit 0
  fi
  python3 scripts/editorial/check_cadence.py "$EXISTING" --posts-dir _posts
  SLUG=$(basename "$EXISTING" .md)
  echo "publish_daily: draft already promoted, re-running pipeline for $SLUG"
else
  python3 scripts/editorial/check_cadence.py "$DRAFT" --posts-dir _posts
  SLUG=$(basename "$DRAFT" .md)
  echo "publish_daily: promoting $DRAFT -> _posts/$SLUG.md"
  git mv "$DRAFT" "_posts/$SLUG.md"
fi

# 2. Scaffold 27 locale stubs + slug-map. Idempotent: re-running
#    leaves real translations (those without the stub marker) alone.
python3 scripts/editorial/translate_post.py "$SLUG"

# 3. Refresh generators so listing pages pick up the new post.
#    gen_articles auto-discovers the latest dated post in _posts/: no
#    manual ARTICLES[0] edit needed any more.
# _layouts/ comes from the theme (make theme-sync, ADR-0014); never gen_layouts.py.
python3 scripts/generators/gen_articles.py
# gen_projects rewrites committed projects.md; intentional here (ADR-0003).
python3 scripts/generators/gen_projects.py --dir _posts
python3 scripts/generators/gen_papers.py
python3 scripts/postbuild/topic_link.py --dir _posts
python3 scripts/generators/build_topics.py
python3 scripts/generators/build_lang_feeds.py
python3 scripts/generators/build_agent_api.py
python3 scripts/dev/render_docs_facts.py

# 4. Either fast source-only preflight (<3s) or full local ./build.sh.
if [[ "${FAST_MODE}" -eq 1 ]]; then
  python3 scripts/editorial/preflight_article.py "_posts/$SLUG.md" --fix-dashes --fix-slugs
  mkdir -p /tmp/sebastienrousseau.github.io
  python3 scripts/editorial/medium_syndicate.py export "_posts/$SLUG.md" \
    --out "/tmp/sebastienrousseau.github.io/medium-${SLUG}.md"
else
  ./build.sh
fi

# 5. Stage source changes: never public/, CI rebuilds it.
git add _posts/ _data/i18n/ _drafts/ project-docs/facts.json scripts/generators/gen_articles.py scripts/generators/build_topics.py 2>/dev/null || true

echo
echo "publish_daily: ready ($SLUG)"
echo
echo "Next steps (in Claude Code):"
echo "  1. List stubs still needing translation:"
echo "        python3 scripts/editorial/translate_post.py $SLUG --list-stubs"
echo "  2. For each stub Claude finds, rewrite the body in the target language"
echo "     (rules in .claude/commands/publish-today.md)"
echo "  3. Nothing to do for the homepage grid: build.sh rebuilds it from"
echo "     the six newest posts (regen_homepage.py)."
echo "  4. If the article fits an existing TOPICS cluster, prepend its slug"
echo "     to that cluster's slugs[] in scripts/generators/build_topics.py"
echo "  5. Re-run: ./build.sh"
echo "  6. Signed commit + push (or open a PR for mobile review):"
echo "        git commit -S -m 'content($TODAY): <title> + 27 translations'"
echo "        git push"
