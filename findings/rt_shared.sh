# Shared workspace, update = none submodule: A) after git submodule update --init --recursive, plain;
# B) control: same clone, the update = none line removed in a local commit, submodule initialized.
# Usage: bash shared2.sh <lci> <dir>
set -u
lci=$1; dir=$2
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
export GIT_AUTHOR_NAME=difftest GIT_AUTHOR_EMAIL=difftest@example.invalid GIT_COMMITTER_NAME=difftest GIT_COMMITTER_EMAIL=difftest@example.invalid
rm -rf "$dir"
git clone -q --branch fx/rt-min-subnone https://github.com/sankalphs/lci-difftest.git "$dir" || exit 1
cd "$dir" || exit 1
git branch -q --unset-upstream
summ() {
  python -c "
import json,sys
d=json.load(open(sys.argv[1]))
print('ok',d.get('ok'),'error',(d.get('error') or {}).get('code'))
r=d.get('result') or {}
print('skipped',[ (s['job'],s['reason']) for s in (r.get('skipped') or [])])
" "$1" 2>&1 || python -c "
import json,sys
d=json.load(open(sys.argv[1]))
print('ok',d.get('ok'),'error',(d.get('error') or {}).get('code'))
r=d.get('result') or {}
print('skipped',[ (s['job'],s['reason']) for s in (r.get('skipped') or [])])
" "$1"
}
echo "== A: init"
git submodule update --init --recursive 2>&1
git submodule status
"$lci" run --json --no-cache --parallel 1 --os-policy strict --job sub > ../a.json 2>/dev/null; echo "A plain exit=$?"; summ ../a.json
echo "== B: control without update = none"
git config -f .gitmodules --unset submodule.nolib.update; git config --unset submodule.nolib.update
git commit -qam "control: no update = none"
git submodule update --init --recursive 2>&1 | grep -v '^Cloning' | head -3
git submodule status
"$lci" run --json --no-cache --parallel 1 --os-policy strict --job sub > ../b.json 2>/dev/null; echo "B plain exit=$?"; summ ../b.json
cd .. && rm -rf "$dir" a.json a2.json b.json
