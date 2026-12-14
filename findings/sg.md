# SG: real-world CI, round 3 (lci main 6a2dd183: Windows abdb238b, WSL 6a2dd183)

Area: CI of small upstream projects (Python, Go, Node/TS), copied into fixtures with workflows close to upstream,
green and red (planted bug) variants. Driver: `python findings/sg_tool.py run <fx>` (copy of uw_tool.py: Windows
then WSL in sequence, private `LCI_TOOL_CACHE` `%TEMP%\sg-tc` and WSL `/var/tmp/sg-tc`, git http.postBuffer=1 MiB).
`findings/sg_envstep.py` inserts a first step that moves tool/package caches under `runner.temp`.
`findings/sg_home.py stamp|check` is the home-write check.

Upstream projects (planned):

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
- Duplicate check: no issue on sankalphs/lci or Sathvikar01/lci (searched "background", "wait-all", "parallel steps").
- Severity: high (enhancement-sized). Real projects use it (filelock); the whole workflow cannot run locally.

## 2. Self-repository `$/` references: a job `uses: $/.github/workflows/x.yml` is refused ("no version specified"), a step `uses: $/.github/actions/x` is skipped as an unknown action; GitHub runs both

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
  whole run, open).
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
- Duplicate check: none on sankalphs/lci or Sathvikar01/lci (searched `$/`, "self repository"). Related: #639 (whole
  run stops), #318 (malformed local reusable uses: gap), commit 3a61d990 (added the `$/` pass-through in load.go).
- Severity: high for the job form (GitHub's recommended syntax; the file cannot run), medium for the step form
  (reported as a gap, but the step does not run).

## Fixtures

| fixture | windows | linux |
|---|---|---|

## Comment candidates

## Notes

## Checked and matching

## Ruled out
