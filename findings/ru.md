# RU: expression engine corners (case() sites, number coercion of strings, steps self entry)

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree, main 6a2dd183). Main 138b83f2 was
built from source (Windows and linux/amd64) for the second finding.

## 1. (low) A number string with trailing NUL characters (`"12\u0000"`) is NaN in lci; GitHub's runner reads it as the number (12)

- OS: both. lci 6a2dd183 (Windows abdb238b) tested; 138b83f2 by source reading (`internal/expr/nullcmp.go` has no change since 6a2dd183).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49278298722 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49277650728 (40 cases).
- On the runner, a string that is converted to a number (`==`/`<`/`>` against a number or boolean, an array
  index) goes through .NET `Double.TryParse`. .NET accepts trailing `\0` characters after the number
  (its `TrailingZeros` rule), so `"12\0"` is 12. lci's `parseNumber` takes only the trimmed text that its
  number regex matches, so the string is NaN.
- Actual (step `env:`, both OSes):

  | expression | GitHub | lci |
  |---|---|---|
  | `fromJSON('"12\u0000"') == 12` | `true` | `false` |
  | `fromJSON('"12\u0000\u0000"') == 12` | `true` | `false` |
  | `fromJSON('"1.5\u0000\u0000"') < 2`, `"1e2\u0000" == 100`, `"+12\u0000" == 12`, `".5\u0000" == 0.5`, `"-0\u0000" == 0` | `true` | `false` |
  | `fromJSON('"12\u0000 "') == 12`, `fromJSON('" 12\u0000 "') == 12` (blanks trimmed first) | `true` | `false` |
  | `fromJSON('"1\u0000"') == true`, `fromJSON('"0\u0000"') == false` | `true` | `false` |
  | `fromJSON('"12\u0000"') < 13`, `> 11`, `<= 12`, `== fromJSON('12')` | `true` | `false` |
  | `fromJSON('[10,20,30]')[fromJSON('"1\u0000"')]` | `20` | `` (null) |
  | `case(fromJSON('"12\u0000"') == 12, 'num', 'nan')` | `num` | `nan` |

- Same on both (not part of the rule): a leading NUL (`"\u000012"`), NUL before other text (`"12\u0000x"`),
  a blank before the NUL (`"12 \u0000"`), hex/octal/Infinity with a NUL (`"0x1F\u0000"`, `"0o17\u0000"`,
  `"Infinity\u0000"`), `"\u0000" == 0`: all NaN/false on both. Step `timeout-minutes:
  ${{ fromJSON('"5\u0000"') }}` runs on both. Job `if: fromJSON('"12\u0000"') == 12` (evaluated by GitHub's
  server) skips the job on both: only the runner has the rule.
- Minimal fixture: `ru-min-nulnum` (excerpt)

  ```yaml
  on: push
  jobs:
    step:
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      steps:
        - env:
            A: ${{ fromJSON('"12\u0000"') == 12 }}
            C: ${{ fromJSON('[10,20,30]')[fromJSON('"1\u0000"')] }}
          shell: bash
          run: |
            echo "DIFF::a=$A"   # GitHub true, lci false
            echo "DIFF::c=$C"   # GitHub 20, lci empty
  ```

- Reproduce: `python harness/difftest.py all ru-min-nulnum`.
- Likely cause: `internal/expr/nullcmp.go:581` `parseNumber` (`strings.TrimSpace` + `numberRE`); .NET also
  accepts any number of trailing `\0` after the parsed number, but not after a blank and not for the
  hex/octal/Infinity forms.
- Also from a step output and from `GITHUB_ENV` (fixture `ru-min-nulout`, GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49279342791, both OSes): a step writes
  `printf 'n=12\0\n' >> "$GITHUB_OUTPUT"` and `printf 'RUN=12\0\n' >> "$GITHUB_ENV"`. Both keep the NUL
  (`toJSON(steps.x.outputs.n)` is `"12\u0000"` on both). Then `steps.x.outputs.n == 12` and `env.RUN == 12` are
  `true` on GitHub, `false` in lci; `fromJSON('[10,20,30]')[steps.x.outputs.n == 12 && 1 || 2]` is `20` on
  GitHub, `30` in lci.
- Severity: low. A NUL after a number in an output or env value is rare (for example a tool that ends its
  output with `\0`, such as `-print0`). The condition then takes the other branch with no error.
- Duplicate check: `gh issue list -R sankalphs/lci --state all --search "NUL number"` / `"trailing NUL"` and the
  same on Sathvikar01/lci: none (#687 is a raw NUL in a string literal that refuses the file; #81 is fromJSON
  syntax).

## 2. (main only) `continue-on-error` of a failing step that wrote no outputs sees an entry `steps.<own id>` (`{"outputs":{}}`); GitHub has no entry (null)

- OS: both. Main 138b83f2 only. 6a2dd183/abdb238b match GitHub. Regression from 5f35c0a1 ("let
  continue-on-error read the failing step's own outputs", the #628 fix).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49278306590 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49277669209 (7 forms).
- The runner puts a step into the steps context only when the step writes an output or when its outcome is
  set, and that comes after continue-on-error. So in the continue-on-error of a failing step that wrote no
  output, `steps.<own id>` is null. Main 138b83f2 always adds the entry with `Running`; it shows as an object
  with only `outputs: {}`.
- Actual (Windows and Linux, failing `run: exit 1` step with id `me`, no outputs):

  | continue-on-error | GitHub | main 138b83f2 | 6a2dd183 |
  |---|---|---|---|
  | `${{ steps.me == null }}` | true: step `failure/success`, job green | false: `failure/failure`, job red | as GitHub |
  | `${{ toJSON(steps.me) == 'null' }}` | true | false | as GitHub |
  | `${{ !contains(toJSON(steps), '"me"') }}` | true | false | as GitHub |
  | `${{ steps.me.outputs == null }}` | true | false | as GitHub |
  | `${{ toJSON(steps.me) == '{}' \|\| steps.me == null }}` | true | false | as GitHub |

  A step that writes an output before it fails (`steps.me3 != null && steps.me3.outputs.k == 'v'`) continues on
  GitHub and on 138b83f2 (the #628 fix works); 6a2dd183 fails it (known #628, closed).
- Minimal fixture: `ru-min-selfnull` (excerpt)

  ```yaml
  on: push
  jobs:
    s:
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      steps:
        - id: test
          continue-on-error: ${{ steps.test == null }}
          shell: bash
          run: exit 1
        - if: always()
          shell: bash
          run: echo "DIFF::test=${{ steps.test.outcome }}/${{ steps.test.conclusion }}"
          # GitHub failure/success (job green); main 138b83f2 failure/failure (job red)
  ```

- Reproduce: build 138b83f2, put it first on PATH, `python harness/difftest.py win ru-min-selfnull`; for Linux
  run `harness/local.py` in WSL with `LCI=<linux build>`.
- Likely cause: `internal/runner/step.go:256-267` adds `self` (with `Running = true`) to `c.Steps` for every
  failing step with an id; `internal/expr/expr.go` `actEnv` and `internal/expr/rewrite.go` `stepEntry` /
  `contextEntry` then give an object with `outputs`. The entry should be added only when the step wrote an
  output (the runner creates the entry on the first output).
- Severity: low (false red only for conditions that test the entry itself, its `outputs`, or `toJSON(steps)`).
- Duplicate check: `gh issue list --search "continue-on-error steps null"` / `"steps own entry"` on both repos:
  none; related closed #628 (the fix that brought this).

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| ru-num1 | https://github.com/sankalphs/lci-difftest/actions/runs/49277650728 | 18 diffs: trailing-NUL number strings | same |
| ru-min-nulnum | https://github.com/sankalphs/lci-difftest/actions/runs/49278298722 | 4 diffs: trailing NUL | same |
| ru-case1 | https://github.com/sankalphs/lci-difftest/actions/runs/49277660148 (+ 49277660185, 49277660014, 49277660015) | MATCH (C40 differs only in the home path, a fixture bug: `~` in a bash replacement) | same |
| ru-case2 | https://github.com/sankalphs/lci-difftest/actions/runs/49278315209 | MATCH (harness artifacts only, see Notes) | same |
| ru-self | https://github.com/sankalphs/lci-difftest/actions/runs/49277669209 | 6a2dd183: me3 only (known #628, closed); 138b83f2: 6 diffs, the no-output entry | same |
| ru-min-nulout | https://github.com/sankalphs/lci-difftest/actions/runs/49279342791 | 3 diffs: trailing-NUL output/env value | same |
| ru-min-selfnull | https://github.com/sankalphs/lci-difftest/actions/runs/49278306590 | 6a2dd183 MATCH; 138b83f2: no-output entry | same |

## Comment candidates

(none)

## Notes

- The `steps.<own id>` entry regression is a side effect of the #628 fix; it could also go as a comment on #628 instead of a new issue.
- ru-case2: the reusable call job is `call / c` on GitHub; lci reports an extra `call` job (harness pairs jobs by
  name, #37 area). The `m` job shows GitHub exit code 4 from an inner composite step with
  `continue-on-error: true`; lci lists no exit code for it. The step results and markers match; not filed.
- WSL ran. The 138b83f2 legs ran from builds in the scratch dir (deleted at the end).

## Checked and matching

- `case()` (ru-case1, ru-case2, both OSes): as an operand and receiver (`case(...) == 16` with `'0x10'`, `[1]`,
  `.a.b`, `.*.a`, `['event_name']`, `contains`, `!`, `||`, compare of two cases, index by a case, `toJSON`,
  `format` of two cases); context instances (`case(true, github.event, 'x') == github.event`,
  `matrix`, `steps.s`, `steps`, `job`, `runner`, `env`, `strategy`); nested case as predicate; lazy branches
  (`format('{', 1)` and `fromJSON('x')` in unchosen values and in predicates after a true one), error in a
  reached predicate; `hashFiles` in values, predicates and as `hashFiles(case(...))`; strings with `,` `)` `''`;
  null/string predicates (`false || null`, `steps.s.outputs.x`) fail on both.
- `case()` at sites: workflow/job/step `env:`, `runs-on` (string and array), job/step `timeout-minutes` (number and
  `'2'`), job/step `continue-on-error`, `concurrency.group` / `cancel-in-progress`, `max-parallel`, `fail-fast`,
  `cancel-timeout-minutes`, job `outputs`, job `name` and `strategy.matrix` (`fromJSON(case(...))`),
  `working-directory`, local composite `with:` and inside the action (`env:`, step `if:`, `working-directory`,
  `continue-on-error`, `outputs.value`), reusable call `with:` (string/number/boolean inputs) and callee
  `outputs.value`.
- `case()` in `if:`: step `if:` after a failed step with `failure()`/`success()`/`always()`/`cancelled()` inside
  case (implicit `success()` decided as on GitHub), `CASE(Failure(), ...)`, string results (`'false'` runs),
  error predicates; job `if:` with `failure()`, `always()`, `needs.*.outputs`, `needs.*.result`, string result,
  `case(true, false, true)`; job `if:` errors `case(1, ...)` and `case(false, true, fromJSON('x'))`.
- Number strings (ru-num1): leading NUL, NUL before text, blank before NUL, hex/octal/Infinity with NUL,
  `"\t12\n"`, `"\u000b12"`, `"\u000c12\r"`, `"\u0085 12"`, `"12 "`, `" 12　"` (all trimmed on both),
  `"\u001c12"`, `"​12"`, `"﻿12"`, `"᠎12"` (NaN on both), `['1']` index, `toJSON` of a NUL string,
  `"NaN\u0000"`.

## Ruled out

- ru-case1 C40 marker: the generator's bash `${V//$'\n'/~}` expands `~` to the home path; GitHub and lci values
  are the same text otherwise. Fixture bug.
