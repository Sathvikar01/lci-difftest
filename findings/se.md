# SE: planner/executor/matrix/reusable/checkout/trigger neighbour cases (main 6a2dd183)

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `~/.local/bin/lci 0.0.0-dev+6a2dd183` (same tree as main 6a2dd183).
Drivers: `findings/se_run.py <fx>...` (publish; then Windows and WSL lci runs one at a time, each after a commit-memory
check; then gh, compare). Generators: `findings/se_gen*.py` (`se_gen2`-`se_gen8` import `se_gen.write` from `findings/`; `se_gen.py` itself
writes only se-callb now, the other calls are commented out). Per-case lci plan/run: `findings/se_percase.py`. Fixture workflows come in pairs `<name>-u.yml` (ubuntu-latest) and `<name>-w.yml`
(windows-latest), so each host compares its own OS.

## 1. Filter patterns with regex escapes that GitHub refuses (`\1`, `\q`, `\u0032`, `\p{L}`) run the workflow in lci; GitHub fails the run ("invalid branches patterns")

- OS: Linux confirmed (WSL lci 6a2dd183). Windows: same code path (`internal/workflow`), not compared (the fixture jobs are
  ubuntu-latest only, so the Windows host skips them as os-mismatch).
- Fixtures: `fixtures/se-ev1` (`esc_1.yml`), `fixtures/se-ev2` (one workflow file per pattern, branch `fx/se-ev2`).
  Minimal workflow (`fixtures/se-ev1/.github/workflows/esc_1.yml`, pushed to branch `fx/se-ev1`):
  ```yaml
  name: ev-esc_1
  on:
    push:
      branches: ['fx/se-ev\1']
  jobs:
    j:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::esc_1=ran"
  ```
- Steps: `python findings/se_run.py se-ev2` (or `python harness/difftest.py all se-ev2`); or in a clone of branch
  `fx/se-ev2`: `lci run --json`.
- Expected (GitHub): the run of each such file fails with no job and the annotation
  `push event contained invalid branches patterns: fx/se-ev\1`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49134149133). The same for the other escapes, also in
  `branches-ignore`, `paths` and `tags` filters that do not apply to the push:
  | file | pattern | GitHub run (failure, 0 jobs) | GitHub text |
  |---|---|---|---|
  | bref9 | `branches: ['fx/se-ev2\9']` | 49134671897 | `invalid branches patterns: fx/se-ev2\9` |
  | esc_q | `fx/se-e\qv2` | 49134689155 | |
  | esc_k | `fx/se-ev\k2` | 49134683209 | |
  | esc_i | `fx/se-e\iv2` | 49134682081 | |
  | esc_e | `fx/se-ev\e2` | 49134681056 | |
  | esc_c | `fx/se-ev\cA2` | 49134679431 | |
  | esc_u_match | `fx/se-ev\u0032` (a .NET match) | 49134684407 | |
  | esc_u_nomatch | `fx/se-ev\u0033` | 49134674735 | |
  | esc_pL_nomatch | `fx/se-ev\p{L}` | 49134688061 | |
  | esc_PL_match | `fx/se-ev\P{L}` | 49134673423 | |
  | esc_Z | `fx/se-ev2\Z` | 49134678319 | |
  | esc_G | `\Gfx/se-ev2` | 49134686785 | `invalid branches patterns: \Gfx/se-ev2` |
  | ign_u | `branches-ignore: ['fx/se-ev\u0032']` | 49134675929 | `invalid branches-ignore patterns: fx/se-ev\u0032` |
  | paths_q | `branches: ['fx/**']` + `paths: ['a\q']` | 49134677079 | `invalid paths patterns: a\q` |
  | tags_1 | `branches: ['fx/**']` + `tags: ['v\1']` | 49134685563 | `invalid tags patterns: v\1` |

  (Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.) Escapes GitHub accepts here:
  `\x32` and `\062` (both match `2`, run 49134690478 and 49134690449), `\b` (valid, no match, no run). `\Q2`
  (`esc_bigq`) is accepted and does not match (GitHub started no run).
- Actual (lci, Linux): every one of the 16 refused files runs its job green (`only in lci (success)`), and `esc_bigq`
  (`fx/se-ev\Q2`) runs too. `lci run` exit 0, `ok: true`; no warning names the pattern. `lci plan` does not list
  the files as invalid (it refuses `[!0]` and a trailing `\` in the same fixture, as GitHub does).
- Likely cause: `internal/workflow/filter.go:399` (`compileGlob`): a `\` + letter or digit outside `regexEscapes`
  returns nil, and `badPattern` (`filter.go:338`) makes the filter `unknown`, which runs the workflow (ADR 0023).
  `patternError` (`internal/workflow/filterlist.go:14`) refuses `[!`, `***`, a trailing `\` and more (#171) but has no
  rule for escapes, so the file is not refused. Go's `regexp` and .NET differ here, but GitHub's own validator refuses
  even escapes that .NET accepts (`\u0032`, `\p{L}`, `\Z`, `\G`), so the fix is a refusal list, not a regex port.
- Version check: not "(main only)". 5b2d0a9 read `\X` as a literal `X` (`fx/se-ev\1` ran, `fx/se-ev2\9` did not run);
  both builds differ from GitHub, which refuses the file. Commit 5cadb8d8 (#257) changed it to "unknown", so all run.
- Duplicate check: closest are #171 (closed; refused patterns `[!`, `[z-a]`, trailing `\`, `\a` matches `a`; fixed on
  main for those forms) and #257 (closed; `\d`, `\w`, `\x31` escapes, fixed). Neither lists the refused escapes: #171 covers class
  and trailing-`\` forms, #257 covers escapes GitHub accepts. So this is a new finding, not a comment. No match in Sathvikar01/lci ("escape", "invalid branches patterns").
- Severity: low-medium. A workflow file that GitHub refuses on every push runs green in lci (false green). A plain
  `\1` is rare in real filters; `\u`/`\p` appear only in copied regexes.

## 2. `concurrency.cancel-in-progress` that evaluates to `''` or null runs green in lci (read as false); GitHub fails the job or run ("Unexpected value ''")

- OS: both (Windows abdb238b, Linux 6a2dd183).
- Minimal fixture `fixtures/se-min-cipempty` (branch `fx/se-min-cipempty`; files `job-u.yml`/`job-w.yml`,
  `wfempty-*.yml`, `wfnull-*.yml`). Job level (`job-u.yml`):
  ```yaml
  name: job-u
  on: push
  jobs:
    src:
      runs-on: ubuntu-latest
      outputs:
        none: ${{ steps.s.outputs.none }}      # never written: ''
      steps:
        - id: s
          shell: bash
          run: echo "nothing written"
    deploy:
      needs: src
      runs-on: ubuntu-latest
      concurrency:
        group: cip-empty-u
        cancel-in-progress: ${{ needs.src.outputs.none }}
      steps:
        - shell: bash
          run: echo "DIFF::deploy=ran"
    deploy_null:
      runs-on: ubuntu-latest
      strategy:
        matrix:
          v: [1]
      concurrency:
        group: cip-null-u
        cancel-in-progress: ${{ matrix.none }}   # null
      steps:
        - shell: bash
          run: echo "DIFF::deploy_null=ran"
    report:
      needs: [deploy, deploy_null]
      if: always()
      runs-on: ubuntu-latest
      steps:
        - shell: bash
          run: echo "DIFF::report=${{ needs.deploy.result }}:${{ needs.deploy_null.result }}"
  ```
  Workflow level (`wfnull-u.yml`): `concurrency: {group: cip-wfnull-u, cancel-in-progress: ${{ github.event.nope }}}`
  and (`wfempty-u.yml`) `cancel-in-progress: ${{ github.event_name == 'nope' && 'true' || '' }}`, one job each.
- Steps: `python findings/se_run.py se-min-cipempty` (or `python harness/difftest.py all se-min-cipempty`); or in a
  clone of the branch: `lci run --json`.
- Expected (GitHub): `deploy` and `deploy_null` get no job; `report` prints `failure:failure`; annotations
  `Error when evaluating 'concurrency' for job 'deploy'. .github/workflows/job-u.yml (Line: 17, Col: 27): Unexpected value ''`
  (the same for `deploy_null`, line 28). Runs: job-u https://github.com/sankalphs/lci-difftest/actions/runs/49136582454,
  job-w 49136582461. Workflow level: the run fails with no job, `evaluate plan concurrency: Error when evaluating
  'concurrency'. .github/workflows/wfempty-u.yml (Line: 5, Col: 23): Unexpected value ''` (wfempty-u 49136582494,
  wfempty-w 49136582438, wfnull-u 49136582437, wfnull-w 49136582435). First seen in `fixtures/se-conc` `c14-*.yml`
  (runs 49136171556, 49136171562).
- Actual (lci, both OS): `deploy`, `deploy_null` and the workflow-level jobs run and pass; `report` prints
  `success:success`; exit 0, `ok: true`, no warning. A string `'true'` (se-conc `c04`) and a number fail as on GitHub.
- Likely cause: `internal/runner/concurrency.go:128-153` (`cancelValue`): `case nil: return false, nil` and
  `if x == "" { return false, nil }`. The comment says "null and the empty string are false, as for a step key; no
  GitHub run tested them." The workflow-level path uses the same function.
- Version check: not "(main only)": 5b2d0a9 read any non-true value as false (also `'true'`); #524 (closed) added the
  string/number check on main but kept `''`/null as false.
- Duplicate check: #524 (closed: a `''` concurrency group, and `cancel-in-progress` giving the string `'true'`),
  #129 (closed: literal non-boolean `cancel-in-progress` at load, run-time number). #391 (closed) is the same pattern
  for job `continue-on-error` (null/'' read as false; fixed). None covers `''`/null `cancel-in-progress`.
  "cancel-in-progress empty" / "cancel-in-progress null" on sankalphs/lci and Sathvikar01/lci: no match.
- Severity: medium. The usual pattern `cancel-in-progress: ${{ github.event_name == 'pull_request' }}` gives a Boolean,
  but `${{ inputs.cancel }}` with an unset string input, or `${{ matrix.cancel }}` with the key missing in some legs,
  gives `''`/null: GitHub fails the job (deploy never runs), lci runs it green and `lci push` posts green.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| se-graph (28 job if: forms over failed/skipped/continue-on-error needs) | MATCH | MATCH |
| se-mout (matrix outputs, fail-fast + continue-on-error legs, run-time matrix) | 1 row only in lci (`dm`, see Notes) | same |
| se-call (status functions in `run:`) | both refuse (match) | both refuse (match) |
| se-callb (reusable inputs/outputs, failed/nested/matrix calls) | caller rows; `cm` ADR 0086 gap | same |
| se-rts (run-time strategy/job keys from needs outputs) | rows only in lci (no legs); markers match | same |
| se-ev1 (34 branch filter patterns) | 0 GitHub jobs (ubuntu only) | `esc_1` only in lci (finding 1) |
| se-ev2 (19 escape patterns) | 0 GitHub jobs | 17 only in lci (finding 1) |
| se-callc (status functions inside called workflows, run-time caller matrix) | `toJSON(matrix)` `{}` vs `null` (#71) | same |
| se-dyn (run-time include-only matrices) | rows only in lci (no legs); markers match | same |
| se-perm (call permissions; broken: `ce_cW.yml` overwrote `ce_cw.yml` on Windows, do not rerun) | - | stopped by #639 |
| se-perm2 (17 call permission cases, one caller file each; lci per case via `se_percase.py`) | 13 match, 4 differ (#205 gap; comment) | (plan only, Windows) |
| se-conc (14 job concurrency values from expressions, one file each) | c14 (finding 2); c01 cross-run confound | c14 (finding 2); c11 cross-run confound |
| se-min-cipempty (finding 2 minimal) | 3 files differ | 3 files differ |
| se-sec (10 call `secrets:` cases, ubuntu only) | - (plan per case: all accepted, as GitHub) | leg row of s01/s02 (#574 comment); rest match |
| se-iso (`--isolate`: clean, persist-credentials, sparse, ref, lfs inputs) | persist `True` (no token, ruled out); failed-ref HEAD (Notes) | same |

## Comment candidates

- **#71** (checked on main 6a2dd183): the strategy part is fixed (a called job under a caller matrix now has
  `strategy.job-index` 0, `job-total` 1), but `matrix` is still `{}` there; GitHub gives `null`. Fixture `se-callc`
  (`callc-u.yml` job `cm`, caller matrix from `fromJSON(needs.prep.outputs.list)`, callee `statf.yml` job `s3` prints
  `toJSON(matrix)`): GitHub `ran:p:0:0:1:null`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49134678017/job/151145611537), lci `ran:p:0:0:1:{}` on Windows and Linux. A static caller matrix (`matrix: {n: [1, 2]}`) gives `{}` too
  (local check on Windows main: `mx1={}|false|1`, while a call without a matrix gives `null|true|1`). Cause: the called
  job gets an empty matrix map, not nil, for a matrix call.
- **#205** (checked on main 6a2dd183): ADR 0086 leaves a call unchecked when no caller level sets `permissions:`
  ("the repository default applies, which lci does not know"). One case does not depend on the repository setting:
  a called job that asks for `id-token: write` (or `write-all`, which holds it) under a caller without permissions.
  `id-token` is `none` in both the restricted and the permissive default, and GitHub fails the run at startup:
  `fixtures/se-perm2` `p17_nocaller_idw.yml` (callee `ce_idw.yml`: `permissions: id-token: write`), "The nested job
  'inner' is requesting 'id-token: write', but is only allowed 'id-token: none'."
  (https://github.com/sankalphs/lci-difftest/actions/runs/49135894373); `p16_nocaller_wa.yml` (callee `write-all`,
  run 49135894469). lci (Windows, `lci plan` per case with `findings/se_percase.py`) plans both as `run`. lci could
  refuse `id-token: write` (and `write-all`) there without knowing the setting. This repo's default is `read`, so
  `p01` (`contents: write`, run 49135894480) and `p02` (`issues: write`, run 49135894452) also fail on GitHub; those
  depend on the setting (documented gap).
- **#574** (checked on main 6a2dd183): the job-level `continue-on-error` variant still shows the symptom. In `se-rts`
  job `coestr` (`continue-on-error: ${{ needs.gen.outputs.coe }}`, the output is the string `true`) the job is
  `failure` with `setup.continue-on-error` "the expression gives the string \"true\", not a boolean" (GitHub: also a
  failure with no legs, `needs.coestr.result` = `failure` on both), but `result.json` lists its leg as `skipped`
  `skip:if-false`. The fail-fast/max-parallel/timeout-minutes forms (`ffstr`, `mpstr`, `tmostr`) are fixed (job
  `failure`, no `skip:if-false` leg). A second variant: a called job that fails at setup because a required secret
  is missing under `secrets: inherit` (`fixtures/se-sec` `s01_inherit_req.yml`, nested: `s02_nested_inherit.yml`):
  the job is `failure` with GitHub's text "Secret REQ is required, but not provided while calling" (GitHub: job
  `call / inner` failure, https://github.com/sankalphs/lci-difftest/actions/runs/49136837018), but its leg is
  `skipped` `skip:if-false` in `result.json` (Linux harness run and Windows `lci run --os-policy host`).

## Notes

- se-conc `c01`/`c11` (group of three blanks from a needs output): GitHub cancelled one of them because the four jobs
  of `c01-u`, `c01-w`, `c11-u`, `c11-w` share the repo-wide group `"   "` (one runs, one waits, a newer pending one
  cancels the older). lci runs each host's two jobs one after the other. Fixture confound, not a finding; the group of
  blanks is accepted on both sides.
- se-callc: a callee job whose `if:` is decided false at plan time under a matrix call (`s2`, `if: ${{ !success() }}`)
  is one row `cm / s2` (skipped) in lci; GitHub lists one skipped job per caller leg (`cm (p) / s2`, ...). The result is
  the same (skipped). Reporting only, not filed.
- Harness rows "only in lci" for a call job (`c1`, `k`, `kk`) are lci's summary rows of a call; GitHub has no such job.
- Rows "only in lci" for a job with a run-time strategy error or a refused run-time matrix (`dm-${{ matrix.k }}-...`,
  `ffstr`, `mpstr`, `tmostr`, `dyn2`, `dyn5`): GitHub makes no job; both sides give `needs.<job>.result` = `failure`.
- se-iso: after a checkout that fails (`ref: heads/fx/se-iso`, `ref: refs/remotes/origin/fx/se-iso`, both fail on
  both sides), `git rev-parse --abbrev-ref HEAD` in the workspace prints `HEAD` on GitHub (actions/checkout has run
  `git init` and set up the remote) and nothing in lci `--isolate` (no repository there). Low; not filed.
- `mpzero (2)` on windows-latest: the harness got an empty GitHub log; the real log has `DIFF::mpzero.2=ran:2` (match).

## Checked and matching

- se-graph (both OS): job `if:` forms over a failed, a `continue-on-error` failed, a plan-skipped need and transitive
  skips: implicit `success()` with `contains(needs.*.result, 'failure')`, `always() && needs.x.outputs.y`, failed-job
  outputs (set before the failure, never-set, `job.status`), `failure()` through a skipped need, `!failure()`,
  `!success()`, `success() == false`, `!(success() && true)`, `format('{0}', success())`, `toJSON(success())`,
  `success() != 'true'`, `success() < 1`, `startsWith(success(), 'f')`, `!cancelled()`, `failure()` without needs,
  `github.event_name == 'push' && failure()`, `join(needs.*.result, ',')`.
- se-mout: matrix outputs with `max-parallel: 1` (last leg wins, an empty value does not overwrite, outputs of a failed
  leg), fail-fast with a `continue-on-error` leg (leg 2 coe failure does not cancel, leg 3 failure cancels leg 4),
  job result `failure`, dependents skipped.
- se-callb: call inputs (number/boolean/string defaults, typed comparisons), outputs of a failed call, a call with
  `needs:` + `if: always()` after a failed job (callee jobs with default `if:` run), a skipped call (`needs.c4.result`
  skipped, outputs empty), nested call (called2 -> called) failure and outputs, static caller matrix with outputs
  (last leg), `failure()`/`!success()` dependents of failed calls.
- se-callc: status functions inside a called workflow under `needs: a` (failed) + `if: always()`: callee jobs with no
  needs see `failure()` false and `success()` true, `!failure()` true; a job after a 2-level call sees the failed `a`
  (`failure()` runs, default skipped); run-time caller matrix (from needs) with a plain callee: `with:` reading
  `strategy.job-index` per leg, fail-fast false, outputs of the last leg, failed leg dependents.
- se-rts: run-time `exclude` removing every combination (one job, matrix `{}`), string `fail-fast`/`max-parallel`/
  `timeout-minutes`/`continue-on-error` from needs (job failure, no legs), `max-parallel: ${{ fromJSON('0') }}` (no
  limit, `strategy.max-parallel` 2), run-time `runs-on`, include with object/array values in job names (`Object`,
  `Array`), nested arrays in a run-time matrix.
- se-dyn: run-time include-only matrix (leg names, `job-index`, key order of `toJSON(matrix)`), include extending a
  base axis + exclude, duplicate include rows, an empty base axis with include, include-only + exclude (job failure on
  both).
- se-iso (`--isolate`, both OS): second checkout `clean:` `yes`/`no`/`False`/`0` keep the untracked file and the
  change, `TRUE`/` true ` clean; sparse-checkout cone with blank and padded lines, non-cone with `!`, `#comment` line,
  `/src/` (fails on both); `ref:` full branch ref, short name, SHA (outputs `ref`/`commit`), `heads/...` and
  `refs/remotes/origin/...` (fail on both); `lfs: yes`/`False`, `set-safe-directory: no`, `show-progress: maybe`.
- se-perm2 (lci 6a2dd183/abdb238b `lci plan` per caller file; GitHub one run per file): refused on both: workflow
  `contents: read` vs callee `contents: write` (p03), job `read-all` vs `issues: write` (p04), `contents: read` vs
  callee `read-all` (p06), callee `contents: WRITE` (p08, invalid value on both), callee workflow-level
  `contents: write` (p09), nested call through a middle workflow without permissions (p12) and a middle call job that
  asks for more (p13), caller `contents: Read` (p15, invalid on both). Accepted on both: `write-all` vs `id-token: write`
  (p05), `contents: write` vs `read` (p07), `{}` vs callee without / with `{}` (p10, p11), workflow `read-all` vs
  `models: read` (p14). A refused call stops the whole lci run (open #639), so the harness run of `se-perm` gave only
  the error; `findings/se_percase.py` plans each caller file alone.
- se-conc (both OS; GitHub fails the job with no legs and lci fails it too): job group from a matrix key that is
  missing (null), scalar `concurrency: ${{ '' }}` from needs, `cancel-in-progress` string `'true'` from needs, literal
  `${{ 1 }}`, group `fromJSON('{"a":1}')` (object), group of 440 and 401 characters, group `${{ null }}`. Accepted on
  both: group of 330 characters, group `${{ 3 }}`, `cancel-in-progress: ${{ 'false' }}`, group of three blanks.
- se-sec (Linux): required secret missing under `secrets: inherit`, direct and through a middle workflow with
  `secrets: inherit` (call and dependents: `failure`), required secret mapped from an unset secret, from `${{ '' }}`,
  from `github.token`, as a literal, with a lower-case key (`req:`; all run, `secrets.REQ == ''` as on GitHub, the
  key is case-insensitive), optional secret absent / inherited, undeclared secret read in the callee (`''`), a middle
  workflow that maps an optional unset secret to a required one (runs).
- se-ev1 (Linux): 33 of 34 branch filter forms (escapes `\d`, `\w`, `\D`, `\x76`, `\-`; classes; `**` without `/`;
  `+`, `?`; case; trailing `/`; `!` re-include; `refs/heads/` prefix; `{1,2}`, `(1)`, `.`; ignore forms; tags-only and
  tags-ignore-only workflows on a branch push; `[!0]` and a trailing `\` refused on both).

## Ruled out

- se-perm2 p01/p02 (caller without `permissions:`, callee asks `contents: write` / `issues: write`): GitHub
  startup_failure (repo default `read`), lci runs. Documented in ADR 0086 (repository default not known, #205); the
  `id-token` part is a comment candidate above.

- se-iso `persist-credentials: True` under `--isolate`: GitHub writes one `extraheader`, lci none (the next step's
  `git config --get-regexp` exits 1). lci has no GITHUB_TOKEN and says so in a note ("persist-credentials: no
  GITHUB_TOKEN secret, so the extraheader is not written; pass --secret GITHUB_TOKEN", `internal/shims/fresh.go:465`).
  Documented token gap (#272), not a parsing error: `yes`, `false `, `''` give no header on both sides.

- se-callb `cm`: a caller matrix that calls a workflow whose job has its own `strategy` stays
  `unsupported:reusable-workflow` (dependents read `needs.cm.result` = `skipped`; GitHub runs it). Documented: ADR 0086
  ("A caller with a `strategy` gives it to each called job when no called job has its own strategy or a nested call").
- se-call: `${{ success() }}` in a `run:` of a called workflow: GitHub refuses the caller runs (0 jobs) and lci refuses
  the run (`Unrecognized function: 'success'`). Match.
