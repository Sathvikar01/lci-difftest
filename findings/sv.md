# SV findings: local reusable workflows (`uses: ./.github/workflows/x.yml`) on main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main is
138b83f2 (its call.go change since 6a2dd183: per-file refusal for #639).

Method:
- Earlier rounds YB, WA, SE, SN matched most of the basic area on 5b2d0a9 / 6a2dd183 (see their "Checked and
  matching"). This round looks for edges they did not try: literal `with:` values into typed inputs, the
  `jobs.*` rewrite of callee output values, joined caller/callee `if:`, callee concurrency, caller-row results.
- lci side first with `lci plan --json` per case in scratch repos (one caller per repo, because a refused call stops
  the whole run on 6a2dd183, #639), then the harness against GitHub.

## 1. Reusable call `with:` plain scalars `1_000`, `1_0.5`, `-1_0`, `0x_10`, `2026-10-12` into a string input change in lci (yaml.v3 schema); GitHub keeps the text

- OS: both. lci 6a2dd183 (run). Source main 138b83f2 and 5b2d0a9 have the same `withText` and `with:` decode (source
  check, not run on 138b83f2); not a regression.
- GitHub reads a plain `with:` scalar with YAML 1.2 core rules. `1_000`, `1_0.5`, `-1_0`, `0x_10` and `2026-10-12`
  are not core numbers or booleans, so a `string` input gets the text as written. Real numbers change on both sides
  and match: `0x10` -> `16`, `0o17` -> `15`, `010` -> `10`, `1.50` -> `1.5` (fixture `sv-lit` s.yml).
- Actual (lci): `toJSON(inputs.uN)` in the called job is `"1000"`, `"10.5"`, `"-10"`, `"16"` and
  `"2026-10-12 00:00:00 +0000 UTC"` (Go `time.Time` text). Windows and WSL, exit 0, no note.
- GitHub: `"1_000"`, `"1_0.5"`, `"-1_0"`, `"0x_10"`, `"2026-10-12"`.
- Minimal fixture `sv-min-us`, run https://github.com/sankalphs/lci-difftest/actions/runs/49221082740 (jobs
  `call / show (ubuntu-latest)` and `call / show (windows-latest)`). First seen in `sv-lit` s.yml case s09
  (`1_000`), run https://github.com/sankalphs/lci-difftest/actions/runs/49212189786.
- Repro: `git clone -b fx/sv-min-us https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`,
  then `lci logs main.yml/call/show --leg 0` on Linux or `lci logs main.yml/call/show --leg 1` on Windows (leg 0 is
  ubuntu, leg 1 is windows; the leg of the other OS is skipped).
- Minimal workflow:

```yaml
# .github/workflows/main.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/c-us.yml
    with:
      u1: 1_000        # GitHub "1_000", lci "1000"
      u5: 2026-10-12   # GitHub "2026-10-12", lci "2026-10-12 00:00:00 +0000 UTC"
# .github/workflows/c-us.yml
on:
  workflow_call:
    inputs:
      u1: {type: string}
      u5: {type: string}
jobs:
  show:
    runs-on: ubuntu-latest
    steps:
      - run: echo '${{ toJSON(inputs.u1) }} ${{ toJSON(inputs.u5) }}'
```

- Likely cause: `internal/workflow/load.go:1015` decodes `with:` with yaml.v3 into `any` and `withText`
  (`load.go:2375`) prints the Go value (`fmt.Sprint`). yaml.v3 drops `_` in numbers and reads a date as
  `time.Time`. The matrix path uses the GitHub core-schema reader of `internal/workflow/scalar.go:149` (#582); `with:`
  does not.
- Severity: medium (a wrong input value, silent; a date or a version-like value such as `1_0` changes).
- Duplicates: none (searched open and closed issues, also open #643-#690). Related open #655 (an explicit
  `!!int 1_0` tag is refused at load; another path). Related closed #582 (the same yaml.v3 schema problem in `strategy.matrix`), #605 (`1_0` in
  number fields), #70 (`1_000` into a `number` input). #260 is about `workflow_dispatch` defaults, where GitHub uses
  YAML 1.1 rules.

## 2. Matrix call: a callee output `${{ jobs.<id>.result }}` is `failure` in lci when any call leg failed; GitHub gives the result of the call leg that ended last

- OS: both. lci 6a2dd183. The `jobs.*` -> `needs` rewrite (`jobsToNeeds`) is the same in 5b2d0a9 and 138b83f2
  (source check); not a regression.
- Setup: the calling job has a matrix (`os` x `v`), `fail-fast: false`, `max-parallel: 1`. Called job `j1` fails for
  `v: a` and passes for `v: b`. Callee outputs `r: ${{ jobs.j1.result }}`, `x: ${{ jobs.j1.outputs.x }}`,
  `y: ${{ jobs.j2.outputs.y }}`. A later job prints `needs.call.outputs.*`.
- GitHub takes all outputs from the call leg that ended last (also when that leg failed):
  - `v: [a, b]` (a `b` leg ends last): `r=success`, `x=b`, `y=b`, `needs.call.result=failure`. Run
    https://github.com/sankalphs/lci-difftest/actions/runs/49222365165.
  - `v: [b, a]` (an `a` leg ends last): `r=failure`, `x=a`, `y=a`. Run
    https://github.com/sankalphs/lci-difftest/actions/runs/49222172356.
- Actual (lci, Windows and WSL, both orders): `r=failure`. `x`, `y` and `needs.call.result` match GitHub.
  lci plans one called job `call/j1` with all call legs, so `jobs.j1.result` is the job result over every leg
  (`failure` when one leg fails). Output values come from the last leg, as on GitHub; only `.result` differs.
- Also seen in `sv-mx` (no `max-parallel`; a `b` leg ended last on GitHub): `after_r1` GitHub `success`, lci
  `failure`, run https://github.com/sankalphs/lci-difftest/actions/runs/49214416279.
- Minimal fixture `sv-min-mxout` (branch `fx/sv-min-mxout`, order `v: [a, b]`).
- Repro: `git clone -b fx/sv-min-mxout https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`,
  then `lci logs main.yml/after --leg 0` on Linux or `lci logs main.yml/after --leg 1` on Windows (`DIFF::r=`).
- Minimal workflow:

```yaml
# main.yml
jobs:
  call:
    strategy:
      fail-fast: false
      max-parallel: 1
      matrix: {v: [a, b]}
    uses: ./.github/workflows/c-mxout.yml
    with: {v: '${{ matrix.v }}'}
  after:
    needs: call
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "r=${{ needs.call.outputs.r }}"   # GitHub success, lci failure
# c-mxout.yml
on:
  workflow_call:
    inputs: {v: {type: string}}
    outputs: {r: {value: '${{ jobs.j1.result }}'}}
jobs:
  j1:
    runs-on: ubuntu-latest
    steps:
      - run: test "${{ inputs.v }}" != a
```

- Likely cause: `internal/workflow/call.go:587` `jobsToNeeds` maps `jobs.j1.result` to the result of the expanded
  matrix job `call/j1`, which `internal/runner/runner.go:942` (`jobStatus(jr.Legs)`) sets over all legs. Outputs
  use the last-leg rule of `runner.go:920`; `result` has no per-leg value.
- Note: GitHub docs say the output of "the last successful completing reusable workflow" wins. The `v: [b, a]` run
  shows that a failed last leg wins too (`x=a`).
- Severity: low (a matrix call whose callee exports a job result; GitHub's value depends on leg order).
- Duplicates: none found (searched "matrix reusable output", "last successful"). Related closed #36 (outputs of a
  failed call), Sathvikar01/lci#222 (jobs in a reusable-workflow matrix read outputs from another invocation).

## Fixtures

All on branches `fx/sv-*` of sankalphs/lci-difftest. lci with `--parallel 1`. "match" = every DIFF marker and job
result equal, except the rows in "Comment candidates" and "Ruled out".

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| `sv-lit` (33 caller files: number, boolean, string literals) | exit 0, match except #70 rows and s09 (finding 1) | exit 1 (planted ubuntu job), same | 33 runs, e.g. s.yml [49212189786](https://github.com/sankalphs/lci-difftest/actions/runs/49212189786) |
| `sv-litr` (16 refused literals, one repo per file) | refused, match | refused, match | 16 runs, e.g. [49212183809](https://github.com/sankalphs/lci-difftest/actions/runs/49212183809) |
| `sv-dflt` (20 callee `default:` cases) | exit 0, match except #70 / #184 rows | exit 0, same | 20 runs, e.g. [49213303434](https://github.com/sankalphs/lci-difftest/actions/runs/49213303434) |
| `sv-out` (26 callee output values) | match | match | [49212996396](https://github.com/sankalphs/lci-difftest/actions/runs/49212996396) |
| `sv-if` (joined `if:`) | match | match | [49213002078](https://github.com/sankalphs/lci-difftest/actions/runs/49213002078) |
| `sv-sec` (secret mapping, required secret) | match | match | [49213456102](https://github.com/sankalphs/lci-difftest/actions/runs/49213456102), [49213456144](https://github.com/sankalphs/lci-difftest/actions/runs/49213456144), [49213455999](https://github.com/sankalphs/lci-difftest/actions/runs/49213455999) |
| `sv-names` (33 input/output/secret names) | accepted, match | accepted, match | 33 runs on `fx/sv-names`, all accepted |
| `sv-lim` (50 / 51 unique called workflows) | l50/n50/d50 run, l51/n51 `config.workflow_invalid`, match | same | l50 [49213769303](https://github.com/sankalphs/lci-difftest/actions/runs/49213769303), l51 [49213768589](https://github.com/sankalphs/lci-difftest/actions/runs/49213768589), n51 [49213768805](https://github.com/sankalphs/lci-difftest/actions/runs/49213768805) |
| `sv-mx` (matrix caller, callee `needs`) | match except `after_r1` (finding 2) | same | [49214416279](https://github.com/sankalphs/lci-difftest/actions/runs/49214416279) |
| `sv-coll` (caller job id = callee job id) | match | match | [49214410280](https://github.com/sankalphs/lci-difftest/actions/runs/49214410280) |
| `sv-str` (20 string `with:` forms) | match | match | [49214557992](https://github.com/sankalphs/lci-difftest/actions/runs/49214557992) |
| `sv-min-mxout` (minimal fixture of finding 2; `v: [b, a]` then `v: [a, b]`) | `[b, a]` match; `[a, b]` `r` differs | same | [49222172356](https://github.com/sankalphs/lci-difftest/actions/runs/49222172356), [49222365165](https://github.com/sankalphs/lci-difftest/actions/runs/49222365165) |
| `sv-min-us` (minimal fixture of finding 1) | 5 markers differ | 5 markers differ | [49221082740](https://github.com/sankalphs/lci-difftest/actions/runs/49221082740) |

## Comment candidates

- **#70** (checked on main 6a2dd183): more literal `with:` values and callee `default:` values pass in lci; GitHub
  refuses the workflow before the run (startup_failure, "Unexpected value '<v>'"). lci runs the call green (exit 0)
  on Windows and WSL. GitHub takes only a YAML number for a `number` input (also `0x10`, `0o17`, `007`, `.5`, `+1`,
  `1E3`, `0x1p4`) and only a YAML boolean for a `boolean` input (`true`, `True`, `TRUE`, `false`, `False`).
  lci checks the text: `strconv.ParseFloat` accepts `Inf`, `NaN`, `infinity`, `-Inf`, and `strings.EqualFold` accepts
  any letter case. A quoted string never fits, also when it looks like the type.

  | where | value | type | GitHub | lci (`toJSON(inputs.v)`) |
  |---|---|---|---|---|
  | `with:` | `Inf` / `NaN` / `infinity` / `-Inf` | number | startup_failure [49212190011](https://github.com/sankalphs/lci-difftest/actions/runs/49212190011) / [49212189751](https://github.com/sankalphs/lci-difftest/actions/runs/49212189751) / [49212189570](https://github.com/sankalphs/lci-difftest/actions/runs/49212189570) / [49212189593](https://github.com/sankalphs/lci-difftest/actions/runs/49212189593) | runs: `Infinity` / `NaN` / `Infinity` / `-Infinity` |
  | `with:` | `' 5'` (quoted) | number | startup_failure [49212189597](https://github.com/sankalphs/lci-difftest/actions/runs/49212189597) | runs: `5` |
  | `with:` | `tRue` / `fAlse` | boolean | startup_failure [49212190097](https://github.com/sankalphs/lci-difftest/actions/runs/49212190097) / [49212189866](https://github.com/sankalphs/lci-difftest/actions/runs/49212189866) | runs: `true` / `false` |
  | `with:` | `'true'` / `'TRUE'` / `'false '` (quoted) | boolean | startup_failure [49212189815](https://github.com/sankalphs/lci-difftest/actions/runs/49212189815) / [49212189934](https://github.com/sankalphs/lci-difftest/actions/runs/49212189934) / [49212189976](https://github.com/sankalphs/lci-difftest/actions/runs/49212189976) | runs: `true` / `true` / `false` |
  | `default:` | `Inf` / `NaN` | number | startup_failure "Error from called workflow ... (Line: 7, Col: 18): Unexpected value 'Inf'" [49213303625](https://github.com/sankalphs/lci-difftest/actions/runs/49213303625) / [49213303239](https://github.com/sankalphs/lci-difftest/actions/runs/49213303239) | runs: `Infinity` / `NaN` |
  | `default:` | `' 5'` (quoted) | number | startup_failure [49213303419](https://github.com/sankalphs/lci-difftest/actions/runs/49213303419) | runs: `null` |
  | `default:` | `${{ '5' }}` | number | startup_failure [49213303348](https://github.com/sankalphs/lci-difftest/actions/runs/49213303348) | runs: `5` |
  | `default:` | `1_000` | number | startup_failure [49213303273](https://github.com/sankalphs/lci-difftest/actions/runs/49213303273) | runs: `1000` |
  | `default:` | `tRue` / `'true'` / `${{ 'true' }}` / `fAlse` | boolean | startup_failure [49213303313](https://github.com/sankalphs/lci-difftest/actions/runs/49213303313) / [49213303309](https://github.com/sankalphs/lci-difftest/actions/runs/49213303309) / [49213303265](https://github.com/sankalphs/lci-difftest/actions/runs/49213303265) / [49213303295](https://github.com/sankalphs/lci-difftest/actions/runs/49213303295) | runs: `true` / `true` / `true` / `false` |
  | `with:` | `.inf` / `-.inf` / `.nan` / `1e400` | number | the run starts, but no called job starts a step; after 45 min each job fails "The hosted runner lost communication with the server", run `failure` ([49212189648](https://github.com/sankalphs/lci-difftest/actions/runs/49212189648) / [49212189610](https://github.com/sankalphs/lci-difftest/actions/runs/49212189610) / [49212189674](https://github.com/sankalphs/lci-difftest/actions/runs/49212189674) / [49212189873](https://github.com/sankalphs/lci-difftest/actions/runs/49212189873)) | runs green: `Infinity` / `-Infinity` / `NaN` / `Infinity` |

  The last row is a GitHub platform fault (a non-finite number in the job message), not a load check. It is still a
  false green: GitHub cannot run such a call. Low priority.

  Matching (both accept, same value): `with:` `0x1p4` (16), `0o17` (15), `0x10` (16), `007` (7), `+1`, `.5`, `1E3`,
  `5.`, `1.5e+3`, `010` (10), `0o10` (8), `True`/`TRUE`/`False`; `default:` `${{ 5 }}`, `0x10`, `0o17`,
  `${{ true }}`, `True`. Both refuse: `with:` `yes`, `Yes`, `on`, `ON`, `off`, `y`, `1`, `''`, `~`, `'0x10'`,
  `1:30`, `true` into number, `0b11` (a YAML error on both sides).
  Shape (one caller file per value; fixtures `sv-lit`, `sv-dflt`; lci needs one repo per refused file on 6a2dd183,
  see #639):

  ```yaml
  # caller
  jobs:
    call:
      uses: ./.github/workflows/c-boolean.yml
      with:
        v: tRue          # or 'true', Inf (number), ...
  # callee
  on:
    workflow_call:
      inputs:
        v: {type: boolean}     # default: tRue gives the same result
  ```

  Commands: `git clone -b fx/sv-lit https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`
  (exit 0; GitHub fails the files b00 b01 b04 b05 b07 n00-n03 n05 n06 n12); the same with `fx/sv-dflt` (GitHub fails
  d00 d01 d02 d04 d05 d08 d09 d10 d12). Likely cause: `internal/workflow/call.go:688` `literalFits` (text test; also
  used for `default:` in `internal/workflow/load.go:2331`). 5b2d0a9 has the same `literalFits` (not a regression).

- **#184** (checked on main 6a2dd183): a string input whose `default:` is a non-string expression keeps the type.
  Callee `inputs: {v: {type: string, default: '${{ 5 }}'}}`, caller passes nothing, the called job prints
  `toJSON(inputs.v)`: GitHub `"5"` ([49213303434](https://github.com/sankalphs/lci-difftest/actions/runs/49213303434),
  fixture `sv-dflt` file d14), lci `5` (Windows and WSL). The `with:` form of #184 is fixed. Likely cause:
  `internal/planner/plan.go:554` sends a default expression to `typedInput`, which keeps the value for a string input
  (the `with:` path uses `typedExpression`). Command: `git clone -b fx/sv-dflt https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`.

- **#182** (checked on main 6a2dd183 and source main 138b83f2): `github.job` in an `on.workflow_call.outputs.*.value`
  is still the caller job id in lci. The default and `with:` parts of #182 are fixed. Callee output
  `o: {value: 'g-${{ github.job }}-${{ jobs.show.outputs.x }}'}`, caller job `call`, a later job prints
  `needs.call.outputs.o`: lci `g-call-ax` (Windows, 138b83f2 build). GitHub gives an empty `github.job` there:
  minimal `fx/yb-min-gjob` (`o: {value: "o-${{ github.job }}-${{ jobs.show.outputs.x }}"}`) prints `out=o--x` in
  job `use`, run https://github.com/sankalphs/lci-difftest/actions/runs/47800128288. Round YB case c12 `o12`
  (`g-${{ github.job }}`): GitHub `g-` (run https://github.com/sankalphs/lci-difftest/actions/runs/47778360817),
  lci `g-call` (rerun on 6a2dd183, Windows and WSL). Command:
  `git clone -b fx/yb-min-gjob https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`, then
  `lci logs main.yml/use` (look for `DIFF::out=`).

## Notes

- `harness/difftest.py all` starts the Windows and the WSL run at the same time. To keep one lci run at a time, I ran
  `publish`, `win`, `linux`, `gh`, `compare` one after the other.
- A non-finite number into a `number` input (`.inf`, `-.inf`, `.nan`, `1e400`) makes the GitHub run hang for 45 min
  (see #70 row). Such fixtures keep a harness `gh` step busy past a 40 min limit.
- On 6a2dd183 one refused call file stops the whole run (#639), so the refused literal cases need one repo per file.
  Main 138b83f2 refuses per file.
- GitHub reads a plain `with:` scalar with YAML 1.2 core rules: `0x10` -> `16`, `0o17` -> `15`, `010` -> `10`,
  `007` -> `7`, `yes` / `on` / `1:30` stay text. This differs from the `workflow_dispatch` default rules of #260.

## Checked and matching

- Callee output values (`sv-out`, run [49212996396](https://github.com/sankalphs/lci-difftest/actions/runs/49212996396)): the
  `jobs.*` rewrite of `on.workflow_call.outputs.*.value` with `jobs['a'].outputs['x']`, `jobs[inputs.k]`, `jobs`
  text inside a string literal with a `''` escape, `}}` inside a literal, two `${{ }}` parts, a job id `my-jobs`,
  a job id `jobs`, `_u`, `JOBS`-style case (`jobs.A.outputs.X`), `(jobs).a`, `jobs[ 'a' ]`, `fromJSON(toJSON(jobs))`,
  `contains(toJSON(jobs), ...)`, `join(jobs.*.outputs.x, ',')`, a nested-call job (`jobs.c.outputs.w`,
  `jobs.c.result`), a skipped job, a `continue-on-error` matrix job, a missing output, `'jobs.a'` literal, a
  quoted value with text after the expression. All 26 values, `needs.call.result` and `join(needs.*.result)` are
  equal on both hosts.
- Joined `if:` of calling job and called jobs (`sv-if`, run [49213002078](https://github.com/sankalphs/lci-difftest/actions/runs/49213002078)): caller
  `always()` / no `if:` / `failure()` after a failed need, a call after a skipped call (`always()`), a call after a
  call that ran on `failure()` (skipped: an ancestor failed), `if: ${{ false }} && ${{ false }}` and
  `if: ${{ needs.ok.result }} == 'nope'` on a calling job (text, so true: the call runs); callee jobs `failure()`,
  `success()`, `always() && !cancelled()` below a root job; `needs.<call>.result` of each call. All equal.
  The Windows `pre` leg is `cancelled` on GitHub (fail-fast after the ubuntu leg) and `failure` in lci
  (`--parallel 1` runs legs one by one): timing, not compared.
- Secrets (`sv-sec`, runs [49213456102](https://github.com/sankalphs/lci-difftest/actions/runs/49213456102),
  [49213456144](https://github.com/sankalphs/lci-difftest/actions/runs/49213456144),
  [49213455999](https://github.com/sankalphs/lci-difftest/actions/runs/49213455999)): a mapping key in other case
  (`MySec:`, `MYSEC:`) for a declared `mysec`, read as `secrets.mysec` / `MYSEC` / `MySec`; a `required: true` secret
  given as `${{ secrets.SV_NOPE_UNSET }}` (unset) or `''`: GitHub runs the call with an empty secret, as lci does;
  an optional secret from `format()`; `toJSON(secrets.opt)` of an unset optional secret. Only lengths were printed.
- Names (`sv-names`, 33 runs on `fx/sv-names`, all `skipped` = accepted): input, output and secret names `1a`, `a.b`,
  `a b`, `-a`, `_a`, `ä`, `a-`, `A_B-c`, `a:b`, `a$`, `a/b`. GitHub accepts every one, as lci does.
- Limits (`sv-lim`): 50 unique called workflows (flat `l50`, through one hub `n50`, 50 unique + a repeat `d50`)
  run on GitHub; 51 (`l51`, `n51`) fail ("invalid workflow file"). lci: see Fixtures.
- Literal values that GitHub refuses and lci refuses too (`sv-litr`, 16 caller files, each GitHub run
  `startup_failure` or a YAML failure, lci `config.workflow_invalid` or invalid file on Windows and WSL, one repo
  per file): boolean `yes`, `1`, `on`, `y`, `~`, `''`, `Yes`, `ON`, `off`; number `''`, `true`, `0b11`, `'0x10'`,
  `~`, `1:30`; string `0b11` (YAML error on both).
- Regression sweep on main 6a2dd183 (old GitHub runs of round YB, lci rerun per case file, Windows and WSL, driver
  `sv_tool.py`, a copy of the YB driver): `yb-fuzz1` (30 case files) and `yb-bad1` (52 load cases). No new difference. Fixed since
  5b2d0a9: c03/c05 (#182 default part), c06-c09 (#317). Left: c12 `o12` (see the #182 comment candidate),
  c13/c14/c21 `workflow_ref` (tool artifact, YB "Ruled out"), c18 legs (YB "Ruled out"), c21/c29 name keys.
- Regression sweep, harness fixtures of round WA (lci rerun on main, compared with the old GitHub runs): wa-types,
  wa-matout, wa-dyn, wa-if2, wa-strat, wa-dual, wa-sec. No new difference; the #37 / #39 / #66 rows of the old
  reports are gone. New only: the caller rows `ub`/`uc`/`ue`/`wb` of wa-types are `failure` (ADR 0136); their
  called job `flaky` fails on GitHub too, so this is right.

## Ruled out

- `sv-if`: the Windows `pre` leg is `cancelled` on GitHub (fail-fast) and `failure` in lci. Timing.
- Harness rows "`main.yml/call`: only in lci": lci reports a caller row; GitHub has no job for it. Naming.
- `sv-lit` and `sv-coll` Linux exit 1: a planted ubuntu-only failing job, the same on GitHub.
