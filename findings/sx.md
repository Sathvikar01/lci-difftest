# SX findings: workflow-level and job-level keys on current main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main
138b83f2 was built offline in a scratch dir (Windows and Linux) and run on the same cases ("main" below).

Method:
- Load verdicts: `findings/sx_gen.py load|load2|load3|load4|ro` writes one workflow file per case into
  `fixtures/sx-load`, `sx-load2`, `sx-load3` (+ `sx-callee`), `sx-load4`, `sx-ro` (ubuntu-latest jobs; files starting with `_` stay in every copy).
  `python findings/sx_tool.py local <fx> windows` and `python findings/sx_tool.py wsl <fx>` run
  `lci run --json --no-cache --os-policy all --parallel 1` per file, one run at a time, with a private
  LCI_STATE_DIR (`SX_LCI`/`SX_LCI_LINUX` + `SX_TAG=-main` select the 138b83f2 build). `sx_tool.py gh <fx>` collects
  GitHub (runs, jobs, markers, refusal texts from the run page via `findings/up_ghload.py`); `sx_tool.py cmp <fx>`
  writes `out/<fx>/sx-report.md` (verdict refused/ran per file, then job names, conclusions and markers).
- Values: harness fixtures `sx-vals`, `sx-vals2`, `sx-vals3`, `sx-vals4` (ubuntu/windows matrix), run with
  `sh findings/sx_run.sh <fx>...` (win, then linux, one lci run at a time; then gh and compare).
  The minimal fixtures `sx-min-jnobj` and `sx-min-pwd` were run the same way.
- GitHub runs whose job never got a runner (empty label set) were cancelled by hand after 4-6 minutes
  (`labels=[]`, `runner_name` empty; the control job of the same push got a runner in seconds).

## 1. A job `name:` that is one expression with an object or array value (`${{ matrix.cfg }}`) runs green with the JSON text as name; GitHub does not create the job

- OS: both. lci 6a2dd183 (installed, Windows and WSL) and a build of main 138b83f2 (Windows and WSL). Not a
  regression: 5b2d0a9 `legName` also interpolates the name with `expr.InterpolateString` (code read, not run).
- GitHub (sx-min-jnobj, https://github.com/sankalphs/lci-difftest/actions/runs/49225377517, conclusion `failure`):
  the jobs `nobj`, `narr` and `nmx` are not created. Run errors: "Error when evaluating 'name' for job 'nobj'.
  .github/workflows/jnobj.yml (Line: 5, Col: 11): A mapping was not expected", the same for `nmx` (Line: 25), and
  "A sequence was not expected" for `narr` (Line: 15). The `after` job (`needs: [nobj, narr, nmx]`, `if: always()`)
  prints `failure-failure-failure` on ubuntu and windows. First seen in sx-vals3 `jn-whole.yml`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49222741489, same error, no job).
- Actual (lci): exit 0, `ok: true`. The legs run with the names `{"a":1}` and `[1]` (nmx: `{"a":1}`), job success,
  steps run (`nobj_Linux=ran`, `narr_Windows=ran`, ...). `after` prints `success-success-success`. No gap, no
  warning.
- Matching: a job name with the object inside text (`o ${{ fromJSON('{"a":1}') }}` gives `o Object` on both), a job
  name with a function error (`${{ fromJSON('x') }}`: no job on GitHub, `needs.<id>.result` = `failure` in both,
  lci exit 1), and a step `name:` object (GitHub: warning "A mapping was not expected", step runs; lci runs it).
- Minimal fixture `sx-min-jnobj` (branch `fx/sx-min-jnobj`).
- Repro: `git clone -b fx/sx-min-jnobj https://github.com/sankalphs/lci-difftest && cd lci-difftest`, then
  `lci run --json --os-policy strict --no-cache --parallel 1` (the main build on WSL was also run with
  `--os-policy all`; same result). Compare the leg names and the `DIFF::` lines.
- Minimal workflow:

```yaml
on: push
jobs:
  nobj:
    name: ${{ fromJSON('{"a":1}') }}   # also ${{ fromJSON('[1]') }}, or ${{ matrix.cfg }} with cfg: [{a: 1}]
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::nobj=ran"     # GitHub: job not created; lci: runs
  after:
    needs: nobj
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::after=${{ needs.nobj.result }}"   # GitHub failure, lci success
```

- Likely cause: `internal/planner/matrix.go:601` `legName` interpolates the name with `expr.InterpolateString`,
  which writes an object or array as JSON text. GitHub evaluates a name that is exactly one expression as a value
  and refuses a mapping or sequence. The fix is to treat that value like a name function error (the
  `setup.name` failure of ADR 0135).
- Severity: medium (false green: GitHub fails the run and gives `needs.<id>.result` = `failure`).
- Duplicates: none found (searched "job name mapping", "name not expected", "job name object"). Related closed:
  #629 (job `environment:` name object), #235 (job output object), #292 (run-name object), #38 (matrix objects in
  the default name suffix).

## 2. (low) Linux: `$PWD` in a bash/sh step is the working-directory text as written (`./sub`, `sub/`, `sub/.`, `sub//`, a symlink name); GitHub gives the clean physical path

- OS: Linux (WSL Ubuntu-26.04). lci 6a2dd183 and a build of main 138b83f2. On Windows, `withPWD` sets no PWD
  (from the code; the fixture is ubuntu only). Not a regression: 5b2d0a9 `withPWD` also appends `PWD=<dir>` (code
  read, not run).
- GitHub (sx-min-pwd, https://github.com/sankalphs/lci-difftest/actions/runs/49225516734, ubuntu-latest, bash):
  `${PWD#"$GITHUB_WORKSPACE"}` is `''` for `working-directory: .` and `defaults.run.working-directory: ./` (also
  `shell: sh`), and `/sub` for `./sub`, `sub/`, `sub/.`, `sub//`, `${{ github.workspace }}/sub/` and `lnk` (a
  symlink to `sub` made in an earlier step). First seen in sx-vals `defs.yml` (`dwd`: `basename "$PWD"` =
  `lci-difftest` on GitHub, `.` in lci).
- Actual (lci, Linux): `/.`, `/./`, `/./sub`, `/sub/`, `/sub/.`, `/sub//`, `/sub/` and `/lnk`. In sx-vals `defs.yml`,
  `basename "$PWD"` is `.` for `working-directory: .`.
- Minimal fixture `sx-min-pwd` (branch `fx/sx-min-pwd`).
- Repro (Linux): `git clone -b fx/sx-min-pwd https://github.com/sankalphs/lci-difftest && cd lci-difftest`, then
  `lci run --json --os-policy strict --no-cache --parallel 1` (the main build was also run with
  `--os-policy all`; same result). Look at the `DIFF::` lines of job `pwd`.
- Minimal workflow:

```yaml
on: push
jobs:
  pwd:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - working-directory: ./sub     # also ., sub/, sub/., sub//
        run: echo "DIFF::dotsub=${PWD#"$GITHUB_WORKSPACE"}"   # GitHub /sub, lci /./sub
```

- Likely cause: `internal/executor/local.go:873` `withPWD` appends `PWD=<dir>` with the directory text as joined
  (it only drops PWD when the path has `..`). Bash keeps an inherited PWD that names the current directory, so the
  `.` elements, the slashes and the symlink name stay. The GitHub runner does not set PWD; bash then takes the
  physical path from `getcwd`. A fix: give `filepath.EvalSymlinks(dir)` (or no PWD).
- Severity: low (a script that compares `$PWD` with `$GITHUB_WORKSPACE` or uses `basename "$PWD"` gets another
  value).
- Duplicates: none open. Related closed #500 (PWD for non-POSIX shells; the fix keeps `PWD=<dir>` for bash/sh) and
  #329 (`lnk/..` cleaned as text).

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| sx-load | diffs (#292 and #373 notes; `__` callee id fixed on main) | same | 92 files, one case each |
| sx-load2 | diffs (#292 note; deferred run-name, ruled out) | same | 15 files |
| sx-load3 | match (perm-null: no GitHub run, note) | match | 15 files |
| sx-load4 | match | match | 26 files: permissions, job ids |
| sx-callee | match | match | 2 files (callee run-name) |
| sx-ro | diffs (#373 note) | same | 12 files |
| sx-vals | diffs (#204 note; wnull/wtrim fixed on main; dw has no checkout, ruled out) | same + finding 2 (`dwd`) | names, defaults, namefail |
| sx-vals2 | match | match | job name contexts, github.job/workflow, env, defaults with expressions |
| sx-vals3 | diffs (finding 1, `jn-whole.yml`) | same | jn-obj, jn-whole, jn-misc |
| sx-vals4 | match | match | workflow/job defaults working-directory with checkout |
| sx-min-jnobj | diffs (finding 1) | same | minimal |
| sx-min-pwd | n/a (ubuntu only) | diffs (finding 2) | minimal |

The `dj` marker (`basename` of the workspace) differs on every side only because the local clone dir has another
name; it is not a difference. In names.yml, `wemoji` and `wnomx` have one name for both matrix legs, so the
compare script pairs them wrongly on Linux (harness artefact).

## Comment candidates

- **#373** (checked on main 6a2dd183 and on a build of main 138b83f2): a `runs-on` with no label at all still runs as a
  full match. GitHub accepts these files, gives the job `labels: []` and never gives it a runner; lci runs the job on
  the host with no gap (`ok: true`, `gaps: []`, leg reason empty), on Windows and WSL with
  `--os-policy all` (from the code, `strict` and `host` give the same: the leg "matches" because nothing in it
  disagrees with the host; not run). Forms:
  `runs-on: []`, `runs-on: {}`, `runs-on: {labels: []}`, `runs-on: ${{ fromJSON('[]') }}`,
  `runs-on: {labels: "${{ fromJSON('[]') }}"}`. GitHub runs (job `queued`, `labels=[]`, `runner_name` empty for
  5 min 30 s, then cancelled by hand; the `control.yml` job of the same push got a runner in seconds):
  https://github.com/sankalphs/lci-difftest/actions/runs/49222721333 (`[]`),
  https://github.com/sankalphs/lci-difftest/actions/runs/49222721014 (`{}`; also 4 min 47 s in
  https://github.com/sankalphs/lci-difftest/actions/runs/49221896034),
  https://github.com/sankalphs/lci-difftest/actions/runs/49222721159 (`{labels: []}`),
  https://github.com/sankalphs/lci-difftest/actions/runs/49222721289 (`${{ fromJSON('[]') }}`),
  https://github.com/sankalphs/lci-difftest/actions/runs/49222721122 (`{labels: "${{ fromJSON('[]') }}"}`).
  Minimal fixture `sx-ro` (one file per form; branch `fx/sx-ro`):
  ```yaml
  on: push
  jobs:
    j:
      runs-on: {labels: []}     # or [], {}, ${{ fromJSON('[]') }}
      steps:
        - run: echo "DIFF::c=ok"
  ```
  Steps: in a git repo with only that file, `lci run --json` (exit 0, job success, no gap). A `null`/`''` label
  (`runs-on: ${{ null }}`) is refused by both (lci `config.expression_invalid` "runs-on expression gives an empty
  label"; GitHub "Unexpected value ''"). Likely cause: `internal/planner/os.go` `noHostedRunner` loops over the
  labels, so an empty list gives no note, and `applyOSPolicy` `matches` is true for a leg with no label OS, no arch,
  no unknown label and no group. Severity: medium (false green: a job GitHub never starts passes locally; the push
  guard accepts it).

- **#292** (checked on main 6a2dd183 and on a build of main 138b83f2): a `run-name:` that is always a mapping or a
  sequence, but is not written as `${{ github.event }}`, still runs green. GitHub refuses each run
  (`startup_failure`, "Error when evaluating 'run-name'. ... A mapping was not expected" / "A sequence was not
  expected"); lci exit 0, job success, no gap, on Windows and WSL:
  | run-name | GitHub run |
  |---|---|
  | `${{ github }}` | https://github.com/sankalphs/lci-difftest/actions/runs/49221895944 |
  | `${{ GITHUB }}` | https://github.com/sankalphs/lci-difftest/actions/runs/49222704819 |
  | `${{ github['event'] }}` | https://github.com/sankalphs/lci-difftest/actions/runs/49222704808 |
  | `${{ github.* }}` (sequence) | https://github.com/sankalphs/lci-difftest/actions/runs/49222704874 |
  | `${{ vars }}` (no `.lci.yml` `vars:`) | https://github.com/sankalphs/lci-difftest/actions/runs/49222704901 |

  Matching: `${{ github.event }}`, `${{ inputs }}`, `${{ fromJSON('[1]') }}`, `${{ github.event_name == 'push' &&
  fromJSON('[1]') }}`, a bad `format`/`fromJSON` on a plan-time value (all refused by both); `x ${{ github }}`
  and `x ${{ fromJSON('[1]') }}` inside text (GitHub run names `x Object`, `x Array`, both run). Likely cause:
  `internal/planner/plan.go` `runName`: `isDeferred` is true for a whole `github` (`refs.Whole`) or any `vars`
  read, and only `wholeEventRE` (`${{ github.event }}` in that spelling) is decided; the whole `github` context,
  its index/filter forms and the whole `vars` context are always objects/arrays too. Minimal fixtures `sx-load`
  (`rn-ghwhole.yml`) and `sx-load2` (`rn-ghupper.yml`, `rn-ghidx.yml`, `rn-ghfilter.yml`, `rn-varswhole.yml`):
  ```yaml
  on: push
  run-name: ${{ github }}
  jobs:
    j:
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::c=ok"
  ```
  Steps: in a git repo with only that file, `lci run --json --no-cache --os-policy all --parallel 1` (exit 0, job
  success, no gap).
  Severity: low (rare; a run-name that is a whole context is a mistake).

- **#204** (checked on main 6a2dd183 and on a build of main 138b83f2): a job `name:` that is only blanks. GitHub
  (https://github.com/sankalphs/lci-difftest/actions/runs/49221964944, sx-vals `names.yml`, matrix `os:
  [ubuntu-latest, windows-latest]`) names the leg of `name: "   "` as `wlit (ubuntu-latest)` (the job id, as if no
  name), and the leg of `name: ${{ '   ' }}` as `    (ubuntu-latest)` (the blanks kept). lci names both
  ` (ubuntu-latest)` / ` (windows-latest)`, so the two jobs also get the same name. Workflow:
  ```yaml
  on: push
  jobs:
    wlit:
      name: "   "
      strategy:
        matrix:
          os: [ubuntu-latest, windows-latest]
      runs-on: ${{ matrix.os }}
      steps:
        - shell: bash
          run: echo "DIFF::wlit=$GITHUB_JOB"
  ```
  Steps: `git clone -b fx/sx-vals https://github.com/sankalphs/lci-difftest && cd lci-difftest`, then
  `lci run --json --no-cache --os-policy all --parallel 1` and read the leg names of `names.yml`. Likely cause:
  `internal/planner/matrix.go` `legName`: a literal name (and a `${{ '...' }}` literal, via `stringLiteral`) is
  trimmed to `""` and the matrix suffix is added; there is no fall back to `job.ID` as in `JobNameValue`.
  Severity: low (display only). Main 138b83f2 already fixed two other cases of the same file: `${{ matrix.none }}`
  now gives `wnull` and `" t ${{ matrix.os }} "` is trimmed (commit 1078238b).

## Notes

- `permissions: ` with no value (null): GitHub started no run at all for that file (no run, no error in the
  Actions list); lci refuses the file (exit 2, "Expected a mapping got scalar"). Not reported: no GitHub verdict.
- A workflow `name:` may not hold an expression on GitHub ("A template expression is not allowed in this
  context"); lci refuses it too. The first `sx-vals` `vals.yml` had one by mistake; `sx-vals2` repeats it with a
  literal name.
- Cancelled by me (no runner, labels `[]`): runs 49221896034, 49222721014, 49222721122, 49222721159, 49222721289,
  49222721333.
- Reserved `__` id in a called workflow (`_dunder.yml`, job `__x`): GitHub refuses the caller ("IDs starting with
  '__' are reserved"). lci 6a2dd183 runs it; main 138b83f2 refuses it (commit 50734ab1). Closed #634 covers it.
- The 138b83f2 build was used on sx-load, sx-load2, sx-load3, sx-callee, sx-ro, sx-vals*, sx-min-*; it gave no
  new difference that 6a2dd183 does not show (no "(main only)" finding).

- Run logs: `out_sx_1.log` (sx-load, Windows), `out_sx_2.log` (sx-load, WSL), `out_sx_3.log` (round 2: sx-ro and
  sx-load2; then sx-load, sx-ro and sx-load2 with the main build), `out_sx_4.log` (round 3: sx-load3, sx-callee, sx-vals*), `out_sx_5.log` (sx-min-jnobj,
  sx-min-pwd), `out_sx_6.log` (sx-load4). User paths are normalised; token-like strings would be redacted.

## Checked and matching

Load verdicts (refused by both, or run by both), Windows and Linux, 6a2dd183 and 138b83f2:
- `run-name`: refused for secrets/env/runner/hashFiles/always/success/job/strategy, a mapping or sequence value,
  `${{ }}`, a bad `format`, `fromJSON(github.ref_name)`, `${{ inputs }}`, `fromJSON('[1]')`. Run for empty, null,
  a number, a bool, inputs.x, `github.job`, payload, workspace, `x ${{ github }}` (`x Object`), `x ${{
  fromJSON('[1]') }}` (`x Array`), `github.token` (empty), a YAML block scalar, an invalid callee run-name (GitHub
  ignores it).
- `github.workflow`/`GITHUB_WORKFLOW` with and without `name:`, `github.job`; workflow `name:` null.
- Workflow `env:`: refused for env/runner/hashFiles/matrix/job/always/strategy/needs/steps, a list, null; run for
  secrets and vars.
- Job `env:`: refused for env/runner/steps/job/hashFiles/always, null; run for secrets, matrix, needs, strategy.
- Job `name:`: refused for runner/hashFiles/always/job, a mapping; run for matrix/strategy/needs/github/env
  values, null, a cut to 97 characters + `...` (UTF-16 count with an emoji), an expression of 156 characters (not
  cut), numbers, bools, `Object`/`Array` in text. A failing name function (`fromJSON('x')`) gives no job and
  `needs.<id>.result` = `failure` in both.
- `runs-on`: refused for env/secrets/runner/hashFiles/always, an extra key, `${{ null }}`, `Labels:` (case), a
  nested sequence; run for a string, an array with a duplicate label (also in other case), a matrix
  expression, a `fromJSON` object with `labels`. An unknown label was not run (ADR 0008: such a label runs on the
  host).
- `defaults.run`: workflow level refused for env/vars/secrets/github expressions, unknown keys, null; run for
  `${{ 'bash' }}`, `{}`, `run: {}`. Job level run for env and matrix, refused for hashFiles/always/unknown key.
  Workflow `defaults.run.working-directory` with checkout, job `defaults.run` over workflow `defaults.run`, and
  `${{ env.D }}/../${{ matrix.d }}` match (sx-vals4).
- `permissions` (sx-load4): refused by both for an unknown scope (workflow and job), `admin`, `Read`, `Contents`,
  `1`, `id-token: read`, a sequence, the strings `none` and `read`; run by both for `read-all`, `write-all`, `{}`,
  `models: read`, `${{ 'read-all' }}` (workflow and job), `contents: ${{ 'read' }}`. `permissions:` null: see Notes.
- Unknown top-level and job keys, and key case (`Jobs:`, `Runs-On:`, `Steps:`, `On:`, `Name:`, `Env:`, `Run:`) are
  refused by both. Job ids `-x`, `1x`, `éx`, ids of 100, 101 and 300
  characters, and `a` with `A` in one file ("'A' is already defined") are refused by both; `_x`, `X`, `a-b` run.
- 299 jobs (`if: false`) and 257 jobs with `needs` run in both. `steps: []`, `steps:` null, `strategy:` null and a
  null job are refused by both.

## Ruled out

- `run-name` that reads the payload (`github.event['head_commit']`), `vars.*` with no `.lci.yml` vars
  (`fromJSON(vars.SX_NOPE)`), or identity (`fromJSON(github.actor)`): lci defers it and runs; GitHub refuses
  (runs 49222704705, 49222704795, 49222704886). Documented in ADR 0022.
- Custom `runs-on` labels without `self-hosted` run on the host (ADR 0008).
- `defs.yml` `dw`/`dwdenv` (sx-vals, sx-vals3) had no checkout, so GitHub failed on a missing `sub`; lci shares one
  workspace (ADR 0040). sx-vals4 repeats them with checkout: match.
- `__` callee job id: fixed on main 138b83f2 (see Notes).
