#!/usr/bin/env bash
# report.sh <dir> <outcome> <out_ref> <out_commit> <depth>
d="$1"; outcome="$2"; ref="$3"; commit="$4"; depth="$5"
echo "DIFF::outcome=$outcome"
[ "$commit" = "$GITHUB_SHA" ] && commit=sha
echo "DIFF::out_ref=$ref"
echo "DIFF::out_commit=$commit"
ws=$(printf '%s' "$GITHUB_WORKSPACE" | tr '\\' '/' | tr 'A-Z' 'a-z')
n=0
while IFS= read -r v; do
  v=$(printf '%s' "$v" | tr '\\' '/' | tr 'A-Z' 'a-z')
  case "$v" in "$ws"|"$ws/"|"*") n=$((n+1));; esac
done < <(git config --global --get-all safe.directory 2>/dev/null)
echo "DIFF::safedir_ws=$n"
cd "$GITHUB_WORKSPACE" || exit 0
echo "DIFF::ws_git=$(git rev-parse --is-inside-work-tree 2>/dev/null || echo no)"
cd "$d" 2>/dev/null || { echo "DIFF::dir=missing"; exit 0; }
if ! git rev-parse --git-dir >/dev/null 2>&1; then echo "DIFF::git=none"; exit 0; fi
echo "DIFF::prefix=$(git rev-parse --show-prefix)"
echo "DIFF::subject=$(git log -1 --format=%s)"
echo "DIFF::abbrev=$(git rev-parse --abbrev-ref HEAD)"
echo "DIFF::shallow=$(git rev-parse --is-shallow-repository)"
echo "DIFF::logn=$(git log --oneline | wc -l | tr -d ' ')"
echo "DIFF::branches=$(git branch --format='%(refname:short)' | sort | tr '\n' ' ')"
br=${GITHUB_REF_NAME}
echo "DIFF::remotes=$(git branch -r --format='%(refname:short)' | grep -E "^origin/(main|${br})" | sort | tr '\n' ' ')"
echo "DIFF::tags_mine=$(git tag | grep '^fxtag-rb-' | sort | tr '\n' ' ')"
if [ "$depth" != "0" ]; then echo "DIFF::tagn=$(git tag | wc -l | tr -d ' ')"; fi
echo "DIFF::url=$(git remote get-url origin 2>/dev/null || echo none)"
echo "DIFF::fetchspec=$(git config --get-all remote.origin.fetch | tr '\n' ' ')"
echo "DIFF::upstream=$(git rev-parse --abbrev-ref --symbolic-full-name '@{u}' 2>/dev/null || echo none)"
cur=$(git branch --show-current)
if [ -n "$cur" ]; then
  echo "DIFF::b_remote=$(git config "branch.$cur.remote" || echo unset)"
  echo "DIFF::b_merge=$(git config "branch.$cur.merge" || echo unset)"
fi
if git config --local --get-all http.https://github.com/.extraheader >/dev/null; then echo "DIFF::extraheader=set"; else echo "DIFF::extraheader=unset"; fi
echo "DIFF::promisor=$(git config --get remote.origin.promisor || echo unset)"
echo "DIFF::pcfilter=$(git config --get remote.origin.partialclonefilter || echo unset)"
echo "DIFF::sparse=$(git config --get core.sparseCheckout || echo unset)/$(git config --get core.sparseCheckoutCone || echo unset)"
echo "DIFF::ls=$(ls -1 | tr '\n' ' ')"
echo "DIFF::status=$(git status --porcelain | wc -l | tr -d ' ')"
echo "DIFF::gcauto=$(git config --get gc.auto || echo unset)"
