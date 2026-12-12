#!/usr/bin/env bash
# Publish a built project site to its -site repo, which GitHub Pages serves at <project>.greenjon.com.
# The site repo holds only built files plus .github/workflows/pages.yml (copied from kit/site-workflow.yml).
# A project's scripts/publish_site.sh builds the site into a directory, then calls this.
# Usage: publish_site.sh [--squash] [--exclude PATTERN]... BUILT_DIR SITE_REPO_DIR GIT_URL
#   --squash   replace the site repo's history with one commit
#   --exclude  an rsync pattern to leave out of the site repo (e.g. media published elsewhere); repeatable
set -euo pipefail
KIT="$(cd "$(dirname "$0")" && pwd)"
SQUASH=0
EXCLUDES=(--exclude=.git --exclude=.github)
while [ $# -gt 0 ]; do
  case "$1" in
    --squash) SQUASH=1 ;;
    --exclude) EXCLUDES+=("--exclude=$2"); shift ;;
    -*) echo "unknown option $1" >&2; exit 2 ;;
    *) break ;;
  esac
  shift
done
[ $# -eq 3 ] || { sed -n '5,7p' "$0" >&2; exit 2; }
BUILT="$1" SITE_REPO="$2" GIT_URL="$3"
[ -f "$BUILT/index.html" ] && [ -f "$BUILT/CNAME" ] || { echo "$BUILT is not a built site (no index.html or CNAME)" >&2; exit 1; }

# Pushes go over a connection that can be flaky: retry, a minute apart.
retry() {
  local n=1
  until "$@"; do
    [ "$n" -ge 30 ] && { echo "giving up after $n tries: $*" >&2; return 1; }
    echo "$(date +%T) attempt $n failed, retrying in 60 s: $* ..." >&2
    n=$((n + 1)); sleep 60
  done
}

if [ ! -d "$SITE_REPO/.git" ]; then
  git clone "$GIT_URL" "$SITE_REPO"
fi

rsync -a --delete "${EXCLUDES[@]}" "$BUILT/" "$SITE_REPO/"
mkdir -p "$SITE_REPO/.github/workflows"
cp "$KIT/site-workflow.yml" "$SITE_REPO/.github/workflows/pages.yml"

cd "$SITE_REPO"
if [ "$SQUASH" = 1 ]; then
  git checkout -q --orphan squashed
  git add -A
  git commit -q -m "Site $(date +%F)"
  git branch -M main
  retry git push --force origin main
else
  git add -A
  if git diff --cached --quiet; then echo "Site unchanged."; exit 0; fi
  git commit -q -m "Site $(date +%F)"
  retry git push origin main
fi
