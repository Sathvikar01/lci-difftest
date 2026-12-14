# RE findings: leg cache correctness on main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main is
138b83f2; `git log 6a2dd183..138b83f2` changes no leg-cache code (`internal/runner/cache.go`, `internal/cli/cache.go`,
`internal/cli/record.go`, `internal/git` only `eaec43f9` commit-message trim). A 138b83f2 build was used only for the
lci-version case (a miss, as expected).
Regression check: 5b2d0a9 already has `dirDigest`/`filesKept` (`1e0e4a14`, Sathvikar01/lci#427, 2026-11-28), the same
`jobReads` texts (no `Defaults`), and `hiddenChanges` without a mode check, so the first four findings and the
`remote_actions` finding are not regressions (`cacheInputs` in `internal/cli/cache.go` has no `remote_actions`
field on 5b2d0a9 or on main). Only the `--failed` kept-leg finding is main only (f73eeb3b).

Method:
- Oracle: a fresh run (`--no-cache`) on the same state. A cached result is wrong when the fresh run gives another
  result. GitHub is the oracle only for `--rerun` (attempt 2 of the GitHub run, `gh run rerun`).
- Driver: `python findings/re_tool.py clone <fixture> <dir>`, `run <dir> <tag> [lci args]` (prints one line per
  leg: `R` ran / `C` cached, status, reason, `cache.off`, `cache.stored`), all runs `lci run --json --parallel 1`.
  Scratch clones in `%TEMP%\re-scratch`. Logs: `findings/out_re_1.log` (Windows), `findings/out_re_2.log` (WSL).
- Prior round YP (findings/yp.md, on 5b2d0a9) checked most input changes; this round re-checks the new main
  mechanisms: needed-job file stamps with directory digests (ADR 0037 Sathvikar01/lci#69, Sathvikar01/lci#100, Sathvikar01/lci#104, Sathvikar01/lci#427, Sathvikar01/lci#805),
  the run-meta scan (ADR 0108, #188, Sathvikar01/lci#804), the tags scan (#187), the clean check with hidden index
  flags (#221), the work-tree size digest (#193).

## 1. Leg cache: a needed job runs again (its ignored files changed), but the job that needs it keeps its cached pass, although it reads the new files (false green)

- Minimal fixture: `re-min-needrun`.
- OS: both (Windows abdb238b and WSL 6a2dd183 give the same result).
- ADR 0037 "Files for later jobs": a needed job is a cache hit only when the ignored paths of the workspace kept
  their size and time (directories: a digest). Else it runs again. The job that needs it does not: its key holds
  only the result and outputs of its needs, and these are the same. No rule makes a dependent run when its needed
  job ran (the task cache of ADR 0103 has one: "a needed job that ran forces a run").
- So when the producer runs again because an ignored input changed and writes new ignored files (the build output),
  the consumer reuses the pass it got with the old files.
- Repro (minimal fixture `re-min-needrun`, branch `fx/re-min-needrun`):

```sh
git clone -b fx/re-min-needrun https://github.com/sankalphs/lci-difftest.git n1 && cd n1
echo release > cfg.local            # ignored local config, read by the build job
lci run --json --parallel 1         # build ran, test ran: success
lci run --json --parallel 1         # build cached, test cached
echo debug > cfg.local
lci run --json --parallel 1         # build RAN (stamp of cfg.local changed), dist/mode.txt is now "debug";
                                    # test: success:cached  <- false green
lci run --json --parallel 1 --no-cache   # test: failure (dist/mode.txt = debug)
```

- Actual: run 3 `build=R:success test=C:success/success:cached`, exit 0. `--no-cache`: `test=R:failure`, exit 1.
- Expected: when a needed leg runs again (not a hit), the legs that need it run again too (as the task cache
  does), or their key holds the stamps of the files they read.
- Minimal workflow:

```yaml
jobs:
  build:
    steps:
      - uses: actions/checkout@v4
      - run: |
          mkdir -p dist; mode=release
          if [ -f cfg.local ]; then mode=$(cat cfg.local); fi
          echo "$mode" > dist/mode.txt
  test:
    needs: build
    steps:
      - uses: actions/checkout@v4
      - run: test "$(cat dist/mode.txt)" = release
# .gitignore: dist/ and cfg.local
```

- The same false green in the bigger fixture `re-cache1` (jobs build/test), where the producer ran again only
  because another job (`upl`, an artifact uploader that runs every time) rewrote an unrelated ignored
  directory `out/`, which made the producer's stamps differ.
- Likely cause: `internal/runner/runner.go:446` (`cacheHit` per leg; no check whether a needed job ran in this
  run), `internal/runner/cache.go:422` (`filesKept` checks only the hit job's own stamps).
- Why this is not only the documented "ignored files" limit (ADR 0037 Consequences; a leaf job that reads a
  changed ignored file is ruled out in the YP round): here lci itself saw the change and ran the needed job again,
  which wrote new files for the job that needs it, and still gave that job the old pass. Neither
  Sathvikar01/lci#100 nor Sathvikar01/lci#427 states a rule for dependents, so this may be a design question.
- Severity: low to medium (false green in the shared workspace, the default of `lci run`; files passed between
  jobs as ADR 0037 Sathvikar01/lci#69 describes). GitHub is not the oracle: on GitHub jobs do not share files.
- Duplicates: none open. Related closed Sathvikar01/lci#100 ("Cached producer stays green after a dependent job's
  ignored file changes"), Sathvikar01/lci#427, Sathvikar01/lci#108 (artifact consumer: fixed, the `dl` leg of
  re-cache1 is never stored).

## 2. Leg cache: `defaults.run.working-directory`/`shell` that read `github.run_attempt` are not keyed; `--rerun` reuses the attempt-1 pass (false green)

- Minimal fixture: `re-min-wdattempt`.
- OS: both (Windows abdb238b and WSL 6a2dd183 give the same result).
- ADR 0108: a job that reads `github.run_number` / `github.run_attempt` has them in its leg cache key. `jobReads`
  (`internal/runner/cache.go:351`) scans the job name, continue-on-error, timeouts, env, outputs, `if:` and the
  steps, but not `defaults.run` (nor `runs-on`, `environment`). `readsEvent` (`cache.go:301`) does scan
  `j.Defaults.Shell`, `j.Defaults.WorkingDirectory`, `j.Environment` and `runs-on`, so the two scans differ.
- Repro (minimal fixture `re-min-wdattempt`):

```sh
git clone -b fx/re-min-wdattempt https://github.com/sankalphs/lci-difftest.git a1 && cd a1
lci run --json --parallel 1                          # wd, shell, step: success
lci run --json --parallel 1 --rerun last             # attempt 2: wd success:cached, shell success:cached,
                                                     # step (reads the attempt in run:) failure
lci run --json --parallel 1 --rerun last --no-cache  # attempt 3: wd failure, shell failure, step failure
```

- GitHub (oracle, `gh run rerun`): minimal fixture run https://github.com/sankalphs/lci-difftest/actions/runs/49234087076
  attempt 1 success; attempt 2: `wd` fails `An error occurred trying to start process '/usr/bin/bash' with working
  directory '.../no-such-dir'` (job 151468111833), `shell` fails `no-such-shell: command not found` (job
  151468112105), `step` fails. Same in fixture `re-cache1` run 49233760781 attempt 2 (job `wd-attempt`
  151464292187).
- Actual (lci, cache on): `wd=C:success/success:cached shell=C:success/success:cached`, while the fresh run of the
  same attempt fails both.
- Minimal workflow:

```yaml
jobs:
  wd:
    defaults:
      run:
        working-directory: ${{ github.run_attempt == 1 && 'data' || 'no-such-dir' }}
    steps:
      - uses: actions/checkout@v4
      - run: echo ok
  shell:
    defaults:
      run:
        shell: ${{ github.run_attempt == 1 && 'bash' || 'no-such-shell' }}
    steps:
      - run: echo ok
```

- Expected: the run-meta scan (`jobReads` for `runMetaRE` and `runIDRE`) also reads `defaults.run.shell`,
  `defaults.run.working-directory`, `runs-on` and `environment`, as `readsEvent` does.
- Likely cause: `internal/runner/cache.go:356` (`texts` in `jobReads` lack `j.Defaults`, `j.RunsOn`,
  `j.Environment`).
- Severity: low (needs an attempt-dependent job default).
- Duplicates: none open. Area of closed #188 (whole `github` context not seen as a run_attempt read); not the same
  field.

## 3. (low, waste) Leg cache: a needed job never hits again while another job rewrites any ignored directory each run (e.g. a job that reads the run id writes a log)

- Minimal fixture: `re-min-stampwaste`.
- OS: both (Windows abdb238b and WSL 6a2dd183 give the same result).
- The stamps of a needed job (ADR 0037 Sathvikar01/lci#69) cover every ignored path of the whole workspace, not the files of the
  job. When any job that runs every time (one that reads `github.run_id`, uploads an artifact, uses actions/cache,
  or fails) writes into an ignored directory, the digest of that directory changes in each run, so the needed job
  is never a hit. Its own inputs did not change.
- Repro (minimal fixture `re-min-stampwaste`: job `log` writes `log/run.txt` with `github.run_id`; `q` needs `p`;
  `.gitignore` has `log/`):

```sh
git clone -b fx/re-min-stampwaste https://github.com/sankalphs/lci-difftest.git s1 && cd s1
lci run --json --parallel 1   # log, p, q ran
lci run --json --parallel 1   # log ran (run id), p RAN, q cached
lci run --json --parallel 1   # same: p never cached
```

- Actual: runs 2 and 3: `log=R p=R q=C`. Expected: `p` is a hit (it did not change; `log/` is not its output).
- Likely cause: `internal/runner/cache.go:82` (`workspaceStamps` stamps all ignored paths at the end of the leg,
  including directories that other jobs write).
- Severity: low (waste only; the run stays correct). In fixture `re-cache1` this rerun of a needed
  producer (`build`) is what lets its consumer (`test`) keep a stale pass.
- Duplicates: none.

## 4. (Linux) An assume-unchanged/skip-worktree file whose exec bit changed counts as clean: cache used and stored, guard green; GitHub fails (exit 126)

- Minimal fixture: `re-min-flagmode`.
- OS: Linux (WSL ext4 clone, `core.fileMode=true`). lci 6a2dd183. Windows has no exec bits.
- `git.Clean` adds `hiddenChanges` (`internal/git/git.go:709`, #221, Sathvikar01/lci#453 and Sathvikar01/lci#526): a flagged file
  is a change when its content differs or it is missing. Its mode is not compared, so a flagged file that became
  executable (or not) on disk is clean, although the step that runs it now gives another result.
- Repro (minimal fixture `re-min-flagmode`, `run.sh` committed as 100644; GitHub fails `./run.sh: Permission
  denied`, exit 126, run https://github.com/sankalphs/lci-difftest/actions/runs/49234792514, job 151466959918):

```sh
git clone -b fx/re-min-flagmode https://github.com/sankalphs/lci-difftest.git f1 && cd f1
lci run --json --parallel 1                 # exec: failure (exit 126), as on GitHub
git update-index --assume-unchanged run.sh
chmod +x run.sh                             # git status --porcelain: empty
lci run --json --parallel 1 --no-cache      # exec: success, ok true, exit 0
lci status --json                           # clean: true, guard: null, local.ok: true -> lci post would be green
```

- The cache side, fixture `re-cache2` (`run.sh` 100755, job `exec`): after a cached pass,
  `git update-index --assume-unchanged run.sh; chmod -x run.sh`; `lci run` gives `exec=C:success/success:cached`,
  `--no-cache` gives `exec=R:failure`. Without the flag the same chmod makes `cache.off: dirty-tree` (correct).
- The wrong result is also stored: in `re-min-flagmode`, after the flag and `chmod +x`, a cached run gives
  `exec=R:success`, `stored: 1`; the next run gives `exec=C:success/success:cached`.
- Expected: a flagged regular file whose execute bit differs from the index mode (100644/100755) is a hidden change
  (when `core.fileMode` is true), as `git status` without the flag reports ` M`.
- Likely cause: `internal/git/git.go:780-786` (`present` entries are compared by `hash-object` only; `st.Mode()`
  is not checked against `e.mode`).
- Severity: low (needs a flagged file; but the result is a false green status).
- Duplicates: none open. Area of closed #221 (missing skip-worktree file) and Sathvikar01/lci#453 / Sathvikar01/lci#526 (edited,
  symlink, submodule flagged entries; mode not named); #210 (core.fileMode=false, closed) is another cause of the
  same symptom.

## 5. (main only) (low) `lci run --failed` after a commit reports the matrix legs that passed at the old commit as `success:cached`, `ok: true`, exit 0, though they fail at HEAD

- Minimal fixture: `re-min-failedkeep`.
- OS: both (Windows abdb238b and WSL 6a2dd183 give the same result).
- The #417 fix (ADR 0141) keeps the passed legs of a failed matrix job: "a kept leg is filled from that run as a
  cache hit is (`cached_from`)". `selectFailed` (`internal/cli/cmd_run.go:222`) takes the last run of the root
  with no check of its commit or tree, so a leg tested at another commit is reported with `cached: true`,
  `reason: success:cached`. GitHub's "re-run failed jobs" always reruns at the same commit, so it never mixes
  commits. AGENTS.md step 3 tells agents to fix, commit and run `lci run --failed` while fixing.
- On 5b2d0a9 `--failed` reran every leg of the job (#417), so the stale leg is new on main: `keptLegs` came with
  f73eeb3b ("run --failed runs only the failed legs of a matrix job", 2026-12-09); 5b2d0a9 `cmd_run.go` has no
  kept legs.
- The same on a dirty tree (fix not committed): next, `echo ok > data/a.txt; echo bad > data/b.txt` (no commit),
  `lci run --failed` gives `cache.off: dirty-tree` but `m (b)=C:success/success:cached`, exit 0; `--no-cache`:
  `m (b)` failure.
- Repro (minimal fixture `re-min-failedkeep`: matrix `x: [a, b]`, the step tests `data/<x>.txt` = ok; b is bad):

```sh
git clone -b fx/re-min-failedkeep https://github.com/sankalphs/lci-difftest.git k1 && cd k1
lci run --json --parallel 1            # m (a) success, m (b) failure
echo ok > data/b.txt; echo bad > data/a.txt
git commit -qam "fix b, break a"
lci run --json --parallel 1 --failed   # m (a) success:cached, cached_from = run 1 (other commit); m (b) success
                                       # ok: true, exit 0, full: false
lci run --json --parallel 1            # m (a) failure
```

- Expected: a kept leg comes only from a run at the same commit and tree (as a cache hit does); else the leg runs
  again (or `--failed` refuses with a hint), or it is not reported as a pass.
- Likely cause: `internal/cli/cmd_run.go:239` (`findRun` of the last run, no SHA/tree check) and `keptLegs`.
- Control: the same commit sequence with two separate jobs (`ja`, `jb`) gives `ja=skip:not-selected`, `ok: true`.
  So with or without kept legs a `--failed` run never checks the jobs it does not run; the difference is only that
  a kept leg is reported as `success:cached` from another commit.
- Severity: low (a reporting error in a partial run; `lci post` refuses a partial run, so no false status).
- Duplicates: none. Related closed #417 (the fix that added kept legs), open #684 (kept leg loses its artifacts).

## 6. Leg cache: `remote_actions: true` set in an ignored `.lci.yml` is not keyed; a shimmed action with a ref GitHub cannot resolve keeps its cached pass

- Minimal fixture: `re-min-shimref`.
- OS: both (Windows abdb238b and WSL 6a2dd183 give the same result). The WSL guard is green; the Windows guard
  is `guard.incomplete` only because of an unrelated runs-on gap.
- The cache key (`cacheInputs`, `internal/cli/cache.go:74`) has no `remote_actions` field. With `remote_actions`
  off, a shimmed action (`actions/checkout@v0.0.0-re-missing`) runs the shim and passes; the per-leg key has no
  remote SHA for it. With `remote_actions: true` a fresh run resolves the ref and fails at setup, as GitHub does.
  An ignored `.lci.yml` keeps the tree clean, so the old pass is reused.
- The prior round (YP) checked the toggle only with a failing remote action; that case misses because the remote
  SHAs are keyed. A shimmed `uses:` has no SHA in the key.
- GitHub (fixture `re-cache3`, job `shimref`, the same step): fails at "Set up job" with "Unable to resolve action
  `actions/checkout@v0.0.0-re-missing`, unable to find version", run
  https://github.com/sankalphs/lci-difftest/actions/runs/49236306691, job 151471898597.
  The minimal fixture fails the same way: run https://github.com/sankalphs/lci-difftest/actions/runs/49236564732,
  job 151472738244.
- Repro (`.lci.yml` is in `.gitignore` in the fixture):

```sh
git clone -b fx/re-min-shimref https://github.com/sankalphs/lci-difftest.git r1 && cd r1
lci run --json --parallel 1              # shimref success (shim), ok success; stored 2
printf 'remote_actions: true\n' > .lci.yml   # git status --porcelain: empty
lci run --json --parallel 1              # shimref success:cached
lci run --json --parallel 1 --no-cache   # shimref failure: setup.failed "Unable to resolve action
                                         # actions/checkout@v0.0.0-re-missing, unable to find version ..."
lci status --json                        # WSL: clean true, guard null, local.ok true
```

- Expected: `remote_actions` (and other `.lci.yml` keys that change how a step runs) is part of the cache key, as
  `.lci.yml` `env`/`vars`/`shells.bash` and `LCI_BASH` (Sathvikar01/lci#534) are.
- Likely cause: `internal/cli/cache.go:74` (`cacheInputs` lacks `RemoteActions`); the per-leg remote SHA list
  covers only actions fetched from GitHub, not shimmed ones.
- Context: with `remote_actions` off the shim passes on an unknown ref by design: ADR 0116 checks the ref of a
  shimmed action only with `remote_actions` (see the closed #320 comment of 2026-12-09). So the bug is only the key:
  a user who turns `remote_actions` on to get the ref check does not get it until another change misses the cache.
- Severity: low to medium (false green after the user asked for the stricter check; the WSL guard stays green).
- Duplicates: none open. Related: closed #320 (shimmed actions ignore the ref; ADR 0116), Sathvikar01/lci#299 and
  Sathvikar01/lci#441 (other run options missing from the key), Sathvikar01/lci#534 (`LCI_BASH` keyed).

## Fixtures

| fixture | windows | linux | GitHub |
|---|---|---|---|
| re-cache1 | needed job ran + consumer cached, defaults.run attempt, stamp waste, tags case (Ruled out) | not run (minimal fixtures cover it) | run 49233760781: attempt 1 success; attempt 2 wd-attempt, c, dl failure, b skipped |
| re-cache2 | n/a (Linux cases) | flagged exec bit (cache side), Checked and correct | run 49234596886 success |
| re-cache3 | `--secret`, `.lci.yml` env/vars, host env, `--inputs`, run_attempt `if:`, new binary | not run | run 49236306691: shimref failure ("Unable to resolve action"), others success |
| re-min-needrun | needed job ran, consumer cached | same as Windows | run 49234093589 success (no oracle: jobs do not share files on GitHub) |
| re-min-wdattempt | defaults.run attempt not keyed | same as Windows | run 49234087076: attempt 1 success, attempt 2 wd/shell/step failure |
| re-min-stampwaste | stamp waste | same as Windows | run 49234100958 success |
| re-min-flagmode | n/a | flagged exec bit | run 49234792514: exec failure (exit 126), ok success |
| re-min-failedkeep | --failed kept leg | same as Windows | run 49235256507 failure (`m (b)`, as committed); `--failed` itself has no oracle |
| re-min-shimref | remote_actions not keyed | same as Windows (guard green) | run 49236564732: shimref failure ("Unable to resolve action", job 151472738244), ok success |

## Comment candidates

None. The closed issues retested here behave as fixed: #193 (`.git/info/attributes` eol change misses) and #417
(`--failed` runs only the failed legs; the stale kept leg is a new finding, not the #417 bug).

## Notes

- There is no `--var` or `--env` flag on `lci run` (main). The `--var`/`--env` cases were mapped to `.lci.yml`
  `env:`/`vars:` (keyed, YP checked them on 5b2d0a9; code unchanged) and to `--secret` (HMAC key).
- `lci run --rerun last` with the transitive needs chain c (fails on attempt 2) -> a (`if: always()`) -> b: lci gives
  b `skip:needs-failed` with and without the cache; GitHub attempt 2 skips b too (run 49233760781). No stale pass.
- The artifact consumer (`dl`, downloads an artifact whose content is the attempt) is never stored, so it runs
  again: correct (Sathvikar01/lci#108 fixed). The uploader is never stored (ADR 0037 Sathvikar01/lci#396).
- A file put inside an uninitialized submodule directory (`git submodule deinit`, or a clone without
  `--recurse-submodules`) is not seen by `git status`, so the tree stays clean and a step that reads it reuses the
  cached pass. The cached result is the one GitHub gives (the directory is empty there), so not reported.
- `LCI_GIT_BASH_LAUNCHER=0/1` (host env) gave the same step environment in a probe (MSYSTEM, PATH head, env names),
  so its absence from the key (compare `LCI_BASH`, Sathvikar01/lci#534) has no seen effect. `LCI_PYTHON_VENV=0` is
  also not in the key; not tested (setup-python, tool downloads out of scope).

## Checked and correct

Windows unless noted; "miss" = the leg ran again.

| change | result |
|---|---|
| no change | every leg cached, except legs that read the run number/id (ADR 0108), upload or download artifacts |
| tracked file, committed | miss, fails |
| untracked file | `cache.off: dirty-tree` |
| `--event workflow_dispatch` | miss |
| `--os-policy all` | miss |
| `origin` URL | miss |
| `--rerun last`, job step reads `github.run_attempt` | miss, fails (as GitHub attempt 2) |
| local tag, job `run:` has `git tag --points-at HEAD` | miss, fails |
| `.git/info/attributes` `*.txt text eol=crlf` + re-checkout (#193 retest) | miss (size digest) |
| index version 4 + `index.skipHash` + assume-unchanged edit | `dirty-tree` |
| split index + skip-worktree edit | `dirty-tree` |
| (WSL) symlink retargeted, not committed | `dirty-tree`, fails |
| (WSL) `chmod -x` on a 100755 file, not committed | `dirty-tree`, fails |
| ignored file of a needed job changed | needed job misses (stamps) |
| `--secret RE_DUMMY=x` -> `y` | miss (every leg: the secret HMAC is a global key) |
| ignored `.lci.yml` `env:` / `vars:` value changed | miss |
| `--inputs flag=a` -> `flag=b` (workflow_dispatch) | miss, fails |
| new lci binary (138b83f2 build) | every leg misses |
| step `if: github.run_attempt != 1` (fixture `re-cache3` job `ifatt`), no change | never cached: it runs again on each run (run-meta key, ADR 0108) |

## Ruled out

- Documented limits (ADR 0037 Consequences; each confirmed once: cached pass, `--no-cache` fails): a host
  environment variable set only in the shell that starts lci (`RE_HOST`, fixture `re-cache3` job `host`); (WSL) fake
  `python` (2.7) first on PATH; (WSL) a file outside the repository (`../outside.txt`) appears. ADR 0037 lists
  "tool versions and environment variables on the host"; it does not name files outside the repository (doc note).
- A local composite action that runs `git tag`/`git describe` is not keyed on the tags (fixture `re-cache1`
  job `tags-comp`: after `git tag re-t1`, cached success, `--no-cache` failure; the same read in a job `run:` misses).
  ADR 0037 keys the tags only for a job `run:` script and names other reads as a limit ("in a way the rules above
  do not see"); ADR 0108 says the same for a composite that reads the run number. Note: `readsEvent` treats every
  non-shim action as an event reader, the tags and run-meta scans do not.
- A local composite that reads `github.run_attempt`/`run_id`: ADR 0108 Consequences ("A local composite action that
  reads it is not seen by the scan").
- `--failed`/partial runs never post a status (guard.partial_run).
