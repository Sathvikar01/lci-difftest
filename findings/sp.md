# SP: job `environment:`, `vars`/`secrets` scope, `permissions:` validation (main 6a2dd183)

lci builds: Windows `lci` = abdb238b, WSL `~/.local/bin/lci` = 6a2dd183 (same tree, main 6a2dd183).
Source main moved on after the build. The #629 fix (45e5a186, 2026-12-13) and the #630 fix (8d1c9a3f) are not in
6a2dd183. To check them, I built source main 138b83f2 offline (`git archive` + `go build`, Windows only) as
`lci-head.exe` in the session scratch dir (deleted at the end).
Driver: `findings/sp_tool.py` (per-file `lci plan` / `lci run --parallel 1`, so one refused file does not stop the
others, #639; GitHub collection through `xi_tool.gh`; WSL through the script file `findings/sp_wsl.sh`).
Generator: `findings/sp_gen.py` (fixture `sp-perm`).

## 1. (main only) A job `environment:` expression that gives a mapping with a `deployment` key fails the job; GitHub runs it

- OS: both. Checked with source main 138b83f2 built for Windows and cross-built for Linux (WSL run); evidence in
  `findings/out_sp_1.log`. The installed 6a2dd183 build runs the job, as GitHub does (harness: MATCH on both hosts).
  The check came with the #629 fix 45e5a186 (2026-12-13), so 5b2d0a9 has no such check (by source; no 5b2d0a9 binary
  was run).
- Minimal workflow (fixture `sp-min-envdeploy`):

```yaml
on: push
jobs:
  depfalse:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    environment: ${{ fromJSON('{"name":"sp-a","deployment":false}') }}
    steps:
      - run: echo "DIFF::depfalse=ran"
  deptrue:   # same, with {"name":"sp-a","url":"https://example.com/d","deployment":true}
  plain:     # environment: sp-a
```

- Expected (GitHub): all 6 legs pass, https://github.com/sankalphs/lci-difftest/actions/runs/49204464383. The same
  case in `sp-env` job `e01-deploykey` also passes: https://github.com/sankalphs/lci-difftest/actions/runs/49203877814.
  GitHub's environment mapping has `name`, `url` and `deployment` (the YAML form `deployment: false` passes too, XV/TF).
- Actual (lci source main 138b83f2, clone of `fx/sp-min-envdeploy` at f75eafe5; Windows
  `lci run --json --no-cache --parallel 1 --os-policy all`, WSL the same without `--os-policy`): `ok: false`,
  `run.job_failed`; `depfalse` and `deptrue`
  fail before any step with `Error when evaluating 'environment' for job 'depfalse'. .github/workflows/dep.yml
  (Line: 9, Col: 18): Unexpected value 'deployment'`; `plain` passes. A valid workflow fails locally, so
  `lci push` refuses it.
- Repro: build lci at 138b83f2 (or later main). Clone `fx/sp-min-envdeploy` and run
  `lci run --json --no-cache --parallel 1`.
- Likely cause: `internal/runner/control.go:290-293` (`environmentError`, added by 45e5a186 for #629). It allows only
  the `name` and `url` keys of a mapping result. GitHub also allows `deployment`.
- Duplicate check: `gh issue list -R sankalphs/lci --state all --search "environment deployment"` and
  `-R Sathvikar01/lci` ("environment deployment", "Unexpected value deployment", "environment mapping key"; list
  fetched again at the end, up to #677). #129 (closed) is a `deployment` expression in the YAML form that lci passes.
  Sathvikar01/lci#373 (closed) is the YAML form `deployment: false` refused by the loader. #629 (closed) is the fix
  that added this check; its comments do not mention `deployment`. None is the expression-mapping case.
- Severity: medium (false red on a valid workflow).
- Minimal fixture: `sp-min-envdeploy`.

## Fixtures

| fixture | windows (6a2dd183) | linux (6a2dd183) | GitHub |
|---|---|---|---|
| sp-perm (36 case files + 9 callees: permission scopes/levels, literal-expression levels, call grants; `lci plan` per file) | 36/36 match | 36/36 match | per-file runs at 97abea4f9c, e.g. k01 https://github.com/sankalphs/lci-difftest/actions/runs/49203741949, k06 https://github.com/sankalphs/lci-difftest/actions/runs/49203741960 |
| sp-env (17 jobs: environment mapping from expressions) | MATCH (ubuntu-only jobs, harness strict: `skip:os-mismatch`) | 9 jobs run green that GitHub fails (#629 area, see the comment candidate) | https://github.com/sankalphs/lci-difftest/actions/runs/49203877814 |
| sp-envlvl (environment-level vars/secrets over repo-level, callee with `secrets: inherit`) | ubuntu-only, skipped (strict) | env-level values differ (documented, Ruled out) | https://github.com/sankalphs/lci-difftest/actions/runs/49203883232 |
| sp-min-envdeploy | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49204464383 (source main 138b83f2 on both hosts: depfalse/deptrue fail with "Unexpected value 'deployment'") |
| sp-min-envkeys | 6 diffs (jobs run green, GitHub fails them) | 6 diffs | https://github.com/sankalphs/lci-difftest/actions/runs/49204472177 (138b83f2 on both hosts: same 6 diffs) |
| xv-perm, xv-env (XV fixtures, recorded GitHub runs; `lci plan` per file on main, Windows) | 4 changes since 5b2d0a9, all now match GitHub (#294 `drives`/`code-quality` literal expressions run; #129 `environment: {}` / url-only refused) | not rerun | recorded XV runs |

## Comment candidates

- **#629** (checked on main 6a2dd183 and on source main 138b83f2): The fix 45e5a186 is not in the 6a2dd183 build.
  There every case of #629 still runs green. On source main 138b83f2 (built from source), a mapping without `name`
  (`{"url":...}`) and a matrix leg whose expression gives an array now fail the job, as on GitHub. But six forms of a
  job `environment:` expression still run green in lci (138b83f2 on Windows and WSL, and 6a2dd183). GitHub fails each
  job before it starts. Fixture `sp-min-envkeys`, GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49204472177 (only `plain` runs; both legs of the other jobs
  get no job):
  - `${{ fromJSON('{"Name":"sp-a"}') }}`: GitHub `Error when evaluating 'environment' for job 'namecase'. ... (Line: 9,
    Col: 18): Unexpected value 'Name'`. Keys are case-sensitive. lci compares them with `strings.EqualFold`
    (`internal/runner/control.go:291,295`).
  - `${{ fromJSON('{"name":"sp-a","URL":"https://example.com/u"}') }}`: GitHub `Unexpected value 'URL'`.
  - `${{ fromJSON('{"name":{"x":"sp-a"}}') }}` and `{"name":["sp-a"]}`: GitHub `A mapping was not expected` /
    `A sequence was not expected`. lci checks only the type of the whole value, not of `name`.
  - `${{ fromJSON('{"name":"sp-a","url":{"x":1}}') }}`: GitHub `A mapping was not expected` before the job starts.
    The url of the expression form is checked at start, not in "Complete job" as the YAML `url:` key of #630.
  - YAML mapping form with an expression name that gives a mapping, `environment: {name: ${{ fromJSON('{"name":"sp-a"}') }}}`:
    GitHub `(Line: 50, Col: 13): A mapping was not expected`.
  lci (6a2dd183 harness on both hosts, and 138b83f2 on Windows): all 12 legs pass. The forms that GitHub accepts
  match: `url` 5 or null, `name` "", blank, null or `true`, and a `format()`-built mapping (`sp-env` e06-e08, e12,
  e13, e15, e16).

## Notes

- The `vars:GITHUB_TOKEN` gap: any job that reads `github.token` gets a `vars:GITHUB_TOKEN` gap
  (`unsupported:var-not-set`), also with `--secret GITHUB_TOKEN`. `lci push`/`post` refuse it (`guard.incomplete`).
  I found it as well (6a2dd183 and 138b83f2 on Windows). It is already open as #677 (SN, `sn-min-tokgap`), so it is
  not repeated here. Extra detail for #677: a step `with: token: ${{ github.token }}` gives the same gap. Cause: `internal/runner/secrets.go` `contextReads` adds
  `GITHUB_TOKEN` for a `github.token` read also when `ctx` is `vars`. `varRefs` -> `runner.go:323` `unsetVars`
  then makes the gap. `secrets.GITHUB_TOKEN` alone gives no gap.
- The GitHub error for a nested job that asks for more permissions lists every scope over the grant. lci names the
  first one. Both refuse the same files. The text is different, and I do not report it.
- GitHub creates an environment for a name from an expression, also `true` (`sp-env` e13, `{"name":true}`). That
  name broke the `sp-` naming rule. It was deleted with its deployment.
- Cleanup (2026-12-14): 13 deployments (sp-a 9, sp-b 1, sp-lvl 2, true 1) made inactive and deleted; environments
  `sp-a`, `sp-b`, `sp-lvl`, `true` deleted; repo var `SP_V`, repo secret `SP_S`, env var `SP_V`/`SP_ONLY` and env
  secret `SP_S` deleted. A new listing shows no `SP_*` var or secret and no `sp-*`/`true` environment. Local
  harness clones (`%TEMP%\lci-difftest-work\fx_sp-*`, WSL `~/difftest-work/fx_sp-*`), `%TEMP%\sp-pc-*`, WSL
  `/tmp/sp-*` and the scratch build (`lci-head`, Go cache, clones) deleted. No `lci-slots` entries were made.
- Not retested on main (left to earlier waves, which ran on 5b2d0a9): `vars` in typed keys with set values
  (`timeout-minutes`, `continue-on-error`; XV), call-level `permissions:` with invalid values (XV/SE), environment
  names with spaces, case, `inputs` or `needs` (TF/XV), `deployments` permission + `environment` + `concurrency`
  together (no local effect to compare), case-variant `secrets:` names in calls and `github.token ==
  secrets.GITHUB_TOKEN` in a callee (nearest: SE `se-sec`, `se-rts`; lci passes the caller's `GITHUB_TOKEN` to every
  callee by source, `internal/planner/plan.go:591`).
- GitHub's `read-all`/`write-all` scope sets (from the k06/k07 errors) match lci's `permissionScopes` table:
  write-all has `artifact-metadata`, `attestations`, `code-quality`, `drives`, `copilot-requests` write and `models`
  read; read-all has `vulnerability-alerts` and `models` read and no `copilot-requests`/`id-token`.
- `environment.url` is not readable by a later job on GitHub either (no context has it), so there is nothing to compare.

## Checked and matching

- Permission scopes at workflow level (sp-perm s01-s17, both hosts): `vulnerability-alerts: read`,
  `copilot-requests: write`, `code-quality: read|write`, `artifact-metadata: write`, `attestations: write`,
  `models: read`, `drives: write`, `id-token: none` run on both. `vulnerability-alerts: write`,
  `copilot-requests: read`, and the unknown scopes `merge-queues`, `administration`, `secrets`, `environments`,
  `codespaces`, `copilot` are refused by both.
- Literal expressions: job `permissions: ${{ 'write-all' }}` runs on both. `${{ 'bogus-all' }}`, workflow
  `${{ 'read' }}` and `${{ 'Write-All' }}` are refused by both.
- Call grants (k01-k15): a literal-expression grant `contents: ${{ 'write' }}` vs a callee `contents: write` runs.
  A literal-expression request `${{ 'write' }}` vs `contents: read` is refused. `${{ 'write' }}` vs `write-all` runs.
  A workflow `${{ 'read-all' }}` vs `contents: write` is refused. A job `${{ 'write-all' }}` over workflow
  `contents: read` runs. Classic-scopes-only write/read maps vs a callee `write-all`/`read-all` are refused.
  `read-all` vs `copilot-requests: write` is refused. A callee workflow-level or job `${{ 'write-all' }}` vs
  `contents: write` is refused. `write-all`/`read-all` vs `vulnerability-alerts: read` runs. `write-all` vs
  `models: read` runs. `contents: read` vs `models: read` is refused. A grant `${{ 'read' }}` vs a request
  `${{ 'write' }}` is refused. All match on both hosts.
- Environment expression mapping forms that GitHub accepts (listed in the #629 comment) run on both. A matrix
  where one leg's environment expression gives an array: GitHub fails the whole job with no legs. 138b83f2 does the
  same. 6a2dd183 runs both legs (#629, fixed after the build).
- sp-envlvl: a job `if: vars.SP_ONLY == 'onlyval'` (env-only var) with `environment:` is skipped on both (job `if:`
  is evaluated before the environment). A job without `environment:` reads the repo values on both. `vars.sp_v`
  and `secrets.sp_s` read the same values as the upper-case names.

## Ruled out

- Environment-level vars and secrets are not applied in lci (sp-envlvl `inenv_v`/`inenv_vl`/`inenv_s`/`inenv_sl`:
  GitHub `env`, lci `repo`; `inenv_only`: GitHub `only`, lci `empty`; the same in the called job with
  `secrets: inherit` + `environment:`). This is documented (Sathvikar01/lci#72, `cmd_run.go` `environmentWarnings`;
  every such job gets the warning).
- A caller without `permissions:` (repo default `read`) and a callee that asks for `write`: GitHub refuses, lci
  runs. This is ADR 0086 (repository default not known). SE covered it (se.md, #205 comment).
- `secrets.GITHUB_TOKEN` / `github.token` are empty in lci without `--secret GITHUB_TOKEN` (ADR 0034).
- sp-env on Windows and sp-envlvl on Windows: the harness runs `--os-policy strict`, so the ubuntu-only jobs are
  `skip:os-mismatch`. The minimal fixtures use an OS matrix.
