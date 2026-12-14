#!/bin/bash
# RE WSL driver: minimal fixtures + Linux-only cases. Scratch: ~/re-scratch
export PATH="$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
T=/mnt/d/Coding/lci-difftest/findings/re_tool.py
S="$HOME/re-scratch"
mkdir -p "$S" && cd "$S" || exit 1
lci version
case "$1" in
min)
  rm -rf n1 a1 s1
  echo "== needrun"
  python3 $T clone re-min-needrun n1 && echo release > n1/cfg.local
  python3 $T run n1 r1; python3 $T run n1 r2
  echo debug > n1/cfg.local
  python3 $T run n1 r3; python3 $T run n1 r4 --no-cache
  echo "== wdattempt"
  python3 $T clone re-min-wdattempt a1
  python3 $T run a1 r1; python3 $T run a1 r2 --rerun last; python3 $T run a1 r3 --rerun last --no-cache
  echo "== stampwaste"
  python3 $T clone re-min-stampwaste s1
  python3 $T run s1 r1; python3 $T run s1 r2; python3 $T run s1 r3
  ;;
linux)
  rm -rf l1
  echo "== linux cases (re-cache2)"
  python3 $T clone re-cache2 l1 || exit 1
  python3 $T run l1 r1
  python3 $T run l1 r2
  echo "-- symlink retarget, not committed"
  ln -sfn data/other.txt l1/link.txt; git -C l1 status --porcelain
  python3 $T run l1 r3 --job link
  git -C l1 checkout -- link.txt
  echo "-- exec bit removed, not committed (core.fileMode=true)"
  chmod -x l1/run.sh; git -C l1 status --porcelain
  python3 $T run l1 r4 --job exec
  chmod +x l1/run.sh
  echo "-- assume-unchanged + chmod -x"
  git -C l1 update-index --assume-unchanged run.sh; chmod -x l1/run.sh; git -C l1 status --porcelain
  python3 $T run l1 r5 --job exec; python3 $T run l1 r6 --job exec --no-cache
  chmod +x l1/run.sh; git -C l1 update-index --no-assume-unchanged run.sh
  echo "-- fake python 2 first on PATH (shell only)"
  mkdir -p "$S/fakepy"; printf '#!/bin/sh\necho "Python 2.7.18"\n' > "$S/fakepy/python"; chmod +x "$S/fakepy/python"
  PATH="$S/fakepy:$PATH" python3 $T run l1 r7 --job pyver
  PATH="$S/fakepy:$PATH" python3 $T run l1 r8 --job pyver --no-cache
  echo "-- file outside the repo"
  echo bad > "$S/outside.txt"
  python3 $T run l1 r9 --job outside; python3 $T run l1 r10 --job outside --no-cache
  rm -f "$S/outside.txt"
  ;;
clean)
  rm -rf "$S"
  ;;
esac
if [ "$1" = flagmode ]; then
  cd "$S" || exit 1; rm -rf f1
  python3 $T clone re-min-flagmode f1 || exit 1
  git -C f1 ls-files -s run.sh
  python3 $T run f1 r1
  git -C f1 update-index --assume-unchanged run.sh; chmod +x f1/run.sh
  echo "status: [$(git -C f1 status --porcelain)]"
  python3 $T run f1 r2 --no-cache
  (cd f1 && lci status --json | python3 -c 'import json,sys; r=json.load(sys.stdin)["result"]; print("status clean=%s guard=%s local.ok=%s" % (r.get("clean"), r.get("guard"), (r.get("local") or {}).get("ok")))')
fi
if [ "$1" = more ]; then
  cd "$S" || exit 1
  echo "== flagmode stored (f1 still has assume-unchanged + chmod +x)"
  python3 $T run f1 r3; python3 $T run f1 r4
  echo "== failedkeep"
  rm -rf k1; python3 $T clone re-min-failedkeep k1 || exit 1
  python3 $T run k1 r1
  echo ok > k1/data/b.txt; echo bad > k1/data/a.txt
  git -C k1 -c user.name=re -c user.email=re@example.invalid commit -qam "fix b, break a"
  python3 $T run k1 r2 --failed; python3 $T run k1 r3
  echo "== shimref"
  rm -rf r1; python3 $T clone re-min-shimref r1 || exit 1
  python3 $T run r1 m1
  printf 'remote_actions: true\n' > r1/.lci.yml; echo "status: [$(git -C r1 status --porcelain)]"
  python3 $T run r1 m2
  (cd r1 && lci status --json | python3 -c 'import json,sys; r=json.load(sys.stdin)["result"]; print("status clean=%s guard=%s local.ok=%s full=%s" % (r.get("clean"), r.get("guard"), (r.get("local") or {}).get("ok"), (r.get("local") or {}).get("full")))')
  python3 $T run r1 m3 --no-cache
fi
