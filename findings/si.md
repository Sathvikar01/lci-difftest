# SI: lci reuse layers across runs (second `lci run` without `--no-cache`) vs fresh GitHub runs

Build: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (both = main 6a2dd183).
Driver: `findings/si_tool.py` (publish c1, then the c2 overlay, to `fx/si-*`; private `LCI_STATE_DIR` per fixture
and host; runs `c1, c1, c2, c2 --no-cache` with `--parallel 1`, no `--os-policy`). Local screen without GitHub:
`findings/si_screen.sh`. Leg cache recheck: `findings/si_yp.sh` (copy of `yp_cases.sh`).

State dirs: Windows `%TEMP%\si-state\<fixture>-win`, WSL `/var/tmp/si-state/<fixture>-linux`, screens
`%TEMP%\si-state\scr-<fixture>` (si-task, si-task2, si-coe), leg cache recheck `%TEMP%\si-state\yp-win` and
`yp-win-runmeta`. All deleted at the end.

All four findings are in the **task cache** (ADR 0103, `.lci.yml` `task_cache`). Each one gives the same result on
Windows and WSL. In each one, run 4 (`--no-cache`) at c2 equals GitHub at c2, and run 1 at c1 equals GitHub at c1.
The code is the same at 5b2d0a9, so none of them is a regression.

Note on GitHub "cancelled": the fixtures use the default `fail-fast: true`, so on GitHub the failed matrix leg
cancels the other one. For each job below, one leg is `failure` and the other is `cancelled`.

## 1. task_cache: a script named in `defaults.run.shell` (job or workflow level) is not a key file; a changed script reuses the old pass (false green)

- OS: both. lci 6a2dd183 (same code at 5b2d0a9).
- ADR 0103 puts each repository file that a `run` step names as a word in the key. For the step-level `shell:`
  lci does this (`scriptWords(s.Run + " " + s.Shell)`), but it does not read `jobs.<id>.defaults.run.shell` or the
  workflow `defaults.run.shell`. A wrapper script given there is not keyed.
- Fixture `si-task`: c1 `ci/wrap.sh` / `ci/wrap3.sh` print `DIFF::wrap=v1`; c2 changes them to print `v2` and
  `exit 3`. Declared inputs: `[src/b.txt]` (unchanged).
- GitHub c2: job `dshell` (job-level default) windows 151328243661 `failure` (`DIFF::wrap=v2`,
  `Process completed with exit code 3.`), ubuntu 151328243639 `cancelled` (fail-fast), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49191721275. Workflow `wfshell.yml` job `run`
  (workflow-level default) ubuntu 151328243900 `failure` (`DIFF::wrap3=v2`, exit 3), windows 151328243719
  `cancelled`, run https://github.com/sankalphs/lci-difftest/actions/runs/49191721202. GitHub c1 (both pass):
  runs 49191670884 and 49191670933.
- Actual (lci, run 3 at c2, both OSes): `ci.yml/dshell` and `wfshell.yml/run` are `success`, `success:cached`,
  warning `task cache: ci.yml/dshell: hit: reused the pass of run 20261214T012634Z-da53 (2 input files unchanged)`.
  Control job `sshell` (the same kind of script in the step's own `shell:`) misses with
  `miss: 1 input file(s) changed: ci/wrap2.sh` and fails, as on GitHub. Run 4 `--no-cache`: dshell and
  wfshell/run fail with `wrap=v2`, as on GitHub.
- Repro: clone `fx/si-task` at c1 (edb7969795); `lci run --json --parallel 1` (stores); check out c2
  (dcb060284e, only `ci/wrap*.sh` and the lockfile change); `lci run --json --parallel 1` -> `success:cached`;
  `lci run --json --parallel 1 --no-cache` -> failure. Or `python findings/si_tool.py win si-task` /
  `linux si-task`.
- Minimal workflow:

```yaml
# .lci.yml
task_cache:
  - job: ci.yml/dshell
    inputs: [src/b.txt]
# .github/workflows/ci.yml
jobs:
  dshell:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: bash ci/wrap.sh {0}   # ci/wrap.sh: c1 exit 0, c2 exit 3
    steps:
      - uses: actions/checkout@v4
      - run: cat src/b.txt
```

- Likely cause: `internal/cli/taskcache.go:238` (`runInputs`) scans `s.Run + " " + s.Shell` only; when `s.Shell`
  is empty the effective shell comes from `j.Defaults.Shell` or `w.Defaults.Shell`, which are not scanned.
- Severity: medium (false green; `lci push` posts green for a commit that fails on GitHub).
- Duplicates: none. Related closed #563 (a `cd sub && bash ./check.sh` script path was not keyed).

## 2. task_cache: the setup-* `cache-dependency-path` file is not a key file; deleting the lockfile reuses the pass, GitHub fails in setup-node

- OS: both (the job is `windows-latest`; on WSL it runs as a substituted leg). lci 6a2dd183 (same at 5b2d0a9).
- ADR 0103 keys the version files of `setup-*` steps (`node-version-file`, ...), but not the file that
  `cache-dependency-path` names. lci's setup-node shim checks that file (run 4 `--no-cache` fails), so a change
  to it changes the result.
- Why this is not the documented "file that a tool finds by itself" (ADR 0103 "The contract"): the workflow names
  the file in a `setup-*` input, and ADR 0103 makes such files mandatory: "the **mandatory files**, also when a
  `!` input excludes them ...: the version file of each `setup-*` step". The shim (lci's own code) reads the
  file and fails without it, as the action does. Only the named `cache-dependency-path` was tested; the default
  lockfile lookup with `cache: npm` and no path was not tested.
- Fixture `si-task`, job `snode`: `setup-node@v4` with `node-version: 24.16.0`, `cache: npm`,
  `cache-dependency-path: web/package-lock.json`. c2 deletes `web/package-lock.json`.
- GitHub c2: `snode` 151328243589 `failure`,
  `##[error]Some specified paths were not resolved, unable to cache dependencies.` Run
  https://github.com/sankalphs/lci-difftest/actions/runs/49191721275 (c1: 49191670884, success).
- Actual (lci, run 3 at c2, both OSes): `success`, `success:cached`,
  `task cache: ci.yml/snode: hit: reused the pass of run ... (2 input files unchanged)`. Run 4 `--no-cache`: failure,
  as on GitHub.
- Repro: as finding 1 (same fixture and commits).
- Minimal workflow:

```yaml
# .lci.yml: task_cache: [{job: ci.yml/snode, inputs: [src/d.txt]}]
  snode:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 24.16.0
          cache: npm
          cache-dependency-path: web/package-lock.json   # deleted at c2
      - run: cat src/d.txt
```

- Likely cause: `internal/cli/taskcache.go:142` (`setupInputs`) adds only the version-file inputs; it could also
  add the `cache-dependency-path` patterns of setup-node, setup-python, setup-go and setup-java (and maybe the
  default lockfiles that a `cache:` input makes the action look for; not tested).
- Severity: low-medium (false green; the user can declare the lockfile, but the workflow names the file and
  ADR 0103 already treats setup-* file inputs as mandatory).
- Duplicates: none. Related closed #151, #290 (setup-node cache lockfile lookup, not the task cache).

## 3. task_cache: `job.workflow_sha` and `toJSON(job)` are not guarded; a declared job replays the old commit SHA as its output (a needing job that checks it fails)

- OS: both. lci 6a2dd183 (same at 5b2d0a9).
- ADR 0103 turns the task cache off for a job that reads `github.sha`, `github.workflow_sha` or the whole `github`
  context (#191). The `job` context also names the commit: `job.workflow_sha` (lci: `g.SHA`,
  `internal/runner/env.go` `jobWorkflow`), and `toJSON(job)` has it. Neither is guarded, so the pass and its
  outputs from c1 are replayed at c2.
- Fixture `si-task`: job `wsha` has output `s: ${{ job.workflow_sha }}` and declared input `[src/a.txt]`; job
  `wsha_check` (needs wsha, not declared) prints `DIFF::wsha_is_head=${{ needs.wsha.outputs.s == github.sha }}`
  and fails when it is false. `wjob` / `wjob_check` do the same with `toJSON(job)` and
  `fromJSON(...).workflow_sha`. c2 changes only files that these jobs do not read.
- GitHub c2: `wsha_check` ubuntu 151328310244, windows 151328310258, `wjob_check` ubuntu 151328298475, windows
  151328298520: all `success`, `DIFF::wsha_is_head=true`, `DIFF::wjob_is_head=true`. Run
  https://github.com/sankalphs/lci-difftest/actions/runs/49191721275.
- Actual (lci, run 3 at c2, both OSes): `wsha` and `wjob` are `success:cached`
  (`task cache: ci.yml/wsha: hit: reused the pass of run ...`); `wsha_check` and `wjob_check` print
  `wsha_is_head=false` / `wjob_is_head=false` and fail (false red). Run 4 `--no-cache`: both `true`, success.
  A job that uses the output to tag, stamp or compare would get the old commit silently (false green or wrong data).
- Repro: as finding 1 (same fixture and commits).
- Minimal workflow:

```yaml
# .lci.yml: task_cache: [{job: ci.yml/wsha, inputs: [src/a.txt]}]
  wsha:
    runs-on: ubuntu-latest
    outputs:
      s: ${{ job.workflow_sha }}
    steps:
      - run: cat src/a.txt
  wsha_check:
    needs: wsha
    runs-on: ubuntu-latest
    steps:
      - run: test "${{ needs.wsha.outputs.s == github.sha }}" = true
```

- Likely cause: `internal/runner/taskcache.go:76` (`taskExprRE`) lists only `github.*` names; it lacks
  `job.workflow_sha` (and `job.check_run_id`, which changes per run). `readsWholeGithub`
  (`internal/runner/cache.go:378`, called at `internal/runner/taskcache.go:125` and `:135`) checks only the
  `github` context, not `toJSON(job)` / `format('{0}', job)`.
- Severity: low-medium (rare read; stale output crosses commits).
- Duplicates: none open. Same class as closed #191 (commit read through `toJSON(github)` and the checkout
  output); if the orchestrator prefers, this can be a comment on #191 (see "Comment candidates").

## 4. task_cache: the step or job `working-directory` is not checked; after the folder is removed, the job reuses its pass, GitHub cannot start the step

- OS: both. lci 6a2dd183 (same at 5b2d0a9).
- ADR 0103 resolves run-step words relative to the step's working directory, but the directory itself is not in
  the key. When it holds no key file, removing it does not change the key.
- Why this is not a documented gap: the job reads no undeclared file. The working directory is a field of the
  workflow (keyed as a whole file) that needs a tree entry; the runner fails before the script starts. ADR
  0103 "The contract" names files that scripts or tools read, not the directories the runner starts in.
- Fixture `si-task2`: job `wdir` (`defaults.run.working-directory: sub`) and job `wdir2` (step
  `working-directory: sub2`) run `cat ../src/e.txt`, declared input `[src/e.txt]`. c2 removes `sub/` and `sub2/`
  (each held only `keep.txt`). Control `wdir3` runs `bash ./check.sh` in `sub3/`; c2 removes `sub3/`.
- GitHub c2 (run https://github.com/sankalphs/lci-difftest/actions/runs/49191903124): `wdir` ubuntu 151328841076
  `failure`: `An error occurred trying to start process '/usr/bin/bash' with working directory
  '.../lci-difftest/sub'. No such file or directory`; `wdir2` ubuntu 151328841298 `failure` (same, `sub2`);
  windows legs `cancelled` (fail-fast). c1 run 49191853790: success.
- Actual (lci, run 3 at c2, both OSes): `wdir` and `wdir2` `success`, `success:cached`,
  `task cache: ci.yml/wdir: hit: reused the pass of run 20261214T012817Z-08ca (2 input files unchanged)`. Control
  `wdir3` misses (`1 input file(s) changed: sub3/check.sh (removed)`) and fails, as on GitHub. Run 4
  `--no-cache`: all three fail, as on GitHub.
- Repro: clone `fx/si-task2` at c1 (93162aad0e); `lci run --json --parallel 1`; check out c2 (b100150c28);
  `lci run --json --parallel 1` -> cached success; `--no-cache` -> failure.
- Minimal workflow:

```yaml
# .lci.yml: task_cache: [{job: ci.yml/wdir, inputs: [src/e.txt]}]
  wdir:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: sub        # sub/ removed at c2
    steps:
      - uses: actions/checkout@v4
      - run: cat ../src/e.txt
```

- Likely cause: `internal/cli/taskcache.go:383` (`stepDirs`) gives the directories only to resolve words; the
  key has no entry for "directory exists" (for example the tree entry or `<none>` of each working directory).
- Severity: low (false green, but a removed working directory is a rare change).
- Duplicates: none. Related closed #563.

## Fixtures

| Fixture | Branch | c1 / c2 | GitHub runs c1 / c2 | Purpose |
|---|---|---|---|---|
| `fixtures/si-task` | `fx/si-task` | edb7969795 / dcb060284e | 49191670884, 49191670933 / 49191721275, 49191721202 | findings 1, 2, 3 (+ controls `plain`, `sshell`) |
| `fixtures/si-task2` | `fx/si-task2` | 93162aad0e / b100150c28 | 49191853790 / 49191903124 | finding 4 (+ control `wdir3`) |
| `fixtures/si-coe` | not published | local screen only | - | continue-on-error and duplicate legs (Notes) |

Each fixture has `c1/` (full tree) and `c2/` (overlay; `_delete.txt` lists removed paths). Logs:
`findings/out_si_1.log` (si-task report), `findings/out_si_2.log` (si-task2 report), `findings/out_si_3.log`
(leg cache recheck, Windows), `findings/out_si_4.log` (si-coe screen).

## Comment candidates

- **#191** (checked on main 6a2dd183): the task cache guard still misses the `job` context. A declared job with
  output `${{ job.workflow_sha }}` (or `${{ toJSON(job) }}`) hits at the next commit and replays the old commit
  SHA; a needing job that compares it with `github.sha` fails locally and passes on GitHub. `taskExprRE`
  (`internal/runner/taskcache.go:76`) has `github.workflow_sha` but not `job.workflow_sha`, and
  `readsWholeGithub` checks only `github`. Evidence: lci-difftest `fx/si-task`, GitHub run 49191721275 (jobs
  `wsha_check`, `wjob_check` success, `*_is_head=true`); lci both OSes `*_is_head=false`. (Reported as finding 3;
  use one or the other.)

## Notes

- GitHub job logs need `gh api --allow-escape-sequences .../jobs/<id>/logs`; without the flag `gh` refuses
  the response, and the first `si_tool.py gh` pass saved empty logs. Fixed in the driver, data fetched again.
- `job.check_run_id` (lci: a hash of run id, job and leg) is not in the leg or task key either. A cached leg
  replays the old id; on GitHub it is new per run. Not observable as a pass/fail difference, so not reported.
- On WSL, the `windows-latest`-only job `snode` runs as a substituted leg; it passed at c1 as on GitHub.
- Deviation from "no downloads": on WSL, `snode` (`node-version: 24.16.0`, default `toolchains: download`) made
  lci download Node 24.16.0 into the shared `~/.cache/lci/toolcache/node/24.16.0` (202 MB, 2026-12-14 01:26 UTC).
  Windows used the host node (v24.16.0), no download. Left in place because other children share the tool cache.
- Doc/code mismatch (low, no result change seen): ADR 0037 says "a leg under job `continue-on-error` [is] never
  cached", and the comment of `cachePut` (`internal/runner/cache.go:493`) says the same, but `cachePut` checks
  only `Status == success` and an empty reason. A job with `continue-on-error: true` that passes is stored and
  reused: si-coe r2, `task cache: ci.yml/coe: hit: reused the pass of run ...` (`out_si_4.log`). A failed step
  under continue-on-error has a reason (`failure:continue-on-error`), so that leg is not stored. The reused pass
  is valid for its key, so this gives no other result than GitHub; only the ADR text is wrong.

## Checked and matching

Task cache (both OSes, si-task / si-task2 / local screens):

| Input changed | Result |
|---|---|
| script named in the step-level `shell:` (`sshell`) | miss (`ci/wrap2.sh`), fails as on GitHub |
| script in the working directory named by a run word (`wdir3`, `sub3/check.sh` removed) | miss, fails |
| tree change outside the declared inputs, job reads only inputs (`plain`) | hit, passes as on GitHub |
| same commit again (run 2) | every declared job hits; result equals run 1 |
| needed job reused (run 2: `wsha`, `wjob` cached at the same commit) | `wsha_check`, `wjob_check` get the replayed output and pass (same commit, so correct) |
| `--no-cache` | every declared job runs; result equals GitHub |
| file outside the workspace, host env var, setup-* version request (from code and ADR 0103, not run) | env vars that a `run` script names are HMAC keys (ADR 0103 line 57); a setup-* range turns the task cache off under `toolchains: download` (line 64); files outside the repository are the documented contract gap (line 85) |

Leg cache recheck on main (Windows only, `findings/si_yp.sh` = YP's cases with `--parallel 1`, state
`%TEMP%\si-state\yp-win`; `findings/out_si_3.log`). Same results as YP on 5b2d0a9 (no regression):

| Input changed | Result on main |
|---|---|
| `.lci.yml` (ignored) `env`, `vars`, `remote_actions`, `skip_jobs` | miss, fails / `skip:config` (no stale pass) |
| secret value, `--inputs`, branch name, `origin` URL | miss, fails |
| remote action `@main` moved; local composite and pinned composite with an inner `@main`; remote reusable workflow `@main` (fake server) | miss / never stored, fails |
| remote action lightweight tag and annotated tag moved (fake server) | miss, fails |
| committed: hashFiles target, `.gitattributes`, local `action.yml`, callee, `+x` mode, empty commit, amended message, rename, submodule added / pointer | miss every time |
| assume-unchanged / skip-worktree edits; untracked file at start | `cache.off: dirty-tree` |
| file made by a step | nothing stored, warning `the run changed the working tree; no leg was cached` |
| actions/cache leg | never stored |
| case-only rename on disk (Windows) | cached; `--no-cache` passes too (as windows-latest) |
| `--job` filter after a full run | cached (same key) |
| leg that failed in run 1, same commit again (`case_tracked` `sub_added` then `sub_ctl`: `t` fails) | `t` runs again and fails; only the passed legs are cached |
| duplicate legs (`reuse: [duplicate-legs]`, matrix value not read) | leg 2 `success:duplicate`; `--no-cache` runs both (`out_si_4.log`) |
| two jobs with the same steps (`same1`, `same2`, si-coe) | both run in every run; each prints its own `$GITHUB_JOB` (`out_si_4.log`) |

The remote ref checks used YP's fake server (local bare repos through `LCI_ACTIONS_URL`), not a real `fx/si-*`
branch of lci-difftest as the action. GitHub always resolves the ref fresh, so a miss is the expected result.

Not compared on main: `case_ignwf` (an ignored callee workflow is now `config.workflow_invalid ... workflow was
not found`: lci plans from git, as GitHub; YP finding 1 area) and the `--event-file` part of `case_flags`
(`usage.no_merge_commit`: a pull_request payload now needs a merge commit; the fixture has none).

## Ruled out

- Documented leg cache limits (ADR 0037 Consequences, re-confirmed by YP on 5b2d0a9, not re-run): host env vars,
  tools on PATH, the time, ignored files read by a leaf job.
- Run number or run id read in a script file or a local composite: ADR 0108, #188.
- Push range or tags read through a script file: ADR 0037.
- Manual edits inside `node_modules` with npm-ci reuse: ADR 0071.
- Task cache: a file that a script opens by itself and that no input names: ADR 0103 "The contract".
- `LCI_PYTHON_VENV` / `LCI_GIT_BASH_LAUNCHER` not in the leg key: lci's own settings, low, not run.
