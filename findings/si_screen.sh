#!/bin/bash
# SI local screen (no GitHub): scratch repo from fixtures/<fx>/c1, lci run, apply c2 overlay (+_delete.txt),
# lci run, lci run --no-cache. Usage: bash findings/si_screen.sh <fx> [extra lci args]
# Windows (Git Bash) or WSL. Scratch: $TMPBASE/si-scr-<fx>; state: $TMPBASE/si-state/scr-<fx>.
fx=$1; shift
ROOT=$(cd "$(dirname "$0")/.." && pwd)
TMPBASE=${TMPBASE:-${TEMP:-/var/tmp}}
S="$TMPBASE/si-scr-$fx"; OUT="$TMPBASE/si-scr-$fx-out"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576 LCI_STATE_DIR="$TMPBASE/si-state/scr-$fx"
export GIT_AUTHOR_NAME=d GIT_AUTHOR_EMAIL=d@x.invalid GIT_COMMITTER_NAME=d GIT_COMMITTER_EMAIL=d@x.invalid
rm -rf "$S" "$OUT" "$LCI_STATE_DIR"; mkdir -p "$S" "$OUT" || exit 1
cd "$S" || exit 1
cp -r "$ROOT/fixtures/$fx/c1/." . && git init -q -b "fx/$fx" && git config core.autocrlf false && git add -A && git commit -qm c1 || exit 1
git remote add origin https://github.com/sankalphs/lci-difftest.git
lci run --json --parallel 1 "$@" > "$OUT/r1.json"; echo "r1 exit $?"
for c in $(ls -d "$ROOT/fixtures/$fx"/c[2-9] 2>/dev/null); do
  [ -f "$c/_delete.txt" ] && while read -r p; do [ -n "$p" ] && git rm -q -r -- "$p"; done < "$c/_delete.txt"
  (cd "$c" && find . -type f ! -name _delete.txt) | while read -r f; do mkdir -p "$(dirname "$f")"; cp "$c/$f" "$f"; done
  git add -A && git commit -q --allow-empty -m "$(basename "$c")"
done
echo "dirty: [$(git status --porcelain)]"
lci run --json --parallel 1 "$@" > "$OUT/r2.json"; echo "r2 exit $?"
lci run --json --parallel 1 --no-cache "$@" > "$OUT/r3.json"; echo "r3 exit $?"
if [ "$OS" = Windows_NT ]; then PY=python; else PY=python3; fi
"$PY" - "$OUT" <<'EOF'
import json, sys, os
for n in ('r1', 'r2', 'r3'):
    d = json.load(open(os.path.join(sys.argv[1], n + '.json'))); r = d.get('result') or {}
    print(n, 'cache', r.get('cache'), 'error', (d.get('error') or {}).get('code'))
    for w in r.get('warnings', []):
        print('  W', w[:230])
    for j in r.get('jobs', []):
        for l in j.get('legs', []):
            if 'os-' not in (l.get('reason') or ''):
                print('   ', j['key'], l['name'], l['status'], l.get('reason'))
EOF
