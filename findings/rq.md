# RQ: `permissions:` validation and visible effects (main 6a2dd183; source main 138b83f2)

Builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree). Source main 138b83f2 was not built:
`git diff 6a2dd183..138b83f2` does not touch `internal/workflow/permissions.go`, `checkPermissions`/`expandCall` in
`internal/workflow/call.go`, `idTokenWrite` in `internal/workflow/load.go` or `oidcWarnings` in
`internal/cli/cmd_run.go` (the only `call.go` change is the per-file refusal of #639). So both results below hold on
138b83f2 by source.

## 1. A called workflow whose workflow-level `permissions:` ask for more than the caller grants runs green when each job lowers them; GitHub refuses the caller at start

- OS: both (Windows abdb238b, WSL 6a2dd183). Severity: medium (false green; GitHub gives `startup_failure` and runs
  no job of the caller file).
- Minimal fixture: `rq-min-wfperm`

```yaml
# .github/workflows/caller.yml
name: caller
on: push
jobs:
  call:
    permissions:
      contents: read
    uses: ./.github/workflows/callee.yml
# .github/workflows/callee.yml
name: callee
on:
  workflow_call:
permissions:          # more than the caller job grants
  contents: write
jobs:
  inner:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    permissions:      # the only job lowers it again
      contents: read
    steps:
      - shell: bash
        run: echo "DIFF::inner_${{ runner.os }}=ran"
```

- Expected (GitHub): the caller file is refused before any job starts:
  "Error calling workflow '.../callee.yml@<sha>'. The workflow is requesting 'contents: write', but is only allowed
  'contents: read'." Caller run (startup_failure, no job):
  https://github.com/sankalphs/lci-difftest/actions/runs/49270653698 (the other file `ok.yml` runs:
  https://github.com/sankalphs/lci-difftest/actions/runs/49270653575).
- Actual (lci, both hosts): `lci plan --json` and `lci run --json` accept the file; `call / inner` runs and passes,
  `ok: true`, exit 0, no gap or warning.
- More forms that GitHub refuses with the same "The workflow is requesting" error and lci runs green (fixture
  `rq-perm`, GitHub sha 8b11234832):
  - callee `permissions: write-all`, job `permissions: {contents: read}`, grant `contents: read` (`g01-wfwa-joblower.yml`,
    https://github.com/sankalphs/lci-difftest/actions/runs/49269724939; GitHub lists every write scope).
  - callee `permissions: {contents: write}`, job `permissions: {}`, grant `contents: read` (`g02-wfcw-jobempty.yml`,
    https://github.com/sankalphs/lci-difftest/actions/runs/49269724908).
  - nested: grant `contents: read` -> middle callee with workflow-level `contents: write` and a call job
    `permissions: {contents: read}` -> plain callee (`rq-perm2` `n01-nested.yml`,
    https://github.com/sankalphs/lci-difftest/actions/runs/49270580964).
  - grant from the caller's workflow-level `permissions: {contents: read}` (no job-level grant) (`n02-wfgrant.yml`,
    https://github.com/sankalphs/lci-difftest/actions/runs/49270580757).
  - callee `permissions: read-all`, job `{}` (`n03-readall.yml`, https://github.com/sankalphs/lci-difftest/actions/runs/49270580815).
  - callee `permissions: ${{ 'write-all' }}` (literal expression), job `{contents: read}` (`n04-wfexpr.yml`,
    https://github.com/sankalphs/lci-difftest/actions/runs/49270580735).
  - callee `permissions: {id-token: write}`, job `{contents: read}`, grant `contents: read` (`n05-idwlower.yml`,
    https://github.com/sankalphs/lci-difftest/actions/runs/49270580823: "requesting 'id-token: write', but is only
    allowed 'id-token: none'").
  - Control that matches: the same callee under a `write-all` grant runs on both (`n06-idwlower-wa.yml`,
    https://github.com/sankalphs/lci-difftest/actions/runs/49270580701).
- When the callee job does not set `permissions:` itself, lci already refuses the same file (it checks the
  workflow-level value through the job: `g15-calleewfidw-jobnone.yml`, GitHub
  https://github.com/sankalphs/lci-difftest/actions/runs/49269724777 "The workflow is requesting 'id-token: write',
  but is only allowed 'id-token: none'"; lci "the nested job 'inner' is requesting 'id-token: write'"). Only the
  form where every job overrides the workflow level is missed.
- Repro: `python harness/difftest.py all rq-min-wfperm` (or `lci run --json` in a clone of `fx/rq-min-wfperm`).
- Likely cause: `internal/workflow/call.go:286` `checkPermissions` compares only `jobPermissions(callee, cj)` of each
  called job with the grant. GitHub also compares the called workflow's own top-level `permissions:` (`callee.Permissions`)
  with the grant, before the job check. Fix: when `callee.Permissions != nil`, check `callee.Permissions.exceeds(grant)`
  first and report "the workflow is requesting ...".
- Duplicate check: `gh issue list -R sankalphs/lci --state all` titles with permission/token: closest is closed #205
  (a called *job* that asks for more than the grant; fixed by `checkPermissions`). This is the separate workflow-level
  rule, which the #205 fix does not cover. If the orchestrator prefers, it fits as a comment on #205.
  Not a regression: 5b2d0a9 had no grant check at all (#205 was fixed after it). `gh issue list --search "workflow is
  requesting"`: only #205 (sankalphs), none on Sathvikar01/lci. #205 body and comments name only the nested-job rule.
  Sathvikar01/lci: no match (titles with permission/id-token/oidc: only closed Sathvikar01/lci#795, newer scope keys).

## Fixtures

| fixture | windows | linux | GitHub |
|---|---|---|---|
| rq-perm (27 case files + 9 callees as published; `rq_tool.py` plan per file, run for o*/g01-03/g08/g12) | 2 diffs (g01, g02); OIDC vars unset everywhere (documented gap, see comment candidate) | same | sha 8b11234832, per-file runs (e.g. g01 49269724939) |
| rq-nullcallee (callee job `permissions:` null) | match (both refuse) | match | https://github.com/sankalphs/lci-difftest/actions/runs/49269724421 |
| rq-perm2 (6 case files + 6 callees: workflow-level callee permissions; only `lci plan` per file) | 5 diffs (n01-n05) | 5 diffs | sha 65ac03bc77, e.g. n01 https://github.com/sankalphs/lci-difftest/actions/runs/49270580964 |
| rq-min-wfperm (harness `all`) | caller.yml runs green (GitHub startup_failure); `ok.yml/red (windows-latest)` cancelled on GitHub by fail-fast (not a bug) | caller.yml runs green | https://github.com/sankalphs/lci-difftest/actions/runs/49270653698, https://github.com/sankalphs/lci-difftest/actions/runs/49270653575 |
| rq-min-oidccall (harness `all`) | OIDC URL `set` on GitHub, `unset` in lci (documented); no warning for `call/inner` | same | https://github.com/sankalphs/lci-difftest/actions/runs/49270667669 |

## Comment candidates

- **#319** (checked on main 6a2dd183; `oidcWarnings`/`idTokenWrite` unchanged on 138b83f2): the fix warns for a job
  whose own (or own workflow's) `permissions:` give `id-token: write`. A called job without its own `permissions:`
  inherits the caller's grant on GitHub, and gets `ACTIONS_ID_TOKEN_REQUEST_URL` and `_TOKEN`. lci gives no warning
  for it, so a local OIDC failure there has no explanation (and `ok: true` hides that the gap exists). Fixture
  `rq-min-oidccall`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49270667669:
  ```yaml
  # caller.yml
  jobs:
    call:
      permissions: {id-token: write, contents: read}
      uses: ./.github/workflows/callee.yml   # callee job `inner` sets no permissions
    direct:
      permissions: {id-token: write, contents: read}
      ...
  ```
  GitHub: both `direct` and `call / inner` see the URL set (both OS legs). lci (Windows abdb238b, WSL 6a2dd183):
  both unset (documented), but `result.warnings` names only `caller.yml/direct`. The same happens when the grant is
  the caller's workflow-level `permissions: {id-token: write}` (`rq-perm` `o04-callwfgrant.yml`,
  https://github.com/sankalphs/lci-difftest/actions/runs/49269724845) and for `o03-callgrant.yml`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49269724657). A callee that sets `id-token: write` itself
  (job or workflow level) is warned (o05, o06). Cause: `internal/workflow/load.go:940` sets `Job.IDToken` from the
  callee file only, and `expandCall` (`internal/workflow/call.go:470`) copies it without the caller's grant.

## Notes

- `lci plan --json` has no warnings field. The OIDC warning comes only from `lci run`. Not reported (plan is a plan).
- `lci plan` refuses the whole plan when any file in `.github/workflows` is invalid, also a callee-only
  (`on: workflow_call`) file that no event starts. `lci run` runs the valid files beside it and lists the file in
  `result.invalid_workflows` (ok false; checked on Windows abdb238b with `ok.yml` + `_c_jobnull.yml`, ADR 0135). GitHub refuses
  the invalid callee file as its own failed run (`_c_jobnull.yml`,
  https://github.com/sankalphs/lci-difftest/actions/runs/49269719621). I moved that case to `rq-nullcallee`.
- Block scalar level `contents: |` + `read` (value `read\n`): both refuse. lci's text "Expected read got read" hides
  the trailing line break (GitHub: "Unexpected value 'read'", equally unclear). Text only, not reported.
- The GitHub error for a workflow-level request lists every scope over the grant; lci (for the job check) names one
  scope. Text only.
- `ok.yml/red` in `rq-min-wfperm`: the GitHub Windows leg was cancelled by fail-fast after the Ubuntu leg failed;
  lci runs one leg per host. Not related to permissions.
- Nothing was created on GitHub (no secret, variable or environment). No token value was printed; markers hold only
  set/unset, plain log lines hold lengths.

- Local `fixtures/rq-perm` differs from its published branch `fx/rq-perm` (8b11234832): `_c_jobnull.yml` and
  `g06-calleejobnull.yml` moved to `fixtures/rq-nullcallee`. `findings/rq_gen.py` writes the published form. Per-file
  driver: `findings/rq_tool.py` (copy of `sp_tool.py`; files starting with `_` stay in every copy, so test
  `rq-min-*` fixtures with the harness, not with this tool).

## Checked and matching

All on both hosts (6a2dd183), against the GitHub runs of `rq-perm` sha 8b11234832 / `rq-perm2` sha 65ac03bc77:
- OIDC request variables: lci leaves them unset everywhere (documented by the #319 warning). Warning present where
  GitHub sets them for: job `id-token: ${{ 'write' }}` (o01), job `permissions: ${{ 'write-all' }}` (o02), callee job
  `id-token: write` (o05), callee workflow-level `id-token: write` (o06), anchor/alias permissions (o09), level alias
  `id-token: *lv` (o10), plain job (o11), workflow `write-all` (o12). No warning where GitHub leaves them unset: callee
  job lowering under `write-all` (o07), job `{}` under workflow `write-all` (o08), job without permissions (o11 `n`).
- Call grants: grant `drives: write` vs callee `drives: write` runs (g03); grant `contents: read` vs callee `drives:
  write` refused (g04); remote callee (`remote_actions: true`) asking `contents: write` over `contents: read` refused
  (g13); callee workflow-level `id-token: write` with a job without permissions refused (g15).
- Validation: job `permissions:` null refused (g05, GitHub "Unexpected value ''"), callee job null refused
  (rq-nullcallee), duplicate scope key refused (g07), context expressions `${{ github.ref_name }}`,
  `${{ github.event_name == ... }}`, `${{ env.P }}` refused (g09, g10, g14), block scalar `read\n` refused (g11),
  folded `>-` `read` runs (g12), job `permissions: *p` with the anchor on a matrix include value holding `drives: write`
  runs (g08).

## Ruled out

- OIDC variables unset in lci: documented (#319 fix, run warning; no OIDC service).
- Caller with no `permissions:` anywhere: not checked by lci (ADR 0086, repository default unknown); se.md covered it.
- Not retested (covered by XV, SX, SP, SE, Y on 6a2dd183/5b2d0a9): scope names, levels (`admin`, `Read`, numbers,
  `id-token: read`, `models: write`), `read-all`/`write-all`/`{}`, literal-expression levels, job-level grants vs
  callee jobs.
