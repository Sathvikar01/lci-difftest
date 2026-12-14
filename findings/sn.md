# SN findings: full sweep of contexts and default env vars on main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source reads use
`git show 6a2dd183:<file>`: the `D:\Coding\lci` checkout is 51 commits newer than the build (it has a567e558, the
RUNNER_TEMP slots of ADR 0162, which the build does not have).

Method:
- `sn-ctx` prints every documented field of `github.*`, `runner.*`, `job.*`, `strategy.*`, `matrix`, `steps.*`,
  `inputs`, `vars`, `env` as `toJSON(<one field>)` (never a whole context), and every default env var (`CI`,
  `GITHUB_*`, `RUNNER_*`, `ImageOS`, `ImageVersion`; `ACTIONS_*`, token-like and non-documented names only
  set/empty; actor only length and equality). Places: a matrix leg (`m1`; `m2` after a `continue-on-error` step and
  a skipped step), a job without matrix (`so`), a local composite action (`cp`; `cpv` for `vars`), a local node
  action main and post (`js`, `jspost`, env only), a run step after them (`m3`, env only), and a reusable workflow
  callee under a caller matrix (`cl`). Push run and two `workflow_dispatch` runs (all defaults; `s=hello b=true c=b
  n=007`).
- `sn-ctx2` reads the `github.*` fields from a workflow `env:`, a job `env:`, a step `env:`, job `outputs:` (read in
  a later job) and a composite `with:`; `runner.*`, `job.*`, `strategy.*`, `steps.*` where they are allowed.
- Values are normalised before printing: workspace/temp/tool-cache/home roots become `<ws>`, `<tmp>`, `<tc>`,
  `<home>`; SHAs, run ids, uuids and the owner become placeholders; ids and SHAs are printed as a form only.
- Generator `findings/sn_gen.py` (`python findings/sn_gen.py` -> `sn-ctx`, `python findings/sn_gen.py 2` ->
  `sn-ctx2`), reporter `findings/sn_rep.py` (copied as `rep.py`), marker grouping `python findings/sn_group.py
  <fixture> [-a]`, driver `sh findings/sn_run.sh <fixture>...` (publish, Windows, WSL, GitHub, compare; one lci run
  at a time, memory check), dispatch driver `python findings/sn_dispatch.py sn-ctx findings/sn_dispatch_cases.json`
  (as harness/q_dispatch.py, but one lci run at a time). Logs `findings/out_sn_1.log` (sn-ctx), `out_sn_2.log`
  (dispatch), `out_sn_3.log` (sn-ctx2), `out_sn_4.log`, `out_sn_5.log` (minimal fixtures).
- Repository variables `SN_V=hello`, `SN_N=007`, `SN_B=true` were set for the runs and deleted after.
- Result: the sweep matches GitHub in almost every field (see "Checked and matching"). One new bug (a wrong gap),
  five comment candidates on closed issues.

## 1. (main only) A job that reads `github.token` gets a gap `vars:GITHUB_TOKEN` ("repository variable not set"), also with `--secret GITHUB_TOKEN`; `lci push`/`post` refuse

- OS: both. lci 6a2dd183 (Windows abdb238b, same tree). Not in 5b2d0a9 (it had no `vars:` gaps at all).
- GitHub: https://github.com/sankalphs/lci-difftest/actions/runs/49202680952 (job `tok` 151363660173: success,
  `tokset=true`). GitHub has no repository variable `GITHUB_TOKEN`; the job reads the automatic token.
- Actual (lci, `sn-min-tokgap`, WSL `lci run --json`): `result.gaps` has
  `{"id": "vars:GITHUB_TOKEN", "kind": "vars", "job": "tok.yml/tok", "reason": "unsupported:var-not-set"}` and
  `parity.status: incomplete`. The same in `sn-ctx` for every job (`sn.yml/ctx`, `sn.yml/solo`,
  `sn.yml/call/inner`). Local checks on Windows (scratch repo, `--os-policy all`):
  - `GITHUB_TOKEN=dummy lci run --json --secret GITHUB_TOKEN`: `missing_secrets: []` but the gap
    `vars:GITHUB_TOKEN` stays, so `parity` stays `incomplete` although the token is given.
  - WSL, clone of `fx/sn-min-tokgap` (only ubuntu jobs, so no `runs-on` gap):
    `GITHUB_TOKEN=dummy lci run --json --secret GITHUB_TOKEN --require-parity` exits 4, `error.code`
    `guard.incomplete`, `error.details.gaps` `["vars:GITHUB_TOKEN"]`, `missing_secrets: []`. So `lci post` and
    `lci push` (same guard) refuse the green status unless `accept_skips` lists the id.
  - `.lci.yml` `vars: {GITHUB_TOKEN: x}` (the fix that the gap suggests) removes the gap, and the token is still
    empty (`tokset=false`, `missing_secrets` names it).
  - `secrets.GITHUB_TOKEN` (not `github.token`) gives no `vars:` gap (correct).
- Minimal fixture: `sn-min-tokgap`.

```yaml
on: push
jobs:
  tok:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::tokset=${{ github.token != '' }}"
```

- Repro: `sh findings/sn_run.sh sn-min-tokgap`, or in a clone of `fx/sn-min-tokgap`:
  `GITHUB_TOKEN=dummy lci run --json --secret GITHUB_TOKEN` and read `result.gaps`.
- Expected: a read of `github.token` is a read of the `GITHUB_TOKEN` secret only (`missing_secrets`, #272); no
  `vars:` gap.
- Likely cause: `internal/runner/secrets.go` `contextReads` (6a2dd183, line 53): `if readsToken(refs) {
  seen[tokenSecret] = true }` runs for every context, so `varRefs` (ctx `vars`) also returns `GITHUB_TOKEN`, and
  `runner.go:323` `unsetVars(varRefs(...))` makes the gap. It came from e6705f0e (2026-12-07, #272: list
  GITHUB_TOKEN in missing_secrets) together with 14e97ec6 (2026-12-07, #372: gap for an unset repository variable).
  The fix: add the token only when `ctx == "secrets"`. Unchanged in the current source (HEAD).
- Severity: medium. Any job with `${{ github.token }}` (a common `token:` input) cannot be pushed with a green
  status without an `accept_skips` entry for a variable that does not exist, and the gap text sends the user to the
  wrong fix.
- Duplicates: none. Searches `vars:GITHUB_TOKEN`, `var-not-set token`, `GITHUB_TOKEN gap`, `github.token vars
  gap` on sankalphs/lci and Sathvikar01/lci found only #272, #372, #319, #58 and Sathvikar01/lci#460 (other
  topics). The comments of #272 and #372 do not name a `vars:` gap for the token. Related closed: #272, #372.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| `sn-ctx` (push) | 3 diffs not known: `GITHUB_RETENTION_DAYS`, `action_path`, callee `max-parallel` (comments #58, #207, #71); rest ADR/known (see "Ruled out"); the `vars:GITHUB_TOKEN` gap in every job | same | https://github.com/sankalphs/lci-difftest/actions/runs/49201251914 |
| `sn-ctx--dd` (dispatch, defaults) | same 3; inputs, `event.inputs`, `ref*`, event keys match | same | https://github.com/sankalphs/lci-difftest/actions/runs/49201534445 |
| `sn-ctx--dg` (dispatch, `s=hello b=true c=b n=007`) | same 3; `inputs.n` `"007"` string, `inputs.b` `true` bool, `event.inputs.*` strings match | same | https://github.com/sankalphs/lci-difftest/actions/runs/49201535249 |
| `sn-ctx2` (env:/outputs:/with:) | `action*` and `event_path` in wf/job env (comments #207, #59); job outputs `github.action*` (comment #414); outputs `runner.temp` (#642, fixed after the build) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49201773358 |
| `sn-min-rtvars` | `rd_env` 90 vs unset, `rd_user` 90 vs 5, `set -u` step fails (job red), `ap_json` null vs "" | same | https://github.com/sankalphs/lci-difftest/actions/runs/49202101151 |
| `sn-min-evpath` | `s1`/`s2` (event_path, action_path) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49202108504 |
| `sn-min-outact` | no GitHub jobs (ubuntu only) | `withco`, `localpost` differ; `plain` matches | https://github.com/sankalphs/lci-difftest/actions/runs/49202114732 |
| `sn-min-callmp` | `cm` unsupported (documented, see Notes); `cpw` MATCH | `cm` unsupported; `cpu` MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49202095687 |
| `sn-min-callmp2` | `cm.plain` `0/1/0/true` vs `1/1/0/true` | same; `cp` (no caller matrix) MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49202674357 |
| `sn-min-tokgap` | no GitHub jobs (ubuntu only); local check above | `tokset` (#272, design); the `vars:GITHUB_TOKEN` gap | https://github.com/sankalphs/lci-difftest/actions/runs/49202680952 |

## Comment candidates

- **#71** (checked on main 6a2dd183): (also in the area of #34) a called job under a caller matrix now gets `job-index` 0, `job-total` 1,
  `fail-fast` true as on GitHub, but `strategy.max-parallel` is `0`; GitHub gives `1`. A call without a caller matrix
  gives `1` on both sides. Fixture `sn-min-callmp2` (caller `cm` with `matrix: {os: [ubuntu-latest,
  windows-latest]}` calls `mp-callee.yml`, whose job `plain` has no strategy and prints
  `toJSON(strategy['max-parallel'])/job-total/job-index/fail-fast`): GitHub `1/1/0/true`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49202674357/job/151363639578 and
  /job/151363639489), lci `0/1/0/true` on Windows and WSL; call `cp` without a matrix `1/1/0/true` on both. Also in
  `sn-ctx` (`cl.strategy.max-parallel`, run 49201251914). Cause: `internal/planner/plan.go:686` (6a2dd183)
  `out.Strategy = {... "max-parallel": float64(0) ...}`; GitHub's one-job strategy has `max-parallel` 1 (#34 rule).
- **#207** (checked on main 6a2dd183): `toJSON(github.action_path)` is still `""` where GitHub gives `null`: in a
  `run:` step, a step `env:`, a job `env:`, a workflow `env:`, a composite `with:` value and job `outputs:` (not in
  an action, where both have the path). In a workflow `env:` and a job `env:` also `github.action`,
  `github.action_ref` and `github.action_repository` are `""` (GitHub `null`; in step `env:` and `run:` both sides
  match: `"__run"`, `""`, `""`). Fixtures `sn-min-rtvars` (marker `ap_json` `null` vs `""`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49202101151), `sn-min-evpath` (step env `SAP`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49202108504) and `sn-ctx2` (`wf.github.action*`,
  `job.github.action*`, `st.`/`with.`/`out.github.action_path`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49201773358), Windows and WSL. Only `toJSON`,
  `format()` of the JSON and `== null` checks see it (`github.action_path == null` is true on both). Cause:
  `internal/act/model/github_context.go:30` `ActionPath string` (and `Action`, `ActionRef`, `ActionRepository`)
  have no null form.
- **#59** (checked on main 6a2dd183): `github.event_path` is still the event file path in a workflow `env:` and a
  job `env:`; GitHub gives `null` there (as for `github.env`/`path`/`output`/`state`/`step_summary`, which now match:
  `null` on both). New detail: on GitHub the first step's `env:` also has `null`, and from the second step on a
  step `env:` has the path. Fixture `sn-min-evpath` (`WEP|JEP|SEP|run:` = `toJSON(github.event_path != null)` in
  workflow env, job env, step env, run): GitHub step 1 `false|false|false|true`, step 2 `false|false|true|true`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49202108504/job/151361855849, ubuntu; windows job
  151361855553 the same); lci `true|true|true|true` for both steps on Windows and WSL. Cause:
  `internal/runner/leg.go:422` (6a2dd183) sets `c.Github.EventPath` before `r.jobEnv(lr)` evaluates the job env.
- **#58** (checked on main 6a2dd183): `GITHUB_RETENTION_DAYS` is still unset in every step (run, composite, local
  node action main and post, called workflow), while `${{ github.retention_days }}` is now `"90"` as on GitHub. So a
  step `env: GITHUB_RETENTION_DAYS: '5'` wins in lci (`5`; GitHub keeps `90`), and a `set -u` script that reads
  `$GITHUB_RETENTION_DAYS` fails in lci (`unbound variable`, job red) and passes on GitHub. Fixture
  `sn-min-rtvars`: markers `rd_env` `90` vs `unset`, `rd_user` `90` vs `5`, `rd_setu` `90` vs step failure
  (https://github.com/sankalphs/lci-difftest/actions/runs/49202101151/job/151361831201 and /job/151361831420),
  Windows and WSL. Cause: `runnerVars` (`internal/runner/env.go:335`) has no `GITHUB_RETENTION_DAYS`; the value is only
  a literal in `internal/runner/runner.go:664`. (`GITHUB_ACTION_REPOSITORY`/`GITHUB_ACTION_REF`, listed in the same
  #58 comments, are now set and empty as on GitHub.)
- **#414** (checked on main 6a2dd183): job `outputs:` on GitHub are evaluated after the post steps, so they read
  `github.action`, `github.action_repository` and `github.action_ref` of the last post step that ran. After
  `actions/checkout@v4` (its post runs last) GitHub gives `__actions_checkout|actions/checkout|v4`; lci gives the
  last main step (`r||` for a run step with id `r`, `__self||` after a local node action with a post). A job with no
  action post (`plain`) matches (`r||`). Fixture `sn-min-outact`, job `read` prints
  `needs.<job>.outputs.a` = `${{ github.action }}|${{ github.action_repository }}|${{ github.action_ref }}`:
  GitHub https://github.com/sankalphs/lci-difftest/actions/runs/49202114732/job/151361911158, lci WSL `withco=r||`,
  `localpost=__self||`. Low: lci shims checkout and runs no checkout post; a fix could set the post's values when a
  shimmed action has a post on GitHub.

## Notes

- A caller with a matrix whose called workflow has a job with its own `strategy` stays as written: the whole call is
  `unsupported:reusable-workflow` with the gap `job:<caller>`, and `lci run` exits 0 (`sn-min-callmp` job `cm`;
  GitHub runs the 2 x 4 called jobs, run 49202095687). This is documented (`internal/workflow/call.go`: "A call
  stays as written (unsupported) when its matrix cannot be given to the called jobs"; ADR 0086). The plan job has
  no `note` that says why; an enhancement candidate at most. A called job with a matrix and no caller matrix runs
  and matches (`cpu`/`cpw` `own` legs `3/3/<i>/true`).
- Job `outputs:` that read `runner.temp`, `github.event_path` or `github.env` give a path that is not the reading
  job's `RUNNER_TEMP` (each job has its own `lci-<random>` temp dir in this build). On GitHub both jobs have the same
  `_temp` path. This is the per-job RUNNER_TEMP of #642, fixed by a567e558 (ADR 0162, RUNNER_TEMP slots) after the
  build; not reported.
- File command file names: GitHub `<tmp>/_runner_file_commands/set_env_<uuid>`, lci `set_env_<n>` (`set_env_7_2`
  in a composite step). Same dir and prefix; only the suffix differs. Cosmetic, not reported.
- `vars` in a composite action `run:` is refused at load on both sides ("Unrecognized named-value: 'vars'"), and
  `continue-on-error` on the calling step keeps the job green on both sides (`sn-ctx` step `compv`).
- Python upper-cases env names on Windows (GitHub gave `STATE_K` on Windows, `STATE_k` on Linux), so the sweep did
  not compare the case of env names on Windows.
- The #71 comment is also in the area of #34 (`max-parallel` 0 when not set).
- WSL: the local node action ran on node 24.24.0 from the lci tool cache (no download); node20 is forced to node24 on
  both sides (GitHub warns).

## Checked and matching

Push and both dispatch runs, Windows and WSL, in every place listed in Method (values normalised):
- `github`: `action` (`__run`, `__run_2`, ids, `__self` and composite inner steps), `action_status`, `api_url`,
  `base_ref`/`head_ref` (`""`), `env`/`path`/`output`/`state`/`step_summary` (in `run:` equal to the env vars;
  `null` in workflow/job `env:`), `event_name`, `event_path` (in `run:` and later step `env:`), `graphql_url`,
  `job`, `ref`, `ref_name`, `ref_protected` (`false`), `ref_type`, `repository`, `repository_owner`,
  `repositoryUrl`, `retention_days` (`"90"`), `run_attempt` (`"1"`), `run_number` (digits), `secret_source`
  (`Actions`), `server_url`, `sha`/`workflow_sha` (sha40), `workflow`, `workflow_ref`, `workspace`,
  `artifact_cache_size_limit`, `actor`/`triggering_actor` type (string), `event.inputs` null on push.
- `runner`: `arch`, `debug` (null), `name` (form), `os`, `temp`, `tool_cache`, `workspace` (= env vars).
- `job`: `status`, `check_run_id` (number form), `container`/`services` (null), `workflow_ref`, `workflow_sha`,
  `workflow_repository`, `workflow_file_path` (caller file in the caller, callee file in the callee).
- `strategy` in a matrix leg (`true/0-1/2/2`), a job without matrix (`true/0/1/1`), a called job without caller
  matrix, a called job with its own matrix; `matrix.os`, `matrix.nope` (null), no-matrix `matrix.os` null.
- `steps`: `outcome`/`conclusion`/`outputs` of a passing step, a failed `continue-on-error` step
  (`failure`/`success`, outputs kept), a skipped step (`skipped`, `{}`), an unknown id (null); composite inner steps.
- `inputs`: push (all null), dispatch defaults and given values (string `"007"` for a number input, bool for
  boolean, choice), callee `with:` types (number 7, bool true, string without default `""`), composite inputs and
  defaults; `github.event.inputs.*` strings.
- `vars` (`"hello"`, `"007"`, `"true"`, unset null) in steps and the callee; `env` typed text (`W_NUM` `"1"`,
  `W_BOOL` `"true"`, `W_FLT` `"1.5"`), precedence workflow < job < step, callee sees only its own workflow env.
- Default env vars in run steps, composite steps, node action main/post (also `STATE_*`, `INPUT_*`), callee:
  `CI`, `GITHUB_ACTION`, `GITHUB_ACTION_PATH` (unset outside actions), `GITHUB_ACTION_REPOSITORY`/`REF` (set and
  empty), `GITHUB_ACTIONS`, `GITHUB_API_URL`, `GITHUB_BASE_REF`/`HEAD_REF` (empty), `GITHUB_ENV` etc. (under
  `RUNNER_TEMP`), `GITHUB_EVENT_NAME`, `GITHUB_EVENT_PATH`, `GITHUB_GRAPHQL_URL`, `GITHUB_JOB`, `GITHUB_REF*`,
  `GITHUB_REPOSITORY`, `GITHUB_REPOSITORY_OWNER`, `GITHUB_RUN_ATTEMPT`, `GITHUB_RUN_NUMBER` (form),
  `GITHUB_SERVER_URL`, `GITHUB_SHA`, `GITHUB_WORKFLOW`, `GITHUB_WORKFLOW_REF`, `GITHUB_WORKFLOW_SHA`,
  `GITHUB_WORKSPACE`, `RUNNER_ARCH`, `RUNNER_DEBUG` (unset), `RUNNER_NAME`, `RUNNER_OS`, `RUNNER_TEMP`,
  `RUNNER_TOOL_CACHE`, `RUNNER_WORKSPACE`. `ACTIONS_*` presence (only names set on a side give a marker): in the
  local node action `ACTIONS_CACHE_MODE`, `ACTIONS_CACHE_SERVICE_V2`, `ACTIONS_CACHE_URL`, `ACTIONS_RESULTS_URL`,
  `ACTIONS_RUNTIME_TOKEN`, `ACTIONS_RUNTIME_URL` are set on both sides; in run steps none of these is set on either
  side. `ACTIONS_ID_TOKEN_REQUEST_*` were not tested (no `id-token: write`; closed #319 not retested).
- Context = env equality for `workspace`, `event_path`, `env`, `path`, `output`, `state`, `step_summary`, `sha`,
  `workflow_sha`, `run_id`, `run_number`, `runner.temp/tool_cache/name/workspace`.
- Push event payload keys (`after`, `base_ref` null, `before` zeros, `commits`, `compare`, `created`, `deleted`,
  `forced`, `head_commit` keys, `pusher` keys, `ref`, `repository.full_name/name`); dispatch payload keys
  (`inputs`, `ref`, `repository`, `workflow`).

## Ruled out

- `GITHUB_ACTOR`, `GITHUB_TRIGGERING_ACTOR`, `GITHUB_ACTOR_ID`, `GITHUB_REPOSITORY_ID`,
  `GITHUB_REPOSITORY_OWNER_ID` unset; `github.actor`, `triggering_actor`, `actor_id`, `repository_id`,
  `repository_owner_id`, `repository_visibility` `""`; no `event.sender`; `event.repository` partial: ADR 0032/0085
  (no identity without `--hosted`). Types match (strings).
- `github.token` `""` and `GITHUB_TOKEN` unset: #272 (design, `missing_secrets`).
- `ImageOS`/`ImageVersion` unset: ADR 0138 (only `--hosted`). `RUNNER_ENVIRONMENT`/`runner.environment`
  `self-hosted`: ADR 0082. `GITHUB_RUN_ID` 15 digits vs 11: ADR 0032.
- `ACTIONS_ORCHESTRATION_ID`, `ACTIONS_RUNNER_ACTION_ARCHIVE_CACHE`, `ACTIONS_RUNNER_RETURN_JOB_RESULT_FOR_HOSTED`
  unset: runner internals.
- `head_commit.author/committer` with `username: ""`: ruled out earlier (`findings/e.md:177`, ADR 0085).
- Harness lines `sn.yml/call: only in lci` and called-job name pairing: harness pairs jobs by name (the caller job
  of a call has no GitHub job).
