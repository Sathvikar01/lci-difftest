# SM findings: Linux host specifics on current main

lci: WSL `~/.local/bin/lci` = `0.0.0-dev+6a2dd183` (main 6a2dd183), Windows `0.0.0-dev+abdb238b` (same tree).
The D:\Coding\lci checkout is at 138b83f2, 51 commits after 6a2dd183 (it holds later fixes, for example
a62551bd for #624 and ADR 0163). Source references below are read with `git show 6a2dd183:<path>`; the
5b2d0a9 comparison uses `git show 5b2d0a9:<path>`.

Method:
- Area: bash and sh wrappers and custom shell forms, signals and job control, process groups, stdio,
  umask and file modes, checkout exec bits and symlinks, locale, ulimit, user and env vars, PATH order
  and shell lookup, RUNNER_TEMP cleanup. No downloads.
- Fixtures print `DIFF::` markers. Most jobs are `ubuntu-latest` only (the Windows lci leg skips them as
  `skip:os-mismatch`); `sm-probe1` has one `windows-latest` bash control job, `sm-min-rtclean` has both OSes.
  Host values (ulimit, sudo, locale) are `INFO` lines, compared by hand.
- Each fixture was dry-run in WSL before publish (`git init` of a copy in /var/tmp/sm-dry, `lci run --json
  --parallel 1`). Scripts: `findings/sm_dry.sh <fixture> [lci args]` (copy, init, run; WSL) and `findings/sm_marks.sh <fixture>`
  (markers from the run logs). They read the fixture from /mnt/d/Coding/lci-difftest.
- Harness logs: `findings/out_sm_1.log` (sm-probe1), `out_sm_2.log` (sm-proc), `out_sm_3.log` (sm-min-setsid,
  sm-min-oom, sm-rtclean), `out_sm_4.log` (sm-misc), `out_sm_5.log` (sm-min-rtclean).

## 1. Linux: each step is a process-group and session leader (GitHub: in the runner's group), so `exec setsid ...` or `shell: setsid ...` passes in lci (false green)

- OS: linux. lci 6a2dd183. Not a regression (by source reading, not run): 5b2d0a9 started each step with
  `Setpgid` (process-group leader, `internal/proctree/proctree_unix.go:18` of 5b2d0a9), and `setsid` forks
  for a group leader too. Main adds
  `Setsid` (commit 28d687ba, the #208 fix), so the step is now also a session leader.
- GitHub (sm-min-setsid, run https://github.com/sankalphs/lci-difftest/actions/runs/49201650663, job
  151360382584): `step_is_group_leader=n` (the step shell's pgid is not its pid). `exec setsid sh -c 'exit 5'`
  fails with exit code 5. `shell: setsid bash -e {0}` with `exit 4` fails with exit code 4. Both outcomes are
  `failure`. In sm-probe1 (run 49200986639) GitHub also gives `sid_self=n`, `ps` stat `S`, and
  `kill -0 -- -$$` fails (no group with the step's pid).
- Actual (lci, WSL): `step_is_group_leader=y`, `sid_self=y`, stat `Ss`, `kill -0 -- -$$` succeeds. Both setsid
  steps are `success` with no exit code. util-linux `setsid` forks when its caller is a process-group leader:
  the parent exits 0 at once, and the command runs on in the background. In sm-proc (run 49201381897) the
  backgrounded command still printed its marker (`es_out=done`), but its exit code is lost.
- Other effects of the group (not tested on GitHub): `kill -- -$$` or `kill 0` in a step signals only the step
  tree in lci; on GitHub `kill -- -$$` has no target group.
- Minimal fixture: `sm-min-setsid`.
- Repro: `python harness/difftest.py all sm-min-setsid` (or `lci run --json` in a WSL clone of
  `fx/sm-min-setsid`).
- Minimal workflow:

```yaml
    runs-on: ubuntu-latest
    steps:
      - id: es
        continue-on-error: true
        run: exec setsid sh -c 'exit 5'     # GitHub: failure (5); lci: success
      - id: ss
        continue-on-error: true
        shell: setsid bash -e {0}
        run: exit 4                          # GitHub: failure (4); lci: success
      - run: |
          echo "DIFF::es=${{ steps.es.outcome }}"
          echo "DIFF::ss=${{ steps.ss.outcome }}"
```

- Likely cause: `internal/executor/proc_unix.go:26` (`cmd.SysProcAttr.Setpgid, cmd.SysProcAttr.Setsid = false,
  true`) and `internal/proctree/proctree_unix.go:18` (`Setpgid = true`). lci needs the group to kill the step
  tree: the group is a documented mechanism (ADR 0030, 0115, 0140), but this effect is not documented. The runner
  makes no group: `ProcessInvoker.cs` (actions/runner) starts the step with .NET `Process`, and the orphan
  cleanup at job end finds processes by `RUNNER_TRACKING_ID` (`JobExtension.cs`).
- Severity: low-medium. The false green needs `setsid` as the step program, or `exec setsid`.
- Duplicates: none. Related closed issues: #73 (setsid orphan outlives the run), #208 (/dev/tty, the reason for
  `Setsid`), #215 (stop signals).

## 2. (low) Linux: step processes get oom_score_adj 0 (inherited from lci); the runner gives every step process 500

- OS: linux. lci 6a2dd183 (5b2d0a9 has no oom_score_adj code either).
- GitHub (sm-min-oom, run https://github.com/sankalphs/lci-difftest/actions/runs/49201657771, job
  151360405120): `step_oom_score_adj=500`, `child_oom_score_adj=500`. sm-probe1 job `sig` also gives `oom=500`.
- Actual (lci, WSL): `0` and `0`, the same value as lci itself.
- Impact: under memory pressure, the Linux OOM killer prefers the step processes on GitHub. In lci a step has
  the same score as lci and the other host processes. A memory-hungry leg (for example `go test -race` in
  3 legs, see AGENTS.md) can then cause the kill of lci or of another host process, not of the step.
- Minimal fixture: `sm-min-oom`.

```yaml
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::step_oom_score_adj=$(cat /proc/$$/oom_score_adj)"   # GitHub 500, lci 0
```

- Repro: `python harness/difftest.py all sm-min-oom`.
- Likely cause: `internal/executor/local.go` `Run` (no write of `/proc/<pid>/oom_score_adj` after the start).
  The runner's `ProcessInvoker.DecreaseProcessPriority` (actions/runner `src/Runner.Sdk/ProcessInvoker.cs`,
  `#if OS_LINUX`) writes 500 for the child, or the value of `PIPELINE_JOB_OOMSCOREADJ` from the step env.
- Severity: low.
- Duplicates: none (no issue or ADR names oom_score_adj).

## 3. (main only) A step that empties RUNNER_TEMP deletes lci's per-leg global git config: a later `git config --global` fails "could not lock config file" (false red, both OSes)

- OS: both (Linux and Windows Git bash). lci 6a2dd183 (WSL) and abdb238b (Windows).
- Since d25a68fb (the #209 fix, ADR 0139), each leg has `GIT_CONFIG_GLOBAL=RUNNER_TEMP/_github_home/.gitconfig`.
  lci writes the file once per leg (`lr.gitConfig`) and sets the variable for every later step. On GitHub
  `_github_home` is only for container jobs, so `ls $RUNNER_TEMP` in sm-probe1 also differs
  (`UUID.sh,_github_workflow,_runner_file_commands,` vs lci `UUID.sh,_github_home,_github_workflow,
  _runner_file_commands,`).
- GitHub (sm-rtclean, run https://github.com/sankalphs/lci-difftest/actions/runs/49201664068, job
  151360425537): after `rm -rf "$RUNNER_TEMP"/*`, `git config --global sm.k after` succeeds (`gc=success`,
  `gc_read=after`). File commands still work after the clean on both (`o=ok`).
- Actual (lci, WSL): the step fails with exit code 255, `error: could not lock config file
  /tmp/lci-<n>/_github_home/.gitconfig: No such file or directory`; `gc=failure`, `gc_read=none`. The
  include of the user's global files is also gone for the rest of the job. Windows lci (abdb238b, Git bash):
  `error: could not lock config file %TEMP%\lci-<n>\_github_home\.gitconfig: No such file or directory`, exit 255.
  No user config changed: `git config --global --get sm.k` is unset on Windows and in WSL after the runs (the
  lci steps also skip the write when `GIT_CONFIG_GLOBAL` is unset).
- sm-min-rtclean (matrix ubuntu-latest + windows-latest, `shell: bash`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49202032588 (jobs 151361605134 ubuntu, 151361605482
  windows): GitHub `gc=success`, `gc_after=after` on both; lci `gc=failure`, exit code 255 on both OSes.
- 5b2d0a9 had no per-leg file: `git config --global` wrote `~/.gitconfig` (bug #209) and the step passed, as on
  GitHub. So the false red is new on main.
- Minimal fixture: `sm-min-rtclean` (both OSes; `sm-rtclean` is the Linux-only first fixture).
- Repro: `python harness/difftest.py all sm-min-rtclean`.
- Minimal workflow:

```yaml
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - run: rm -rf "$RUNNER_TEMP"/* 2>/dev/null; true
      - id: gc
        continue-on-error: true
        run: git config --global sm.k after   # GitHub passes; lci: could not lock config file (255)
      - run: echo "DIFF::gc=${{ steps.gc.outcome }}"
```

- Likely cause: `internal/runner/gitconfig.go:69-84` (`setGitConfig` writes the file only when
  `lr.gitConfig == ""`; a later step gets the variable for a file that no longer exists). A fix can write the
  file again when it is missing, or keep it outside RUNNER_TEMP.
- Severity: low (needs a step that empties RUNNER_TEMP; then every later `git config --global` fails).
- Duplicates: none (searched sankalphs/lci and Sathvikar01/lci for `GIT_CONFIG_GLOBAL`, `_github_home`,
  `could not lock config`, `global git config`: only #209, #69, Sathvikar01/lci#23). Related closed #209.
  HEAD 138b83f2 still has the same `setGitConfig` (`git diff 6a2dd183 HEAD -- internal/runner/gitconfig.go` is
  empty).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| sm-probe1 | MATCH (wctl) | 21 diffs (triage below) | 49200986639, 49200986918 |
| sm-proc | skipped (ubuntu only) | es, ss, exit codes, to98_alive | 49201381897 |
| sm-min-setsid | skipped | es, ss, step_is_group_leader, exit codes | 49201650663 |
| sm-min-oom | skipped | step/child oom_score_adj | 49201657771 |
| sm-rtclean | skipped | gc, gc_after, gc_read, exit code 255 | 49201664068 |
| sm-min-rtclean | gc, gc_after, exit code 255 | gc, gc_after, exit code 255 | 49202032588 |
| sm-misc | skipped | envpwd_py, steppwd_py (envpwd_bash = clone dir name only) | 49201833185 |

## Comment candidates

- **#329** (checked on main 6a2dd183): an earlier comment (main 4b225af1) already says the "Secondary" part
  (bash `$PWD` = `lnk`) stays. New here: it is the same for `shell: sh` (dash) and `shell: bash {0}`, and the
  `pwd` builtin output also differs. With `working-directory: lnk` (a checked-out symlink to `sub`), GitHub gives `$PWD` and
  `pwd` = `.../sub` for bash, sh and `bash {0}` (the runner passes no PWD; the shell takes the physical cwd).
  lci gives `.../lnk` for all three, because `withPWD` sets `PWD=<dir>` for POSIX shells
  (`internal/executor/local.go:873-887` of 6a2dd183). Python matches (no PWD, cwd `sub`). Fixture
  `sm-probe1`, job `modes`, run https://github.com/sankalphs/lci-difftest/actions/runs/49200986639.

- **#500** (checked on main 6a2dd183): a `PWD` that the workflow sets is still lost for non-POSIX shells. The
  earlier comment (5b2d0a9) saw the step directory; main now gives no `PWD` at all. A `shell: python3 {0}` step
  with `env: PWD: /etc` prints `/etc` on GitHub and `unset` in lci; after `echo PWD=/var/tmp >> $GITHUB_ENV`
  GitHub prints `/var/tmp` and lci prints `unset`. Bash steps match (bash replaces the value with its cwd on both).
  Cause: `withPWD` drops every `PWD=` entry before it checks the shell (`internal/executor/local.go:878-885` of
  6a2dd183). Fixture `sm-misc`, markers `steppwd_py`, `envpwd_py`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49201833185 (job 151360956977).

- **#215** (checked on main 6a2dd183): after a step timeout, GitHub keeps a background child of the step
  alive for the next `if: always()` step; lci kills the whole process group. Step: `timeout-minutes: 1`,
  `sleep 98 >/dev/null 2>&1 & wait`; next step `pgrep -fx 'sleep 98'`: GitHub `to98_alive=y`, lci `n`. The
  runner sends SIGINT and SIGTERM to the step process and then calls `KillProcessTree()`, which off Windows
  kills only that process; lci's own `proc_unix.go` comment says the same, but the timeout path in
  `internal/executor/local.go` `Run` (`_ = tree.Kill()` after `ctx.Err()`, still at HEAD line 356) kills the
  group. ADR 0140 writes "then kills the tree", so this may be intended. INT/TERM traps, `wait` codes 130/143
  and the 7-9 s gap match. Fixture `sm-proc`, job `timeout`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49201381897 (job 151359525858).

## Notes

- Stop grace on 6a2dd183 is 7.5 s after SIGINT and 7.5 s after SIGTERM (runner: 2.5 s after SIGTERM); ADR 0163
  fixes it after the build, not filed.
- `nohup lci run`: the ignored SIGHUP passes to the steps (`SigIgn` 0x1001; GitHub 0x1000). lci started with
  `&` from a script: SIGINT is reset (lci handles it), steps get 0x1000. Host-launch effect, not filed.
- Host values (no lci bug): GitHub `ulimit -n 65536 -s 16384 -c unlimited`, WSL `10240 8192 0`; GitHub
  `TERM=dumb`, `DEBIAN_FRONTEND=noninteractive`, `XDG_CONFIG_HOME`; lci passes the host values (ADR 0032).
  `OLDPWD` is set in lci steps from the shell that started lci (GitHub: empty), also host env.
- #73 (closed) re-checked by hand in WSL (no GitHub run: each GitHub job has its own VM): a step that starts
  `setsid sh -c 'sleep 20; touch ...' &`, a `set -m` background job and a `nohup` job. After `lci run` exits,
  no `sleep 20` is alive and no file is written 25 s later. Still fixed on 6a2dd183. lci adds nothing to
  PATH for a plain run step.
- `--isolate` (local WSL run of a copy of sm-probe1, no GitHub run needed): the `modes`, `tmp1`, `tmp2` markers
  match GitHub except the known items above (RUNNER_TEMP 0700, `_github_home`, TMPDIR, PWD through `lnk`).
- Host umask (local WSL check, `(umask 077; lci run)`): steps get umask 0077 and new files 600 (GitHub 0022,
  644). ADR 0083 gives umask 022 only under `--hosted`, so this is documented. With `--isolate` the checked-out
  files are 644/755 and the workspace 755 (ADR 0082 holds).
- Not tested: `/tmp` between jobs (#429 area), PATH order with the tool cache and setup-* actions (no
  downloads), job cancel, `groups` membership (host), `bash -i`.
- `TMPDIR` is set in lci (per-leg OS temp dir, ADR 0030 / #429), unset on GitHub: design.
- RUNNER_TEMP is 0700 on 6a2dd183: #624, fixed by a62551bd after the build.
- GitHub has extra open fds in the step shell (142, 145); lci has 0,1,2,3,255. Not filed (runner internals).

## Checked and matching

- Shell argv and flags: default (`bash -e {0}`), `bash` (`--noprofile --norc -e -o pipefail`), `sh` (dash,
  `-e`), `bash {0}`, `bash -l {0}` (login), `/bin/bash -e {0}`, `env bash {0}`, `bash -c ". {0}"`; script in
  RUNNER_TEMP, `.sh` only for the names bash/sh (a path or `env` gives no extension), mode 644, bytes as
  written (no trailing newline for a quoted scalar, `>-` folded, heredoc end without newline).
- `sh -c {0}` fails (script not executable), `shell: '{0}'` with a shebang fails: same outcome.
- `set +e` first, `cd` in one step (next step back in the workspace), `exec bash -c`, `exec sh -c 'exit 7'`.
- Signals: SigIgn 0x1000 (SIGPIPE ignored, #115 fixed), SigBlk 0, `yes | head -1` PIPESTATUS `1 0`, INT trap
  via `kill -INT $$`, `bash -c 'kill -TERM $$'` = 143, `wait` of a background job, EXIT trap output with exit 0
  and exit 3, /dev/tty fails ENXIO at once (rc 2, #208 fixed).
- stdio: stdin is a fifo at EOF, not a TTY; `read` rc 1; `cat` ends at once; stdout/stderr are separate fifos.
- A background process of a step lives on for the next step; a file it writes later is seen.
- Modes: umask 0022, new file 644 / dir 755 in RUNNER_TEMP and the workspace, file-command files and the event
  file 644, /tmp 1777, tracked files 644/755, dirs 755, symlinks (dir, file, dangling) kept, `core.symlinks`
  unset, `core.filemode` true.
- Locale C.UTF-8, `wc -m` of é = 1, bytes 2, `${#v}` = 1, `sort` order; uid not 0, `$USER`/`$LOGNAME` = `id -un`,
  `$SHELL` /bin/bash, `CI=true`, `$PWD` = workspace, HOME = passwd home.
- PATH: GITHUB_PATH newest first; a fake `bash` (and `sh`) in GITHUB_PATH is used for later `shell: bash`,
  default and `shell: sh` steps on both; `command -v` finds GITHUB_PATH tools.
- RUNNER_TEMP: a file stays for later steps of the job and is gone in the next job. Old step scripts stay
  in RUNNER_TEMP for the job (6 `.sh` files at step 9 on both).
- sm-misc: `{0}` twice in a custom shell (both replaced); step `env: PATH: /nonexistent` with `shell: bash` /
  `shell: sh` (the shell is still found, `$BASH=/usr/bin/bash`); `umask 077` does not carry to the next step;
  `OLDPWD` from GITHUB_ENV reaches bash and python; `kill -9 $$` = 137, `kill -HUP $$` = 129; `kill -PIPE $$`
  is ignored (the step goes on).

## Ruled out

- `absbash.sext` / `envbash.sext` markers: both sides have no extension; the diff is only the unnormalised path.
