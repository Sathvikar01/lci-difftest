#!/bin/bash
# drive.sh <lci-binary> <branch> <prep-shell-code> <job>[:leg] [<job>[:leg]...]
# Clones fx/<branch> into /tmp/ri-scratch/w-<branch>, runs lci with a private state dir, prints raw/DIFF lines.
export PATH="$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
LCI="$1"; BR="$2"; PREP="$3"; shift 3
mkdir -p /tmp/ri-scratch || exit 1
export LCI_STATE_DIR=/tmp/ri-scratch/state
W="/tmp/ri-scratch/w-$BR"
rm -rf "$W"
git clone -q --branch "fx/$BR" https://github.com/sankalphs/lci-difftest.git "$W" || exit 1
cd "$W" || exit 1
git branch --unset-upstream 2>/dev/null; git update-ref -d "refs/remotes/origin/fx/$BR"
eval "$PREP"
"$LCI" version | head -1
"$LCI" run --json --os-policy strict --no-cache --parallel 1 $LCI_EXTRA >/tmp/ri-scratch/run.json 2>/tmp/ri-scratch/run.err
echo "lci exit=$?"
python3 -c "
import json;d=json.load(open('/tmp/ri-scratch/run.json'));r=d.get('result') or {}
print('ok', d.get('ok'), 'run', r.get('run_id'))
for f in r.get('failures') or []: print('FAIL', f.get('job'), f.get('step'), f.get('exit_code'))
"
for jl in "$@"; do
  j="${jl%%:*}"; leg=""; [ "$j" != "$jl" ] && leg="--leg ${jl#*:}"
  for s in 1 2 3 4 5 6 7 8 9 10 11 12 13 14; do
    out=$("$LCI" logs "$j" $leg --step $s --tail 0 2>/dev/null) || break
    echo "== $jl step $s"
    printf '%s\n' "$out" | grep -E '^(DIFF::|raw |##\[|Process|.*exit code)' | sed -e "s#/home/$(id -un)#~#g" -e "s#$(id -un)#USER#g"
  done
done
