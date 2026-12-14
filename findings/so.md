# SO findings: local and remote JavaScript actions on main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183).

Method:
- Actions use Node built-ins only and the file-command protocol directly (`GITHUB_OUTPUT`/`GITHUB_STATE` heredocs).
  The action library is branch `fx/so-act` (fixture `so-act`, commit baa8e2d264e5360d095bad85655293fb1f88fe95):
  `probe` (pre/main/post, input defaults from `github.*`/`runner.temp`), `fail`, `ok` and one action per
  `runs.using` / `runs.main` case. Local copies of `probe` are in the test fixtures.
- Driver: `sh findings/so_run.sh <fixture>...` (publish, lci Windows one fixture at a time, lci WSL one at a time,
  GitHub, compare; it waits while free commit memory is under 1500 MB).
- Earlier rounds covered local node actions on 5b2d0a9 (XL, YG, TJ, YS, UX, WI). This round looks at remote
  actions, `GITHUB_ACTION*` names and env, the results/cache service variables and remote `runs.using` /
  `runs.main` forms on main.

## 1. Repository action with a `runs.using` GitHub refuses (`node22`, `node`, `'node24 '`): lci skips it as a gap, job passes; GitHub fails "Set up job"

- OS: both. lci 6a2dd183, and the same code at checkout HEAD 138b83f2. Not a regression: 5b2d0a9 has the same
  planner rule (`internal/planner/steps.go:200`, `ReasonRemoteActionUnknown`).
- Documented gap, so this disagrees with an ADR rule. ADR 0093 says: "a path with no action, or a `runs.using`
  that cannot run, is unsupported (`unsupported:remote-action-missing`, `unsupported:remote-action-type`). These
  stay gaps under 0090, except a ref that names nothing and a path with no action file: they fail the leg before
  its first step (0141)." ADR 0141 also says "`accept_skips` for an action no longer hides a bad ref of it".
  The rule treats every unknown `runs.using` the same. But `node22`, `node` and `'node24 '` are not "cannot run
  here" cases (such as docker without Docker): GitHub's runner refuses them at "Set up job" on every runner,
  the same way as the two 0141 exceptions. A fix can add them to the 0141 exceptions and keep the gap for
  values that GitHub accepts.
- GitHub (so-min-using, run https://github.com/sankalphs/lci-difftest/actions/runs/49202965286, jobs ubuntu
  151364561639, windows 151364561634): the job fails in "Set up job", no step runs:
  `##[error]System.ArgumentOutOfRangeException: ... ('using: node22' is not supported, use 'docker', 'node12', 'node16', 'node20' or 'node24' instead.')`
  then `##[error]Failed to load sankalphs/lci-difftest/fx/so-act/u-node22/action.yml`.
- Actual (lci, Windows and Linux): exit 0. The step is `skipped` `unsupported:remote-action-type` with gap
  `action:sankalphs/lci-difftest/u-node22`; the steps before and after it run (`before=1`, `after=1`); the job
  is `success`. The same for `node25`, `node` and the quoted `'node24 '` (so-forms jobs `u_node25`, `u_node`,
  `u_sp`, run https://github.com/sankalphs/lci-difftest/actions/runs/49202374953). `node12`, `node20`, `Node24`
  (Windows runs, Linux fails) match.
- lci reads the `action.yml` at plan time, so it knows the type is one that GitHub refuses. For a missing remote
  action it already fails the job as GitHub does (`ps.SetupError`, #150). For a local action an unknown
  `runs.using` already fails the step (XL, matches GitHub).
- Minimal fixture: `so-min-using`

```yaml
    steps:
      - run: echo "DIFF::before=1"
      - uses: sankalphs/lci-difftest/u-node22@fx/so-act   # action.yml: runs: {using: node22, main: main.js}
      - if: always()
        run: echo "DIFF::after=1"
```

- Repro: `sh findings/so_run.sh so-min-using`.
- Likely cause: `internal/planner/steps.go:247` (`case !a.Known:` gives `StatusUnsupported`,
  `ReasonRemoteActionUnknown`; it could set `ps.SetupError` with the runner text, as the `a == nil` case above it).
- Severity: medium-low. `lci run` reports ok with a gap; `lci push` refuses it unless the gap is in
  `accept_skips`. A user who accepts the gap ("lci cannot run this action type") gets a green status for a commit
  whose GitHub job fails.
- Duplicates: none (`gh issue list --search "runs.using"`, `"remote-action-type"`, both repos). Related closed:
  #150 (missing action fails the job, ADR 0141), #206 (remote call refused by GitHub was only a gap), #251 (case
  of `runs.using`), #318 (malformed local reusable `uses:` was a gap), #511 (local action re-read at run time).

## 2. (low) Pre hook of the 2nd+ call of a repository action: `${{ github.action }}` in `with:`, `env:` and input defaults is `__owner_repo`, not `__owner_repo_2`

- OS: both. lci 6a2dd183, and the same code at checkout HEAD 138b83f2 (`step.go:945`). Not a regression: 5b2d0a9
  has the same `stepEnv` (`lr.nextAction(s)`).
- GitHub (so-min-preact, run https://github.com/sankalphs/lci-difftest/actions/runs/49202958906, jobs ubuntu
  151364539636, windows 151364539926): three calls without `id` of actions from one repository. In the pre hook
  of the second call, `GITHUB_ACTION`, `INPUT_ACT` (default `${{ github.action }}`), `INPUT_W`
  (`with: w: ${{ github.action }}`) and `E` (`env: E: ${{ github.action }}`) are all
  `__sankalphs_lci-difftest_2`; the third call gives `_3`.
- Actual (lci, both OSes): `GITHUB_ACTION` is right (`_2`, `_3`), but `INPUT_ACT`, `INPUT_W` and `E` in the pre
  hook are `__sankalphs_lci-difftest` for both calls. Main and post are right. `pre-if:
  endsWith(github.action, '_3')` is evaluated right (the pre hook runs).
- Also in so-js1 (job `ids`, markers `r2_pre_in_act`, `s1_pre_in_act`; job `life2`, `p2_pre_in_act`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49202368460.
- Minimal fixture: `so-min-preact`

```yaml
      - uses: sankalphs/lci-difftest/preact@fx/so-act2     # has runs.pre; input act default ${{ github.action }}
        with: {tag: a1, w: "${{ github.action }}"}
        env: {E: "${{ github.action }}"}
      - uses: sankalphs/lci-difftest/preact@fx/so-act2     # pre: GitHub _2 everywhere; lci GITHUB_ACTION _2, the rest no suffix
        with: {tag: a2, w: "${{ github.action }}"}
        env: {E: "${{ github.action }}"}
```

- Repro: `sh findings/so_run.sh so-min-preact`.
- Likely cause: `internal/runner/step.go:869` `stepEnv` passes `lr.nextAction(s)`, not `lr.actionID(s)`. In the
  pre stage `runPres` (`internal/runner/pre.go:120-130`) restores `lr.uses`, so `nextAction` gives the base name;
  only `actionID` reads `lr.preIDs`.
- Severity: low (an action whose pre hook keys a state file, cache key or log on `github.action` gets the same key
  for two calls).
- Duplicates: none. Related closed: #490, #491 (`github.action` names), Sathvikar01/lci#845.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| so-act | (action library, branch fx/so-act, commit baa8e2d2; no workflow) | | |
| so-act2 | (action library, branch fx/so-act2: preact, preif, req) | | |
| so-act3 | (action library, branch fx/so-act3: penv) | | |
| so-js1 | diffs: pre-hook `github.action` of the 2nd/3rd call, casing job (#636), env noise (see Notes) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49202368460 |
| so-forms | diffs: u_node22, u_node, u_node25, u_sp (refused `runs.using` skipped as a gap); 11 other cases MATCH | same | https://github.com/sankalphs/lci-difftest/actions/runs/49202374953 |
| so-min-preact | pre-hook `github.action` diff | same | https://github.com/sankalphs/lci-difftest/actions/runs/49202958906 |
| so-min-using | refused `runs.using`: gap, job green | same | https://github.com/sankalphs/lci-difftest/actions/runs/49202965286 |
| so-js2 | `cr1_post_gap` (#64 comment); annotations (#99 comment); `req` MATCH | same | https://github.com/sankalphs/lci-difftest/actions/runs/49202974739 |
| so-preenv | MATCH (markers and annotations) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49204457730 |
| so-cachesvc | cache service error replies (Notes) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49204599150 |
| so-r-yg-inputs | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49203319179 |
| so-r-yg-inputs2 | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49203327125 |
| so-r-yg-life | markers MATCH (exit-code list only) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49203335805 (+ 49203335787, 49203335800) |
| so-r-yg-life2 | markers MATCH (exit-code list only) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49203345335 (+ 49203345364) |
| so-r-yg-rt | markers MATCH (exit-code list only) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49203354662 |
| so-r-yg-rt2 | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49203361910 |
| so-r-tj-rt | known: env key case, `RUNNER_ENVIRONMENT` (design), `run_base` (fixture) | `run_base` only | https://github.com/sankalphs/lci-difftest/actions/runs/49203369203 |
| so-r-wi-node | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49203375723 |
| so-r-wi-proc | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49203382296 |

Logs: `findings/out_so_1.log` (so-js1, so-forms), `out_so_2.log` (so-min-preact, so-min-using, so-js2),
`out_so_3.log` (so-r-* sweep), `out_so_4.log` (so-preenv), `out_so_5.log` (so-cachesvc).

## Comment candidates

- **#64** (checked on main 6a2dd183): the fix gives a node action inside a local composite the composite's
  `GITHUB_ACTION_PATH` in its main script, but not in its post script. A repository node action
  (`sankalphs/lci-difftest/probe@fx/so-act`, with `runs.post`) called by the local composite
  `./.github/actions/comp`: GitHub's post sees `GITHUB_ACTION_PATH` = `<workspace>/./.github/actions/comp`
  (marker `cr1_post_gap=ws:.github/actions/comp`), lci's post has it unset (`<unset>`), both OSes. Main matches
  (`cr1_main_gap`). Fixture `so-js2` job `comp`, run https://github.com/sankalphs/lci-difftest/actions/runs/49202974739
  (jobs ubuntu 151364592752, windows 151364592349). Likely cause: the post runs with `lr.frame == nil`, and
  `runNode` (`internal/runner/action.go:757`) sets `GITHUB_ACTION_PATH` only from `lr.frame`; the `post` keeps
  `outer` frames that could give the path. Same code at checkout HEAD 138b83f2 (`action.go:825-826`).
- **#99** (checked on main 6a2dd183): a local composite action whose steps call a repository action with
  `runs.pre`: GitHub warns ``` `pre` execution is not supported for local action from './.github/actions/comp' ```
  (warning annotation) at the start of the composite step and again at its post, once per composite step (4
  annotations for 2 steps). lci gives no annotation; it only logs `##[notice]runs.pre of an action that a local
  action calls is not run: GitHub does not prepare it (ADR 0114)`. Fixture `so-js2` job `comp` (same run), compared
  with `python findings/o_annot_cmp.py so-js2`. Likely cause: `preNotRun` (`internal/runner/action.go`) warns only
  when the node action itself is local (`./`); the runner warns for the local composite that holds it.

## Notes

- Main regression sweep: 9 earlier node-action fixtures (yg-inputs, yg-inputs2, yg-life, yg-life2, yg-rt, yg-rt2,
  tj-rt, wi-node, wi-proc; 5b2d0a9 rounds) copied to `so-r-*` and run again on main with fresh GitHub runs: no
  regression. `ex.big-stderr-exit.tail` (TJ, #308) now matches. The yg-rt marker ignore for
  `GITHUB_ACTION_REPOSITORY/REF` was dropped: they match now.
- The harness lists `failing exit codes GitHub=[] lci=[...]` for every failed node action step: the GitHub logs have
  no `Process completed with exit code N` line for node actions. Job and step results match; harness
  noise, not lci.
- so-js1 `casing` job fails on Windows (`SankalpHS/LCI-Difftest/probe` then `sankalphs/lci-difftest/probe`):
  that is #636 (closed; its fix 0be6bc99 is after 6a2dd183). Linux matches.
- Remote action directory layout differs: GitHub `<work>/_actions/<owner>/<repo>/<ref>/<path>` (a SHA ref adds the
  owner: `sankalphs/lci-difftest/<sha>/probe`); lci `<cache>/lci-difftest/<sha>/files/<path>`, also for a branch
  ref. `__dirname` is not under `dirname(RUNNER_WORKSPACE)/_actions`. Design of the remote action cache (ADR 0093,
  #148, #192); not reported.
- Only on GitHub: `ACTIONS_ORCHESTRATION_ID` (already in the #58 comment), `NPM_CONFIG_PREFIX` /
  `npm_config_prefix` on windows-latest (image env), input default `${{ github.token }}` non-empty (the harness
  passes no token; #272).
- `lci run` exit 0 for so-forms and so-min-using: the refused `runs.using` step is a gap (`ok` with gaps, ADR 0090).

- Cache service protocol (ADR 0139), fixture `so-cachesvc`, run https://github.com/sankalphs/lci-difftest/actions/runs/49204599150 (jobs ubuntu 151369822627, windows 151369822880): lci answers HTTP 200 `{"ok": false}` where GitHub's CacheService returns a twirp error. Not reported: ADR 0139 says `CreateCacheEntry` for a reserved key answers `ok: false` on purpose, and `@actions/cache` gives the same log for both (by toolkit source reading, not run). Details:
  - OS: both. lci 6a2dd183. Not a regression: 5b2d0a9 had no cache service for actions (#161).
  - GitHub (so-cachesvc, run https://github.com/sankalphs/lci-difftest/actions/runs/49204599150, jobs ubuntu
    151369822627, windows 151369822880): a node action calls
    `twirp/github.actions.results.api.v1.CacheService/<method>` on `ACTIONS_RESULTS_URL` with
    `ACTIONS_RUNTIME_TOKEN`, as `@actions/cache` does:
    - `CreateCacheEntry` for a key and version that already exist: HTTP 409, body keys `code+msg`.
    - `FinalizeCacheEntryUpload` for a key that was never created: HTTP 404, `code+msg`.
    - `GetCacheEntryDownloadURL` with `key: ""`, with a 600-character key, or without `version`: HTTP 400,
      `code+meta+msg`.
    - A successful `CreateCacheEntry` and `FinalizeCacheEntryUpload` also hold a `message` key.
  - Actual (lci, both OSes): every one of these is HTTP 200 with `{"ok": false, ...}` (`recreate`, `badfinal`,
    `emptykey`, `longkey`, `nover`); success bodies have no `message`. An unknown method is 404 on both
    (lci body `code+msg`, GitHub `code+meta+msg`).
  - Matching: miss (`ok:false`), create, upload (PUT `x-ms-blob-type: BlockBlob`), finalize, hit with the same
    bytes, another version misses, `restore_keys` prefix and exact-key prefix hits, an upper-case key misses, a key
    with a comma can be created on both.
  - Effect: `@actions/cache` checks the key (empty, > 512, comma) before it calls, and it turns both a non-ok
    reply and a 409 into `ReserveCacheError` / "Unable to finalize", so its log is the same. A client that keys on
    the status (409 = "already cached, skip") or a raw caller sees other results.
  - Minimal fixture: `so-cachesvc` (one local node action, `.github/actions/cs/main.mjs`, Node `fetch` only).
  - Repro: `sh findings/so_run.sh so-cachesvc`. The run creates one GitHub cache entry per OS (`so-cs-*`);
    delete them after (`gh cache list -R sankalphs/lci-difftest --key so-cs-`, `gh cache delete <id>`).
  - Likely cause: `internal/shims/results_cache.go:95-186` (`cacheLookup`, `cacheCreate`, `cacheFinalize` return
    `ok: false` maps; `cacheTwirp` at line 51 writes them with 200).
  - Severity: low.
  - Duplicates: none (`CacheService`, `twirp`, `CreateCacheEntry`, `cache service 409`, both repos). Related
    closed: #161, #642.
- Not tested: `using: node16`; a remote action with no `runs.main`; exit paths of a remote pre/post on main; a fake
  `node` on `GITHUB_PATH` before a remote action; `post-if: cancelled()`.

## Checked and matching

All on both OSes unless noted.

- Remote node actions (`owner/repo/path@branch`, `@<full sha>`): `GITHUB_ACTION` `__sankalphs_lci-difftest`,
  `_2`, `_3` across different paths of one repository and with a run step (`__run`) and local actions
  (`__self`, `__self_2`) between; step `id` wins. `GITHUB_ACTION_REPOSITORY` / `GITHUB_ACTION_REF` (branch with
  `/`, full SHA) in pre, main and post; empty for local actions and run steps. Input defaults
  `${{ github.action_repository }}`, `${{ github.action_ref }}`, `${{ github.action }}` (main and post),
  `${{ runner.temp }}`; `${{ github.action_path }}` is `""` in a node action default on both.
- No `GITHUB_ACTION_PATH` for a top-level node action (local or remote). A step `env:` or a `GITHUB_ENV` value
  for `GITHUB_ACTION_PATH` reaches the node action on both; a user `GITHUB_ACTION`, `GITHUB_ACTION_REPOSITORY`,
  `GITHUB_ACTION_REF` is replaced by the runner value in node actions (step `env:` and `GITHUB_ENV`); run steps
  see `GITHUB_ACTION_REPOSITORY`/`REF` as `""`.
- `cwd` = workspace; node major 24; `ACTIONS_RUNTIME_TOKEN`, `ACTIONS_RUNTIME_URL`, `ACTIONS_RESULTS_URL`,
  `ACTIONS_CACHE_URL`, `ACTIONS_CACHE_SERVICE_V2`, `ACTIONS_CACHE_MODE` set for node actions (pre, main, post)
  and unset in run steps; `ACTIONS_ID_TOKEN_REQUEST_*`, `GITHUB_TOKEN`, `NODE_OPTIONS` unset in both.
- Pre/post order with mixed remote and local actions, the same action three times, a SHA pin; post state from
  main (`STATE_phase` heredoc); `INPUT_*` names; outputs from `GITHUB_OUTPUT` heredoc.
- `post-if: failure()` after a failed main under `continue-on-error` (skipped: job status stays success) and
  without it (runs); `post-if: success()` after a failed step (skipped); `if: always()` step after a failure.
- `runs.using`: `node12`, `node20` run on node 24 (#62); `Node24` runs on Windows and fails on Linux (#251).
- `runs.main` of a remote action: UTF-8 BOM `.js`, `main.ts` (node 24 type stripping), `.mjs` with top-level
  await, `.js` under `"type": "module"`, `.cjs` under `"type": "module"`, `../probe/../u-node20/main.js`
  (outside the action directory), `./sub/../main.js`; `dist\index.js` runs on Windows and fails on Linux.
- Remote action with a required input not given, a `deprecationMessage` input given, an unknown `with:` key:
  `INPUT_*` set, the step passes, annotations match (`so-js2` `req`).
- Pre hook writes (`so-preenv`): `GITHUB_ENV` from pre is seen by the first job step (also `${{ env.X }}`), by
  later pre hooks and overrides job `env:` (`JE`); a step `env:` still wins in that step's own pre and main;
  `GITHUB_PATH` from pre is on PATH for the first step (tool found) and for main and post;
  `::add-mask::` in pre masks the first step; `GITHUB_OUTPUT` from pre gives no step output; `GITHUB_STATE`
  from pre reaches main and is replaced by main's state for post; step summary and `::notice` from pre (annotations
  match).
- Node action inside a local composite: main `GITHUB_ACTION_PATH` = composite path (#64 fix), `github.action`
  of the inner steps; pre of the inner repository actions not run on either side.
- Cache service success paths (see Notes, `so-cachesvc`).

## Ruled out

- Unknown `runs.using` in a local action: both fail the step (XL).
- `with:` object/array values: refused (Sathvikar01/lci#682 fix), as on GitHub (XL).
