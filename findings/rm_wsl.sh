#!/bin/bash
# rm WSL leg: rm_wsl.sh <head_branch> <pr_number> <mode: ef|plain|planef|planplain> <out.json> [payload.json]
set -u
br="$1"; n="$2"; mode="$3"; out="$4"; pf="${5:-}"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
export PATH="$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin"
w="$HOME/rm-work/${br//\//_}-$mode"
rm -rf "$w"; mkdir -p "$HOME/rm-work"
git clone -q --single-branch --branch "$br" https://github.com/sankalphs/lci-difftest "$w" || exit 1
cd "$w" || exit 1
case "$mode" in
  ef|planef)
    git fetch -q origin "+refs/pull/$n/merge:refs/remotes/pull/$n/merge" "+refs/pull/$n/head:refs/remotes/pull/$n/head" || exit 1
    git checkout -q --detach "refs/remotes/pull/$n/merge" ;;
esac
case "$mode" in
  ef) lci run --json --no-cache --parallel 1 --os-policy strict --event-file "$pf" > "$out.raw" 2>"$out.err" ;;
  planef) lci plan --json --event-file "$pf" > "$out.raw" 2>"$out.err" ;;
  plain) lci run --json --no-cache --parallel 1 --os-policy strict --event pull_request > "$out.raw" 2>"$out.err" ;;
  planplain) lci plan --json --event pull_request > "$out.raw" 2>"$out.err" ;;
esac
echo "exit=$? head=$(git rev-parse --short=8 HEAD)"
python3 - "$out.raw" "$out" <<'PY'
import json, os, re, sys
raw, out = sys.argv[1:3]
MARK = re.compile(r'^(?:.*?\s)?DIFF::([A-Za-z0-9_.-]+)=(.*)$')
env = json.load(open(raw, encoding='utf-8'))
r = env.get('result') or {}
res = {'ok': env.get('ok'), 'error': (env.get('error') or {}).get('code'), 'workflows': [], 'jobs': {}}
for w in r.get('workflows') or []:
    res['workflows'].append({k: w.get(k) for k in ('file', 'status', 'reason')})
ld = r.get('log_dir') or ''
rj = os.path.join(ld, 'result.json')
full = json.load(open(rj, encoding='utf-8')) if os.path.exists(rj) else {}
for job in full.get('jobs', []):
    for leg in job.get('legs') or [job]:
        m = {}
        for st in leg.get('steps') or []:
            lp = os.path.join(ld, st.get('log') or '')
            if st.get('log') and os.path.isfile(lp):
                for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                    mm = MARK.match(line)
                    if mm:
                        m[mm.group(1)] = mm.group(2)
        res['jobs'][job['key'].split('/')[0] + '/' + leg.get('name', job.get('id', ''))] = {'status': leg.get('status'), 'reason': leg.get('reason', ''), 'markers': m}
json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
print(json.dumps({'ok': res['ok'], 'error': res['error'], 'workflows': res['workflows'],
                  'jobs': {k: [v['status'], v['reason'], v['markers'].get('head_sha', '')[:8]] for k, v in res['jobs'].items()}}, indent=1))
PY
