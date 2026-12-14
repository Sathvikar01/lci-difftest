# SC findings: workflow loader and expression neighbours (main 6a2dd183)

lci: Windows `lci 0.0.0-dev+abdb238b` (same tree as main 6a2dd183), WSL `~/.local/bin/lci` 6a2dd183.
Regression check: `%TEMP%\sc-old\lci-old.exe`, built offline from `git archive 5b2d0a9` (Windows only).

Method:
- Driver `findings/sc_tool.py`. `all <fixture>`: publish (harness), full lci run on Windows, then in WSL (one run at a
  time, `--parallel 1`, `findings/sc_local.py`), GitHub, harness compare, plus a load table per workflow file.
- `findings/sc_wfloop.py` (steps `wfwin`, `wflinux`, `wfold`): one clone, then one lci run per workflow file with the
  other workflow files deleted. This is necessary because one invalid file or one plan-time expression error stops the
  whole lci run. `mall <fixture>` = publish, wfwin, wflinux, wfold (5b2d0a9), GitHub, `errs`.
- `errs` reads the `(Line: N, Col: M)` texts from the public run page of runs with no jobs. The text prefix tells a
  file error ("The workflow is not valid", "Invalid workflow file") from a job error ("Error when evaluating 'X' for
  job 'j'"). A GitHub run with no jobs is NOT always an invalid file: see Ruled out.
- `findings/sc_mintable.py <fixture>` prints GitHub | lci Windows | lci Linux | lci 5b2d0a9 per file.
- Generators: `sc_gen_load1.py` (sc-load1..3), `sc_gen_expr.py` (sc-expr1, sc-expr2), `sc_gen_typed.py`
  (sc-typed1), `sc_gen_load4.py` (sc-load4), `sc_gen_min.py` (sc-min-* except sc-min-mxtyped).
  `sc-min-mxtyped/mx.yml` is the `mx` job of sc-typed1 `typed.yml` without the `.inf`/`.nan` values, cut by a
  one-off script. `sc_cmpwf.py` compares markers per leg.

## 1. (main only) An explicit `!!int 1_0` or `!!float 1_0.5` tag is refused at load; GitHub reads 10 and 10.5 and runs the file

- OS: both. Severity: medium. A valid file is refused (`config.workflow_invalid`, exit 2), and the whole run stops.
- Regression evidence: `timeout-minutes: !!int 1_0` (g5). GitHub runs green
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136238240). 5b2d0a9 runs it green too. Main refuses it.
- Other cases:
  - `env: X: !!int 1_0`: GitHub gives `X=10` (https://github.com/sankalphs/lci-difftest/actions/runs/49136238221).
  - `env: X: !!float 1_0.5`: GitHub gives `X=10.5` (https://github.com/sankalphs/lci-difftest/actions/runs/49136238261).
  - 5b2d0a9 ran these two files but gave the text `1_0` and `1_0.5`, so it was wrong there too. Main refuses them.
  - First seen: sc-load2 `t15.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/49134187457.
- lci main (Windows and WSL): `g1.yml:10: The value '1_0' on line 10 and column 10 is invalid for the type
  'tag:yaml.org,2002:int'` (also for `!!float 1_0.5` and the timeout form).
- Likely origin: the tag checks of 3f835914 "YAML tags type a plain scalar; refuse the tags GitHub refuses" or 81d7bc6b
  "refuse signed and upper-case hex and octal scalars". Both are after 5b2d0a9 and carry the error text (`git log -S`).
- Matching neighbours (both refuse, GitHub has no jobs): `!!int 0x_1F`, `!!int +0x10`, `!!int 0b10`, `!!int 1:30`.
  5b2d0a9 accepted `0x_1F`, `+0x10` and `0b10`, so main fixed those.
- ADR 0087 says an explicit core tag on a value of another type is an error "as in YamlObjectReader". GitHub's
  explicit-tag reader accepts `_` digit separators in `!!int` and `!!float`, so `1_0` is of the tag's type.
- Minimal fixture: `sc-min-tagint` (g1, g2, g5 differ; g3, g4, g6, g7 match).

```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    env:
      X: !!int 1_0
    steps:
      - run: echo "X=$X"   # GitHub: X=10; lci main: load error
```

## 2. A reusable-workflow input type written with capitals (`type: Number`, `type: STRING`) refuses the callee at load; GitHub runs the call when no value is given

- OS: both. Severity: low. 5b2d0a9 gives the same error (not a regression).
- GitHub: a callee with `inputs: {n: {type: Number}}` and a call with no `with:` runs green, `toJSON(inputs.n)` =
  `null` (https://github.com/sankalphs/lci-difftest/actions/runs/49189178844; `type: STRING`:
  https://github.com/sankalphs/lci-difftest/actions/runs/49189178786). First seen: sc-load4 r05,
  https://github.com/sankalphs/lci-difftest/actions/runs/49135066025.
- lci (Windows, WSL and 5b2d0a9): `t1-callee.yml:6: Expected string got Number (column 15)`,
  `config.workflow_invalid`, exit 2.
- The new part is only "a valid callee is refused". That the refusal stops every other workflow is open #639.
- Neighbour that matches: with a value (`with: {n: 5}`) GitHub also refuses the call: startup failure `Unexpected
  defined type 'Number' when converting input value for 'n'`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136808179, `sc-min-callin` c4, c5).
- ADR 0078 says nothing about the case of the type name.
- Minimal fixture: `sc-min-calltype` (t1, t2, ok.yml).

```yaml
# .github/workflows/t1.yml
on: push
jobs:
  c:
    uses: ./.github/workflows/t1-callee.yml
# .github/workflows/t1-callee.yml
on:
  workflow_call:
    inputs:
      n:
        type: Number
jobs:
  cj:
    runs-on: ubuntu-latest
    steps:
      - run: echo "n=${{ toJSON(inputs.n) }}"   # GitHub: n=null; lci: load error, exit 2
```

## Fixtures

| fixture | content | windows | linux |
|---|---|---|---|
| sc-smoke | driver check (ok, `timeout-minutes: 1_0`, exit 3) | match | match |
| sc-load1 | numbers, booleans, empty and null fields (57 files) | see #606, #104 | same |
| sc-load2 | tags, `<<`, duplicate keys, anchors, `if:` forms (56 files) | finding 1, #551 | same |
| sc-load3 | expression literals and syntax at load (51 files) | #594, ADR gap | same |
| sc-expr1, sc-expr2 | about 330 expressions, runner (step env) and server (matrix) rules | #239, #81, #298 | same |
| sc-typed1 | typed plain scalars in 12 places; 16 risky values, null forms | #606 (q11) | same |
| sc-load4 | composite action.yml (k01-k25), reusable inputs (r01-r25) | finding 2, #70, #639 | same |
| sc-min-hexfloat | hex-float forms | #606 | same |
| sc-min-nan | `.NaN` timeouts | #104 | same |
| sc-min-litbool | literal non-booleans in job fields | match | match |
| sc-min-merge2 | `<<` placements | #551 | same |
| sc-min-tagint | explicit tags with `_` | finding 1 | same |
| sc-min-neginf | `-Infinity`, `-NaN` | ADR 0024 gap | same |
| sc-min-bighex | hex literals above 32 bits | #594 | same |
| sc-min-srvfold | Unicode case in server rules | #239 | same |
| sc-min-negstr | unary minus on non-numbers | match | match |
| sc-min-srverr | `format`/`case` error in a matrix | #298 | same |
| sc-min-srvjson | `fromJSON` in server rules | #81 | same |
| sc-min-mxtyped | typed matrix values without `.inf`/`.nan` | match | match |
| sc-min-callin | number inputs: quoted, `1_0`, capital types with a value | #70 | same |
| sc-min-calltype | capital input types, call with no value | finding 2 | same |

## Comment candidates

- **#606** (checked on main 6a2dd183): hex floats outside the lower-case unsigned form are still not read as numbers.
  GitHub runs `timeout-minutes: 0x1P4` (https://github.com/sankalphs/lci-difftest/actions/runs/49136209291), step
  `timeout-minutes: 0X1p4` (https://github.com/sankalphs/lci-difftest/actions/runs/49136209355), `+0x1p4`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136209374) and `max-parallel: 0x.8p1`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136209324). lci refuses each file: `Unexpected value
  '0x1P4'` (also a callee `timeout-minutes: 0x1P4`, sc-load4 r23, GitHub green). In `env:`, GitHub gives
  `0x1P4`=16, `0X1p4`=16, `+0x1p4`=16, `0x.8p1`=1, `0x1p+4`=16, `0x1.p1`=2 (run 49136209291) and `-0x1p4`=-16
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136209411); lci keeps the text (`-0x1p4`; `0x1P4` in
  sc-typed1 q11, https://github.com/sankalphs/lci-difftest/actions/runs/49135058857). ADR 0161 says "0X1p4, 0x1P4 and
  -0x1p4 stay strings; no run shows GitHub's result": these runs now show it. Fixture `sc-min-hexfloat`.
- **#104** (checked on main 6a2dd183): `.NaN` in a timeout. GitHub runs job `timeout-minutes: .NaN`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136214746) and `cancel-timeout-minutes: .NAN`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136214754) green. lci fails the job
  (`job timeout-minutes: "NaN" is not a positive number of minutes`) and refuses the cancel-timeout file at load
  (`cannot unmarshal !!str `NaN` into float64`). Step `timeout-minutes: .nan` matches. Fixture `sc-min-nan`.
- **#551** (checked on main 6a2dd183): more places where GitHub reads `<<` as a plain key and lci refuses the file with
  "GitHub does not support YAML merge keys": a matrix `include` entry key (GitHub `matrix['<<']` = `x`,
  https://github.com/sankalphs/lci-difftest/actions/runs/49136229374), a service id
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136229409), a service `env` key
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136229356), an unquoted `workflow_dispatch` input name
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136229361) and a `workflow_call` secret name with a
  `secrets: {<<: x}` call (https://github.com/sankalphs/lci-difftest/actions/runs/49136229428). 5b2d0a9 also refuses.
  An `exclude` entry `<<` is refused by both (GitHub: "Matrix exclude key '<<' does not match any key within the
  matrix"). Fixture `sc-min-merge2`.
- **#594** (checked on main 6a2dd183): hex literals above 32 bits in server rules. `if: 0x100000000 > 0`: GitHub runs
  the job (https://github.com/sankalphs/lci-difftest/actions/runs/49136246652); lci skips it (skip:if-false, exit 0,
  silent). Job `name: b2 ${{ 0x100000000 }}`: GitHub job `b2 4294967296`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136246668); `${{ 0x7FFFFFFFFFFFFFFF }}`: GitHub
  `b3 9.22337203685478E+18` (https://github.com/sankalphs/lci-difftest/actions/runs/49136246720). lci fails both jobs:
  `Unexpected symbol: '0x100000000'`. In a step `env:` both sides fail (match). 5b2d0a9 refused all four files at
  load. Fixture `sc-min-bighex`.
- **#298** (checked on main 6a2dd183; also #135): an evaluation error in `strategy.matrix` stops the whole lci run with
  `config.expression_invalid` (exit 2, no workflow runs). GitHub fails only that job: "Error when evaluating
  'strategy' for job 'j'. (Line: 7, Col: 13): Error from function 'format': The following format string references
  more arguments than were supplied: {1}" (https://github.com/sankalphs/lci-difftest/actions/runs/49136263684),
  `case(1, 'a', 'b')` (https://github.com/sankalphs/lci-difftest/actions/runs/49136263620), and `ok.yml` in the same
  push runs green (https://github.com/sankalphs/lci-difftest/actions/runs/49136263652). Same for a matrix vector that
  is `[]` ("Matrix vector 'z4' does not contain any values", https://github.com/sankalphs/lci-difftest/actions/runs/49135054622)
  and sc-expr2 s-fn / s-fnb. The whole-run stop: a full lci run of `sc-min-srverr` on Windows (`out_sc_11.log`),
  and the full sc-expr1 runs on Windows and WSL (`out_sc_3.log`: `config.expression_invalid` on s-fn, no job ran).
  5b2d0a9 also stops the run. ADR 0025 names some matrix errors (an exclude key that is not a matrix key) as
  `config.expression_invalid`. Fixture `sc-min-srverr`.
- **#239** (checked on main 6a2dd183): GitHub's SERVER rules fold the case pairs that #239 removed. Job
  `if: "'K' == 'k'"` (Kelvin sign U+212A): GitHub runs the job, lci skips it. Job name
  `${{ 'K'=='k' }} ${{ 'ẞ'=='ß' }} ${{ 'Å'=='å' }} ${{ 'Ω'=='ω' }} ${{ 'ſ'=='s' }} ${{ 'İ'=='i' }} ${{ 'k'<'K' }}`
  (U+212A, U+1E9E, U+212B, U+2126, U+017F, U+0130): GitHub `true true true true true false true`, lci
  `false false false false false false true`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136251743). The same expressions in a step give
  `false,...,false,true` on both (match). 5b2d0a9 behaves as main. ADR 0024 describes `OrdinalIgnoreCase` for
  comparisons but says nothing about a different server rule. Fixture `sc-min-srvfold`.
- **#81** (checked on main 6a2dd183): `fromJSON` in SERVER rules is strict JSON on GitHub; lci uses the lenient runner
  reader there too. GitHub job errors: matrix `fromJSON('NaN')` "Unexpected symbol: 'NaN'"
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136269593), job name `fromJSON('0x10')` "Invalid number
  syntax: '0x10'" (https://github.com/sankalphs/lci-difftest/actions/runs/49136269638), matrix
  `fromJSON('undefined')` (https://github.com/sankalphs/lci-difftest/actions/runs/49136269547). Job
  `if: fromJSON('Infinity') > 0`: GitHub skips the job (https://github.com/sankalphs/lci-difftest/actions/runs/49136269607).
  lci runs all four jobs green (`n-16`, matrix leg `NaN`). sc-expr2 s-fn adds `1e400`, `-1e400`, `Infinity`,
  `-Infinity`, `1_0` and `"\x41"` (https://github.com/sankalphs/lci-difftest/actions/runs/49135505126). In a step,
  `fromJSON('NaN')` is `NaN` on both (https://github.com/sankalphs/lci-difftest/actions/runs/49136269541).
  5b2d0a9 refused these with `config.expression_invalid` (whole run). ADR 0024 describes the lenient reader
  (#81) and says nothing about server rules. Fixture `sc-min-srvjson`.
- **#70** (checked on main 6a2dd183): a plain YAML string into a `number` input still passes. GitHub startup
  failure: callee `default: '5'` ("Error from called workflow ... (Line: 7, Col: 18): Unexpected value '5'",
  https://github.com/sankalphs/lci-difftest/actions/runs/49136808170), caller `with: {n: '5'}`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49136808162) and `with: {n: 1_0}` ("Unexpected value
  '1_0'", https://github.com/sankalphs/lci-difftest/actions/runs/49136808153). lci runs the call green with
  `inputs.n` = 5 and 10 (exit 0). ADR 0078 says "a `with:` text with no expression is converted to the input type";
  GitHub converts only a YAML number. 5b2d0a9 also accepts. Fixture `sc-min-callin` c1-c3.

## Notes

- Known open issue: **#639** (call refused at plan time stops the whole run). sc-load4 r16 (`with: {n: ${{ '5' }}}`,
  GitHub "The workflow is not valid ... Unexpected value '5'") and r09 (`with: {b: ${{ 1 }}}`, GitHub job error
  "evaluate reusable workflow inputs: ... Unexpected value '1'") stop the whole lci run with `config.expression_invalid`.
  r08 (`with: {b: yes}`) and r19 (callee boolean `default: yes`) stop it with `config.workflow_invalid`.
- GitHub hangs: a matrix with `.inf`/`.nan` values (sc-typed1 `mx`, run 49135058770), a callee number input
  `default: .nan` (sc-load4 r20, run 49135066593) and `with: {n: .inf}` (r21, run 49135066077) kept the job
  `in_progress` with 0 steps for more than 10 minutes. I cancelled the runs. lci runs them green. A hang has no lci
  equivalent, so this is not reported as a bug. The same matrix without those values matches (`sc-min-mxtyped`).
- The 5b2d0a9 build also refuses step-level `timeout-minutes: 0X1p4` and `.nan` with "Unknown Property run"; main fixed it.
- The sc-smoke and sc-load1..3 "match" rows were judged before I saw that a GitHub run with no jobs can be a job
  error, not an invalid file. Each of those files has one job, so these rows compare only "no job ran" on both sides.
- WSL ran for all fixtures. Nothing was installed. No environment, secret, variable or tag was created.

## Checked and matching

- Load: duplicate keys (case and typed), `needs: [a, A]`, anchors and aliases, core and unknown tags (except finding 1),
  `if:` forms (null, empty, `${{ }}`, literals), empty and null fields (`needs: []`, `environment: ''`,
  `container: ~`, `run-name: ''`), 1e309 / 0o40000000000 / 0b101 / `0x` / `1e` / `TRUE` / `Null` refused on both,
  1e-400 / 0xFFFFFFFF / `Infinity` / `NaN` / `1.e5` / 9007199254740993 / `GITHUB.ref` / `fromjson` / `env.a-b` / `00`
  accepted on both, all sc-load3 syntax errors and parameter-count errors.
- Literal non-booleans and non-numbers in job `continue-on-error`, `cancel-in-progress`, `fail-fast`, `max-parallel`,
  `timeout-minutes`, `cancel-timeout-minutes` (`sc-min-litbool`): same outcome on both.
- Unary minus on a string, a boolean and a context (`sc-min-negstr`): refused on both.
- About 330 expression cases (format, fromJSON, toJSON, contains, startsWith, endsWith, join, case, comparisons and
  coercion, object filters, literals, escapes) in step env: all values match on Windows and Linux (sc-expr1, sc-expr2).
  Server values match except #239 and #81.
- Typed plain scalars in workflow env, step env, composite `with:`/defaults/outputs, working-directory, matrix values
  and keys, job outputs, callee input defaults and outputs, job names (sc-typed1, sc-min-mxtyped): all match except q11.
- Composite action.yml cases k01-k25 (sc-load4, Linux): the job conclusions match (13 failures, 12 passes). Only
  conclusions were compared; lci gave no error text for the failed jobs.
- Reusable inputs r01, r03, r04, r06, r11-r15, r17, r18, r22, r24: match.

## Ruled out

- C3 (`${{ 1 }}`, `${{ 0.0 }}`, `${{ null }}`, `${{ true }}` in job continue-on-error, cancel-in-progress,
  timeout-minutes, cancel-timeout-minutes): GitHub fails only the job ("Error when evaluating 'continue-on-error'
  for job 'j'", run 49136221379 with a second job that runs green). lci also fails only that job. Match. The sc-load1
  table showed "INVALID" only because the run had no other job.
- `-Infinity` (`${{ -Infinity }}` in env, job name, `if: -Infinity < 0`, matrix): GitHub runs, lci refuses. ADR 0024
  documents it ("`-Infinity` has no act form and is still refused"). Runs 49136241251, 49136241252, 49136241378.
- `${{ -'1' }}` (sc-load3 x45 had no GitHub run): the minimal fixture shows GitHub refuses it too (run 49136260076).
