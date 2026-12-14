# RC findings: workflow syntax and runtime features that GitHub Actions added or changed in 2024-2026

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main is
138b83f2: its 51 new commits do not touch the code paths below (`git diff 6a2dd183 138b83f2 -- internal/act/schema`
is empty; the `internal/workflow/load.go` diff only adds the `__` id check and the environment name/url place,
not `dropNewerKeys`/`dropQueue`; `internal/planner/os.go` is unchanged), so each finding also holds on 138b83f2.

Method:
- Feature list from three sources: the GitHub changelog (label actions, 2026 entries), the docs (workflow syntax,
  expressions), and a diff of GitHub's current workflow schema
  (`actions/languageservices` `workflow-parser/src/workflow-v1.0.json`, last change 2026-11-12) against the act schema
  in lci (`internal/act/schema/workflow_schema.json`).
- Each feature was first screened with `lci plan --json` in a scratch repo, then run as a fixture with
  `python harness/difftest.py all <fixture>` (GitHub, lci Windows, lci WSL).

## 1. Container and service `options: ''` (empty string) make lci refuse the whole workflow file ("Unexpected value ''"); GitHub accepts it since 2026-01-22 and runs the jobs

- OS: both. lci 6a2dd183 (and main 138b83f2).
- GitHub's workflow schema changed `container-mapping.options` from `non-empty-string` to `string` on 2026-01-22
  (actions/languageservices commit "Allow empty string for container options (#312)"); the service mapping
  (`service-container-mapping`, 2026-03-31) has `options: string` too. The docs (workflow syntax,
  `jobs.<job_id>.container.options`) give no non-empty rule.
- GitHub (fixture `rc-copts`): workflow `copts` (job `ctr`: `container: {image: alpine:3.20, options: ''}`) run
  https://github.com/sankalphs/lci-difftest/actions/runs/49231264660 success, jobs ctr 151455533889, plain
  151455533641/151455533922; workflow `svcopts` (job `svc`: `services: {s: {image: alpine:3.20, options: ''}}`) run
  https://github.com/sankalphs/lci-difftest/actions/runs/49231264703 success, jobs svc 151455534213, plain
  151455533898/151455534240.
- Actual (lci, Windows and Linux): both files are invalid, `config.workflow_invalid`
  `.github/workflows/copts.yml:8: Unexpected value '' (column 16)` (svcopts.yml: line 9, column 18); the run is red
  ("2 invalid workflow file(s)"), exit 1. No job of either file runs, also not the plain jobs beside them. The
  same for `options: ${{ '' }}`.
- Minimal fixture: `rc-copts` (files `copts.yml`, `svcopts.yml`, plus `control.yml` that runs on both sides).
- Minimal workflow:

```yaml
on: push
jobs:
  ctr:
    runs-on: ubuntu-latest
    container:
      image: alpine:3.20
      options: ''
    steps:
      - run: echo ran
```

- Likely cause: `internal/act/schema/workflow_schema.json` `container-mapping.options` is still
  `non-empty-string` (act's older schema); `dropNewerKeys` (`internal/workflow/load.go`) handles only the newer
  permissions, `concurrency.queue` and `snapshot`.
- Severity: medium (false red; a valid file is refused, its other jobs do not run).
- Origin: commit a7d5b76e ("fix(workflow): refuse empty values at load, as GitHub does", the #162 fix) made act's
  schema checker apply `require-non-empty`; act's `container-mapping.options` is `non-empty-string`, so `options: ''`
  became refused (before, the checker ignored the rule). GitHub's schema had already changed it to `string`.
- Duplicates: none. #162 (closed) is the opposite direction (empty values lci accepts and GitHub refuses); this is a
  side effect of its fix, so it could also go as a comment on #162.

## 2. `cache-mode:` (workflow or job level, GitHub 2026-09-10) makes lci refuse the whole workflow file ("Unknown Property cache-mode"); GitHub runs it

- OS: both. lci 6a2dd183 (and main 138b83f2: no `cache-mode` anywhere in the source).
- GitHub changelog 2026-09-10 "Control GitHub Actions cache access with cache-mode"
  (https://github.blog/changelog/2026-09-10-control-github-actions-cache-access-with-cache-mode/) and the docs
  (https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax, `cache-mode` and
  `jobs.<job_id>.cache-mode`): values `read`, `write`, `write-only`, `none`; the job value wins over the workflow
  value; default `write` for `push`, `read` for low-trust events; a reusable workflow gets no more than its caller.
  GitHub's languageservices schema does not have the key yet; the service does.
- GitHub (fixture `rc-cachemode`): `cmjob.yml` (job `cache-mode: none`) run
  https://github.com/sankalphs/lci-difftest/actions/runs/49231588368 success, jobs 151456548623 (ubuntu),
  151456549009 (windows); "Set up job" logs `Cache mode: none`. `cmroot.yml` (workflow `cache-mode: read`) run
  https://github.com/sankalphs/lci-difftest/actions/runs/49231588797 success: "Set up job" logs `Cache mode: read`;
  the `actions/cache@v4` post step does not save (`##[warning]Cache reservation failed: cache write denied: token
  has no writable scopes`), so the `actions/cache/restore@v4` of the next job misses (`cache-hit` empty, "Cache not
  found for input keys"). Jobs save 151456549696/151456549304, restore 151456619057/151456619074.
- Actual (lci, Windows and Linux): both files are invalid, `config.workflow_invalid`
  `Unknown Property cache-mode` (`cmroot.yml` line 3 column 1; `cmjob.yml` line 9 column 5); run red ("2 invalid workflow
  file(s)"), exit 1; no job of either file runs.
- Minimal fixture: `rc-cachemode` (`cmjob.yml` is the smallest case; `control.yml` runs on both sides).
- Minimal workflow:

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    cache-mode: none
    steps:
      - run: echo ran
```

- Expected beyond load: `read`/`none` make the actions/cache shim save nothing (warning, step passes);
  `write-only`/`none` make restores miss; a job value wins over the workflow value.
- Likely cause: `internal/act/schema/workflow_schema.json` has no `cache-mode` (workflow-root, job-factory,
  workflow-job); `dropNewerKeys` (`internal/workflow/load.go`) does not drop it; the cache shim has no mode.
- Severity: medium (false red: a valid file is refused; new key that workflows adopt for cache-poisoning
  hardening).
- Duplicates: none (searched "cache-mode", "cache mode").

## 3. `concurrency` with `queue: max` and `cancel-in-progress: true` runs green in lci; GitHub refuses the file ("The combination ... is not allowed")

- OS: both. lci 6a2dd183 (and main 138b83f2).
- Docs (https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax, `concurrency`): "`queue:
  max` cannot be combined with `cancel-in-progress: true`". Changelog 2026-05-07
  (https://github.blog/changelog/2026-05-07-github-actions-concurrency-groups-now-allow-larger-queues).
- GitHub (fixture `rc-qcip`): `wfq.yml` (workflow-level) run
  https://github.com/sankalphs/lci-difftest/actions/runs/49231598984 failure, no jobs, "(Line: 5, Col: 10): The
  combination of 'queue: max' and 'cancel-in-progress: true' is not allowed"; `jobq.yml` (job-level) run
  https://github.com/sankalphs/lci-difftest/actions/runs/49231597195 failure, "(Line: 11, Col: 14): ..." (same
  text).
- Actual (lci, Windows and Linux): both files run, jobs `success`, exit 0 (false green).
- More forms (fixture `rc-qcip2`, all green in lci on both OSes):
  - `queue: MAX` + `cancel-in-progress: true`: GitHub refuses the file, "(Line: 5, Col: 10): The combination of
    'queue: max' and 'cancel-in-progress: true' is not allowed" (run
    https://github.com/sankalphs/lci-difftest/actions/runs/49233417374).
  - `queue: ${{ 'max' }}` + `cancel-in-progress: true`: GitHub refuses the file (failure, no jobs, `qexprq.yml`, run
    https://github.com/sankalphs/lci-difftest/actions/runs/49233414563).
  - `queue: max` + `cancel-in-progress: ${{ true }}`: GitHub runs the workflow but makes no job: "Error when
    evaluating 'concurrency'. .github/workflows/qexpr.yml (Line: 5, Col: 10): The combination of 'queue: max' and
    'cancel-in-progress: true' is not allowed" (run https://github.com/sankalphs/lci-difftest/actions/runs/49233419138,
    failure).
  - Matching: `queue: max` + `cancel-in-progress: false` runs on both; `cancel-in-progress: 'true'` (a string) is
    refused by both ("Unexpected value 'true'").
- Minimal fixture: `rc-qcip`.
- Minimal workflow:

```yaml
on: push
concurrency:
  group: g
  queue: max
  cancel-in-progress: true
jobs:
  a:
    runs-on: ubuntu-latest
    steps:
      - run: echo ran
```

- Likely cause: `dropQueue` (`internal/workflow/load.go`) drops `queue: max` before act's schema check, and no
  check looks at the pair. GitHub's error is at the `cancel-in-progress` value (line 5 col 10 / line 11 col 14).
- Severity: medium (false green; a push gate passes a file that GitHub refuses).
- Duplicates: #295 (closed: `queue` refused) is the fix that let this through; not the same case.

## 4. (low) `runs-on: xcode-27` (GitHub-hosted macOS arm64 label, 2026) is a custom label in lci: runs on the host as a full match, no gap, also with `--os-policy strict`

- OS: both. lci 6a2dd183 (and main 138b83f2, `internal/planner/os.go` unchanged).
- Changelog 2026-09-10 "Xcode 27 runner image now runs on macOS 27"
  (https://github.blog/changelog/2026-09-10-xcode-27-runner-image-now-runs-on-macos-27/): `runs-on: xcode-27` or
  `xcode-27-xlarge`, macOS arm64 runners.
- GitHub (fixture `rc-labels`, run https://github.com/sankalphs/lci-difftest/actions/runs/49231605181, job
  `lab (xcode-27)` 151456597393): `runner.os` = `macOS`, `runner.arch` = `ARM64`.
- Actual (lci, harness runs with `--os-policy strict`): the leg runs as a match. Windows: `runner.os` `Windows`,
  `X64`; Linux: `Linux`, `X64`. No gap, no note; `lci plan --json` gives `label_os: ""`, `status: run`, no `note`.
  The same leg with `runs-on: macos-26` gets `label_os: darwin` and a mismatch note.
- Minimal fixture: `rc-labels` (leg `xcode-27`).
- Repro: `lci plan --json` on a workflow with `runs-on: xcode-27`; `lci run --json --no-cache --os-policy strict`.
- Likely cause: `internal/planner/os.go` `hostedNameRE` / `hostedImages` and the label-to-OS map (ADR 0008) know
  only `ubuntu-*`, `windows-*`, `macos-*` names; `xcode-*` labels are custom labels, "no OS opinion".
- Design check: ADR 0008 gives custom labels "no OS opinion", but `xcode-27` is no custom label: GitHub-hosted runners
  serve it. ADR 0025 says "A real image that the list misses is only a substituted leg with a note under `host`, not
  a failure"; here the leg gets no note and no substitution, and `--os-policy strict` does not skip it.
- Severity: low (a macOS-only job passes green on a Windows or Linux host without a gap).
- Duplicates: none. Related closed #373 (labels GitHub never serves), #190.

## 5. The workflow lockfile `.github/workflows/actions.lock` (GA 2026-10-28) is ignored: lci runs the moved branch head of a remote action; GitHub runs the locked commit

- OS: both. lci 6a2dd183 (and main 138b83f2: no `actions.lock` reader in the source; the only "lockfile" hits are
  npm lockfiles in `internal/runner/reuse.go`).
- Changelog 2026-10-28 "GitHub Actions workflow lockfiles are generally available"
  (https://github.blog/changelog/2026-10-28-github-actions-workflow-lockfiles-are-generally-available/), docs
  https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles: a workflow listed in
  `.github/workflows/actions.lock` is onboarded; "The locked commit is what runs when the workflow executes", also
  when the tag or branch moved; every action dependency of an onboarded workflow must be in the lockfile.
- Setup: branch `fx/rc-actlib` of sankalphs/lci-difftest holds a composite action in `action.yml` with two commits:
  A 11088163839e9b462b470fcd9dfd60037904f033 prints `actver=A`, B f34908c59314e51a216d3f9ae2785ae7a36ee41f (head)
  prints `actver=B`. Fixture `rc-lock` has `.lci.yml` `remote_actions: true`, two workflows that both run
  `uses: sankalphs/lci-difftest@fx/rc-actlib`, and an `actions.lock` (format v0.0.3, as `gh actions-lock` writes it)
  that lists only `locked.yml` and pins the dependency `sankalphs/lci-difftest@fx/rc-actlib` to commit A
  (`ref: 'fx/rc-actlib'`, `commit: 'sha1-1108816...'`, `owner_id: 140191187`, `repo_id: 1485655976`).
- GitHub: `locked` run https://github.com/sankalphs/lci-difftest/actions/runs/49234273203 (jobs 151465281576 windows,
  151465282152 ubuntu): "Set up job" logs `Using locked action versions from the workflow's lockfile` and
  `Download action repository 'sankalphs/lci-difftest@fx/rc-actlib' (SHA:11088163839e9b462b470fcd9dfd60037904f033)`;
  the step prints `actver=A`. `unlocked` run https://github.com/sankalphs/lci-difftest/actions/runs/49234273208
  prints `actver=B` (not onboarded).
- Actual (lci, Windows and Linux, `lci run --json --no-cache --parallel 1` with the fixture's `remote_actions: true`):
  both workflows print `actver=B`; no gap, no warning about the lockfile. Without `remote_actions` the action is a
  skip gap (`skip:unknown-action`) on both workflows (no lockfile use either).
- Missing pin (fixture `rc-lock2`): `actions.lock` lists `nopin.yml` with no dependency (`'.github/workflows/nopin.yml':
  []`, `dependencies: {}`), and `nopin.yml` uses `sankalphs/lci-difftest@fx/rc-actlib`. GitHub: run
  https://github.com/sankalphs/lci-difftest/actions/runs/49234458778 conclusion `startup_failure`, no job (the docs
  name the error "lockfile missing pin for ..."). lci (Windows and Linux, `remote_actions: true`): the job runs and
  passes, the action prints `actver=B` (false green).
- Minimal fixture: `rc-lock` (needs branch `fx/rc-actlib`); `rc-lock2` for the missing pin.
- Likely cause: `internal/remote` resolves `uses:` refs with `git ls-remote`/fetch only; nothing reads
  `.github/workflows/actions.lock`.
- Severity: medium (a locked workflow runs other action code locally than on GitHub; the lockfile exists to stop
  exactly that). Shimmed actions (checkout, setup-*) ignore the ref anyway (ADR 0010), so the effect is on
  repository actions under `remote_actions: true`.
- Duplicates: none (searched "lockfile", "actions.lock").

## Fixtures

| fixture | windows | linux |
|---|---|---|
| rc-copts | file refused (`options: ''` container and service) | same |
| rc-newkeys | MATCH | MATCH |
| rc-node | MATCH (markers); GitHub's Node 20 warning annotation missing | same |
| rc-cachemode | files refused (`cache-mode`) | same |
| rc-qcip | files run green (GitHub refuses) | same |
| rc-case | MATCH (values, arg-count errors) | MATCH |
| rc-ctx | MATCH (by hand) | MATCH (by hand) |
| rc-anchors | MATCH | MATCH |
| rc-concempty | MATCH (both refuse) | MATCH |
| rc-deploy | `deployment: ${{ 1 }}` green (GitHub job error); other forms MATCH | same |
| rc-min-deploy | run-time non-boolean `deployment` green (GitHub job error) | same |
| rc-qcip2 | 3 queue forms green (GitHub refuses) | same |
| rc-lock | locked workflow runs action head B (GitHub locked commit A) | same |
| rc-lock2 | onboarded workflow without pin runs green (GitHub startup_failure) | same |
| rc-labels | xcode-27 runs as Windows X64 (GitHub macOS ARM64); vs2026-arm skipped (arch, strict) | xcode-27 as Linux X64; ubuntu-slim `runner.environment` self-hosted (ADR 0082) |

## Comment candidates

- **#99** (checked on main 6a2dd183): GitHub's runner now adds a warning annotation for every action that declares
  Node 12, 16 or 20: "Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run
  on Node.js 24: ./.github/actions/n12, ./.github/actions/n16, ./.github/actions/n20, actions/checkout@v4. For
  more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/"
  (one annotation per job, both OSes; run https://github.com/sankalphs/lci-difftest/actions/runs/49231580439,
  fixture `rc-node`). lci runs these actions on Node 24 as GitHub does (process.versions.node major 24 for node12,
  node16, node20, and node20 with `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION: true`) but makes no annotation
  (`lci run --json --no-cache`: no warning for the job). The source has no "forced to run on Node.js 24" text.

- **#129** (checked on main 6a2dd183): problem 3 (a `deployment` expression that is not a boolean) is fixed only
  for literal expressions: `deployment: ${{ 'notbool' }}` and `${{ 'true' }}` are now refused at load as on GitHub.
  An expression that reads a context still runs green in lci: `environment: {name: rc-nodeploy, deployment: ${{
  github.run_number }}}` and `deployment: ${{ github.event_name }}` (also the literal `${{ 1 }}`). GitHub makes no
  job and fails the run: "Error when evaluating 'environment' for job 'j'. .github/workflows/drun.yml (Line: 11,
  Col: 19): Unexpected value '2'" (run https://github.com/sankalphs/lci-difftest/actions/runs/49233918541),
  "... devent.yml (Line: 11, Col: 19): Unexpected value 'push'" (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49233918656), "... dnum.yml ...: Unexpected value '1'" (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49233411091). lci (`lci run --json --no-cache`, Windows and
  WSL): the jobs pass (false green). `deployment: ${{ github.event_name == 'push' }}` passes on both. Fixture
  `rc-min-deploy` (minimal). Cause by source (also main 138b83f2): `internal/workflow/load.go` `environmentDeployments`
  and the `pick(mapValue(job, "environment"), "deployment")` cut take the `${{ }}` value out before evaluation, and
  no run-time step evaluates it.

## Notes

- GitHub creates the environment `rc-nodeploy` for a job with `environment: {name: rc-nodeploy, deployment: false}`
  (deleted on 2026-12-14).
- Branch `fx/rc-actlib` holds the two-commit test action for `rc-lock` and `rc-lock2`. Keep it for the repro.
- Not tested: job `snapshot` (custom images need larger runners, which the brief excludes), schedule `timezone` at fire time, parallel/background steps (known #701).

## Checked and matching

- rc-newkeys (run https://github.com/sankalphs/lci-difftest/actions/runs/49231271940): root `description:`,
  `schedule` with `timezone:`, `issues` types `status_changed`/`field_added`/`field_removed`/`typed`/`untyped`,
  `pull_request` types `stacked`/`enqueued`/`dequeued`/`milestoned`/`demilestoned`, `on: image_version` with
  `names`/`versions`/`types`, a dispatch `choice` with an `''` option, `concurrency.queue: single`, permissions
  `artifact-metadata`/`models`/`code-quality`/`vulnerability-alerts`, `environment.deployment: false`, `case()` in
  a run script: lci accepts the file and runs the job as GitHub does.
- rc-case (runs https://github.com/sankalphs/lci-difftest/actions/runs/49232244538 and four more): `case()` values,
  predicates that are not booleans (number, string, null, object, array, NaN: the step fails on both), `case` in a
  run script and in step `if:`; argument-count errors refused at load on both sides (GitHub "Too few parameters
  supplied: 'case'" for 0-2 arguments, "Even number of parameters supplied, requires an odd number of parameters" for
  4). All 22 markers are equal on both OSes (GitHub Windows leg cancelled by fail-fast after its report step). Not
  compared: the steps for chains, lazy branches, `CASE` upper case and nested `case` were `skipped` on GitHub (both
  OSes) and in lci alike, so their values were not seen (cause not found; it is the same on both sides).
- rc-ctx (run https://github.com/sankalphs/lci-difftest/actions/runs/49233028294): `job.check_run_id` > 0,
  `job.workflow_file_path`/`workflow_repository`/`workflow_ref`/`workflow_sha` in the caller and in a local called
  workflow (callee path in the callee, caller in `github.workflow_ref`), `strategy.job-index/job-total/fail-fast/
  max-parallel`: all equal (compared by hand, the harness does not pair called jobs).
- rc-anchors (runs https://github.com/sankalphs/lci-difftest/actions/runs/49233019844, 49233021460): anchors on a
  whole job, a step list, a step, an env mapping, a scalar; typed scalars `0x10`, `1.50`, `True` through aliases;
  a `<<` merge key in job `env:` is refused by both (GitHub run failure, no jobs; lci invalid workflow).
- rc-concempty (runs 49233013159, 49233013101, ...): workflow-level `concurrency: ''` and `${{ '' }}` are refused by
  GitHub (failure, no jobs) although its schema says `string`; lci refuses too. Container `entrypoint:` refused by
  both (GitHub "(Line: 8, Col: 7): Unexpected value 'entrypoint'").
- rc-node (run https://github.com/sankalphs/lci-difftest/actions/runs/49231580439): local actions with `using:`
  node12/16/20/24 all run on Node 24 on both sides (Node 20 removal, 2026-09-23); the opt-out
  `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION: true` changes nothing on both.
- Service `entrypoint:`/`command:` (schema 2026-03-31) accepted by `lci plan`; reusable limits 10 levels / 50
  workflows (2025-11-06) are in `internal/workflow/call.go`; upload-artifact `archive: false` and `digest` are in the
  artifact shims (covered by earlier rounds).
- The action.yml schema of the runner (`actions/runner` `src/Runner.Worker/action_yaml.json`) has not changed since
  2022, so no new action.yml key exists to compare.
- lci plan screen (no GitHub run needed, lci matches the schema): 26 dispatch inputs refused ("at most 25"), 25
  accepted; `timezone: ''` and an unknown IANA zone refused; root `description:` mapping refused.

## Ruled out

- `concurrency.queue: max` is not modelled: three jobs in one group with `queue: max` in one run, lci cancels the
  middle one (`cancelled`), GitHub queues up to 100. ADR 0087 says "lci keeps its default queue of a group (one
  pending run); `max` is not modelled". Documented, not filed.
- A custom runs-on label (one that no GitHub-hosted runner has, e.g. `foo-bar`) has no OS and runs on the host
  (ADR 0008: "other labels: no OS opinion"). The `xcode-27` finding is only about labels that GitHub-hosted runners serve.
