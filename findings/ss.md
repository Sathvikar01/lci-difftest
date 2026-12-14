# SS findings: job control flow on current main (matrix, needs, status functions, timeouts, outputs)

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main
138b83f2 was built in a scratch dir (`lci 0.0.0-dev+138b83f2`) for the fail-fast annotation and to recheck each
finding (see each finding for how).

Method: earlier rounds (XI, XK, YX, UE, YE, WO, WP, TE) covered most of this area on 5b2d0a9. This round aimed at
cases they did not run: include/exclude value coercion beyond the #78 table, run-time matrices of odd shapes,
matrix job outputs from failed/cancelled/masked legs, fail-fast with continue-on-error legs, job timeouts as
expressions, the run conclusion, `strategy.*` in job-level fields, and the fail-fast annotation of 138b83f2.
Fixtures run with `--parallel 1`; legs that must end in order use `max-parallel: 1` on GitHub too. The harness runs
ubuntu-only jobs on the Linux side only (the Windows side lists them `skip:os-mismatch`), so every minimal fixture
has an `os: [ubuntu-latest, windows-latest]` axis. Generator of `ss-mx`: `findings/ss_gen.py`; table view:
`python findings/ss_mxtab.py ss-mx linux`. A Windows rerun with `--os-policy all` covers the ubuntu-only fixtures
(Notes; compare: `python findings/ss_wincmp.py <fixture>`). Logs: `out_ss_1.log` (wave 1), `out_ss_2.log`, `out_ss_3.log`,
`out_ss_4.log` (ss-min-srvoct), `out_ss_5.log` (Windows `--os-policy all` reruns).

## 1. (main only) Matrix include/exclude: the string `'true'`/`'false'` matches the boolean in lci; GitHub does not (include adds a new leg, exclude keeps the boolean leg)

- OS: both. lci abdb238b / 6a2dd183; main 138b83f2 by `lci plan --json` (same legs). 5b2d0a9 (checked by code reading) compared values
  exactly, so `'true'` did not match `true` there, as on GitHub. The #78 fix (5ec87fa6, `expr.MatrixEqual`) added
  "a string matches a boolean only as the text true or false".
- GitHub compares an include/exclude scalar with a matrix value as the `==` operator does: a string and a boolean
  both become numbers, so `'true'`, `'True'` and `'false'` match no boolean (NaN). The #78 table row "`'true'`
  matches `true` (yes)" came from fixture `j-mx-exclude` (run 47648875964, job `typed`, axis `[1, 2, true, '3']`,
  exclude `'1'`, `'true'`, `3`): there `true` was removed by the `'1'` entry (`'1' == true`), not by `'true'`.
- lci (`internal/expr/nullcmp.go` `MatrixEqual`, called by `internal/planner/matrix.go` `matches`): a string and a
  boolean match when the string is exactly `true`/`false`. So lci merges `{v: 'true'}` into the `true` legs, and
  `exclude: [{v: 'true'}]` removes the boolean `true` legs.
- GitHub (minimal fixture `ss-min-mxbool2`, run https://github.com/sankalphs/lci-difftest/actions/runs/49213197444):
  - `inc` (axis `v: [true, false]`, include `{v: 'true', tag: str-true}`): `str-true` is a new leg
    `inc  "true" str-true` (job 151397485572); the `true` legs have no `str-true` tag.
  - `exc` (axis `v: [true, 'true', 'x']`, exclude `{v: 'true'}`): 4 legs; the boolean `true` legs stay
    (151397485525, 151397485436), only the string `'true'` legs go.
- lci (both hosts): `inc`: `str-true` is merged into both `true` legs (`inc ubuntu-latest true str-true`), no
  `"true"` leg. `exc`: 2 legs (`exc=2`, GitHub `4`), the boolean `true` legs are removed.
- More forms (fixture `ss-mx`, run https://github.com/sankalphs/lci-difftest/actions/runs/49206985445, Linux): axis
  `[true]` with include `'true'` (job `cbool`): GitHub new leg, lci merged; axis `[false]` with include `'false'`
  (`cfalse`): GitHub new leg, lci merged; axis `[true, false, 'true', 1, 0]` with exclude `{a: 'true'}` (`xbool`):
  GitHub keeps `true` (4 legs), lci removes it (3 legs). `'True'`/`'TRUE'`/`' true'` match no boolean on both sides.
- The other string/boolean forms (`'1'` = `true`, `''`/`'0'` = `false`, `true` = `'1'`) differed on 5b2d0a9 too:
  see the #78 comment candidate.
- Effect: other legs than on GitHub get the include values (an `experimental: true` or an extra `env` lands on the
  wrong leg), and the leg count and `strategy.job-total`/`job-index` differ.
- Repro: `python harness/difftest.py all ss-min-mxbool2`.
- Minimal fixture: `ss-min-mxbool2`

  ```yaml
  jobs:
    inc:
      name: inc ${{ matrix.os }} ${{ toJSON(matrix.v) }} ${{ matrix.tag }}
      runs-on: ${{ matrix.os || 'ubuntu-latest' }}
      strategy:
        fail-fast: false
        matrix:
          os: [ubuntu-latest, windows-latest]
          v: [true, false]
          include:
            - {v: 'true', tag: str-true}
            - {v: '1', tag: str-1}
            - {v: '0', tag: str-0}
      steps:
        - shell: bash
          run: echo "DIFF::inc=${{ strategy.job-total }}"
  ```

- Likely cause: `internal/expr/nullcmp.go:629` `MatrixEqual` (the string/boolean case); ADR 0025 says "except that
  a string matches a boolean only as the text true or false", from the #78 table row above.
- Severity: medium-low (wrong legs and leg values, no error).
- Duplicates: #78 (closed; its fix added this rule). Nothing open.

## 2. An include entry that adds a leg without the `runs-on` matrix key makes lci refuse the whole run (plan error, exit 2); GitHub fails only that job and runs the others

- OS: both. lci abdb238b / 6a2dd183. Main 138b83f2: `lci plan --json` on the first fixture `fx/ss-min-mxbool`
  (same shape: include-added legs without `os`) gives `config.expression_invalid` ".github/workflows/b.yml:5: job
  inc: runs-on expression gives an empty label, want a non-empty string". 5b2d0a9 has the same plan error
  (`internal/planner/plan.go:964` of 5b2d0a9), so this is not a regression.
- ADR 0025 says: "When `runs-on` reads the matrix and so gives an empty label or group, only that job fails, when it
  starts, as on GitHub: the plan leaves the leg to the runner (`runs_on_at_run_time`), and the other jobs run." lci
  does this only for the empty matrix of #79.
- An include entry that matches no leg adds a new leg with only its own keys. With `runs-on: ${{ matrix.os }}` that
  leg has an empty label.
- GitHub (minimal fixture `ss-min-incos`, run https://github.com/sankalphs/lci-difftest/actions/runs/49213210834):
  run annotation `Error when evaluating 'runs-on' for job 'inc'. .github/workflows/incos.yml (Line: 6, Col: 14):
  Unexpected value ''`; job `inc` fails (no leg runs); job `other` runs on both OSes (151397527478,
  151397527151). Run conclusion failure. The same in run https://github.com/sankalphs/lci-difftest/actions/runs/49212781759
  (job `exc` of that file ran).
- lci: exit 2, no job of any workflow file runs (`other` missing on both hosts).
- Commit ad63a61e (refs #79) moved the empty-matrix case (`exclude` removes every combination) to run time, "as on
  GitHub: only that job fails"; an include-added leg is the other way to get an empty `runs-on` from the matrix and
  still stops the plan.
- Repro: `python harness/difftest.py all ss-min-incos`.
- Minimal fixture: `ss-min-incos`

  ```yaml
  jobs:
    inc:
      runs-on: ${{ matrix.os }}
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
          v: [1]
          include:
            - v: 2
      steps:
        - shell: bash
          run: echo "DIFF::inc=${{ matrix.v }}"
    other:
      runs-on: ${{ matrix.os }}
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      steps:
        - shell: bash
          run: echo "DIFF::other=ran"
  ```

- Likely cause: `internal/planner/plan.go` (the runs-on check that ad63a61e changed only for the empty matrix of
  #79).
- Severity: medium-low (red on both sides, but lci runs nothing, also not the other workflow files, so the agent
  sees no other failures).
- Duplicates: #79, #135 (closed; same "only that job fails" rule for other causes), #163 (closed, other empty
  runs-on cases). Nothing open.

## 3. (main only) Job `if:`: octal strings above Int32 are read as unsigned numbers (`'0o37777777777' == 4294967295` runs the job); GitHub's server reads them as no number

- OS: both. lci abdb238b / 6a2dd183. Main 138b83f2 not run: `internal/expr/nullcmp.go` has no change between
  6a2dd183 and 138b83f2 (`git diff --stat`), so the same is expected. 5b2d0a9 (checked by code
  reading) got o2, o5, o6 and o7 right (runner rules: an octal above UInt32 is NaN, `'0o37777777777'` is -1, so
  `== 4294967295` was false). It ran o3 and o4 (Int32 wrap); main fixed those.
- GitHub (minimal fixture `ss-min-srvoct`, run https://github.com/sankalphs/lci-difftest/actions/runs/49213683162):
  `'0o17777777777' == 2147483647` and `'0o10' == 8` run (o1, o9); `'0o20000000000' == 2147483648` (o2),
  `'0o20000000000' == -2147483648` (o3), `'0o37777777777' == -1` (o4), `'0o37777777777' == 4294967295` (o5),
  `'0o40000000000' == 4294967296` (o6), `'0o37777777777' > 0` (o7) and `'0o37777777777' < 1` (o8) are all skipped:
  an octal text above Int32 is not a number on the server. Hex is unsigned there (`'0xFFFFFFFF' == 4294967295` and
  `'0x7FFFFFFFFFFFFFFF' > 4294967296` run).
- lci: o2, o5, o6 and o7 run on both hosts (`parseServerNumber` parses `0o` as UInt64, like hex); o3, o4, o8 are
  skipped (match).
- The #594 fix (server rules) treats `0o` as `0x`. sankalphs/lci#592 shows GitHub refuses octal literals above
  Int32 at load: strings follow the same Int32 limit.
- Repro: `python harness/difftest.py all ss-min-srvoct`.
- Minimal fixture: `ss-min-srvoct`

  ```yaml
  jobs:
    o5:
      if: ${{ '0o37777777777' == 4294967295 }}
      runs-on: ${{ matrix.os }}
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      steps:
        - shell: bash
          run: echo 'DIFF::o5=ran'
  ```

- Likely cause: `internal/expr/nullcmp.go:610` `parseServerNumber` (the `t[1] == 'o'` branch).
- Severity: low.
- Duplicates: #594 (closed; the regression comes from its fix), #592 (closed, literals). Nothing open.

## 4. (low) Fail-fast cancel annotation (main 138b83f2): a matrix value character outside the BMP gives two `_` in the configuration id; GitHub gives one

- OS: Windows host checked (main 138b83f2 built from source; the id code is OS-independent). 6a2dd183 and 5b2d0a9
  make no fail-fast annotation (#99), so only 138b83f2 shows this.
- GitHub (minimal fixture `ss-min-ffid`, run https://github.com/sankalphs/lci-difftest/actions/runs/49214209180,
  job 151400726690): axis `v: [slow, 'x𝄞y']`, the second leg fails, the running first leg gets `The strategy
  configuration was canceled because "surr.x_y" failed`. Fixture `ss-ffann` (run 49213222313): value `'é x𝄞'` gives
  `"uni._x_"`.
- lci 138b83f2 (`lci run --json --parallel 2 --os-policy all --no-cache`, scratch clone): `"surr.x__y"`; the
  `ss-ffann` value gives `uni._x__` by `configIDs` (the run gave that leg no annotation: the slow leg was not yet
  in a step when the other failed).
- All other ids matched GitHub: 25-character cut (`long.abcdefghijklmnopqrstuvwxy`), unique suffixes after the cut
  (`dlong.abcdefghijklmnopqrstuvw_2`, `dup.a_b_2`, case `dupcase.x_2`), `_` before a digit or `-` (`_3_10`, `_-x`,
  `_1_5`), `__x` → `_x`, objects/arrays (`_1_x`, `_1_two`), `''`/null → `job`, include-added leg `fast_yes`, two keys
  `ubuntu-latest_20`, a `name:` with the matrix (`named.bad`); runs of invalid characters are not merged (`a  b` →
  `a__b`, `a...b` → `a___b`, `é` → `_`). A leg cancelled before it starts (`max-parallel: 1`) gets no annotation on
  GitHub either.
- Repro: publish `ss-min-ffid`, then in a clone of `fx/ss-min-ffid`: `lci run --json --parallel 2 --os-policy all
  --no-cache` and read `"surr.` in the run's `result.json`.
- Minimal fixture: `ss-min-ffid`

  ```yaml
  jobs:
    surr:
      runs-on: ubuntu-latest
      strategy:
        matrix:
          v: [slow, 'x𝄞y']
      steps:
        - shell: bash
          run: if [ "${{ strategy.job-index }}" = 0 ]; then sleep 25; else sleep 5; exit 1; fi
  ```

- Likely cause: `internal/planner/matrix.go` `configIDs`: `strings.Repeat("_", max(utf16.RuneLen(r), 1))`; GitHub
  writes one `_` per character (a surrogate pair counts as one).
- Severity: low (annotation text only).
- Duplicates: #99 (closed; ADR 0168 says "the 25-character cut and the unique suffixes come from the runner source;
  no GitHub run tested them": this run confirms them). Nothing open.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| ss-mx | 49206985445, 49206985468 | `--os-policy all`: same 56 legs and markers as linux | diffs: string/boolean and hex include/exclude matches |
| ss-dyn | 49206991453 | `--os-policy all`: MATCH, as linux | MATCH (failed jobs have no GitHub job to pair) |
| ss-out | 49206997631 | `--os-policy all`: same 1 diff as linux | 1 diff: `needs.mo.outputs.*` order (Notes) |
| ss-ff | 49207003420 | refused (my error: `success()` in a step) | same on GitHub |
| ss-ff2 | 49212803116 | `--os-policy all`: MATCH | MATCH |
| ss-to | 49207012502 | `--os-policy all`: MATCH | MATCH |
| ss-coe | 49207018656 | `--os-policy all`: MATCH | MATCH (run success, lci exit 0) |
| ss-strat | 49212810408 | refused (my error: `+`) | same on GitHub |
| ss-strat2 | 49213216744 | `--os-policy all`: same 1 diff as linux | 1 diff: last-ended leg output (timing, Notes) |
| ss-min-mxbool | 49212781759 | plan error (include leg without `os`) | same |
| ss-min-mxbool2 | 49213197444 | string/boolean include/exclude diffs | same |
| ss-min-mxhex | 49212788572 | plan error (include leg without `os`) | same |
| ss-min-mxhex2 | 49213203602 | hex include/exclude diffs, octal job `if:` | same |
| ss-min-mxinf | 49212795228 | (GitHub: runs-on error only; Notes) | |
| ss-min-incos | 49213210834 | plan error, `other` not run | same |
| ss-min-srvoct | 49213683162 | o2, o5, o6, o7 run only in lci | same |
| ss-ffann | 49213222313 | skipped | diffs from `--parallel 1` only; annotation ids by hand |
| ss-min-ffid | 49214209180 | GitHub + main 138b83f2 by hand: non-BMP id | |

`ss-ff`, `ss-strat`, `ss-min-mxbool`, `ss-min-mxhex` and `ss-min-mxinf` have only their `fx/` branches: the local
folders were fixed and renamed (`ss-ff2`, `ss-strat2`, `ss-min-mxbool2`, `ss-min-mxhex2`) or deleted (`ss-min-mxinf`).

## Comment candidates

- **#78** (checked on main 6a2dd183, and 138b83f2 by `lci plan --json`): matrix include/exclude still differ when a
  string meets a boolean. GitHub converts both to numbers (as `==`): `'1'` matches `true`, `''` and `'0'` match
  `false`, and the boolean `true` matches the string axis value `'1'`, `false` matches `'0'`/`''`. lci matches a
  string and a boolean only as the text `true`/`false` (`expr.MatrixEqual`), so these forms add new legs instead.
  GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49213197444 (fixture `ss-min-mxbool2`, axis
  `v: [true, false]`, include `{v: '1', tag: str-1}`, `{v: '0', tag: str-0}`): `str-1` is merged into both `true`
  legs (jobs 151397485145, 151397485604) and `str-0` into both `false` legs (151397485616, 151397485587); lci adds the
  new legs `inc  "1" str-1` and `inc  "0" str-0` (6 legs, GitHub 5). Fixture `ss-mx` (run 49206985445): axis
  `[false]` merges `'0'`, `''` on GitHub; axis `['']` merges `false`; axis `['1']` merges `true`; axis `['0']` merges
  `false`; lci merges none of them. Also, the table row "`'true'` matches `true`" in this issue came from
  `j-mx-exclude` job `typed`, where `true` was removed by the `'1'` entry; `'true'` matches no boolean on GitHub (the
  main-only part is reported separately).
- **#594** (checked on main 6a2dd183 and 138b83f2): matrix `include`/`exclude` values are still matched with
  runner number rules (`expr.MatrixEqual` calls `coerceTypes(l, r, false)`), so hex strings wrap to Int32 there.
  GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49213203602, fixture `ss-min-mxhex2`, axis
  `v: [4294967295, -1]`, include `{v: '0xFFFFFFFF', tag: hex}`) merges the include into the `4294967295` legs
  (job 151397506280); lci merges it into the `-1` legs. With axis `[4294967295, -1, 2147483648]` and exclude
  `'0xFFFFFFFF'`, `'0x80000000'` GitHub keeps only `-1` (151397506089); lci keeps `4294967295` and `2147483648` and
  removes `-1`. Fixture `ss-mx` (run 49206985445) also shows `'0x80000000'` merging into `2147483648` on GitHub,
  and `'0xFFFFFFFF'`/`'0o37777777777'` merging into `-1` only in lci. Large octal strings match no number on
  GitHub (`'0o37777777777'` is neither `4294967295` nor `-1`).
## Notes

- Windows side of the ubuntu-only fixtures (`ss-mx`, `ss-dyn`, `ss-out`, `ss-ff2`, `ss-to`, `ss-coe`,
  `ss-strat2`): the harness adds `--os-policy strict`, so it skips them on Windows. They were rerun on the Windows
  host with a scratch copy of the harness runner that passes `--os-policy all`, and compared job by job with every
  GitHub job. Results are in the Fixtures table.
- Run conclusion against lci `ok`/exit: all fixtures agree (GitHub success = exit 0, failure = exit 1, plan errors
  exit 2). `ss-to`: GitHub run `cancelled` (job timeout), lci exit 1; both not green.
- Not tested: a job output that holds a real repository secret (only `::add-mask::` values were tested; covered by
  #175/#176 in earlier rounds).

- Main 138b83f2 was checked by hand: `lci plan --json` on `ss-min-mxbool2` gives the same legs as 6a2dd183, and on
  `fx/ss-min-mxbool` the same plan error as the include-added leg without `os`. The build and its scratch
  clones were deleted at the end. The fail-fast annotation needs a leg that is still running when another leg
  fails, so it was checked with `lci run --parallel 2 --os-policy all` (scratch clone, private `LCI_STATE_DIR`).
- `needs.<matrix job>.outputs.*` order (`ss-out`, `join(needs.mo.outputs.*, ',')`): GitHub gave
  `failure,late2,v3,set,one,lit-3, ` (keys st, after, x, e, first, lit, sp: neither the declaration order nor
  sorted), lci sorts the keys. A rerun of all 11 jobs (run 49206997631 attempt 2, job 151423389025) gave
  `v3,set,one,lit-3,failure,late2, `, so GitHub's order for a matrix job differs between attempts; lci sorts.
  Not a comment.
- `.inf` as a matrix value: the GitHub leg fails "The hosted runner lost communication with the server" (run
  49206985468, job `cinf-0`, hung 45 minutes; attempt 2, job 151420980060, had no log output after 11 minutes while
  the other legs ended in seconds, and was cancelled); lci runs it with the string `"Infinity"` (`toJSON(matrix.a)`), and an include
  `'infinity'` merges (case-insensitive string compare), GitHub adds it as a new leg. GitHub cannot run the leg, so
  not reported.
- Job names: on 6a2dd183 a matrix name with an empty trailing expression keeps a trailing blank
  (`oct ubuntu-latest 4294967295 `); GitHub trims. Fixed on main by 1078238b.
- `ss-strat2` `needs.sj.outputs.idx`: GitHub 1, lci 2. The legs ran in parallel on GitHub (no max-parallel), so the
  last-ended leg is timing; not a finding.

## Checked and matching

Linux (WSL 6a2dd183) for all fixtures. Windows (abdb238b) for `ss-mx`, `ss-dyn`, `ss-out`, `ss-ff2`, `ss-to`,
`ss-coe`, `ss-strat2` (`--os-policy all`) and the `ss-min-*` fixtures; `ss-ffann` items are Linux only.
- Include/exclude number and string forms: `'1'`, `' 1 '`, `'0x1'`, `'1e0'`, `'01'`, `'+1'`, `'1.'`, `'0o1'`,
  `'.1e1'` match `1` (`'1_0'` does not); `'1.50'`, `'1.5e0'`, `'15e-1'` match `1.5`; strings without case
  (`alpha`/`ALPHA` match `Alpha`, blanks and `İ` do not); null axis vs `''`/`0`/`false`; exclude `'2'`, `' 3 '`,
  `'0x4'`, `'5.0'`; exclude `~` vs `''`/`0`/`false`; small octal include (`'0o10'` = 8).
- Run-time matrices (`fromJSON` of a needs output): `[]`, `{}`, `"x"`, `5`, `null`, 257 legs, `{"include":[]}`,
  `{"exclude":[...]}` only, a top-level array: job failure, `always()` dependant reads `failure`; nested arrays,
  mixed scalar types (`[1,"1",true,"true",null,1.0]` = 6 legs), objects, include-only, exclude-all (runs once),
  run-time include/exclude coercion: same legs, `job-total`, values.
- Matrix job outputs: last-ended non-empty value wins, empty value does not override, failed continue-on-error leg's
  outputs kept, skipped step output kept from an earlier leg, `lit-${{ matrix.v }}`, `job.status` output; fail-fast
  job outputs (cancelled leg never ran), `if: always()` step output in the failed leg.
- Masked job outputs (`::add-mask::`): an output holding the value or a part of it is dropped; a case-variant is
  kept; `pre-${{ masked }}` dropped. Output size: 400 KB passes, 600 KB and 2 x 300 KB fail the job and drop outputs (the limit is under 600 KB,
  so an output over 1 MB fails too; not run separately).
- fail-fast: continue-on-error leg does not trigger it; all failing legs under continue-on-error give a success job
  and a default dependant runs; `fail-fast`/`max-parallel`/`continue-on-error` from needs outputs; include-added
  legs with `continue-on-error: ${{ matrix.exp == true }}`; `strategy.fail-fast`/`max-parallel` values from
  `${{ 1 == 1 }}` and `${{ 2 }}`.
- Timeouts: `timeout-minutes` from a matrix expression; a leg that times out (cancelled) does not trigger fail-fast;
  its `always()` step sees `cancelled`; dependants `failure()`/`cancelled()` skipped, `always()` and `!cancelled()`
  run with `needs.tm.result=cancelled`; `timeout-minutes: 0` and `${{ -1 }}` run.
- Run conclusion: only continue-on-error failures (matrix leg and plain job) plus an `if: false` job: GitHub
  success, lci exit 0.
- `strategy.*` in job `name:`, `continue-on-error:`, `timeout-minutes:`, `env:`, `outputs:` and `runs-on:` (lci
  runs it, not unsupported); run-time matrix gates `if: needs.gen.outputs.list != '[]'`, `!= ''`,
  `fromJSON(...)[0] != null`; dependants of a gated (skipped) job: default skipped, `!failure()` runs; a matrix job
  skipped by a failed need: `needs.skm.result=skipped`, outputs empty.
- Both sides refuse `success()` in a step script and the `+` operator.

## Ruled out

- `ss-ffann` conclusion/step diffs: with `--parallel 1` lci never has a second leg running when the first fails, so
  the slow legs are cancelled before they start (GitHub: cancelled while running). Harness setting, not a bug.
- `ss-dyn`/`ss-strat2` "only in lci" jobs named `...-${{ strategy.job-index }}`: GitHub lists no job for a job
  that fails at matrix expansion, so the harness cannot pair it; the `needs.*.result` markers match.
