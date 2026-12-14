# SU findings: expression engine on current main (6a2dd183)

lci: Windows `lci 0.0.0-dev+abdb238b` (same tree as main 6a2dd183), WSL `~/.local/bin/lci` 6a2dd183. Source main is
138b83f2; between 6a2dd183 and 138b83f2 the expression code changed only in `internal/expr/rewrite.go` (a step that has
not ended has only `outputs` in `steps.<id>`, #628) and the Windows hashFiles names (#622), so no 138b83f2 build was
needed.

Method:
- Regression re-runs of earlier expression fixtures as `su-r-*` copies (c-expr, d-expr2, j-expr-cmp, j-expr-fmt,
  j-expr-json, yw-expr1, xz-sites2, xz-server2) with the harness.
- Generator `findings/su_gen.py`:
  - `su-g1`: 526 runner cases (number literals, strings, mixed comparisons, `!`/`&&`/`||` values and short-circuit,
    format, fromJSON/toJSON, join/contains/startsWith/endsWith, filters and property access). Each case is evaluated
    twice: whole value in step `env:` (marker `e<key>`) and inside `run:` text (marker `t<key>`, a heredoc).
  - `su-g2`: the second half of the comparison cases (lci refused `g-cmp1.yml` of su-g1 whole, see the NUL finding),
    and follow-ups: `-0` operands of `&&`/`||` (27 cases), numbers and strings read through a path after `fromJSON`
    (56 cases).
  - `su-s1`: other sites: workflow `env:`, job `env:`, job `outputs:` (read by a later job), step `if:`, job `if:`,
    `with:` of a local composite action and of a local JS action.
  - `su-ld`: load-time cases, one workflow file per case (literals, identifiers, control characters in strings,
    status functions in wrong places). Driver `findings/su_ld.py` (one lci run per file, `findings/sc_wfloop.py`).
- Logs: `out_su_1.log` (su-r-*), `out_su_2.log` (su-g1, xz copies), `out_su_3.log` (su-g2, su-s1), `out_su_4.log`
  (su-s2, su-min-neg0, su-min-json400, su-min-nul), `out_su_5.log` (su-ld), `out_su_6.log` (su-min-ws).

## 1. `toJSON` of a `fromJSON` object that holds an out-of-range number (`1e400`) writes the raw text `1e400`; GitHub writes `Infinity`

- OS: both. lci 6a2dd183. Severity: low-medium (the JSON text differs; a later `fromJSON` of it reads another value
  only in the GitHub case; a check on the text differs).
- Evidence (su-g2 `g-jpath.yml`, both OSes, https://github.com/sankalphs/lci-difftest/actions/runs/49211155462/job/151390937318
  and https://github.com/sankalphs/lci-difftest/actions/runs/49211155462/job/151390936811):
  - `toJSON(fromJSON('{"a":1e400}').a)`: GitHub `Infinity`, lci `1e400`.
  - `toJSON(fromJSON('{"a":{"x":1.0,"y":"é","z":1e400}}').a)`: GitHub `{"x": 1, "y": "é", "z": Infinity}`, lci
    `{"x": 1, "y": "é", "z": 1e400}` (pretty-printed on both).
  - Also the old fixture xz-sites2 (copy `su-r-xz-sites2`, `json.yml` `n_obj400`, `toJSON(fromJSON('{"a":1e400}').a)`):
    GitHub `Infinity`, lci `1e400` (Linux leg; https://github.com/sankalphs/lci-difftest/actions/runs/49210491087).
- Matching: `toJSON(fromJSON('1e400'))` and `toJSON(fromJSON('-1e400'))` (no object, so the act path) give
  `Infinity`/`-Infinity` on both; `{"a":Infinity}`, `{"a":-Infinity}`, `{"a":1e-400}`, `{"a":NaN}` through a path match.
- Minimal fixture: `su-min-json400` (one job, ubuntu-latest and windows-latest; step env A-E; planted check
  `test "$A" = 1e400`). GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49211905492 (jobs
  https://github.com/sankalphs/lci-difftest/actions/runs/49211905492/job/151393320589 ubuntu, https://github.com/sankalphs/lci-difftest/actions/runs/49211905492/job/151393320275 windows); lci on Windows and WSL:

  | env | expression | GitHub | lci |
  |---|---|---|---|
  | A | `toJSON(fromJSON('{"a":1e400}').a)` | `Infinity` | `1e400` |
  | B | `toJSON(fromJSON('{"a":[1e400,-1e400,1E999]}'))` | `{"a": [Infinity, -Infinity, Infinity]}` | `{"a": [1e400, -1e400, 1E999]}` |
  | C | `toJSON(fromJSON('[1e400]'))` | `[Infinity]` | same (match) |
  | D | `fromJSON('{"a":1e400}').a` | match | match |
  | E | `toJSON(fromJSON('{"a":1e400}'))` | `{"a": Infinity}` | `{"a": 1e400}` |

  (JSON shown on one line; both sides pretty-print it.) The planted check fails on GitHub and passes in lci.
  Command: `python harness/difftest.py all su-min-json400`, or `lci run --json --os-policy strict --no-cache` in a
  checkout of the fixture.
- Likely cause: `internal/expr/rewrite.go` `orderedNumbers` (line 609): `exprparser.JSONNumber("1e400")` returns
  `+Inf` with a range error, and on an error or a non-finite value the function keeps the `json.Number` text as it is,
  which `toJSON` writes raw. `fromJSONText` keeps the text because `1e400` is valid JSON. This is the key-order path
  of ADR 0117 (a `fromJSON` text with `{`, alone or with a property path).
- Duplicate check: #81 (closed, lenient fromJSON; `1e400` was refused on 5b2d0a9), #314 (closed, big integers). Not
  the same: here the value is read, and only the written text is wrong.

## 2. (low) A NUL character inside an expression string literal makes lci refuse the whole workflow file; GitHub evaluates it

- OS: both. lci 6a2dd183. Severity: low (rare text; but the file is refused, `1 invalid workflow file(s)`, and none of
  its jobs run).
- Evidence: su-g1 `g-cmp1.yml` step env `V: "${{ 'a' < 'a\u0000' }}"` (YAML escape `\u0000`). GitHub runs the file,
  value `true` (https://github.com/sankalphs/lci-difftest/actions/runs/49210478211/job/151388772856). lci (Windows and
  WSL): `config.workflow_invalid` for this file: `.github/workflows/g-cmp1.yml:57: Failed to parse: scan error while
  lexing expression: invalid character NUL (column 14)`; the 45 other cases of the file did not run.
- More evidence (su-ld, one file per case, `lci run --json --os-policy strict --no-cache` per file on both OSes):
  - `ld-c00.yml` `'a' < 'a\u0000'`: GitHub `true`
    (https://github.com/sankalphs/lci-difftest/actions/runs/49212165418/job/151394147029); lci exit 2
    `config.workflow_invalid`.
  - `ld-c10.yml` `'a\u0000b' == 'a'`: GitHub `false`; lci refuses the file.
  - `ld-c12.yml` `run:` text `${{ 'a\u0000' }}`: GitHub prints `a` (cut at the NUL,
    https://github.com/sankalphs/lci-difftest/actions/runs/49212165358/job/151394146160); lci refuses the file.
  - Exception: `ld-c11.yml` `${{ '\u0000' }}` (a NUL as the only character of the string) loads in lci; the value is
    empty on both.
  - Matching: `1\u0000` (NUL outside a string) and `'a'\u0001== 'a'`: both refuse the file.
- Minimal fixture: `su-min-nul`: `z.yml` (one step, env `V: "${{ 'a' < 'a\u0000' }}"`, prints `DIFF::nul=$V`) and
  `other.yml` (prints `DIFF::other=ran`). GitHub runs both files: https://github.com/sankalphs/lci-difftest/actions/runs/49211912854
  (z.yml, `nul=true`, jobs https://github.com/sankalphs/lci-difftest/actions/runs/49211912854/job/151393343283 ubuntu, https://github.com/sankalphs/lci-difftest/actions/runs/49211912854/job/151393343650 windows) and
  https://github.com/sankalphs/lci-difftest/actions/runs/49211912830 (other.yml). lci (Windows and WSL):
  `lci run --json --os-policy strict --no-cache` exits 1, `run.job_failed`, `1 invalid workflow file(s); 0 of 1 jobs
  failed`; other.yml runs, z.yml does not. Command: `python harness/difftest.py all su-min-nul`.
- Note: the file is named `z.yml` because `nul.yml` cannot be checked out on Windows (reserved device name).
- Likely cause: the error text (`scan error while lexing expression: invalid character NUL`) comes from the
  actionlint v1.7.7 expression lexer that lci uses. Why `'\u0000'` alone passes is not known.
- Related: the same lexer also refuses some whitespace characters between tokens (NBSP, U+3000, `\f`, `\v`); that is
  a separate finding in this report, and the two may be one issue.

## 3. (low) Unicode or control whitespace between expression tokens (NBSP, U+3000, \f, \v) makes lci refuse the whole workflow file; GitHub reads it as a space

- OS: both. lci 6a2dd183. Severity: low (rare text, often pasted by accident; but the whole file is refused, and
  none of its jobs run).
- GitHub reads NBSP (U+00A0), U+3000, form feed and vertical tab between tokens as whitespace. lci (actionlint v1.7.7
  lexer) refuses them. Tab matches. Other whitespace characters (U+0085, U+2028, U+2000-U+200A) were not tested
  between tokens.
- Evidence (su-ld, one file per case, env `V: "${{ 'a'<WS>== 'a' }}"` with a YAML escape for `<WS>`):

  | file | `<WS>` | GitHub | lci (Windows and WSL) |
  |---|---|---|---|
  | `ld-c15.yml` | `\t` | `true` | `true` (match) |
  | `ld-c16.yml` | `\u00a0` (NBSP) | `true` (https://github.com/sankalphs/lci-difftest/actions/runs/49212165586/job/151394147666) | exit 2, `config.workflow_invalid`: `.github/workflows/ld-c16.yml:14: Failed to parse: got unexpected character '\u00a0' while lexing expression, expecting 'a'..'z', ...` |
  | `ld-c17.yml` | `\u3000` | `true` (https://github.com/sankalphs/lci-difftest/actions/runs/49212165252/job/151394146105) | same error, `'\u3000'` |
  | `ld-c18.yml` | `\f` | `true` (https://github.com/sankalphs/lci-difftest/actions/runs/49212165374/job/151394146733) | same error, `'\f'` |
  | `ld-c19.yml` | `\v` | `true` (https://github.com/sankalphs/lci-difftest/actions/runs/49212164959/job/151394146034) | same error, `'\v'` |

- Minimal fixture: `su-min-ws`: `ws.yml` (one step, env `A`-`D` = `${{ 'a'\u00a0== 'a' }}`, `\u3000`, `\f`, `\v`
  in YAML double-quoted strings; prints `DIFF::<k>=<value>`) and `other.yml` (prints `DIFF::other=ran`). GitHub
  https://github.com/sankalphs/lci-difftest/actions/runs/49212917431 (jobs https://github.com/sankalphs/lci-difftest/actions/runs/49212917431/job/151396569711 ubuntu,
  https://github.com/sankalphs/lci-difftest/actions/runs/49212917431/job/151396570047 windows): `A=true B=true C=true D=true`. lci (Windows and WSL):
  `lci run --json --os-policy strict --no-cache` exits 1, `run.job_failed`, `1 invalid workflow file(s); 0 of 1 jobs
  failed`; only other.yml runs. Command: `python harness/difftest.py all su-min-ws`.
- Not main only: 5b2d0a9 uses the same actionlint v1.7.7 lexer (not run on 5b2d0a9).
- Likely cause: the actionlint expression lexer (used through `internal/expr` and act's parser) skips only some
  whitespace characters. The same lexer also refuses a NUL inside a string literal (a separate finding in this
  report); the two may be one issue.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| su-r-c-expr | 1 diff (toJSON(matrix) key order, ADR 0117) | same |
| su-r-d-expr2 | MATCH | MATCH |
| su-r-j-expr-cmp | MATCH | MATCH |
| su-r-j-expr-fmt | MATCH | MATCH |
| su-r-j-expr-json | MATCH | MATCH |
| su-r-yw-expr1 | MATCH | MATCH |
| su-r-xz-server2 | (first run: whole run stopped, #298); patched: s20/s30 server toJSON of U+0085/U+001F (#93/#315, known) | same |
| su-r-xz-sites2 | (first run: whole run stopped, #298); patched: n_obj400 (finding 1), N037 job.* order (comment #65) | same |
| su-g1 | 7 diffs (comment #406), g-cmp1.yml refused (finding 2) | same |
| su-g2 | 76 diffs (comment #406 and finding 1) | same |
| su-s1 | MATCH for workflow env, job env, job outputs, step if, job if (except jif25 `fromJSON('Infinity')`, known #81 comment of SC); `with:` cases invalid on GitHub (no checkout), redone in su-s2 | same |
| su-s2 | MATCH (185 `with:` markers: composite and node20 JS action) | MATCH |
| su-ld (110 files) | 7 files differ: c00, c10, c12 (finding 2), c16-c19 (finding 3) | same |
| su-min-neg0 | comment #406 (5 markers, planted check) | same |
| su-min-json400 | finding 1 (A, B, E) | same |
| su-min-nul | finding 2 | same |
| su-min-ws | finding 3 | same |

## Comment candidates

- **#406** (checked on main 6a2dd183): negative zero is still lost when `&&` or `||` returns it. GitHub returns the
  operand itself and keeps `-0`; lci prints `0`. Severity: low (only the text of a zero; a check on it can pass in
  lci and fail on GitHub). The same on Windows and in WSL, in `run:` text and in step `env:`.
  - Minimal fixture `su-min-neg0` (one job, ubuntu-latest and windows-latest; `run:` text prints the five values
    below; a planted check `test "${{ 0 || -0 }}" = "0"` fails on GitHub and passes in lci). GitHub run
    https://github.com/sankalphs/lci-difftest/actions/runs/49211898797 (jobs
    https://github.com/sankalphs/lci-difftest/actions/runs/49211898797/job/151393300512 ubuntu,
    https://github.com/sankalphs/lci-difftest/actions/runs/49211898797/job/151393300738 windows).
    Repro: `lci run --json --os-policy strict --no-cache` in a checkout of the fixture, then read the `DIFF::` lines
    of the job log (or `python harness/difftest.py all su-min-neg0` in lci-difftest).

    | expression | GitHub | lci |
    |---|---|---|
    | `0 \|\| -0` | `-0` | `0` |
    | `-0 && 1` | `-0` | `0` |
    | `toJSON(false \|\| -0.0)` | `-0` | `0` |
    | `format('{0}', '' \|\| -0)` | `-0` | `0` |
    | `startsWith(0 \|\| -0, '-')` | `true` | `false` |

  - Wider set (su-g2 `g-neg0.yml`, 19 of 27 cases differ,
    https://github.com/sankalphs/lci-difftest/actions/runs/49211155498/job/151390936656 ubuntu and
    https://github.com/sankalphs/lci-difftest/actions/runs/49211155498/job/151390936258 windows): also
    `toJSON(true && -0)`, `toJSON(-0 || -0)`, `toJSON(fromJSON('[]') && -0)`, `toJSON(1 && -0.0)`,
    `toJSON(null || -0.0e0)`, `toJSON(0 || -1e-400)`, `toJSON(-1e-400 && 1)`, `toJSON(0 || fromJSON('-0.0'))`,
    `toJSON(true && fromJSON('-1e-400'))`, `contains(0 || -0, '-')`. Matching: `-0`, `toJSON((-0))`,
    `toJSON(case(true, -0, 1))`, `toJSON(case(false, 1, -0))` give `-0` on both; `toJSON(fromJSON('-0.0') || 0)`
    gives `0` on both.
  - Likely cause: `internal/act/exprparser/interpreter.go` `getSafeValue` (line 642) returns the int `0` for every
    float zero, and `evaluateLogicalCompare` (lines 664-679) passes the chosen operand through it. The #406 fix
    covers the literal (`-0` becomes `-0.0` for act), not the value that `&&`/`||` return. 5b2d0a9 has the same
    code, so this is not a main-only regression.
- **#65** (checked on main 6a2dd183): `job.*` lists its values sorted by key in lci; GitHub uses the runner order.
  `toJSON(toJSON(job.*))` in a job without services/container: GitHub `[check_run_id, workflow_ref, workflow_sha,
  workflow_repository, workflow_file_path, status]`, lci `[check_run_id, status, workflow_file_path, workflow_ref,
  workflow_repository, workflow_sha]` (old fixture xz-sites2 `sites.yml` job `nd` marker `N037`, copy
  `su-r-xz-sites2`, https://github.com/sankalphs/lci-difftest/actions/runs/49210491186 and the other runs of that
  push). ADR 0117 lists the order of `env.*`, `matrix.*`, `inputs.*`, `steps.*`, `needs.*` only.
- **#298** (checked on main 6a2dd183): `strategy.matrix` value `toJSON(format('{0:}', 1))` (GitHub's server refuses
  `{0:}`; ADR 0024) stops the whole lci run with `config.expression_invalid` (old fixtures xz-server2 job s19 and
  xz-sites2 `server.yml` job mx); GitHub fails only that job. SC already has the same comment candidate; add only as
  more evidence.

## Notes

- Not done: more `1e400` probes for finding 1 (`false || fromJSON('{"a":1e400}')`, case-duplicate keys
  `{"a":1e400,"A":2}`, lenient `{a:1e400}`).
- `python findings/su_gen.py g1` no longer makes the su-g1 that ran (the NUL case is out of `cmp` now).
- su-g1 `cases.json` was written before the NUL case was taken out of `cmp`; the keys `cmp061`..`cmp105` of su-g2
  are the cases `cmp062`..`cmp106` of su-g1.

## Checked and matching

- su-g1: 526 cases x 2 sites (step env and run text) match on both OSes, except the `-0` cases of comment #406 (3 cases) and the
  refused file (finding 2). Categories: number literals (`.5`, `5.`, `1e+3`, `007`, `+1`, `0o17`, `0xA`, `1e-400`,
  `-1e-400`, `9007199254740993`, G15 text), strings and `''` escapes, `${{`/`}}` inside strings, mixed-type
  comparisons (arrays/objects vs scalars, NaN with `<`/`<=`/`>=`, Infinity strings, `'1e400'`, `'0x10'`, `' 1 '`,
  `'0o17'`, Unicode digits and spaces, case folding incl. `ǅ`/`ǆ`, `ß`, `ı`, `ς`, Deseret), context identity
  (`github == github`, `env == env`, `matrix == matrix`, `steps == steps`, `job == job`), `!`/`&&`/`||` values and
  precedence, short-circuit over an erroring right side (`false && fromJSON('{')`, `true || format('{', 1)`,
  `false && hashFiles('../x')`), format (`{{`, `}}`, unmatched braces, `{0:x}`, `{0,3}`, more than 10 args, nested),
  fromJSON edge JSON (duplicate keys, depth 63/64/65, big integers, `-1e-400`, surrogate pairs and lone surrogates,
  `\u` escapes), toJSON indentation and escapes, join/contains/startsWith/endsWith on arrays, objects and null,
  object filters (`a.*.b`, `*.*`, filters on null and strings, `.*` then index) and property names with `-`, case
  and number-string indexes.
- su-g2: 45 comparison cases and 54 of 56 path cases match.
- su-s1/su-s2 sites: workflow `env:`, job `env:`, job `outputs:` read by a later job, step `if:` (60 cases), job `if:`
  (52 cases), `with:` of a local composite action (value, `toJSON`, mixed text) and of a node20 JS action. Objects
  and arrays in workflow/job env and in job outputs fail the same way on both (GitHub: "A sequence was not
  expected" / "Fail to evaluate job outputs").
- su-ld load-time cases, all match: signed and odd number literals (`-.5`, `-5.`, `-007`, `+.5`, `-.0`, `+-1`, `--1`,
  `- -1`, `-0x0`, `0xFFFFFFFFF`, `1.5.5`, `1e1e1`, `1e+`, `0x.8`, `00.5`), identifiers (`github.event-name`,
  `github.a-`, `github._x`, `github.1x`, non-ASCII `.ä`), spaces around `.`/`[`/`(`, case of function names and
  keywords (`FROMJSON`, `TRUE`, `Null`, `nan`, `INFINITY`), `"a"`, `'a' 'b'`, chained `==`, trailing commas;
  status functions and `hashFiles` in wrong places (env, workflow/job env, outputs, `with:`, step/job `name`,
  `runs-on`, `timeout-minutes`, `continue-on-error`, `working-directory`, job `if:`), wrong argument counts
  (`success(1)`, `case(true)`, `join()`, `toJSON()`, `contains('a')`, `fromJSON('1','2')`, `format()`), and control
  characters inside strings (`\u0001`, `\b`, `\v`, `\f`, `\u001f`, `\u007f`, `\u0085`, `\u2028`, `\ufeff`).
- Regression re-runs: no regression in c-expr, d-expr2, j-expr-cmp, j-expr-fmt, j-expr-json, yw-expr1; xz-server2 and
  xz-sites2 only the known/listed diffs.

## Ruled out

- su-r-c-expr `matrix_json` (`toJSON(matrix)` key order): ADR 0117 says "`toJSON` of a context still sorts its keys".
