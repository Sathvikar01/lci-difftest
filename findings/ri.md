# RI findings: Linux leg parity of the step process environment

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main is
138b83f2.

Method:
- Area: the process environment of a Linux step (umask, rlimits, nice, signal dispositions, inherited file
  descriptors, stdin/stdout/tty), the shell templates (`bash -e {0}`, `bash --noprofile --norc -eo pipefail {0}`,
  `sh -e {0}`), `$0` and the script file, exit codes of steps killed by signals, background processes that hold
  the step output, exec bits, CRLF shebangs, `env -S`, and the names of the runner variables.
- WSL baseline (the shell that the harness starts lci from): umask 0022, `ulimit -n` 10240 (hard 1048576),
  `ulimit -s` 8192, nice 0, no ignored or blocked signals, fds `0 1 2 3 7` (fd 7 comes from `wsl.exe`).
- No `sudo` cases (WSL has no password for sudo).

- Every fixture also ran in WSL with a 138b83f2 build (`findings/ri_drive.sh`, see Notes; output in
  `out_ri_7.log` and in the findings). The results were the same as on 6a2dd183. For `ri-env1` job `sig`
  the 138b83f2 check is the `failures[]` list of `--json` (it lists only the first legs: 143, 137, 139).

## 1. (Linux) A background process that writes to its step's stdout over 5 s after the step ended gets EPIPE in lci (pipe closed); on GitHub the write succeeds

- OS: Linux (WSL). lci 6a2dd183 and 138b83f2 (5b2d0a9 too, there after 2 s). Windows: #673 (lci kills the
  process after 5 s) is a separate issue.
- Area: #237 (closed) made lci read the output 5 s after the step process exits, as the runner. It did not
  look at what happens to the writer after that bound.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49239267910, job
  https://github.com/sankalphs/lci-difftest/actions/runs/49239267910/job/151481552175): the step ends about
  5 s after its shell exits (the log has `tick 0`..`tick 4`, later ticks are not in the log). The background
  writers keep running: the bash `echo` at 8 s returns 0 (`DIFF::bash=rc=0`), the python loop prints all 10
  ticks and writes its file (`DIFF::py=done`).
- Actual (lci, WSL, 6a2dd183 and 138b83f2): `DIFF::bash=rc=1` (the `echo` gets EPIPE; its error text goes to
  the same closed pipe, so no log shows it), and the python `print` fails the same way, so the loop stops and
  its file is missing (`DIFF::py=none`). The control job
  (writer redirected to /dev/null) matches (`control=rc=0`).
- Longer bound (fixture `ri-min-latepipe2`, run https://github.com/sankalphs/lci-difftest/actions/runs/49240489257,
  job https://github.com/sankalphs/lci-difftest/actions/runs/49240489257/job/151485548597): writes 15 s, 40 s
  and 70 s after the step started (the loop sleeps 15, 25, 30 s), while later steps run, all succeed on GitHub
  (`DIFF::long=w15=0 w25=0 w30=0`); lci: `w15=1 w25=1 w30=1`. The lines are in no GitHub log.
  So the runner keeps the old step's pipe open for the job. In the same fixture, the exit codes of a step that
  leaves `sleep 20 &` and then exits 3 or kills itself with TERM match (3, 143).
- Same in the larger fixture `ri-env1` (job bg, step "bg writer after exit": GitHub `writer_done=tail-done`,
  lci `none`; https://github.com/sankalphs/lci-difftest/actions/runs/49238301516/job/151478405351).
- Impact: a server or watcher started with `cmd &` in one step (no output redirect) and used by later steps.
  It dies on its first log line after the 5 s bound (Python, Node and most loggers exit on EPIPE; SIGPIPE is
  ignored in the step, #115). On GitHub it keeps running (its output is not shown). Later steps then fail in
  lci only (false red), or a check that the server stopped passes in lci only.
- Minimal fixture: `ri-min-latepipe`.
- Minimal workflow:

```yaml
jobs:
  late:
    runs-on: ubuntu-latest
    steps:
      - run: |
          ( set +e; sleep 8; echo "late-bash"; echo "rc=$?" > "$RUNNER_TEMP/ri-bash" ) &
          echo started
      - run: |
          sleep 10
          echo "DIFF::bash=$(cat "$RUNNER_TEMP/ri-bash" 2>/dev/null || echo none)"   # GitHub rc=0, lci rc=1
```

- Likely cause: `internal/executor/local.go:326` `cmd.WaitDelay = waitDelay` (5 s, line 29). `cmd.Stdout` is
  not an `*os.File`, so Go makes a pipe and, when WaitDelay expires, closes its read end
  (`exec.ErrWaitDelay`). The runner stops reading at its bound but keeps the pipe open (writes go into the
  pipe buffer). A fix could keep the read end open and drain (discard) it until the leg ends, or hand the
  step a pipe whose read end lci keeps.
- Severity: medium (false red for background servers that log to stdout; silent on GitHub).
- Duplicates: #237 (closed; output bound, not the writer's fate), #673 (open, Windows: the process is
  killed), #73 (orphans). None covers the Linux EPIPE.

## 2. (Linux) Shell lookup skips a non-executable file of the shell's name earlier on PATH (GITHUB_PATH); GitHub takes it and fails the step: Permission denied

- OS: Linux (WSL). lci 6a2dd183 and 138b83f2 (5b2d0a9 has the same `IsExecutableFile` check).
- The runner's `WhichUtil` takes the first PATH entry where the name exists as a file. It does not check the
  exec bit. It skips a directory and a dangling symlink (both match lci in this fixture). lci's lookup
  (`shell.ResolveBash`, `findInPath` with `isProgram`) also needs `mode & 0111 != 0`, so it goes on to a later
  executable copy.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49239500201, job
  https://github.com/sankalphs/lci-difftest/actions/runs/49239500201/job/151482300097): the four steps fail
  before the shell starts: `##[error]An error occurred trying to start process '/home/runner/work/_temp/ri/a/rish'
  with working directory '...'. Permission denied` (the same for `a/bash`, `a/sh`, `a/python`). Markers
  `o_rish`, `o_bash`, `o_sh`, `o_py` = `failure`.
- Actual (lci): all four steps pass. `shell: rish {0}` runs the later executable `b/rish` (`ran_rish=b`);
  `shell: bash` runs `/usr/bin/bash`, `shell: sh` dash, `shell: python` the system python.
- Matching cases: a directory of the same name first (`rishd`) and a dangling symlink first (`rishl`) are
  skipped on both sides.
- When it happens: a GITHUB_PATH dir that holds tools without the exec bit, for example files from
  `actions/download-artifact` (artifacts do not keep modes), a zip without modes, or files from a Windows
  checkout. A step then fails on GitHub and passes in lci (false green). By the source, the default shell
  (`bash -e {0}`) uses the same lookup (not run).
- Minimal fixture: `ri-which`.
- Minimal workflow:

```yaml
jobs:
  lookup:
    runs-on: ubuntu-latest
    steps:
      - run: |
          t="$RUNNER_TEMP/ri"; mkdir -p "$t/a"
          printf '#!/bin/sh\necho fake\n' > "$t/a/bash"; chmod 644 "$t/a/bash"
          echo "$t/a" >> "$GITHUB_PATH"
      - shell: bash          # GitHub: start error "Permission denied" (a/bash); lci: /usr/bin/bash runs
        run: echo "BASH=$BASH"
```

- Likely cause: `internal/shell/bash.go:271` `IsExecutableFile` (`fi.Mode()&0o111 != 0`), used through
  `shell.IsProgram` by `findInPath` (`internal/executor/local.go:578`, `:728`) and by `lookBash`
  (`shell.ResolveBash`). The runner's rule for Linux would be: the first regular file (or a symlink to one).
- Severity: low (false green; needs a non-executable file of the shell's name earlier on PATH).
- Duplicates: none for Linux. Related: #731 (open, Windows: the runner takes the first file of a dir, not the
  PATHEXT order), #330, #568 (other GITHUB_PATH entries the runner treats differently in the lookup).

## 3. (Linux) After a step timeout, lci kills every process the step left (background, waited children); on GitHub they live on into the next steps

- OS: Linux (WSL). lci 6a2dd183 and 138b83f2. 5b2d0a9 had the same kill (there at once, #215). Only a step
  `timeout-minutes` was run; a cancel, a job timeout and Windows were not.
- The runner at a step timeout sends SIGINT to the step process, after 7.5 s SIGTERM, after 2.5 s more it kills
  the tree, and it stops at the first point where the step process has exited. lci does the same signals
  (ADR 0140, ADR 0163), but after the step process exits it always kills "what is left of the tree".
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49240964812): the step `sleep 301
  >/dev/null 2>&1 &` then `sleep 201 ... & wait $!` (case `waitint`, job
  https://github.com/sankalphs/lci-difftest/actions/runs/49240964812/job/151487103351) or a foreground
  `sleep 202` (case `fgsleep`, job https://github.com/sankalphs/lci-difftest/actions/runs/49240964812/job/151487102885)
  times out after 1 minute (`##[error]The action 'step that times out' has timed out after 1 minutes.`). In
  the next `if: always()` step both background processes are still alive: `bg_alive=y`, `waited_alive=y`. The
  shell itself is gone (`sh_alive=n`).
- Actual (lci, 6a2dd183 and 138b83f2): the same timeout message and outcome, then `bg_alive=n`,
  `waited_alive=n`.
- Impact (step timeout): a server or recorder started in a step that times out (`continue-on-error: true`, or a later
  `if: always()` / `failure()` step that reads its state, dumps its log or stops it cleanly) is gone in lci. A
  cleanup step that expects the process (for example `kill $(cat pidfile)` under `set -e`, or a log upload of
  a still running process) behaves differently. The rest of the leg sees fewer processes than on GitHub.
- Minimal fixture: `ri-tmokill`.
- Minimal workflow:

```yaml
jobs:
  tmo:
    runs-on: ubuntu-latest
    steps:
      - id: s
        timeout-minutes: 1
        continue-on-error: true
        run: |
          sleep 301 >/dev/null 2>&1 &
          echo $! > "$RUNNER_TEMP/bgpid"
          sleep 202
      - if: always()
        run: |
          kill -0 "$(cat "$RUNNER_TEMP/bgpid")" && echo "DIFF::bg_alive=y" || echo "DIFF::bg_alive=n"   # GitHub y, lci n
```

- Likely cause: `internal/executor/local.go:352-358` (`if ctx.Err() != nil { _ = tree.Kill() ... }`) kills the
  process group after the step process exited from SIGINT/SIGTERM. `stop` (`local.go:384`) already returns
  without `tree.Kill()` when the process exits in a grace period, as the runner does. Without the extra kill,
  the tree would stay until `Close` (orphan cleanup by `RUNNER_TRACKING_ID`, as the runner's "Complete job").
  ADR 0140 says "What is left of the tree is then killed" and calls it the runner's rule; this run shows the
  runner does not do it on Linux. The comment at that line cites Sathvikar01/lci#498 (closed: a cancel race in
  `start()` and a Job Object handle held until `Close`); that issue is about freeing the tree, not about
  killing processes that the runner keeps.
- Severity: low-medium (only after a step timeout; cleanup steps and later steps differ).
- Duplicates: none. Related: #215 (closed: signals before the kill), #673 (open, Windows: background process
  killed 5 s after a normal step end), #539 (closed, --isolate checkout git children at a job timeout).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| ri-env1 (probe, sig, bg; runs 49238301472, 49238301427, 49238301516) | MATCH (only a bash control step) | 5 diffs: `writer_done` (late writer EPIPE), `fds`/`shfds`/`pyfds`, `ghnames`, `ulimit_s` (ruled out / known, see below) |
| ri-min-latepipe (run 49239267910) | skip (ubuntu only) | 2 diffs: `bash`, `py` (late writer EPIPE) |
| ri-which (run 49239500201) | skip | 9 diffs (non-executable shell file on PATH) |
| ri-sig2 (run 49239507651) | skip | MATCH |
| ri-pctpath (run 49240065137) | skip | MATCH |
| ri-min-latepipe2 (run 49240489257) | skip | 1 diff: `long` (late writer EPIPE) |
| ri-tmokill (run 49240964812) | skip | 3 diffs: `bg_alive` x2, `waited_alive` (processes killed after a step timeout) |
| ri-symws (run 49240075989) | skip | 2 diffs (`hash_nonempty`, `toplevel_eq_ws`: the fixture has no checkout step, lci's shared workspace has the files; ADR 0040, ruled out). From a symlinked cwd: see #380 comment |

## Comment candidates

- **#380** (checked on main 6a2dd183): also on 138b83f2. The fix (76abc285, hashFiles walks a linked workspace root)
  makes `hashFiles` work when lci is started from a path through a symlink, but `GITHUB_WORKSPACE` and
  `github.workspace` stay the logical (symlinked) path. In such a run, `$(cd "$GITHUB_WORKSPACE" && pwd -P)`,
  `pwd -P`, python `os.getcwd()` and `git rev-parse --show-toplevel` all differ from `GITHUB_WORKSPACE`. On
  GitHub they are equal (fixture `ri-symws`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49240075989: `ws_phys=y`, `pwdP_eq_ws=y`,
  `py_cwd_eq_ws=y`). Repro in WSL: clone `fx/ri-symws` to `/tmp/w`, `ln -s /tmp/w /tmp/lnk`, `cd /tmp/lnk`,
  `lci run --json --no-cache`: `ws_phys=n`, `pwdP_eq_ws=n`, `toplevel_eq_ws=n`, `py_cwd_eq_ws=n` (`pwd_eq_ws=y`,
  `hash_nonempty=y`). Tools that compare `os.getcwd()` or the git top level with `GITHUB_WORKSPACE` (path
  maps of coverage, pytest rootdir, `git` path checks) then see two paths. Resolving the start directory with
  `filepath.EvalSymlinks` (as `git rev-parse --show-toplevel` does, and as the #380 body proposed) would give
  GitHub's view; the fix commit only says that lci "keeps that path as the workspace". Not the same as #700
  (open: `$PWD` text of a `working-directory`), #732 (open, Windows 8.3 names) or #441 (Windows drive case).

## Notes

- Driver for the WSL runs with a given build and the raw (non-marker) lines: `findings/ri_drive.sh <lci> <fixture>
  <prep> <job>[:leg]...`. Run it as a file in WSL (`wsl -d Ubuntu-26.04 bash ri_drive.sh ...`); pass prep code
  that holds `$` from a script file, because `wsl.exe` re-parses its arguments. It clones `fx/<fixture>` into
  `/tmp/ri-scratch`, runs `lci run --json --os-policy strict --no-cache --parallel 1` with a private
  `LCI_STATE_DIR`, then `lci logs <job> --step N --tail 0`.
- WSL `/tmp` was emptied at least twice during the round (before 07:58 and 08:01 UTC; WSL seems to stop when
  idle). No harness run was in progress then; the driver copies nothing into `/tmp` that a later run needs.
- Not tested: file names with a newline in GITHUB_PATH (a line cannot hold one), `sudo` cases (WSL has no
  password for sudo), a step timeout on Windows, a cancel or a job timeout for the third finding.
- Known and still seen (no new comment): the step is a session and process-group leader (#674, `sid=pid`);
  RUNNER_TEMP holds an extra `_github_home` dir (per-leg git config, #676 area); `GITHUB_RETENTION_DAYS`
  unset (comment on #58 already says so on 6a2dd183).
- Host environment that lci passes through by design (ADR 0032, ADR 0162 for TMPDIR): GitHub has
  `TERM=dumb`, `SHLVL=1`, no `OLDPWD`, no `TMPDIR`; lci steps get the host `TERM`, `SHLVL` (+1), `OLDPWD`, and
  a per-leg `TMPDIR`.

- Pass-through control (WSL, 138b83f2, `umask 027; ulimit -n 4096; renice -n 3` before `lci run`): steps get
  umask 0027, `ulimit -n` 4096, nice 3. lci passes the host values on and sets none itself, so GitHub's values
  (0022, 65536, 0) are image settings.
- Do not rerun `fx/ri-env1` job `bg` in the shared WSL: it uses `pgrep`/`pkill -f` patterns (`sleep 31`,
  `late`) that can hit processes of other runs of the same user.

## Checked and matching

- Process: umask 0022, nice 0, SigIgn 0x1000 (only SIGPIPE ignored) for bash, dash and an exec'd child, SigBlk
  0, ulimit -n soft = the host's soft limit (Go's raised limit is not passed on).
- stdio: stdin, stdout, stderr are pipes (stdout and stderr different pipes), stdin empty at EOF, `tty` = "not a
  tty", `[ -t 0 ]`/`[ -t 1 ]` false, `/dev/tty` cannot be opened, python `isatty()` False.
- Shell forms: default `/usr/bin/bash -e <script>` (`$-` = `ehB`, pipefail off), `shell: bash`
  `/usr/bin/bash --noprofile --norc -e -o pipefail <script>` (pipefail on), `shell: sh` `/usr/bin/sh -e`
  (dash, `$-` = `e`); `set -e` in functions under `||` and `if`, command substitution.
- Script file: `$0` absolute, in RUNNER_TEMP, `.sh`/`.py`, mode 644, owned by the step user, `BASH_SOURCE` =
  `$0`, line count as written, the script of an earlier step still exists in a later step.
- cwd: a `cd` and an `export` do not carry into the next step.
- Exit codes of a step killed by a signal: TERM 143, KILL 137, SEGV 139 (also `sh -c 'kill -SEGV $$'` and a
  real segfault, run and `exec`), INT 130, HUP 129, ABRT 134, USR1 138, ALRM 142, RTMIN 162, signal 64 192,
  XFSZ 153; QUIT, PIPE, TSTP, TTIN do not stop the step (the step goes on, exit 0); a TERM trap with `exit 7`;
  `exit 256` = 0, `exit -1` = 255; `kill -STOP $$` ends at the step timeout on both.
- Background processes: a step with `sleep 31 &` (stdout held) ends 3-9 s after its shell, also with only
  stderr held; with all three redirected it ends at once; the process lives on in the next step.
- A step that closes stdout (`exec 1>&-`, then `echo`) fails with exit 1; one that closes stdout and stderr and
  exits 3 fails with 3.
- Files: a committed 100644 script run as `./noexec.sh` = 126; a CRLF shebang (`#!/usr/bin/env bash\r`) = 127;
  `#!/usr/bin/env -S bash -e` runs; a script made in the step without `chmod` = 126.
- Shell lookup through GITHUB_PATH entries with `%NAME%` on Linux (`ri-pctpath`): a set name (`%LANG%`) is
  expanded and an unset one (`%RINOPE%`) stays literal, on both sides; a directory or a dangling symlink of the
  shell's name is skipped on both sides (`ri-which`).
- Runner variable names: same set, except `GITHUB_RETENTION_DAYS` (#58 comment), the actor and id names
  (ADR 0085: only with gh login / `--hosted`), `ImageOS`/`ImageVersion` (ADR 0138: only `--hosted`).

## Ruled out

- `fds`: GitHub steps inherit two extra descriptors from the runner (`142`, `145`); lci steps get only 0-2.
  This is the runner's leak, not a parity rule. lci passes on descriptors that its own parent leaked
  (an `lci` started from a `wsl.exe` shell shows fd 7 in steps), as the runner does.
- `ulimit_s`: GitHub image 16384, WSL 8192 (host limit).
- `ACTIONS_RUNNER_ACTION_ARCHIVE_CACHE`, `ACTIONS_RUNNER_RETURN_JOB_RESULT_FOR_HOSTED`: hosted runner
  internals.
