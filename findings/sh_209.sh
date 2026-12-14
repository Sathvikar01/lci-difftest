#!/bin/bash
# SH: #209 check (steps write the global git config). The lci process gets a fake HOME/USERPROFILE, so a
# broken fix writes only <dir>/home/.gitconfig. The real ~/.gitconfig is hashed before and after (not printed).
# usage: bash sh_209.sh <lci binary> <scratch dir> <fixture dir>   (Git Bash on Windows, or WSL)
L="$1"; D="$2"; F="$3"
[ -n "$L" ] && [ -n "$D" ] && [ -d "$F" ] || { echo "usage: sh_209.sh <lci> <dir> <fixture>"; exit 2; }
REAL="$HOME/.gitconfig"
h0=$(sha256sum "$REAL" 2>/dev/null | cut -c1-16)
rm -rf "$D"; mkdir -p "$D/repo" "$D/home" || exit 1
cp -r "$F/." "$D/repo/" || exit 1
export LCI_STATE_DIR="$D/state" LCI_ACTIONS_DIR="$D/actions"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd "$D/repo" || exit 1
git init -q -b main . && git -c user.name=fx -c user.email=fx@example.invalid add -A && \
  git -c user.name=fx -c user.email=fx@example.invalid commit -qm sh209 || exit 1
"$L" version
HOME="$D/home" USERPROFILE="$(cygpath -w "$D/home" 2>/dev/null || echo "$D/home")" \
  "$L" run --json --no-cache --parallel 1 > "$D/run.json"; echo "exit=$?"
echo "markers: $(grep -rhao 'DIFF::[a-z_]*=\[[^]]*\]' "$LCI_STATE_DIR"/runs/*/ 2>/dev/null | sort | uniq -c | tr '\n' ' ')"
if [ -e "$D/home/.gitconfig" ]; then echo "fake home .gitconfig: EXISTS ($(grep -c zxdifftest "$D/home/.gitconfig") zxdifftest lines)"; else echo "fake home .gitconfig: absent"; fi
h1=$(sha256sum "$REAL" 2>/dev/null | cut -c1-16)
[ "$h0" = "$h1" ] && echo "real ~/.gitconfig: unchanged" || echo "real ~/.gitconfig: CHANGED"
echo SH209 DONE
