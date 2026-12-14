# SZ findings: local composite actions (`uses: ./path`) on current main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main is
138b83f2; its delta from 6a2dd183 in this area (`git log 6a2dd183..138b83f2 -- internal/runner/action.go
internal/workflow/action.go`) is only the posts of node actions in composites (f06bf897, 1a72f002), outside this
shell-only area, so no 138b83f2 build was made.

Method:
- Area: local composite actions. Earlier waves VS (composite deep) and XL (local-action fuzz) covered status
  functions, env layers, GITHUB_ENV/PATH, working-directory, nesting, self-recursion with a stop, input defaults
  with contexts, undeclared `with:` keys, deprecationMessage. This round tests what they did not: the type of
  `inputs.*` and of outputs, inner GITHUB_OUTPUT of steps without a declared output, `uses:` path forms (blanks,
  dots, unicode, spaces, root, outside the workspace), `hashFiles` inside a composite, GITHUB_STATE inside a
  composite, empty and repeated inputs, schema keys of composite steps, expression errors in each field of an inner
  step, `github.action_path` in step `env:`/`if:`, expressions in `uses:`, unbounded recursion.
- Generator: `findings/sz_gen.py <fixture>`. Driver: `sh findings/sz_run.sh <fixture>...` (publish, lci Windows,
  lci WSL, one lci run at a time, then `findings/sz_gh.py`: the harness `gh` + `compare` with a 120 s limit per
  job-log download). Logs: `findings/out_sz_1.log` (sz-comp1), `out_sz_2.log` (sz-comp2, sz-min-outobj),
  `out_sz_3.log` (sz-comp3, sz-min-usestrim, sz-min-usesexpr), `out_sz_4.log` (sz-min-envfail).

## 1. A composite action output whose `value:` is an object or array passes as JSON text; GitHub fails the step ("A mapping was not expected") and drops all outputs

- OS: both. lci 6a2dd183. 5b2d0a9 has the same code (`internal/runner/action.go:334-339` of 5b2d0a9), so not a regression.
- Minimal fixture: `sz-min-outobj`.

```yaml
# .github/actions/o/action.yml
name: o
outputs:
  obj: {value: "${{ fromJSON('{\"a\":1}') }}"}
  arr: {value: "${{ fromJSON('[1,2]') }}"}
  txt: {value: plain}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::inner=ran"
# workflow (matrix ubuntu-latest, windows-latest)
      - uses: actions/checkout@v4
      - id: o
        continue-on-error: true
        uses: ./.github/actions/o
      - if: always()
        run: |
          echo "DIFF::outcome=${{ steps.o.outcome }}"
          echo "DIFF::obj=${{ steps.o.outputs.obj }}"
          echo "DIFF::arr=${{ steps.o.outputs.arr }}"
          echo "DIFF::txt=${{ steps.o.outputs.txt }}"
```

- Steps: `python harness/difftest.py all sz-min-outobj` (or run `lci run --json --no-cache` in a clone of branch
  `fx/sz-min-outobj`).
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/49229955162, jobs 151451301597 ubuntu,
  151451301103 windows): the inner step runs, then the step fails with
  `##[error]The template is not valid. <workspace>/./.github/actions/o/action.yml (Line: 3, Col: 16): A mapping was not
  expected,<workspace>/./.github/actions/o/action.yml (Line: 4, Col: 16): A sequence was not expected` (one output per
  action in sz-comp1, run 49223536536 jobs 151430468343 / 151430468310, gives the same texts). `outcome=failure`, and
  every output is empty, also the plain `txt`.
- Actual (lci, Windows and WSL): `outcome=success`, `obj={"a":1}`, `arr=[1,2]`, `txt=plain`; no error, no annotation.
- Likely cause: `internal/runner/action.go:518` (`composite`): the output value goes through `expr.InterpolateString`,
  which writes an object or array as JSON; there is no type check as for job outputs (`internal/runner/control.go:191`,
  the #235 fix) and the plan (`internal/planner/plan.go:289`).
- Severity: medium (false green: an action that returns an object or array by mistake passes in lci).
- Duplicates: none (sankalphs/lci titles with output + object/array/mapping; Sathvikar01/lci "composite output object",
  "output mapping was not expected"). Related closed #235 (job outputs object/array; fixed only for job outputs), #249
  (output without value).

## 2. A step `uses: ' ./path'` (leading blank) refuses the whole workflow file (5b2d0a9: a gap); GitHub trims the value and runs the local action

- OS: both. lci 6a2dd183. 5b2d0a9 had no load check for a step `uses:` (`git log -S"Expected format {org}/{repo}"`:
  added in 07150eb1, the #318 fix, after 5b2d0a9; that commit trims a job `uses:` but not a step `uses:`). On 5b2d0a9 the
  value has no `./` prefix and no `@`, so the step was `unsupported:invalid-step` (a gap; the action did not run either,
  other jobs ran). Not labelled "(main only)" because 5b2d0a9 did not run the action, but main now loses the whole file.
- Minimal fixture: `sz-min-usestrim` (four workflow files, one case each).

```yaml
# lead.yml (matrix ubuntu-latest, windows-latest)
      - uses: actions/checkout@v4
      - id: a
        continue-on-error: true
        uses: ' ./.github/actions/pp'     # trail.yml: './.github/actions/pp '   tab.yml: "./.github/actions/pp\t"
        with: {k: lead}
      - if: always()
        run: echo "DIFF::outcome_lead=${{ steps.a.outcome }}"
```

- Steps: `python harness/difftest.py all sz-min-usestrim`.
- Expected (GitHub, runs lead https://github.com/sankalphs/lci-difftest/actions/runs/49230326537 (jobs 151452493529
  ubuntu, 151452493268 windows), trail 49230326530 (151452493421, 151452493712), tab 49230326581 (151452493533,
  151452493090)): the server trims the value; the action runs (`outcome=success`) with `GITHUB_ACTION_PATH` =
  `<workspace>/./.github/actions/pp` (no blank).
- Actual (lci, Windows and WSL):
  - leading blank: the whole file is refused at load, no job of it runs (exit 1, `1 invalid workflow file(s)`):
    `config.workflow_invalid`, `.github/workflows/lead.yml:17: Expected format {org}/{repo}[/path]@ref. Actual ' ./.github/actions/pp'`.
  - trailing blank or tab: the step fails, `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under './.github/actions/pp '`
    (`outcome=failure`). This part is already in a comment on closed #378 (still so on 6a2dd183).
- A blank inside a composite action's own `uses:` (`uses: './.github/actions/pp '` in action.yml) fails on GitHub
  too (the runner does not trim it): lci matches (`inner.yml`, run 49230326761).
- Likely cause: `internal/workflow/load.go:1086` (`ActionRefFormat(as.Uses)` on the untrimmed value; `./` prefix
  test fails for `' ./'`); the step `uses:` is never trimmed (`convertStep`), as 07150eb1 does for a job `uses:`.
- Severity: medium for the leading blank (all jobs of the file are lost, `lci push` blocked for a file GitHub runs);
  low for the trailing blank (one step fails).
- Duplicates: #378 (closed; remote `uses:` with blanks; a comment there reports the local trailing blank, not the
  whole-file refusal); #318 (closed; job `uses:` trimmed by its fix 07150eb1).

## 3. A step `uses: ./.github/actions/${{ 'pp' }}` (expression in a local path) passes lci's load; GitHub refuses the file: "A template expression is not allowed"

- OS: both. lci 6a2dd183 (5b2d0a9 has no check either).
- Minimal fixture: `sz-min-usesexpr`.

```yaml
# usesexpr.yml (matrix ubuntu-latest, windows-latest)
      - uses: actions/checkout@v4
      - id: a
        continue-on-error: true
        uses: ./.github/actions/${{ 'pp' }}
        with: {k: usesexpr}
      - if: always()
        run: echo "DIFF::outcome=${{ steps.a.outcome }}"
```

- Steps: `python harness/difftest.py all sz-min-usesexpr`.
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/49230334555): no job runs, the run
  fails: `Invalid workflow file: .github/workflows/usesexpr.yml#L1 (Line: 17, Col: 15): A template expression is not
  allowed in this context`. The second file of the fixture (`plain.yml`, run 49230336265) runs.
- Actual (lci, Windows and WSL): the file loads, the job runs; the step fails (`Can't find 'action.yml' ... under
  './.github/actions/${{ 'pp' }}'`), and with `continue-on-error` the job passes (`ok: true`). Same in sz-comp3
  (`sz-uexpr.yml`, run 49230317885).
- Inside an action.yml (`uses: ./acts/${{ inputs.n }}` in a composite step) both fail the step (sz-comp3 `ux`): match.
- Likely cause: `internal/workflow/load.go:1081-1088`: a step `uses:` is not checked for `${{` (the schema has
  no context for `uses`, `internal/act/schema/schema.go:141` gives GitHub's text, but the step `uses:` is not
  validated there).
- Severity: low-medium (false green with `continue-on-error`; GitHub fails the whole run).
- Duplicates: none (sankalphs/lci and Sathvikar01/lci searched: "uses expression template", "template expression is not
  allowed"). Related closed #105 (expressions in shell/needs/keys/step id), #293 (literal expressions at load). An earlier
  wave (XV) found `uses: ${{ vars.X }}` refused on both: lci refuses it only because the value fails `ActionRefFormat`; a
  value that starts with `./` passes that check.

## 4. (low) Composite step `env:` value that fails to evaluate: GitHub still runs the script (with no step `env:` at all), then fails the step; lci does not run it

- OS: both. lci 6a2dd183. 5b2d0a9 has the same code (`internal/runner/step.go:55-58` of 5b2d0a9), so not a regression.
- Steps: `python harness/difftest.py all sz-min-envfail`.
- Minimal fixture: `sz-min-envfail` (first seen in sz-comp1 `hf` and sz-comp3 `hfenv`). Run
  https://github.com/sankalphs/lci-difftest/actions/runs/49230894855 (jobs 151454326693 ubuntu, 151454327103 windows):
  GitHub `body=ran [][]`, `side=yes`, `outcome=failure`, `always=ran`; lci (both) no `body`, `side=no`,
  `outcome=failure`, `always=ran`.

```yaml
# .github/actions/e/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      env:
        BAD: ${{ fromJSON('x') }}
        GOOD: still
      run: |
        echo "DIFF::body=ran [$BAD][$GOOD]"
        echo side > "$RUNNER_TEMP/sz-envfail-side.txt"
    - shell: bash
      run: echo "DIFF::next=ran"
    - if: always()
      shell: bash
      run: echo "DIFF::always=ran"
# workflow: - id: e / continue-on-error: true / uses: ./.github/actions/e, then a step that prints the outcome and
# whether $RUNNER_TEMP/sz-envfail-side.txt exists
```

- Expected (GitHub, sz-min-envfail run above; also sz-comp3 run https://github.com/sankalphs/lci-difftest/actions/runs/49230319623
  jobs 151452471373 ubuntu, 151452471306 windows, and sz-comp1 run 49223536536 jobs 151430468388, 151430468359): an error
  annotation `The template is not valid. <workspace>/./.github/actions/e/action.yml (Line: 7, Col: 14): Unexpected
  character encountered while parsing value: x. Path '', line 0, position 0.`, then the script runs with the whole `env:` dropped (`body=ran [][]`, also
  the valid `GOOD`), then the step is failed; the next step is skipped, the `always()` step runs. Same for an
  object value (`A mapping was not expected`) and for a failing `hashFiles()` in `env:`.
- Actual (lci, Windows and WSL): the step fails before the script; no `body` marker, no side effect; next/always as
  on GitHub. No annotation.
- A job step (not in a composite) with the same `env:` does not run its script on GitHub either: lci matches there
  (sz-comp3 `jenv`).
- Likely cause: `internal/runner/step.go:80-85` (`step()`: an `env:` error sets the step to failure and returns before
  the script, also for a composite inner step; the runner's composite handler logs the error and starts the inner step
  with no step env).
- Severity: low (same outcome; a script with side effects runs on GitHub only).
- Duplicates: none (sankalphs/lci titles; Sathvikar01/lci "composite env error", "env evaluate composite step").
  Related closed #300 (composite `if:` error ends the action).

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| sz-comp1 | diffs (object output, `uses:` trailing blank; `..` path, recursion, toJSON(inputs) ruled out) | same | run 49223536536 |
| sz-comp2 | lci refused sz.yml (`uses:` leading blank); sz-uexpr.yml only in lci (`uses:` expression) | same | runs 49229949454, 49229947581; superseded by sz-comp3 |
| sz-comp3 | diffs (composite `env:` error); sz-uexpr.yml only in lci (`uses:` expression); rest MATCH | same | runs 49230319623, 49230317885 |
| sz-min-outobj | 4 diffs (confirmed: object output) | 4 diffs (confirmed) | run 49229955162 |
| sz-min-usestrim | lead only on GitHub, trail/tab diffs, inner MATCH (confirmed: `uses:` blanks) | same | runs 49230326537, 49230326530, 49230326581, 49230326761 |
| sz-min-usesexpr | usesexpr only in lci (confirmed: `uses:` expression), plain MATCH | same | runs 49230334555, 49230336265 |
| sz-min-envfail | 2 diffs (confirmed: composite `env:` error) | 2 diffs (confirmed) | run 49230894855 |

## Comment candidates

- **#378** (checked on main 6a2dd183): for a LOCAL action step, `uses: './.github/actions/pp '` and
  `uses: "./.github/actions/pp\t"` still fail the step in lci (`Can't find 'action.yml' ... under './.github/actions/pp '`);
  GitHub trims and runs the action (runs https://github.com/sankalphs/lci-difftest/actions/runs/49230326530,
  https://github.com/sankalphs/lci-difftest/actions/runs/49230326581, both OSes). A leading blank now refuses the whole
  file at load (see the "(main only)" leading-blank finding). Inside an action.yml GitHub does not trim (fails too).
- **#99** (checked on main 6a2dd183): runner-made error annotations missing for local composite actions: a composite
  output value that fails to evaluate (`fromJSON('x')`, object, array: GitHub `The template is not valid. <path>
  (Line: 3, Col: 14): ...`), a local `uses:` that names no action (`./acts/pp/action.yml`: GitHub `Can't find
  'action.yml', 'action.yaml' or 'Dockerfile' under '<path>'. Did you forget to run actions/checkout before running
  your local action?`) and an inner step `env:` that fails to evaluate: GitHub has an error annotation, lci none
  (run https://github.com/sankalphs/lci-difftest/actions/runs/49223536536, jobs 151430468343 outs, 151430468805
  paths, 151430468388 hf). For an action.yml that does not load, GitHub writes three error annotations (`Failed to
  load <path>`, the `TemplateValidationException` text, the short text); lci two, and for an unknown key it says
  `Unknown Property timeout-minutes` where GitHub says `Unexpected value 'timeout-minutes'` (same family as #167).
  Also an inner step whose `run:`, `env:`, `with:` (of a nested `uses:`) or `working-directory:` fails to evaluate
  (`fromJSON('x')`): GitHub writes an error annotation `The template is not valid. <workspace>/./acts/e_run/action.yml
  (Line: 6, Col: 12): Unexpected character encountered while parsing value: x. ...` (and a warning `Encountered an
  error when evaluating display name ...` for the default name of the `run:` case); lci writes none (it has only the
  display-name warning of a `name:` expression) (run https://github.com/sankalphs/lci-difftest/actions/runs/49230319623,
  jobs 151452470990 ubuntu, 151452471271 windows).

## Notes

- Self-calling composite (`acts/rec` calls `./acts/rec` with no stop), sz-comp1 `rec`: on GitHub the ubuntu runner
  crashes after 51 s (`Stack overflow. at YamlDotNet.Core.Scanner.ScanPlainScalar()`, job failure, the
  `continue-on-error` of the step does not help) and the windows job runs until the 6 min job timeout (cancelled);
  GitHub cannot serve the job logs (the download hangs). lci stops at its 100-level bound (ADR 0043) and the step
  fails under `continue-on-error`, so the job passes. ADR 0043 documents the bound; not a finding. Do not rerun
  this job (huge log).
- `toJSON(inputs)` inside a composite: GitHub lists the keys in `with:` order, then the declared defaults; lci sorts
  them. ADR 0117 says `toJSON` of a context still sorts its keys: design, not filed.
- The harness keeps the last value of a repeated marker key: the `types` job of sz-comp1 compared only the second
  call (`with:` values given as `${{ }}` expressions). The first call (literals) was compared from the raw logs on
  Windows (GitHub job 151430468264 vs the lci step logs `types/1/2.log`, `3.log`): all 44 lines match except `t_all`
  (key order, design).
- File and line numbers in the likely causes are from source main 138b83f2 (`git diff 6a2dd183 138b83f2` of
  `internal/runner/action.go`, `step.go`, `internal/workflow/load.go` does not change the cited code: 138b83f2 behaves the
  same by source).
- Not tested: 5f35c0a1 (continue-on-error reads the failing step's own outputs, on main after 6a2dd183) inside a
  composite; node actions in composites (posts) are outside this shell-only area.
- Missing required input: no warning on GitHub and none in lci (both `inputs.req` = `""`).
- `sz_gen.py sz-comp2` now writes the sz-comp3 content (the leading-blank and tab cases moved to sz-min-usestrim);
  `fixtures/sz-comp2` and branch `fx/sz-comp2` keep the published version.
- Free commit memory before each lci run: 19-25 GB (out_sz_*.log). WSL ran normally.

## Checked and matching

sz-comp1 / sz-comp3 (both OS):
- Input types: every `inputs.*` is a string (`toJSON` of `with: 7`, `true`, `${{ 7 }}`, defaults `7`, `0x10`
  -> `"16"`, `true`, `1.50` -> `"1.5"`); a declared input without default and not given is `""`; an undeclared one is
  `null`; `inputs.b == true` false, `inputs.b == 'true'` true, `inputs.n == 7` true, `inputs.n < 10` true;
  `inputs.my-input` / `inputs.MY-INPUT`, `inputs['sp ace']`; `if: inputs.f` with `'false'` runs, `!inputs.f` skips;
  `INPUT_*` not set in composite steps.
- Outputs: `${{ 3 }}`, `${{ true }}`, `${{ null }}` (`""`), `${{ 1.50 }}`, text with expressions, a missing step
  (`""`), output names read without case (`steps.w.outputs.VAL`, `steps.W`), heredoc multi-line, `job.status`,
  outcome of a skipped step; inner GITHUB_OUTPUT keys that no `outputs:` declares (`leak`, `noid`) are not outputs of
  the composite step; output types in the job are strings. Output `value:` with `hashFiles()` or `secrets` refused
  at load on both; `fromJSON('x')` fails the step on both.
- Paths: `./acts/pp`, `/`, `//`, `/.`, `./acts/../acts/pp`, a dir with a space, a dot, unicode (`ünï`), the repo root
  (`./`, `./.`) run on both with the same `GITHUB_ACTION_PATH` / `github.action_path` text after the workspace;
  `./acts/pp/action.yml` fails on both.
- hashFiles in a composite step: patterns are relative to the workspace, not the action dir (`marker.txt` false,
  `acts/hf2/marker.txt`, `**/hf2/marker.txt`, an absolute path under `github.workspace` true); in `if:` too.
- GITHUB_STATE / `::save-state::` in a composite run step: no `STATE_*` in later inner steps or job steps; no
  `GITHUB_ACTION_PATH` in a job step after the composite.
- Empty and repeated inputs: `with: a: ''`, `${{ '' }}` give `""` (not the default), `' '` kept; a second and third
  call of the same action do not keep inputs of the earlier call.
- Schema of action.yml: unknown keys refused on both (composite step `timeout-minutes`, `strategy`, `bogus`, `with`
  on a run step, `shell`/`working-directory` on a uses step, `runs.foo`, `runs.main` in a composite, output-definition
  `bogus`, a scalar output or input definition); accepted on both: input `type:`/unknown keys, top-level unknown keys,
  an inner `name:` expression.
- Expression errors in inner steps: `run:` (step fails, next skipped, `always()` runs), `name:` (step runs, passes),
  `working-directory:` (fails, script not run), `continue-on-error:` (step runs, passes), nested `with:` (fails), an
  empty `run: ""` (passes), `working-directory: ${{ inputs.wd }}` = `''` (workspace).
- `github.action_path` in the `env:` / `if:` of a job step before, at and after a local composite step: empty on both
  (unlike #537's `action_repository`).
- Missing required input (`""`, no warning on either side) and the undeclared-input step: same outcome.

## Ruled out

- `uses: ./../zz-sz-act` (an action outside the workspace, created by an earlier step): GitHub runs it
  (`GITHUB_ACTION_PATH` `<workspace>/./../zz-sz-act`); lci skips the step as gap `unsupported:local-action-missing`.
  ADR 0027 documents "a path outside the repository is `unsupported:local-action-missing`": design (a reported gap).
- `toJSON(inputs)` key order: ADR 0117 (see Notes).
- Recursion without a stop: ADR 0043 bound (see Notes).
