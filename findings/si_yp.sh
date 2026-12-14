#!/usr/bin/env bash
# si (copy of yp_cases.sh, --parallel 1): leg cache invalidation tests (lci only; GitHub always runs fresh).
# Usage: bash yp_cases.sh <scratch-base-dir> <case>...
# Each case makes a fresh repo under <base>/<case>, outside any git work tree,
# and runs: r1 (must pass, store), ctl (no change: must be CACHED),
# mutate one input, r2 (no --no-cache), r3 (--no-cache: the real result).
# A stale pass = r2 CACHED while r3 fails (or prints another value).
set -u
export LCI_STATE_DIR=${LCI_STATE_DIR:?set a private LCI_STATE_DIR}
BASE=$1; shift
HERE=$(cd "$(dirname "$0")" && pwd)
case "$(uname -s)" in
  MINGW*|MSYS*) HOSTOS=windows; LCI=lci; PY=python; RUNS=windows-latest
    P() { cygpath -m "$1"; } ;;
  *) HOSTOS=linux; LCI=$HOME/.local/bin/lci; PY=python3; RUNS=ubuntu-latest
    P() { printf '%s' "$1"; } ;;
esac
mkdir -p "$BASE"
if git -C "$BASE" rev-parse --show-toplevel >/dev/null 2>&1; then
  echo "refuse: $BASE is inside a git work tree"; exit 2
fi
# Never the shared action cache; fake server = local bare repos.
export LCI_ACTIONS_DIR=$(P "$BASE/_actions_cache")
export LCI_ACTIONS_URL=$(P "$BASE/_server")
SUM=$(P "$HERE/yp_sum.py")
G() { git -c core.autocrlf=false -c user.name=yp -c user.email=yp@example.invalid "$@"; }

newrepo() { # newrepo <name>
  R=$BASE/$1; rm -rf "$R"; mkdir -p "$R/.github/workflows"; cd "$R" || exit 2
  git init -q -b main; git config core.autocrlf false
  git config user.name yp; git config user.email yp@example.invalid
}
commit() { git add -A; git commit -qm "${1:-c}"; }
run() { # run <label> [lci args...]
  local l=$1; shift
  "$LCI" run --json --parallel 1 ${YP_FLAGS:-} "$@" > "$R/../$(basename "$R").$l.json" 2>"$R/../$(basename "$R").$l.err"
  local rc=$?
  printf '[rc=%s] ' "$rc"
  "$PY" "$SUM" "$l" "$(P "$R/../$(basename "$R").$l.json")"
}
dlog() { # dlog <job-key> : DIFF lines of the last run
  "$LCI" logs "$1" --tail 0 2>/dev/null | grep -o "DIFF::.*" | head -3 | sed "s|^|    $1: |"
}
hdr() { echo; echo "=== $1 ($HOSTOS) ==="; }
wf() { # wf <file> : workflow from stdin, @RUNS@ replaced
  sed "s/@RUNS@/$RUNS/g" > ".github/workflows/$1"
}
# bare repo on the fake server: srv <owner/repo> <workdir-with-files>
srv_init() { # srv_init owner/repo -> creates server bare + work clone in $BASE/_work/owner_repo
  local o=${1%/*} n=${1#*/}
  rm -rf "$BASE/_server/$o/$n" "$BASE/_work/${o}_$n"
  mkdir -p "$BASE/_server/$o" "$BASE/_work"
  git init -q --bare -b main "$BASE/_server/$o/$n"
  git init -q -b main "$BASE/_work/${o}_$n"
}
srv_push() { # srv_push owner/repo <branch> : commit work dir and force-push branch
  local o=${1%/*} n=${1#*/}
  ( cd "$BASE/_work/${o}_$n" && G add -A && G commit -qm "v$(date +%s%N)" && \
    G push -q -f "$BASE/_server/$o/$n" "HEAD:refs/heads/$2" )
}
srv_sha() { local o=${1%/*} n=${1#*/}; git -C "$BASE/_work/${o}_$n" rev-parse HEAD; }

# ---------------------------------------------------------------- cases
std_flow() { # after setup and mutate function name $1
  run r1; run ctl; "$1"; run r2; run r3 --no-cache
}

case_env() { hdr "host env var read by a step"
  newrepo env
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: echo "DIFF::foo=$YP_FOO"; test "$YP_FOO" != bad
        shell: bash
EOF
  commit; export YP_FOO=good
  m() { export YP_FOO=bad; }; std_flow m; unset YP_FOO
}

case_path() { hdr "tool on PATH changes"
  newrepo path; mkdir -p "$BASE/path_bin"
  printf '#!/bin/sh\necho tool v1\nexit 0\n' > "$BASE/path_bin/yptool"; chmod +x "$BASE/path_bin/yptool"
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: yptool
        shell: bash
EOF
  commit; OLDPATH=$PATH; export PATH="$BASE/path_bin:$PATH"
  m() { printf '#!/bin/sh\necho tool v2 broken\nexit 3\n' > "$BASE/path_bin/yptool"; }
  std_flow m; export PATH=$OLDPATH
}

case_time() { hdr "time-dependent output frozen"
  newrepo time
  wf ci.yml <<'EOF'
on: push
jobs:
  a:
    runs-on: @RUNS@
    outputs:
      t: ${{ steps.s.outputs.t }}
    steps:
      - id: s
        run: echo "t=$(date +%s%N)" >> "$GITHUB_OUTPUT"
        shell: bash
  b:
    needs: a
    runs-on: @RUNS@
    steps:
      - run: echo "DIFF::t=${{ needs.a.outputs.t }}"
        shell: bash
EOF
  commit
  run r1; dlog ci.yml/b; run r2; run r3 --no-cache; dlog ci.yml/b
}

case_ignored() { hdr "ignored file read by a leaf job and by a needed job"
  newrepo ignored
  printf 'cfg.txt\n' > .gitignore
  wf ci.yml <<'EOF'
on: push
jobs:
  leaf:
    runs-on: @RUNS@
    steps:
      - run: grep -q good cfg.txt
        shell: bash
  needed:
    runs-on: @RUNS@
    steps:
      - run: grep -q good cfg.txt
        shell: bash
  after:
    needs: needed
    runs-on: @RUNS@
    steps:
      - run: echo ok
        shell: bash
EOF
  commit; echo good > cfg.txt
  m() { echo bad > cfg.txt; }; std_flow m
}

case_ignwf() { hdr "ignored workflow file / local action / callee edited"
  newrepo ignwf
  printf '.github/workflows/local.yml\n.github/actions/\n.github/workflows/callee.yml\n' > .git/info/exclude
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: echo tracked
        shell: bash
EOF
  commit
  wf local.yml <<'EOF'
on: push
jobs:
  ign:
    runs-on: @RUNS@
    steps:
      - run: exit 0
        shell: bash
EOF
  wf ci2.yml <<'EOF'
on: push
jobs:
  act:
    runs-on: @RUNS@
    steps:
      - uses: ./.github/actions/a
  call:
    uses: ./.github/workflows/callee.yml
EOF
  mkdir -p .github/actions/a
  printf 'name: a\nruns:\n  using: composite\n  steps:\n    - run: exit 0\n      shell: bash\n' > .github/actions/a/action.yml
  sed "s/@RUNS@/$RUNS/g" > .github/workflows/callee.yml <<'EOF'
on: workflow_call
jobs:
  c:
    runs-on: @RUNS@
    steps:
      - run: exit 0
        shell: bash
EOF
  commit "ci2 tracked"
  git status --short
  m() {
    sed -i 's/exit 0/exit 7/' .github/workflows/local.yml .github/actions/a/action.yml .github/workflows/callee.yml
  }
  std_flow m
}

case_lciyml() { hdr "ignored .lci.yml options (env keyed; remote_actions, skip_jobs, actions_cache)"
  newrepo lciyml
  printf '.lci.yml\n' > .git/info/exclude
  srv_init ypfake/act1
  printf 'name: act1\nruns:\n  using: composite\n  steps:\n    - run: exit 5\n      shell: bash\n' > "$BASE/_work/ypfake_act1/action.yml"
  srv_push ypfake/act1 main
  wf ci.yml <<'EOF'
on: push
jobs:
  ra:
    runs-on: @RUNS@
    steps:
      - uses: ypfake/act1@main
  dep:
    runs-on: @RUNS@
    steps:
      - run: echo dep
        shell: bash
  uses_dep:
    needs: dep
    runs-on: @RUNS@
    steps:
      - run: test "${{ needs.dep.result }}" = success
        shell: bash
  envj:
    runs-on: @RUNS@
    steps:
      - run: test "$E1" != bad
        shell: bash
EOF
  commit
  printf 'remote_actions: false\nenv:\n  E1: good\n' > .lci.yml
  run r1; run ctl
  printf 'remote_actions: true\nenv:\n  E1: good\n' > .lci.yml; run remote_on
  printf 'remote_actions: true\nskip_jobs: [dep]\nenv:\n  E1: good\n' > .lci.yml; run skip_dep
  printf 'remote_actions: true\nskip_jobs: [dep]\nenv:\n  E1: bad\n' > .lci.yml; run env_bad
  run all_nocache --no-cache
}

case_flags() { hdr "flags: secrets, event-file, event, inputs, branch, os-policy, origin, origin/HEAD"
  newrepo flags
  rm -rf "$BASE/flags_origin.git"; git init -q --bare -b main "$BASE/flags_origin.git"
  wf ci.yml <<'EOF'
on:
  push:
  workflow_dispatch:
    inputs:
      x:
        default: good
  pull_request:
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: |
          echo "DIFF::s=${{ secrets.S1 }} ref=${{ github.ref }} ev=${{ github.event_name }} in=${{ inputs.x }} repo=${{ github.repository }} title=${{ github.event.pull_request.title }}"
          test "${{ secrets.S1 }}" != bad
          test "${{ github.ref }}" != refs/heads/bad
          test "${{ inputs.x }}" != bad
          test "${{ github.repository }}" != ypbad/repo
          test "${{ github.event.pull_request.title }}" != bad
        shell: bash
EOF
  commit
  printf 'S1=good\n' > "$BASE/flags_sec.env"
  run r1 --secret-file "$(P "$BASE/flags_sec.env")"; run ctl --secret-file "$(P "$BASE/flags_sec.env")"
  printf 'S1=bad\n' > "$BASE/flags_sec.env"
  run secret_changed --secret-file "$(P "$BASE/flags_sec.env")"
  run inputs_r1 --event workflow_dispatch --inputs '{"x":"good"}'
  run inputs_bad --event workflow_dispatch --inputs '{"x":"bad"}'
  git switch -q -c bad; run branch_bad; git switch -q main
  git remote add origin "$(P "$BASE/flags_origin.git")"
  run origin_local
  git remote set-url origin https://github.com/ypbad/repo.git
  run origin_ypbad
  git remote remove origin
  printf '{"action":"opened","number":7,"pull_request":{"number":7,"title":"good","merge_commit_sha":"%s","mergeable":true,"head":{"ref":"main","sha":"%s"},"base":{"ref":"main","sha":"%s"}}}\n' "$(git rev-parse HEAD)" "$(git rev-parse HEAD)" "$(git rev-parse HEAD)" > "$BASE/flags_ev.json"
  run ev_good --event-file "$(P "$BASE/flags_ev.json")"; run ev_good_ctl --event-file "$(P "$BASE/flags_ev.json")"
  sed -i 's/"title":"good"/"title":"bad"/' "$BASE/flags_ev.json"
  run ev_bad --event-file "$(P "$BASE/flags_ev.json")"
  : # si: --os-policy not allowed by the brief
}

case_actor() { hdr "github.actor from local identity"
  newrepo actor
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: |
          echo "DIFF::actor=${{ github.actor }} trig=${{ github.triggering_actor }} pusher=${{ github.event.pusher.name }} sender=${{ github.event.sender.login }} hc=${{ github.event.head_commit.author.name }}"
          test "${{ github.actor }}" != ypother
          test "${{ github.event.pusher.name }}" != ypother
        shell: bash
EOF
  commit; run r1; dlog ci.yml/t; run ctl
  git config user.name ypother; git config user.email other@example.invalid
  run r2; run r3 --no-cache; dlog ci.yml/t
}

case_runmeta() { hdr "run number/id read in a script file or a local composite"
  newrepo runmeta
  printf '#!/usr/bin/env bash\necho "DIFF::n=$GITHUB_RUN_NUMBER"\ntest "$GITHUB_RUN_NUMBER" -le 1\n' > check.sh
  mkdir -p .github/actions/rn
  printf 'name: rn\nruns:\n  using: composite\n  steps:\n    - run: test "${{ github.run_number }}" -le 1\n      shell: bash\n' > .github/actions/rn/action.yml
  wf ci.yml <<'EOF'
on: push
jobs:
  script:
    runs-on: @RUNS@
    steps:
      - run: bash ./check.sh
        shell: bash
  comp:
    runs-on: @RUNS@
    steps:
      - uses: ./.github/actions/rn
  inline:
    runs-on: @RUNS@
    steps:
      - run: test "$GITHUB_RUN_NUMBER" -le 1
        shell: bash
EOF
  commit
  run r1; run r2; run r3 --no-cache
}

case_assume() { hdr "assume-unchanged / skip-worktree edits with a clean status"
  newrepo assume
  echo bad > a.txt; echo bad > b.txt
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: grep -q good a.txt && grep -q good b.txt
        shell: bash
EOF
  commit
  git update-index --assume-unchanged a.txt; git update-index --skip-worktree b.txt
  echo good > a.txt; echo good > b.txt
  echo "status: [$(git status --porcelain --untracked-files=normal --ignore-submodules=none)]"
  run r1; run r2
}

case_remote() { hdr "remote refs moving (fake server, remote_actions: true)"
  newrepo remote
  printf 'remote_actions: true\n' > .lci.yml
  # direct @branch
  srv_init ypfake/direct
  printf 'name: d\nruns:\n  using: composite\n  steps:\n    - run: exit 0\n      shell: bash\n' > "$BASE/_work/ypfake_direct/action.yml"; srv_push ypfake/direct main
  # inner moving action used by a local composite and by a pinned remote composite
  srv_init ypfake/inner
  printf 'name: i\nruns:\n  using: composite\n  steps:\n    - run: exit 0\n      shell: bash\n' > "$BASE/_work/ypfake_inner/action.yml"; srv_push ypfake/inner main
  srv_init ypfake/outer
  printf 'name: o\nruns:\n  using: composite\n  steps:\n    - uses: ypfake/inner@main\n' > "$BASE/_work/ypfake_outer/action.yml"; srv_push ypfake/outer main
  OUTER=$(srv_sha ypfake/outer)
  # remote reusable workflow @branch
  srv_init ypfake/wf
  mkdir -p "$BASE/_work/ypfake_wf/.github/workflows"
  sed "s/@RUNS@/$RUNS/g" > "$BASE/_work/ypfake_wf/.github/workflows/c.yml" <<'EOF'
on: workflow_call
jobs:
  c:
    runs-on: @RUNS@
    steps:
      - run: exit 0
        shell: bash
EOF
  srv_push ypfake/wf main
  mkdir -p .github/actions/loc
  printf 'name: loc\nruns:\n  using: composite\n  steps:\n    - uses: ypfake/inner@main\n' > .github/actions/loc/action.yml
  sed "s/@RUNS@/$RUNS/g; s/@OUTER@/$OUTER/g" > .github/workflows/ci.yml <<'EOF'
on: push
jobs:
  direct:
    runs-on: @RUNS@
    steps:
      - uses: ypfake/direct@main
  localcomp:
    runs-on: @RUNS@
    steps:
      - uses: ./.github/actions/loc
  pinnedcomp:
    runs-on: @RUNS@
    steps:
      - uses: ypfake/outer@@OUTER@
  rwf:
    uses: ypfake/wf/.github/workflows/c.yml@main
EOF
  printf '.lci.yml\n' > .git/info/exclude
  commit
  m() {
    sed -i 's/exit 0/exit 9/' "$BASE/_work/ypfake_direct/action.yml" "$BASE/_work/ypfake_inner/action.yml" "$BASE/_work/ypfake_wf/.github/workflows/c.yml"
    srv_push ypfake/direct main; srv_push ypfake/inner main; srv_push ypfake/wf main
  }
  std_flow m
}

case_tracked() { hdr "tracked changes (each one is a commit; must miss)"
  newrepo tracked
  echo ok > src.txt; echo d1 > data.txt; printf '*.md linguist-generated\n' > .gitattributes
  printf '#!/usr/bin/env bash\nexit 0\n' > run.sh
  mkdir -p .github/actions/a
  printf 'name: a\nruns:\n  using: composite\n  steps:\n    - run: exit 0\n      shell: bash\n' > .github/actions/a/action.yml
  sed "s/@RUNS@/$RUNS/g" > .github/workflows/callee.yml <<'EOF'
on: workflow_call
jobs:
  c:
    runs-on: @RUNS@
    steps:
      - run: exit 0
        shell: bash
EOF
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: echo "DIFF::h=${{ hashFiles('data.txt') }}"; test "$(cat src.txt)" = ok; bash run.sh
        shell: bash
      - uses: ./.github/actions/a
  call:
    uses: ./.github/workflows/callee.yml
EOF
  commit; run r1; run ctl
  echo d2 > data.txt; commit hash; run hashfile
  printf '*.md -diff\n' > .gitattributes; commit attr; run gitattributes
  sed -i 's/exit 0/exit 0 # v2/' .github/actions/a/action.yml; commit act; run action_yml
  sed -i 's/exit 0/exit 0 # v2/' .github/workflows/callee.yml; commit callee; run callee
  chmod +x run.sh; git update-index --chmod=+x run.sh; git commit -qm mode; run mode_x
  git commit -q --allow-empty -m empty; run empty_commit
  git commit -q --amend --allow-empty -m "amended message"; run amend_msg
  git mv src.txt src2.txt; git commit -qm mv; run rename
  # submodule pointer
  rm -rf "$BASE/tracked_sub"; git init -q -b main "$BASE/tracked_sub"
  ( cd "$BASE/tracked_sub" && echo 1 > f && G add f && G commit -qm s1 )
  git -c protocol.file.allow=always submodule -q add "$(P "$BASE/tracked_sub")" sub; git commit -qm sub; run sub_added; run sub_ctl
  ( cd "$BASE/tracked_sub" && echo 2 > f && G commit -qam s2 )
  ( cd sub && git -c protocol.file.allow=always pull -q origin main )
  echo "status after sub move: [$(git status --porcelain --ignore-submodules=none)]"
  run sub_moved_uncommitted
  git commit -qam "sub ptr"; run sub_ptr_committed
}

case_acache() { hdr "actions/cache leg is never stored"
  newrepo acache
  printf 'out/\n' > .gitignore
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - uses: actions/cache@v4
        id: c
        with:
          path: out
          key: yp-${{ runner.os }}-1
      - run: echo "DIFF::hit=${{ steps.c.outputs.cache-hit }}"; mkdir -p out; echo x > out/f
        shell: bash
EOF
  commit; run r1 --actions-cache persist; run r2 --actions-cache persist
}

case_filemode() { hdr "core.fileMode=false: exec bit on disk only (status clean)"
  newrepo filemode
  printf '#!/bin/sh\necho DIFF::ran=1\nexit 0\n' > run.sh
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: ./run.sh
        shell: bash
EOF
  git config core.fileMode false; commit
  echo "index mode: $(git ls-files -s run.sh | cut -c1-6)"
  chmod +x run.sh
  echo "status: [$(git status --porcelain --untracked-files=normal --ignore-submodules=none)]"
  run r1; run r2
  git config core.fileMode true
  echo "status with fileMode=true: [$(git status --porcelain)]"
}

case_untracked() { hdr "untracked files: present at start; made by a step"
  newrepo untracked
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: test ! -e bad.txt
        shell: bash
EOF
  commit; run r1; run ctl
  echo x > bad.txt; echo "status: [$(git status --porcelain)]"; run untracked_present
  "$LCI" status --json > "$BASE/untracked.status.json"
  "$PY" -c "import json,sys;r=json.load(open(sys.argv[1]))['result'];print('    status guard:',json.dumps(r.get('guard'))[:160])" "$(P "$BASE/untracked.status.json")"
  rm -f bad.txt
  newrepo untracked2
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: echo made > made_by_step.txt
        shell: bash
EOF
  commit; run step_makes_file; rm -f made_by_step.txt; run again_after_rm
}

case_vars() { hdr "ignored .lci.yml vars"
  newrepo vars
  printf '.lci.yml\n' > .git/info/exclude
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: test "${{ vars.V1 }}" != bad
        shell: bash
EOF
  commit; printf 'vars:\n  V1: good\n' > .lci.yml
  m() { printf 'vars:\n  V1: bad\n' > .lci.yml; }; std_flow m
}

case_tags() { hdr "remote action tags moved: lightweight and annotated (fake server)"
  newrepo tags
  printf 'remote_actions: true\n' > .lci.yml; printf '.lci.yml\n' > .git/info/exclude
  srv_init ypfake/tagged
  printf 'name: t\nruns:\n  using: composite\n  steps:\n    - run: exit 0\n      shell: bash\n' > "$BASE/_work/ypfake_tagged/action.yml"
  srv_push ypfake/tagged main
  ( cd "$BASE/_work/ypfake_tagged" && G tag -f v1 && G tag -f -a v2 -m v2 && \
    G push -q -f "$BASE/_server/ypfake/tagged" refs/tags/v1 refs/tags/v2 )
  wf ci.yml <<'EOF'
on: push
jobs:
  light:
    runs-on: @RUNS@
    steps:
      - uses: ypfake/tagged@v1
  annotated:
    runs-on: @RUNS@
    steps:
      - uses: ypfake/tagged@v2
EOF
  commit
  m() {
    sed -i 's/exit 0/exit 4/' "$BASE/_work/ypfake_tagged/action.yml"; srv_push ypfake/tagged main
    ( cd "$BASE/_work/ypfake_tagged" && G tag -f v1 && G tag -f -a v2 -m v2b && \
      G push -q -f "$BASE/_server/ypfake/tagged" refs/tags/v1 refs/tags/v2 )
  }
  std_flow m
}

case_symlink() { hdr "symlink to a tracked file (committed change) and to an ignored file (content change)"
  newrepo symlink
  git config core.symlinks true
  printf 'secret.txt\n' > .gitignore
  echo good > target.txt; ln -s target.txt link_tracked; ln -s secret.txt link_ignored; echo good > secret.txt
  wf ci.yml <<'EOF'
on: push
jobs:
  tr:
    runs-on: @RUNS@
    steps:
      - run: grep -q good link_tracked
        shell: bash
  ig:
    runs-on: @RUNS@
    steps:
      - run: grep -q good link_ignored
        shell: bash
EOF
  commit; echo "link modes: $(git ls-files -s link_tracked link_ignored | cut -c1-6 | tr '\n' ' ')"
  run r1; run ctl
  echo bad > target.txt; commit tgt; run tracked_target_committed
  echo bad > secret.txt; run ignored_target_changed; run r3 --no-cache
}

case_caserename() { hdr "case-only rename (Windows): committed, and on disk only"
  newrepo caserename
  echo good > Data.txt
  wf ci.yml <<'EOF'
on: push
jobs:
  t:
    runs-on: @RUNS@
    steps:
      - run: ls; test -f Data.txt
        shell: bash
EOF
  commit; run r1; run ctl
  mv Data.txt tmp.txt; mv tmp.txt data.txt
  echo "on-disk rename status: [$(git status --porcelain)] ignorecase=$(git config core.ignorecase)"
  run disk_only; run disk_only_nocache --no-cache
  git mv -f Data.txt data.txt 2>/dev/null || { git rm -q --cached Data.txt; git add data.txt; }
  git commit -qm "case rename"; echo "committed: $(git ls-files)"; run committed
}

case_filters() { hdr "--job / --workflow filters after a full run"
  newrepo filters
  wf ci.yml <<'EOF'
on: push
jobs:
  a:
    runs-on: @RUNS@
    steps:
      - run: echo a
        shell: bash
  b:
    needs: a
    runs-on: @RUNS@
    steps:
      - run: echo b
        shell: bash
EOF
  commit; run r1; run job_b --job b; run wf_ci --workflow ci.yml
}

for c in "$@"; do ( "case_$c" ); done
