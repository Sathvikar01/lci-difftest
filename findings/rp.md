# RP: job `environment:` (url evaluation context and timing, name errors vs skip/continue-on-error/callee)

lci builds: Windows `lci` = abdb238b, WSL `~/.local/bin/lci` = 6a2dd183 (same tree, main 6a2dd183). Source main
138b83f2 (has the #629 fix 45e5a186 and the #630 fix 8d1c9a3f) built offline as `lci-head.exe` / `lci-head-linux` in
`%TEMP%\rp-scratch` (deleted at the end). Each fixture ran with the harness (6a2dd183, both hosts, GitHub), then with
the 138b83f2 build through `harness/local.py` (`LCI=<build>`, `--no-cache --os-policy strict --parallel 1`) on both
hosts on the same published commit.

## 1. (main only) (low) Environment name length check (#296) reads `github.job`, which GitHub sees as null: a name of 255 characters on GitHub fails the job

- OS: both. lci 6a2dd183 (installed, Windows abdb238b and WSL) and source main 138b83f2 (built, both hosts). 5b2d0a9 has
  no length check, so it runs the job as GitHub does: this came with the #296 fix 7d4f7039.
- Minimal fixture: `rp-min-envlen`.

```yaml
on: push
jobs:
  j:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    # GitHub reads github.job as null here: the name is rp- + 252 x = 255 characters
    environment: rp-${{ github.job }}xxxx...x   # 252 x
    steps:
      - run: echo "DIFF::j=ran"
  control:   # same matrix, environment: rp-u
```

- Expected (GitHub): both legs of `j` pass, https://github.com/sankalphs/lci-difftest/actions/runs/49270377442.
  GitHub creates the environment `rp-` + 252 `x` (255 characters, from the environments API): `github.job` is null when
  the server evaluates the environment name. The same in `rp-gh` `g-len.yml` (250 x, environment of 253 characters):
  https://github.com/sankalphs/lci-difftest/actions/runs/49269797823. `rp-gh` also shows that GitHub evaluates the
  name with `github.job`, `github.workspace`, `github.action`, `github.action_path`, `github.event_path`, `github.env`
  and `github.output` as null (`toJSON(...) == 'null'`; GitHub created the environment `rp-g-true`).
- Actual (lci, both builds, both hosts; harness `lci run --json --no-cache --os-policy strict --parallel 1`): `j` fails
  before any step with `Unable to create environment with name "rp-jxxx...x"; Unable to fetch the information for the
  environment 'rp-jxxx...x' targeted by this job.` (256 characters, `github.job` = `j`). `control` passes. lci exits 1,
  so `lci push` refuses a workflow that GitHub runs. Evidence: `out_rp_1.log`.
- Repro: clone `fx/rp-min-envlen` (sankalphs/lci-difftest) and run `lci run --json --no-cache --parallel 1`.
- Likely cause: `internal/runner/leg.go:224` calls `environmentName(lr.j.Environment, lr.ctx)` with the run-time leg
  context. The name check of #629 (`internal/runner/runner.go:818`) uses `planner.Server(planner.ServerContext(...))`,
  which clears `github.job`, `workspace`, `action`, `event_path`, `env`, `output`, ... (added for #413 by 8954d974).
  The length check should use the same server context. By source, the other cleared fields (`github.workspace`, ...)
  go into the length check too; only `github.job` was run.
- Severity: low (false red; needs a long name that reads a run-time `github` value).
- Duplicate check: `gh issue list --state all --search` "environment name 255", "environment github.job", "Unable to
  create environment" on sankalphs/lci and Sathvikar01/lci: only #296 (closed, the fix that added the check; no comments)
  and #629. Neither covers the context of the check. Same root as #413 (closed: job keys that GitHub evaluates before
  the job see no runner `github` fields; the fix 8954d974 added `planner.ServerContext`). The #296 length check, added
  later by 7d4f7039, is a place that #413's fix does not cover: the orchestrator may choose a comment on #413 instead.

## Fixtures

| fixture | windows 6a2dd183 | linux 6a2dd183 | windows 138b83f2 | linux 138b83f2 | GitHub |
|---|---|---|---|---|---|
| rp-url (10 files: url reads job.status, env from GITHUB_ENV, job env replaced by GITHUB_ENV, steps outcome/conclusion, matrix/runner/strategy/github.job, number url, url error + job outputs, url error + job continue-on-error, url error in one matrix leg) | 5 diffs (#630, fixed after the build) | 6 diffs (#630) | MATCH | MATCH | runs 49268717370 (u-coestep), 49268717281 (u-jobenv), 49268717295 (u-outs), 49268717506 (u-mxleg), 49268717221 (u-coejob) |
| rp-name (9 files + callee: name error vs needs-skip, `if: failure()`, run-time `if:` false, needs-output name error, job continue-on-error, always() dependent, callee name/url errors) | diffs (#629/#630, fixed after the build) | diffs (#629/#630) | MATCH (lci lists jobs GitHub never creates: not a diff) | MATCH | runs 49268729023 (n-err), 49268728544 (n-coe), 49268729050 (c-name), 49268728740 (c-url) |
| rp-fn (6 files: `success()`, `always()`, `hashFiles()` in the name; `success()`, `failure()`, `hashFiles()` in the url) | MATCH (lci refuses every file at load: `Unrecognized function`) | MATCH | not run (same loader) | not run | all 6 refused ("workflow file issue"), e.g. 49269788539 (url `success()`), 49269792112 (name `hashFiles`) |
| rp-gh (12 files: server-side `github.*` in the name via `toJSON(...) == 'null'`, unset `vars.X`, `toJSON(inputs)` on push, name length with `github.job`) | g-len: the finding above; g-inputs/g-runattempt/g-retentiondays: #629 (fixed after the build) | same | g-len: the finding above; rest MATCH | same | 49269797823 (g-len), 49269797918 (g-job), 49269798007 (g-inputs, failure) |
| rp-min-envlen | the finding above | the finding above | the finding above | the finding above | 49270377442 |
| rp-min-envlen2 (length check forms: 256 characters from an expression mapping `{"name": ...}`; 255 code points of U+1F600 (507 UTF-16 units); 255 code points of U+00E9) | MATCH | MATCH | MATCH | MATCH | 49272465999 (map256: both legs fail "Unable to create environment"), 49272465622 (astral: success), 49272465802 (BMP: success) |
| rp-more (name `strategy.job-index` per leg; url `job.workflow_file_path` + `job.check_run_id`) | m-jobidx: #629 (fixed after the build) | same | MATCH | MATCH | 49271246144, 49271246117 |

## Comment candidates

None. The #629/#630 cases that differ on 6a2dd183 all match on 138b83f2, and SP already posted the #629 forms that
still differ.

## Notes

- GitHub counts the environment name limit in code points: 255 x U+1F600 (507 UTF-16 units) is created. lci
  (`utf8.RuneCountInString`) agrees. For the failing 256-character `l-map256` name GitHub still left an `rp-xxx...`
  environment of 255 characters (no deployments).
- Cleanup done 2026-12-14: 51 deployments in `rp-*` environments made inactive and deleted; environments `rp-u`,
  `rp-n`, `rp-g-true`, `rp-g-v`, the long `rp-xxx...` names (253 and 255 characters, twice) and the two non-ASCII
  `rp-...` names of `rp-min-envlen2` deleted. A new listing shows
  no `rp*` environment and no `rp*` deployment. No `RP_*` variable or secret was made (listings checked: none). Local
  harness clones (`%TEMP%\lci-difftest-work\fx_rp-*`, WSL `~/difftest-work/fx_rp-*`), WSL `~/rp-scratch` and
  `%TEMP%\rp-scratch` (138b83f2 builds, drivers) deleted. No `--isolate`, so no `lci-slots` entries. To rerun the
  fixtures, delete the environments that GitHub creates again (see the list above) and their deployments.
- Out dirs `out/rp-*` hold `report-6a.md` (6a2dd183) and `report-head.md` (138b83f2); `report.md` is the last compare.
- No environment-level input exists in lci (`lci help --json`, `lci schema`, `internal/config`): environment vars and
  secrets are not applied (ARCHITECTURE.md:129, Sathvikar01/lci#72). TF, SP and YO already compared the precedence, so
  this wave creates no `RP_*` variables or secrets.
- `setup.environment` is in `lci schema` and in `docs/cli-contract.md`.

## Checked and matching

On 138b83f2, both hosts (6a2dd183 differs only by #629/#630, which are fixed after that build):
- `environment.url` is evaluated in "Complete job" with: `job.status` = `success` (also after a continue-on-error step
  failure), `steps.s.outcome` = `failure` / `conclusion` = `success`, `env` that holds `GITHUB_ENV` writes (a
  `GITHUB_ENV` value replaces the job `env:` value: GitHub fails `env.RPJ == 'job' || fromJSON('{')`, lci too),
  `runner.os`, `strategy.job-total`, `github.job`, `matrix`. `url: ${{ 5 }}` passes.
- A url error keeps the job outputs (`needs.u-outs.outputs.o` = `fromstep`, result `failure`) on both.
- Job `continue-on-error: true` + url error: job failure, dependent without `always()` runs and reads `success`.
- url error in one matrix leg: only that leg fails; `needs.<job>.result` = `failure`.
- Name error: not evaluated when the job is skipped by failed needs, by `if: failure()`, or by a run-time `if:` from
  needs outputs. A name from a bad needs output fails the job. Job `continue-on-error: true` does not help (dependent
  skipped). An `always()` dependent reads `failure` and empty outputs.
- Callee job: name error -> call result `failure`, call output empty; url error -> called job failure, call output kept.
- Status functions and `hashFiles()` in the name or the url: GitHub refuses the file, lci refuses it at load (both
  builds).
- Server context of the name (`rp-gh`, expression `(toJSON(github.X) == 'null' || toJSON(github.X) == '""') &&
  format('rp-g-{0}', toJSON(github.X) == 'null') || fromJSON('{')`): for `github.job`, `workspace`, `action`,
  `action_path`, `event_path`, `env`, `output` the job runs on both. GitHub's value is null (it created the environment
  `rp-g-true`); lci's value (null or "") is not observed. `run_attempt`, `retention_days` are set and `toJSON(inputs)`
  on push is not `null` (job fails on GitHub and on 138b83f2). `strategy.job-index`/`job-total` are known per leg (one
  leg error fails the whole job, no legs; `rp-more`). Unset `vars.RP_NOPE == ''` is true on both.
- url context: `job.workflow_file_path` and `job.check_run_id > 0` are true on both.
- Length check forms (`rp-min-envlen2`, both builds): a 256-character name from an expression mapping fails on both
  (no bypass); 255 code points outside or inside the BMP run on both.

## Ruled out

- Environment-level vars and secrets and their precedence over repo values: not applied in lci, documented
  (ARCHITECTURE.md:129, Sathvikar01/lci#72); TF, SP and YO compared it. Not repeated.
- Every 6a2dd183 diff in rp-url, rp-name, rp-gh (g-inputs, g-runattempt, g-retentiondays) and rp-more (m-jobidx) is
  #629 or #630 (closed; fixes 45e5a186 and 8d1c9a3f are after the build). 138b83f2 matches GitHub on all of them.
- "only in lci" rows: lci lists a job that GitHub never creates (a name error fails it before any runner job), and the
  caller row of a reusable call. Harness pairing, not a diff.
