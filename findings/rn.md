# RN findings: dynamic and unusual matrices, strategy context

lci: Windows abdb238b, WSL 6a2dd183 (= main 6a2dd183). Source main 138b83f2 (no change in `intValue`, `internal/planner/plan.go`).

## 1. `strategy.max-parallel` outside the Int32 range (`2147483648`, `1e10`, `2147483647.9`, `-2147483649`) runs as "no limit" in lci; GitHub refuses the workflow file

- OS: both (WSL 6a2dd183 with the harness; Windows abdb238b with `--os-policy all`: the same legs and values). Not a
  regression: 5b2d0a9 also ran `2147483648` and `1e10` (it refused fractions and negatives for another reason).
- GitHub (expected): a literal `max-parallel` that does not fit in an Int32 makes the whole file invalid:
  `Invalid workflow file: .github/workflows/b.yml#L1 value out of range when converting to an integer number`. No job runs.
  - `2147483648`: https://github.com/sankalphs/lci-difftest/actions/runs/49252149898
  - `4294967297`: https://github.com/sankalphs/lci-difftest/actions/runs/49252147333
  - `1e10`: https://github.com/sankalphs/lci-difftest/actions/runs/49252152443
  - `-2147483649`: https://github.com/sankalphs/lci-difftest/actions/runs/49252154548
  - `2147483647.9` (also refused: the range check is before the fraction is cut): https://github.com/sankalphs/lci-difftest/actions/runs/49252157327
  - `5000000000` beside other jobs in one file (`strat.yml` of rn-vals; the whole file and its other 6 jobs did not run): https://github.com/sankalphs/lci-difftest/actions/runs/49251399909
  - An expression `max-parallel: ${{ 5000000000 }}` loads, but the job fails before it starts:
    `Error when evaluating 'strategy' for job 'm'. value out of range when converting to an integer number` (job conclusion failure, no legs):
    https://github.com/sankalphs/lci-difftest/actions/runs/49252159725
  - Run-time values fail the job the same way (no legs; `needs.X.result` = failure): `max-parallel:
    ${{ fromJSON(needs.gen.outputs.n) }}` with `5000000000`, and a whole `strategy: ${{ fromJSON(needs.gen.outputs.s) }}` with
    `"max-parallel":5000000000`: https://github.com/sankalphs/lci-difftest/actions/runs/49253312908 (`rn-min-mprt`). lci runs
    all three jobs green (`report=success|success|success`, GitHub `failure|failure|failure`).
  - Matches: `2147483647` runs, `strategy.max-parallel` = `2147483647` (https://github.com/sankalphs/lci-difftest/actions/runs/49252159743).
- Actual (lci, WSL 6a2dd183): every case loads and runs green; the leg sees `strategy.max-parallel` = `1` (the number of legs,
  as for "no limit"). The rn-vals `strat.yml` file ran all its jobs.
- Repro: `max-parallel: 2147483648` in a one-leg matrix job (`.github/workflows/b.yml` of the fixture):
  ```yaml
  on: push
  jobs:
    m:
      strategy:
        max-parallel: 2147483648
        matrix:
          v: [x]
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::mp_b=${{ strategy.max-parallel }}"
  ```
  `git clone -b fx/rn-mpbig https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --no-cache`.
- Likely cause: `internal/planner/plan.go` `intValue` (line 1487): `if f < 1 || f > math.MaxInt32 { return 0, nil }` makes a value
  above Int32 "no limit". GitHub converts the number to Int32 and fails when it is out of range (also below `-2147483648`), at
  load for a literal and when the job starts for an expression.
- Related: #164 (closed; 0, -1, 1.5 must run, they do), #605 (closed; `max-parallel: 1_0`). Not a duplicate: #350 is the step
  `timeout-minutes` limit.
- Severity: low-medium (a typo such as an extra digit gives a file that GitHub refuses, but lci runs it green).
- Same on main 138b83f2 (Linux build in WSL).
- Minimal fixture: `rn-mpbig` (one file per value; `b.yml` is the minimal case); run-time forms: `rn-min-mprt`.

## 2. Job `timeout-minutes`/`cancel-timeout-minutes` that fails for one matrix leg: lci fails that leg and runs the others; GitHub fails the whole job before any leg

- OS: both (WSL 6a2dd183 with the harness; Windows abdb238b with `--os-policy all`: same legs, same result).
- GitHub (expected): the job fails when it is expanded, with no legs:
  `Error when evaluating 'timeout-minutes' for job 'deploy'. .github/workflows/jtm.yml (Line: 5, Col: 22): Unexpected value ''`
  and `Error when evaluating 'cancel-timeout-minutes' for job 'ctm'. ... (Line: 17, Col: 29): Unexpected value ''`.
  No step runs, also not in leg `b` that sets `t: 5`. `needs.deploy.result` = `failure`.
  https://github.com/sankalphs/lci-difftest/actions/runs/49253323069 (also in rn-nullkey `a.yml`, with `t: ''` and `t: '5'`:
  https://github.com/sankalphs/lci-difftest/actions/runs/49252821092).
- The same for an expression error in one leg: `timeout-minutes: ${{ fromJSON(matrix.j) }}` with `j: '{'` (`Error when
  evaluating 'timeout-minutes' for job 'jtmerr'. ... Error from function 'fromJSON' ...`):
  https://github.com/sankalphs/lci-difftest/actions/runs/49265683997 (`rn-legerr`). lci runs `jtmerr (5)` (both OS). A job
  `env:` value that fails in one leg fails only that leg on both (match).
- Actual (lci): leg `deploy (a)` fails (timeout-minutes null); leg `deploy (b, 5)` runs its steps and passes
  (`DIFF::deploy_b=ran`). The same for `ctm`. The job result is `failure` on both, so the run is red on both; but the steps of
  the good legs run (for example a deploy step) where GitHub runs none. With `t: '5'` (a string) lci fails each leg on its
  own; GitHub again fails the job once.
- Minimal workflow:
  ```yaml
  on: push
  jobs:
    deploy:
      timeout-minutes: ${{ matrix.t }}
      strategy:
        fail-fast: false
        matrix:
          v: [a]
          include:
            - v: b
              t: 5
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::deploy_${{ matrix.v }}=ran"
  ```
  `git clone -b fx/rn-min-jtmnull https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --no-cache`.
- Likely cause: `internal/runner/runner.go:800-826` (main 138b83f2) evaluates `continue-on-error` (#84) and `environment`
  (#629) for every leg before the job starts and fails the whole job on an error; `timeout-minutes` and
  `cancel-timeout-minutes` (`internal/runner/control.go:150-169`) are evaluated per leg only.
- Related: #84 and #391 (closed): the same GitHub rule for job `continue-on-error`, fixed there only for that key. #692
  (open) is another case where GitHub fails one job and lci acts per plan (an include leg without the `runs-on` key).
- Severity: low (the run is red on both; lci runs steps of legs that GitHub never starts).
- Same on main 138b83f2 (Linux build in WSL).
- Minimal fixture: `rn-min-jtmnull`.

## Fixtures

| fixture | windows | linux |
|---|---|---|
Windows column: the harness Windows side has no ubuntu legs; "all" = rerun on the host with `--os-policy all` (same as Linux).

| fixture | windows | linux |
|---|---|---|
| rn-vals | ubuntu only; str.yml refused on both (`length()` is no function) | fromJSON `-0.0` leg names (#60 comment); `strat.yml` refused on GitHub (max-parallel 5000000000, out-of-range finding) |
| rn-mpbig | all: same as linux | max-parallel out of Int32 range runs |
| rn-min-mprt | all: same as linux | run-time max-parallel out of range runs |
| rn-negz | all: same as linux | `(-0)` leg names (#60 comment) |
| rn-strat2 | ubuntu only | MATCH (null job continue-on-error: legs shown skip:if-false, see Notes) |
| rn-wstrat | ubuntu only | MATCH (failed jobs have no GitHub job entry; results match) |
| rn-dyn2 | ubuntu only | MATCH |
| rn-ffy | all: same as linux | `max-parallel: ~` runs (#104 comment); 8 other forms match |
| rn-nullkey | ubuntu only | null job timeout-minutes (whole-job finding); null defaults.run.shell (#162 comment); `$PWD` `/.` (known, Ruled out) |
| rn-min-jtmnull | all: same as linux | whole-job timeout-minutes finding |
| rn-min-dshnull | all: same as linux | #162 comment |
| rn-str2 | MATCH (4 windows-latest legs) | evaluated `name:` `''`/blank/tab differ on 6a2dd183; MATCH on main 138b83f2 (fixed by 1078238b) |
| rn-legerr | all: same as linux | concurrency null / timeout-minutes fromJSON error per leg (whole-job finding); job env error per leg matches |

## Comment candidates

- **#574** (checked on main 6a2dd183 and 138b83f2): the fix (515a72d7) leaves a job without legs only for a run-time strategy error. A job whose `continue-on-error: ${{ matrix.exp }}` fails (null in one leg; GitHub: `Unexpected value ''`, one failed job without legs, https://github.com/sankalphs/lci-difftest/actions/runs/49252169978, fixture `rn-strat2` job `coenull`) is still reported by lci as a failed job whose legs are each `skipped` `skip:if-false` (`coenull (a)`, `coenull (b, true)`), next to the `setup.continue-on-error` failure. The result (`needs.coenull.result` = failure, run red) matches. Cause: `internal/runner/runner.go:800-811` sets the job failure but keeps `jr.Legs`; the `environment` check below it (line 822) empties `jr.Legs`.

- **#162** (checked on main 6a2dd183 and 138b83f2, Windows and WSL): a job `defaults.run.shell: ${{ matrix.sh }}` where a leg has no `sh` key (null) or `sh: ''` still runs that leg with the default shell and passes (`needs.build.result` = success, run green). GitHub fails those legs before any step: `The template is not valid. .github/workflows/dsh.yml (Line: 7, Col: 16): Unexpected value ''`, job result failure. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49253334380 (fixture `rn-min-dshnull`). An earlier comment on this issue (2026-12-07) named the `''` form; the fix (a7d5b76e) does not cover it. Cause: `internal/planner/steps.go` (about line 447-476): an evaluated `''` falls through to `raw == ""` and the default shell.
- **#104** (checked on main 6a2dd183 and 138b83f2, Windows and WSL): `strategy.max-parallel: ~` loads and runs (`strategy.max-parallel` = number of legs); GitHub refuses the file: `Invalid workflow file: .github/workflows/mpnull.yml#L1 (Line: 6, Col: 21): Unexpected value ''`. https://github.com/sankalphs/lci-difftest/actions/runs/49252820402 (fixture `rn-ffy`, file `mpnull.yml`). The same rule as `timeout-minutes: ~` in #104. `fail-fast: ~` and `matrix: ~` are refused on both.

- **#60** (checked on main 6a2dd183 and 138b83f2): a matrix leg whose value is `-0.0` from `fromJSON` (a literal `x: ${{ fromJSON('[-0.0, -0, 1]') }}` or a run-time `fromJSON(needs.gen.outputs.m)` with `{"x":[-0.0,-0,2]}`) is named `lit (-0)` / `dyn (-0)` in lci; GitHub names it `lit (0)` / `dyn (0)`. `${{ matrix.x }}` in a step is `0` on both, and the JSON `-0` (integer form) leg is `(0)` on both. YAML `-0.0` / `-0` in a static matrix give `(0)` on both. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49252158471 (fixture `rn-negz`, jobs `lit`, `dyn`). Cause: `nameParts` (`internal/planner/matrix.go`) uses `expr.ToString`, and `FormatNumber` (`internal/expr/template.go:204`) returns `-0` for a negative zero.

## Notes

- GitHub run names: a run of `strat.yml` on this branch showed the name of another fixture's workflow (`yz-strat`) because the file was refused before its `name:` was read. Not lci.
- Job `concurrency: ${{ matrix.g }}` with no `g` in one leg: GitHub fails the whole job before any leg (`Error when evaluating 'concurrency' for job 'conc'. ... Unexpected value ''`, https://github.com/sankalphs/lci-difftest/actions/runs/49265683997); lci fails only that leg and runs `conc (b, ...)`. Not reported: ADR 0113 decides "A value that GitHub refuses fails the leg before its first step". Same shape as the whole-job timeout-minutes finding; the orchestrator may add it there if the ADR text is only about the value check.

- Main 138b83f2 (built for Linux in scratch, run in WSL on rn-str2, rn-vals, rn-negz): same results as 6a2dd183 except the
  evaluated job `name: ${{ matrix.n }}` cases. 6a2dd183 names a leg with `n: ''` or no `n` as `''`, and keeps `'  sp  '` and
  `"\ttab"`; GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/49255644386) and 138b83f2 give `evn`, `sp`,
  `tab` (fixed by 1078238b, "Fixes #204"). No regression seen on 138b83f2.

## Checked and matching

- Number values in names and steps (YAML `1.10`, `1e3`, `1.0e+2`, `1e-7`, `0.000001`, `1e15`, `1.5e300`, `123456789012`, `0.1`, `2.50`; JSON `1e-7`, `1.10`, `1e20`): names (`1E-07`, `1E+15`, `1.5E+300`, `1E+20`), `toJSON`, `format`, `== 100`.
- Run-time matrix: string `"a\nb"` value (name `d (a\nb)`), object value (`format` gives `Object`), `.inner` sub-object as matrix, literal `name: Lit` gets the suffix, object values in default names, exclude-all + include (static and run-time: only include legs, job-total 2), duplicates + include extend both, null/`""`/false/0 values, key case `X` vs include `x`, `matrix: ${{ needs.gen.outputs.m }}` (string) fails on both, `max-parallel` from a needs output `'1.5'` = 1.
- Whole-strategy expression from needs: `{"Matrix":...}`, `{"matrix":null}`, `{"matrix":[]}`, string `fail-fast`, string/null `max-parallel`, null `fail-fast`, an unknown key: job failure on both; `{}` and `{"fail-fast":false}` run one leg (matrix null, job-total 1); `max-parallel` 1.5 = 1, 0 = number of legs; include in the whole strategy; literal `fromJSON` whole strategy.
- `strategy.max-parallel` for `1.9` (1), `0` and `-1` (number of legs), `${{ 2.7 }}` (2); `fail-fast: ${{ 'a' == 'A' }}` true.
- `matrix.*` / `strategy.*` filters (`join`, `toJSON`, `contains`), keys `node-version`, `1a`, `a b`, case-insensitive `matrix.abc`, nested `matrix.cfg.n[1]`; env values that are objects/arrays (`${{ matrix }}`, `${{ strategy }}`, `format('{0}', obj)`) fail the step on both ("A mapping was not expected").
- Empty containers as values (`[]`, `{}`, `[[]]`, `{a: {}}`, `[{}, 1]`, `[null, ""]`) in names and toJSON. `runs-on: ${{ matrix.ro }}` with `[ubuntu-latest]`.
- Names (rn-str2, also 4 windows-latest legs): default name over 100 characters cut to 97 + `...`; literal name + suffix
  cut; expression name over 100 characters not cut; newline and tab in values and in names; ` pad `, `(p)`.
- Strategy scalar forms (rn-ffy): `fail-fast: TRUE` runs; `'true'`, `yes`, `1`, `~` refused on both; `max-parallel: 0x10`
  (16) and `1e1` (10) run; `'2'`, `.inf`, `true` refused on both; `strategy: {}` and `strategy: {fail-fast: false}` run one
  leg; `strategy: ~` and `matrix: ~` refused on both.
- Missing matrix key (null) per leg: step `continue-on-error` (GitHub and lci fail that leg), step `working-directory` (default
  directory), job `environment` (no environment), step `timeout-minutes` (step runs).
- Duplicate leg display names (two legs named `same` via `name: same${{ '' }}`, and a matrix leg with the same name as another job): needs results match.

## Ruled out

- `length()` in a step env: GitHub refuses the file ("Unrecognized function"), lci too. My fixture error.
- `working-directory: ${{ matrix.k }}` with `k: '.'`: `basename "$PWD"` is `.` in lci (Linux), the workspace name on GitHub.
  Known: #700 (open).
- Step `timeout-minutes: ${{ matrix.k }}` with null or `'5'`: GitHub writes an error annotation ("An error occurred when
  attempting to determine the step timeout") but runs the step; lci runs it with no annotation. Annotations: #99 area, not new.
