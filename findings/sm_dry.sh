#!/bin/bash
# usage: sm_dry.sh <fixture> [lci args...]
set -u
fx=$1; shift
export PATH=$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
d=/var/tmp/sm-dry/$fx
rm -rf "$d"; mkdir -p "$d" || exit 1
cp -r "/mnt/d/Coding/lci-difftest/fixtures/$fx/." "$d/" || exit 1
cd "$d" || exit 1
python3 - <<'EOF'
import json, os
c = json.load(open('difftest.json')) if os.path.exists('difftest.json') else {}
for f in c.get('exec', []):
    os.chmod(f, 0o755)
for l, t in c.get('symlinks', {}).items():
    if os.path.lexists(l):
        os.remove(l)
    os.symlink(t, l)
EOF
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@e GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@e
git init -q -b fx/$fx . && git add -A && git commit -qm init || exit 1
lci run --json --parallel 1 "$@" > "$d.json" 2>"$d.err"
echo "exit=$?"
python3 - "$d.json" <<'EOF'
import json, sys
r = json.load(open(sys.argv[1]))
print('ok', r.get('ok'), r.get('error'))
res = r.get('result') or {}
for f in res.get('failures', []) or []:
    print('FAIL', f.get('job'), f.get('step'), (f.get('tail') or '')[-400:])
print('log_dir', res.get('log_dir'))
EOF
