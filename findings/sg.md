# SG: real-world CI, round 3 (lci main 6a2dd183: Windows abdb238b, WSL 6a2dd183)

Area: CI of small upstream projects (Python, Go, Node/TS), copied into fixtures with workflows close to upstream,
green and red (planted bug) variants. Driver: `python findings/sg_tool.py run <fx>` (copy of uw_tool.py: Windows
then WSL in sequence, private `LCI_TOOL_CACHE` `%TEMP%\sg-tc` and WSL `/var/tmp/sg-tc`, git http.postBuffer=1 MiB).
`findings/sg_envstep.py` inserts a first step that moves tool/package caches under `runner.temp`.
`findings/sg_home.py stamp|check` is the home-write check.

Upstream projects:

| fixture | upstream | commit | license |
|---|---|---|---|
| sg-filelock, sg-filelock2 | https://github.com/tox-dev/filelock | e0146e84f56c0002a273f22d4b7224da89e065ef | MIT |
| sg-stamina, sg-stamina2, sg-stamina3 | https://github.com/hynek/stamina | cec3d12e54405fc88b5bfb852411947285d7f78a | MIT |
| sg-jwt | https://github.com/golang-jwt/jwt | fbcecfe98dc2c57aade2cf21eea0ff1e757ae201 | MIT |
| sg-gover | https://github.com/hashicorp/go-version | 5ca63ba49818bf0b8776df7976f57420f3ac169b | MPL-2.0 |
| sg-pfilter | https://github.com/dorny/paths-filter | f3360c560367c9daf72b88c0e6164162034c5721 | MIT |
| sg-yargs | https://github.com/yargs/yargs | 1c05d042541b6f1ec3a5f08e5be2897f8b34d9f3 | MIT |

Each fixture keeps the upstream LICENSE; each workflow file starts with a comment that lists every change (dropped
jobs/steps and why). Common changes: `push` on any branch; matrix cut to ubuntu-latest + windows-latest and 1-2
versions; a first step (`sg caches under runner.temp`, findings/sg_envstep.py) that moves npm/pnpm/go/golangci/uv/
pre-commit/deno caches, GOPATH, GIT_CONFIG_GLOBAL, Linux HOME and Windows APPDATA/LOCALAPPDATA under runner.temp
(never the real home); DIFF:: marker steps; `.lci.yml` `remote_actions: true`; `--parallel 1`.
Dropped: Coveralls upload (jwt), codeql/scorecard/release/dependabot workflows, filelock jobs nfs/smb (sudo mounts),
symlink (HKLM registry), termux (docker), release (secrets), hooks (pre-commit network-heavy remote reusable),
paths-filter jobs test-container-without-token (container:) and test-wd-without-token (checkout path:).

## Findings

## 1. Background steps are refused: `background:`, `wait:` (and `wait-all:`, `cancel:`, `parallel:`) make the workflow file invalid in lci; GitHub runs them

- OS: both. lci main 6a2dd183 (Windows abdb238b, WSL 6a2dd183). Not a regression: the keys are new on GitHub
  (changelog 2026-06-25 "Actions steps can now be run in parallel",
  https://github.blog/changelog/2026-06-25-actions-steps-can-now-be-run-in-parallel/; workflow syntax docs list
  `background`, `wait`, `wait-all`, `cancel`, `parallel`).
- Found in: upstream tox-dev/filelock `check.yaml` (job `coverage`: a `background: true` download-artifact step with
  `id: coverage-data`, later a step `wait: coverage-data`). lci cannot run that workflow at all.
- GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/49189074372 (fixture `sg-min-bgstep`). Job `bg`
  (both OS) green: the foreground step runs while the background step sleeps (`fg_sees_bg=no`,
  `fg_slow_outcome=` empty), the `wait` step ends after it, then `after_file=yes`, `bg_out=from-bg`,
  `bg_outcome=success`. Job `bgfail`: the background step fails (exit 3), the foreground step still runs, the
  `wait bad` step fails, `after wait` is skipped, `report` (if: always()) gives `bad_outcome=failure`; job red.
- lci (both hosts): `config.workflow_invalid` (exit 2): `.github/workflows/bg.yml:50: Unknown Property wait (column 9)`.
  A file with only `background: true` (no wait step) gives `Unknown Property background`. Per ADR 0135 `lci run`
  runs the other workflows and fails this file; `lci plan` refuses the whole repository.
- Minimal fixture `fixtures/sg-min-bgstep` (`.github/workflows/bg.yml`):
  ```yaml
  on: push
  jobs:
    bg:
      runs-on: ubuntu-latest
      steps:
        - id: slow
          background: true
          shell: bash
          run: |
            sleep 8
            echo "v=from-bg" >> "$GITHUB_OUTPUT"
        - run: echo "DIFF::fg_slow_outcome=${{ steps.slow.outcome }}"
        - wait: slow
        - run: echo "DIFF::bg_out=${{ steps.slow.outputs.v }}"
  ```
  Repro: `git clone -b fx/sg-min-bgstep https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`.
- Also in a remote callee: tox-dev/github-workflows `.github/workflows/check.yaml@b9f1edf8` (filelock job `check`)
  has a `wait:` step at line 114. lci refuses the caller: `config.workflow_invalid` `.github/workflows/check.yaml:245:
  job check: error calling workflow "tox-dev/github-workflows/...check.yaml@b9f1edf8...": ...:114: Unknown Property wait`
  (exit 2, fixture `sg-filelock`; in that fixture the workflow was not even triggered by the branch push, see Notes).
- Likely cause: the step schema `internal/act/schema/workflow_schema.json` (and `internal/act/model/workflow.go`
  Step) has no `background`, `wait`, `wait-all`, `cancel` or `parallel`; the runner runs steps one at a time.
- Duplicate check (again 2026-12-14, `--state all`): no issue on sankalphs/lci or Sathvikar01/lci (searched
  "background step", "background:", "wait-all", "parallel steps"). Only #73, #74 (closed) and #673 (open): native
  shell background processes (`cmd &`, `start /b`), another area.
- Severity: high (enhancement-sized). Real projects use it (filelock); the whole workflow cannot run locally.

## 2. Self-repository `$/` refs: job `uses: $/.github/workflows/x.yml` refused ("no version specified"), step `uses: $/.github/actions/x` skipped as unknown; GitHub runs both

- OS: both. lci main 6a2dd183. GitHub docs (workflow syntax, "Reuse workflows"): `$/` is the recommended same-repository
  form for `jobs.<id>.uses` and for step `uses:`; it takes no `@ref`, resolves at the running commit, and a step
  action needs no checkout.
- Found in: upstream tox-dev/filelock `check.yaml` job `release`: `uses: $/.github/workflows/prepare-release.yaml`.
- GitHub: run https://github.com/sankalphs/lci-difftest/actions/runs/49190119373 (`caller.yml`): `call / inner` green
  with `callee_x=hello`, `after` gets `call_result=success`, `call_y=got-hello`. Run
  https://github.com/sankalphs/lci-difftest/actions/runs/49190119350 (`stepform.yml`): the `$/.github/actions/hello`
  composite step runs green.
- lci, job form (both hosts): `config.workflow_invalid` (exit 2): `.github/workflows/caller.yml:4: job call: invalid
  value workflow reference "$/.github/workflows/callee.yml": no version specified`. The refusal also stopped the other
  workflow file of the run (`stepform.yml` did not run): that part is #639 (a call refused at plan time stops the
  whole run; closed, fix 3fe0511a is newer than the tested build 6a2dd183). Current main 138b83f2 still has no `$/`
  case in `internal/workflow/call.go` (only the `load.go` pass-through), so the refusal itself stays. The whole-run
  stop was not run again on a build with 3fe0511a.
- lci, step form (fixture `sg-min-selfref2`, only `stepform.yml`): `ok: true`, but the step is a gap
  `{"id": "action:$/.github/actions/hello", "reason": "skip:unknown-action"}`: it does not run and its outputs are
  empty (GitHub: green, outputs set). A later step that reads the output would differ.
- Minimal fixtures: `fixtures/sg-min-selfref` (caller + callee + step form), `fixtures/sg-min-selfref2` (step form only):
  ```yaml
  # caller.yml
  on: push
  jobs:
    call:
      uses: $/.github/workflows/callee.yml
      with: {x: hello}
  # stepform.yml (steps)
      - id: h
        uses: $/.github/actions/hello
        with: {who: world}
  ```
  Repro: `git clone -b fx/sg-min-selfref https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`.
- Likely cause: `internal/workflow/call.go` `callRefError` (about line 362) knows only `./.github/workflows/` and
  `owner/repo/...@ref`; a `$/` value falls into the remote branch and has no `@`, so "no version specified".
  `internal/workflow/load.go` `ActionRefFormat` passes `$/` step values on ("left to the planner"), but the step
  planner has no `$/` local-action case, so it is an unknown action.
- Duplicate check (again 2026-12-14, `--state all`): none on sankalphs/lci or Sathvikar01/lci (searched `$/`,
  "self repository", "same repository uses"). Related: #639 (whole
  run stops), #318 (malformed local reusable uses: gap), commit 3a61d990 (added the `$/` pass-through in load.go).
- Severity: high for the job form (GitHub's recommended syntax; the file cannot run), medium for the step form
  (reported as a gap, but the step does not run).

## 3. --isolate: each job and matrix leg gets its own github.workspace path (GitHub: one path per run), so absolute paths in artifacts break later jobs (coverage combine false red)

- OS: both. lci main 6a2dd183. Not a regression, by ADR only (not run on 5b2d0a9): ADR 0122 says a leg without a
  slot "uses a new temp workspace, as before", so isolated legs had separate paths before slots too.
- Found in: upstream hynek/stamina `ci.yml` (fixture `sg-stamina2`, `--isolate`). The `tests` legs upload `.coverage.*`
  data with absolute paths `<workspace>/.nox/tests-*/.../site-packages/stamina/*.py`; the `coverage` job downloads them
  and runs `coverage combine` with `[tool.coverage.paths] source = ["src", ".nox/tests*/**/site-packages"]`. coverage.py
  makes a relative pattern absolute against the current directory, so it remaps only data from the same workspace path.
  GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49194338051): combine maps everything to `src`,
  3 summary rows, 100%, `coverage` and `required-checks-pass` green. lci WSL: `Combined 6 files`, the report lists
  `/tmp/lci-slots/94d66fdcb035de8e/w/fx_sg-stamina2-.../.nox/tests-3-14-.../stamina/_core.py` and
  `/tmp/lci-slots/db4f15ceef0b84a1/w/...` (one slot per leg) unmapped, 24 rows, TOTAL 97%, `--fail-under=100` exit 2;
  `coverage` and the alls-green gate red.
- Minimal fixture `fixtures/sg-min-wspath` (`lci_args: --isolate`): job `a` (matrix n: 1, 2) writes `$GITHUB_WORKSPACE`
  into an artifact; job `b` (needs a) compares. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49203885168:
  `legs_same_ws=yes`, `jobs_same_ws=yes` (ubuntu and windows). lci (Windows and WSL): `legs_same_ws=no`,
  `jobs_same_ws=no`.
  ```yaml
  jobs:
    a:
      strategy: {matrix: {n: [1, 2]}}
      runs-on: ubuntu-latest
      steps:
        - run: printf '%s' "$GITHUB_WORKSPACE" > ws-${{ matrix.n }}.txt
        - uses: actions/upload-artifact@v4
          with: {name: 'ws-${{ matrix.n }}', path: 'ws-${{ matrix.n }}.txt'}
    b:
      needs: a
      runs-on: ubuntu-latest
      steps:
        - uses: actions/download-artifact@v4
          with: {pattern: 'ws-*', merge-multiple: true}
        - run: '[ "$(cat ws-1.txt)" = "$GITHUB_WORKSPACE" ] && echo same || echo differs'
  ```
  Repro: `git clone -b fx/sg-min-wspath https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --isolate`.
- Without `--isolate` the path is the same, but the shared tree has its own design limits (ADR 0040): in
  `sg-stamina3` the `tests` job's `rm -rf src` removes `src` from the shared tree, so the combine has no `src` and
  fails the same way. So the stamina workflow cannot pass in lci in either mode.
- Likely cause: ADR 0122 F1 slot path `<temp>/lci-slots/<hash of repository, job, leg, runs-on OS>/w/<repository name>`
  (one path per job and leg). ADR 0085 records "each isolated leg has its own workspace path, a GitHub job has the same
  one" and fixed only actions/cache versioning for it (#437, closed: commit 0976dba2). No ADR (0040, 0085, 0109,
  0122) accepts the path difference as a limit for other data, so this is reported as a bug.
- Duplicate check: #437 (closed, same root cause, cache symptom only; fixed). No issue for paths inside artifacts or
  other tool data. Comment candidate on #437 or a new issue (orchestrator's choice).
- Severity: medium-high. `lci push` isolates by default (ADR 0109), and cross-job coverage combine (hynek/attrs/
  pallets style, `[tool.coverage.paths]`) is common in Python CI: a false red.

## Fixtures

| fixture | GitHub run(s) | windows | linux |
|---|---|---|---|
| sg-min-bgstep | 49189074372 | finding 1 (file refused) | finding 1 |
| sg-min-selfref | 49190119373, 49190119350 | (ubuntu-only) | finding 2 (call refused; whole run stops = #639) |
| sg-min-selfref2 | 49192032443 | (ubuntu-only) | finding 2 (step form: skip:unknown-action, outputs empty) |
| sg-min-wspath (--isolate) | 49203885168 | finding 3 (`legs_same_ws`, `jobs_same_ws` no) | finding 3 |
| sg-jwt | 49190128691, 49190128766 | MATCH (go 1.21 leg red on both: tparse@v0.20.0 needs newer go) | MATCH |
| sg-gover | 49190135112 | MATCH | MATCH |
| sg-pfilter (--isolate) | 49192054225, 49192054113 | MATCH (build, self-test) | MATCH (11 jobs; test-change-type red on both: push event diffs against the default branch, upstream expects pull_request) |
| sg-yargs | 49194394598 | MATCH (windows job) | MATCH (test (22), test-with-updated-direct-dependencies, coverage red on both: upstream tests fail on this date; test (24) cancelled by fail-fast on both) |
| sg-stamina | 49192044234 | tests/typing jobs skip:needs-skipped (build-package is ubuntu: os-mismatch, design) | coverage: GitHub red from my added Windows test legs (Windows paths in coverage data, fixture artifact); lci red at fail-under (no Windows legs, shared tree) |
| sg-stamina2 (--isolate, ubuntu-only tests) | 49194338051 | as sg-stamina | finding 3: combine unmapped slot paths, coverage + gate red (GitHub green) |
| sg-stamina3 (shared) | 49203916992 | as sg-stamina | coverage + gate red: shared tree lost `src` (`rm -rf src` of tests job; ADR 0040 design); `tests_3.14_covfiles` 3 vs 6 (shared tree) |
| sg-filelock | none (GitHub starts no run: `push` with only `tags-ignore` skips branch pushes) | `config.workflow_invalid` from the remote callee's `wait:` (finding 1) | same |
| sg-jwt-bug (plant: failing TestSGPlantFails, unused func for lint) | 49220078813, 49220079082 | plant hits on both (test legs red, lint red) | plant hits on both; lint `exit_code` GitHub [] vs lci [1] is a harness artifact (node action: GitHub log has only `##[error]issues found`) |
| sg-gover-bug (plant: failing TestSGPlantFails) | 49220087799 | plant hits on both | plant hits on both; which legs fail-fast cancels differs (`--parallel 1` order) |
| sg-pfilter-bug (plant: filter on `not_existing_path/plant.txt`) | 49220103143, 49220103051 | MATCH | MATCH |
| sg-yargs-bug (plant: failing mocha test) | 49220121670 | plant hits on both | plant hits on both; fail-fast cancel order only |
| sg-stamina-bug (plant: failing test, ubuntu-only tests, shared) | 49220136199 | as sg-stamina | plant hits on both; coverage as sg-stamina3 (shared tree) |
| sg-filelock-bug (plant: failing test, 1 test leg) | 49220167391 | plant hits on both | plant hits on both; capability job differs as in sg-filelock2 (shared tree) |
| sg-filelock2 | 49203904721 | Test 3.14 windows red in lci only: 2 of 2993 tests fail on the host (`WinError 32` file in use, Windows ACL count test in the user temp dir: host environment, see Ruled out) | tests 3.14/3.13/pypy3.11 match; `without sqlite3` red in lci (shared tree: `.venv` of the other leg exists, ADR 0040); combine red on both (GitHub exit 1 from Windows paths in coverage data, lci exit 2 fail-under) |

## Comment candidates

- **#437** (checked on main 6a2dd183): --isolate gives each job and matrix leg its own `github.workspace` path
  (`<temp>/lci-slots/<hash of repository, job, leg, OS>/w/<repo>`, ADR 0122); GitHub keeps one path per run (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49203885168: `legs_same_ws=yes`, `jobs_same_ws=yes`; lci
  Windows and WSL: `no`, `no`, fixture `fx/sg-min-wspath`). The fix 0976dba2 corrected only the actions/cache version.
  Absolute paths in artifacts still break later jobs: hynek/stamina's `coverage combine` (`[tool.coverage.paths]`)
  leaves the slot paths unmapped and fails `--fail-under=100` (GitHub green, run 49194338051, fixture
  `fx/sg-stamina2`). Same root cause, new symptom (finding 3); a new issue is also possible.

## Notes

- Tested builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183. Checked on current main 138b83f2 by source
  only: no `background`/`wait` keys in `internal/act/schema/workflow_schema.json` (finding 1), no `$/` case in
  `internal/workflow/call.go` (finding 2).
- Regressions: none. Findings 1 and 2 use GitHub syntax newer than 5b2d0a9 (5b2d0a9 not run for them). Finding 3
  existed in 5b2d0a9 (isolated legs also had separate temp workspaces).
- Host uv is 0.8.13; stamina/filelock need `uv` with `--python-preference`/newer lock features. For the Windows lci
  runs only, `findings/sg_tool.py` put a portable uv 0.13.15 (`%TEMP%\sg\uvbin`, deleted at the end) first on PATH.
  ADR 0069: the setup-uv shim uses the host uv and never downloads. Nothing was installed in WSL (WSL already had
  uv 0.13.15 in `~/.local/bin`, dated 2026-12-12, from an earlier child).
- GitHub: a `push` trigger with only `tags`/`tags-ignore` does not run on branch pushes (upstream filelock
  `check.yaml` has `push: {tags-ignore: ["**"]}` plus `branches`); my first cut dropped `branches` and GitHub started
  no run. lci's filter (`internal/workflow/filter.go`) agrees. Fixed in `sg-filelock2` with `branches: ["**"]`.
- filelock `actions.lock` (pins for a pre-commit hook) dropped; hooks job dropped (network-heavy remote reusable).
- Runtimes: sg-filelock2 Windows lci 31 min (2993 tests), WSL about 70 min (tests 3.13, 3.14, pypy3.11, no sqlite3).
- GitHub's Windows test legs upload coverage data with `D:\a\...` paths; stamina's and filelock's combine on Linux
  cannot map them (GitHub red too, exit 1). That is why the stamina fixtures 2/3/bug keep tests ubuntu-only.
- Home check (`findings/sg_home.py`): golangci-lint-action v9.3.0 sets `GOLANGCI_LINT_CACHE` to
  `%USERPROFILE%\.cache\golangci-lint` (`src/cache.ts` `getLintCacheDir`: USERPROFILE on win32, HOME elsewhere) and
  overrides the job env. Its `src/install.ts` also extracts the binary into `process.env.HOME`. Under lci on Windows
  that is the real home (ADR 0087, documented, not a bug). So the Windows lint steps of `sg-jwt`, `sg-gover`,
  `sg-jwt-bug` and `sg-gover-bug` wrote 2776 cache files to `%USERPROFILE%\.cache\golangci-lint` (06:48, 06:53,
  11:05, 11:08) and two binary folders `%USERPROFILE%\golangci-lint-2.15.0-windows-amd64` (06:46, sg-jwt) and
  `...-2.16.0-windows-amd64` (06:52, sg-gover), 41 MB each. I deleted all of them. The `.cache\golangci-lint`
  directory (created 2026-12-07 by an earlier run) and its one older file stay. Lesson: a fixture with this action
  must also set `HOME` and `USERPROFILE` under `runner.temp` for that step.
- Not attributed, left: Go telemetry counters in `%APPDATA%\go\telemetry\local` (go 1.23.4/1.24.x/1.25.x, 06:43-08:10;
  `sg_tool.py` seeds go 1.24.13, which is in the list, so some may be SG) and `%LOCALAPPDATA%\go-build` changes (Go
  build cache). Other home changes (npm-cache with cwd of fixture `b-node-ws`, opencode,
  `~/go/pkg/mod/.../sankalphs/lci`, setup-pnpm) are not from SG fixtures.

## Checked and matching

- sg-jwt, sg-gover, sg-pfilter (--isolate), sg-yargs: job and step results, DIFF:: markers and outputs match on both
  hosts. sg-filelock2: Linux test legs match. All six planted bugs hit on both hosts and on GitHub.
- Features covered with no difference: matrix include/exclude with `fromJson(needs.<job>.outputs.<x>)` dynamic matrix
  (filelock), job outputs over `needs`, `if: failure()`/`always()` steps, alls-green gate with `toJSON(needs)`
  (re-actors/alls-green), remote composite action (hynek/build-and-inspect-python-package), setup-go/setup-node/
  setup-python/setup-uv with cache, `actions/cache` with `${{ env.GOMODCACHE }}`, upload-artifact named with
  `runner.os`, download-artifact `pattern` + `merge-multiple`, `GITHUB_STEP_SUMMARY`, `concurrency` with expressions,
  `defaults.run.shell: bash` on Windows, golangci-lint-action, local node action outputs read with `fromJSON` and
  `contains` (paths-filter self-test), fail-fast cancel of a matrix.

## Ruled out

- Shared tree (ADR 0040, design): sg-stamina3 `rm -rf src` in the tests job removes `src` for the coverage job;
  `tests_3.14_covfiles` 3 vs 6; filelock `without sqlite3`/capability legs see the `.venv` of another leg.
- `--parallel 1` order: which matrix legs fail-fast cancels before they start (gover-bug, yargs-bug, yargs).
- Harness: lint `exit_code` [] vs [1] for node actions (GitHub log has no exit code line).
- Host environment: filelock Windows `WinError 32` (file in use in the lci temp dir) and
  `test_windows_directory_privacy_counts_every_entry_that_allows` (ACL count 1336 in the user temp dir); 2 of 2993.
- os-mismatch skips: ubuntu-only `build-package` on the Windows host gives `skip:needs-skipped` for its dependents
  (documented).
- sg-stamina Windows test legs: fixture artifact (my added legs break GitHub's combine too).
- sg-jwt go 1.21 leg: red on GitHub and lci (tparse@v0.20.0 needs a newer go).
