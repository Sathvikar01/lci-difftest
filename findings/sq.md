# SQ: remote actions and remote reusable workflows on main 6a2dd183

lci: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree, main). Driver: `python findings/sq_tool.py all <fixture>`
(private `LCI_ACTIONS_DIR` %TEMP%\sq-actions and /tmp/sq/actions, `--parallel 1`).

Action library: branch `fx/sq-actlib` (commit L1 bca4be22, tags `fxtag-sq-lw`, `fxtag-sq-ann`) and `fx/sq-actlib2` (L2 55b591a4).
Callee library: branch `fx/sq-wflib` (8fe3fd15, tags `fxtag-sq-wlw`, `fxtag-sq-wann`). Dummy repo secret `SQ_DUMMY`. The secret and all `fxtag-sq-*` tags are deleted at the end
of the round (annotated tag objects: `fxtag-sq-ann` on bca4be22, `fxtag-sq-wann` 55c1d198 on 8fe3fd15).

Rounds before (ZD, YR, TA, XB, UD, YS) tested 5b2d0a9; this round retests the area on main and adds new shapes.

## 1. A local composite action with an inner remote `uses:` that GitHub cannot resolve (bad ref or no action file, also under `if: false`) runs green; GitHub fails the step

- OS: both. lci: main 6a2dd183 (Windows abdb238b, same tree). Severity: medium (false green; lci reports a gap, the job and
  the step are `success`).
- GitHub: when a LOCAL composite step (`uses: ./.github/actions/x`) starts, the runner downloads and reads every action
  that the composite uses (also those of steps that `if:` skips). A ref that names nothing fails the composite step:
  `##[error]Unable to resolve action `sankalphs/lci-difftest@fx/sq-no-such-branch`, unable to find version
  `fx/sq-no-such-branch``; a path without `action.yml`: `##[error]Can't find 'action.yml', 'action.yaml' or 'Dockerfile'
  for action 'sankalphs/lci-difftest/noaction@fx/sq-actlib'.` No inner step runs (`inner_before` not printed); the job
  fails. Runs: https://github.com/sankalphs/lci-difftest/actions/runs/49206528815 (sq-min-localnest), and 49205710969 (sq-refs jobs lbadif
  https://github.com/sankalphs/lci-difftest/actions/runs/49205710969/job/151373479948, lbadref
  https://github.com/sankalphs/lci-difftest/actions/runs/49205710969/job/151373479965).
- lci (Windows and WSL): the composite runs its other inner steps (`inner_before=ran`, `inner_after=ran`), the bad inner
  step is skipped as a gap (`unsupported:remote-action-missing` or `skip:remote-action-unavailable`), the composite step and
  the job are `success`.
- The same actions as a JOB step, or inside a REPOSITORY composite (ref names nothing), fail the leg in lci on main, as on
  GitHub (ADR 0093, #150). Only the local-composite case is left: GitHub resolves its actions when the step starts, not in
  "Set up job", so this is not #150's "Set up job" failure.
- Minimal fixture: `sq-min-localnest` (4 jobs: `lfile` missing action file, `lfileif` same under `if: false`, `lref` ref
  names nothing, `lrefif` same under `if: false`).

```yaml
# .github/actions/lref/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::lref.inner_before=ran"
    - uses: sankalphs/lci-difftest/info@fx/sq-no-such-branch
      if: false          # GitHub fails also without this line
      with: {tag: lref}
# workflow: checkout, then `uses: ./.github/actions/lref`  (.lci.yml: remote_actions: true)
```
- Likely cause: `internal/planner/steps.go` `nestedRefNotFound` runs only for repository composites (from `remoteAction`);
  the inner steps of a local composite are classified when they run (`internal/runner/action.go` `composite`), where a
  failed fetch or missing action file becomes a skip gap instead of failing the composite step. ADR 0093 (with 0141)
  says a ref that names nothing and a path with no action file "fail the leg before its first step"; this case does not.
- Reproduce: `python harness/difftest.py all sq-min-localnest`.
- Duplicates: #150 (closed; job steps and repository composites, "Set up job") is related, not the same.

## 2. (low) Two `uses:` of one action commit under different refs (branch, SHA, `refs/heads/...`) share one action directory; GitHub gives each ref its own directory

- OS: both. Severity: low (an action that writes into `GITHUB_ACTION_PATH` sees the files of an earlier step that used
  another ref of the same commit).
- Minimal fixture: `sq-min-markref2` (no tags; one job, four steps of the `mark` action of `fx/sq-actlib`, commit
  bca4be22; `mark` prints `$GITHUB_ACTION_PATH/marker.txt` or `absent`, then appends its tag):

```yaml
      - uses: sankalphs/lci-difftest/mark@fx/sq-actlib
        with: {tag: a_branch}
      - uses: sankalphs/lci-difftest/mark@bca4be2210b1228289ca86374e150e48f58d46b7
        with: {tag: b_sha}
      - uses: sankalphs/lci-difftest/mark@fx/sq-actlib
        with: {tag: c_branch_again}
      - uses: sankalphs/lci-difftest/mark@refs/heads/fx/sq-actlib
        with: {tag: d_refs_heads}
```

- GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/49207874665, both OS): "Set up job" has one `Download
  action repository 'sankalphs/lci-difftest@<ref>' (SHA:bca4be22...)` line per ref string, and the action directory is per
  ref (`_actions/<owner>/<repo>/<ref>`). Markers: `b_sha` = `absent`, `c_branch_again` = `a_branch,`, `d_refs_heads` =
  `absent`.
- lci (Windows and WSL): `b_sha` = `a_branch,`, `c_branch_again` = `a_branch,b_sha,`, `d_refs_heads` =
  `a_branch,b_sha,c_branch_again,`.
- Also with tags (lightweight and annotated tag of the same commit): run
  https://github.com/sankalphs/lci-difftest/actions/runs/49205710969/job/151373479878 (sq-refs `mark`) and
  https://github.com/sankalphs/lci-difftest/actions/runs/49206534822 (sq-min-markref); those tags are deleted now.
- Likely cause: `internal/runner/actioncopy.go` `actionRoot`: the leg copy is
  `_legs/leg-*/<owner>/<repo>/<sha>/files`, one per commit. ADR 0093 documents this `<sha>` path and says a file
  written in `GITHUB_ACTION_PATH` "is seen by the later steps of that job only"; it does not name the difference for
  two refs of one commit, where GitHub keys the directory by the ref string. Duplicates: #192 (closed; cross-job persistence, fixed) is
  the same mechanism, not this case.

## 3. (low, Linux) A symlink in a remote action repository stays a symlink in lci; GitHub's runner gives a regular file with the target's content

- OS: Linux (on Windows both sides give a text file that holds the target). Severity: low.
- GitHub (run 49205710969 job https://github.com/sankalphs/lci-difftest/actions/runs/49205710969/job/151373480014, and
  https://github.com/sankalphs/lci-difftest/actions/runs/49206541465 sq-min-symlink): `exec/link.sh -> run.sh` (mode 120000) in `fx/sq-actlib`: `[ -L link.sh ]` = n,
  `[ -f ]` = y, content = run.sh's (`#!/bin/bash ...`), it runs.
- lci (WSL): `[ -L link.sh ]` = y (`internal/remote/archive.go` `extract` makes `root.Symlink`; the leg copy keeps it).
  Content and execution match.
- Minimal fixture: `sq-min-symlink`. Duplicates: none (#377 is export-ignore/subst/LFS).

## Fixtures

Libraries (branches only, no workflows, no runs): `sq-actlib` (`fx/sq-actlib`, L1 bca4be22), `sq-actlib2`
(`fx/sq-actlib2`, L2 55b591a4), `sq-actlib3` (`fx/sq-actlib3`, d65b1565, `wrapinfo`), `sq-actlib-js`
(`fx/sq-actlib-js`, eb4148f5), `sq-wflib` (`fx/sq-wflib`, 8fe3fd15), `sq-wflib2` (`fx/sq-wflib2`, 91426f1e).
`fx/sq-mov` is a moved branch (L1, then L2 55b591a4 now). The tags `fxtag-sq-*` are deleted, so the fixtures marked
"tags" do not run again as they are.

| Fixture | GitHub run | Result |
|---|---|---|
| `sq-refs` (tags) | 49205710969 | findings 1, 2, 3; #150 candidate; Windows stops at #636 |
| `sq-refs2` (tags) | 49207206415 | match |
| `sq-calls` | 49205717914 | caller matrix: gaps (Ruled out) |
| `sq-calls2` (tags) | 49206173701 | #94 candidate; rest match |
| `sq-calls3` | 49207867898 | `report` skipped in lci by design (Notes) |
| `sq-calls4` | 49208454525 | workflow outputs, `action.yml` before `action.yaml` |
| `sq-js` | 49206179805 | match |
| `sq-min-nestfile` | 49206521302 | #150 candidate |
| `sq-min-localnest` | 49206528815 | finding 1 |
| `sq-min-markref` (tags) | 49206534822 | finding 2 |
| `sq-min-markref2` | 49207874665 | finding 2 (minimal) |
| `sq-min-symlink` | 49206541465 | finding 3 |
| `sq-wf-short` | 49206547157 | match (refused) |
| `sq-wf-refheads` | 49206554107 | match (refused) |
| `sq-wf-filecase` | 49206561433 | #206 candidate (Windows) |
| `sq-wf-dircase` | 49206568495 | match (refused) |
| `sq-wf-ownercase` | 49206576501 | #94 candidate (owner case); runs on both |
| `sq-wf-localcase` | 49207213276 | match (refused) |
| `sq-mov1` | 49207220654 | v1 matches; #537 candidate |
| `sq-mov2` | 49207861194 | v2 matches; #537 candidate |
| `sq-min-actref` | 49207881451 | #537 candidate |

## Comment candidates

- **#206** (checked on main 6a2dd183; Windows): a remote called workflow whose file name differs in letter case
  (`.../.github/workflows/SQ-Callee.yml@fx/sq-wflib` for `sq-callee.yml`) runs green in lci on Windows. GitHub refuses
  it, as in #206's "the file is not at the ref" case. Severity: medium (false green: GitHub refuses the whole run).
  - GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/49206561433, fixture `sq-wf-filecase`): no jobs;
    annotation on `.github/workflows/w.yml#L5`: `error parsing called workflow ".github/workflows/w.yml" ->
    "sankalphs/lci-difftest/.github/workflows/SQ-Callee.yml@fx/sq-wflib" : failed to fetch workflow: workflow was not
    found.`
  - lci Windows: exit 0, the called jobs run (`call_w / j`, `call_w / leaf / lj` success), `plain` runs.
  - lci WSL: exit 2, `config.workflow_invalid` `failed to fetch workflow: workflow was not found:
    .github/workflows/SQ-Callee.yml is not in sankalphs/lci-difftest at 8fe3fd15...` (match).
  - Minimal fixture: `sq-wf-filecase`:

    ```yaml
    on: push
    jobs:
      call_w:
        uses: sankalphs/lci-difftest/.github/workflows/SQ-Callee.yml@fx/sq-wflib   # file is sq-callee.yml
        with: {tag: x, os: windows-latest}
    ```
  - Likely cause: `internal/cli/remote.go:121` `os.ReadFile(filepath.Join(r.Dir, ref.Path))`: NTFS ignores case;
    GitHub reads the path from git (case-sensitive). 5b2d0a9 has the same `ReadFile`, so not "main only". A LOCAL call
    `./.github/workflows/SQ-Local.yml` (file `sq-local.yml`) is refused by lci on Windows too (fixture
    `sq-wf-localcase`, run 49207213276), so only the remote reader is affected.
  - Related (closed): #289 (`.github/Workflows/` dir case of trigger files on Windows), #338 (checkout ref case). A
    case-variant DIRECTORY (`.GitHub/Workflows/`) is refused by lci on both OS (match).
- **#94** (checked on main 6a2dd183): in a job of a REMOTE called workflow (`uses: owner/repo/.github/workflows/x.yml@ref`),
  `job.workflow_ref`, `job.workflow_sha`, `job.workflow_repository` and `job.workflow_file_path` are all `''` in lci (both
  OS). `internal/runner/env.go` `jobWorkflow` returns them empty on purpose: "A workflow of another repository (ADR 0093)
  leaves the keys empty: no GitHub run shows them." GitHub run 49206173701 (fixture `sq-calls2`, callee
  `sankalphs/lci-difftest/.github/workflows/sq-callee.yml`, commit 8fe3fd15) shows them:
  - `@fx/sq-wflib`: `job.workflow_ref` = `sankalphs/lci-difftest/.github/workflows/sq-callee.yml@refs/heads/fx/sq-wflib`,
    `workflow_sha` = `8fe3fd15...`, `workflow_repository` = `sankalphs/lci-difftest`, `workflow_file_path` =
    `.github/workflows/sq-callee.yml`.
  - `@fxtag-sq-wlw` (lightweight tag): `...@refs/tags/fxtag-sq-wlw`, sha = the commit.
  - `@fxtag-sq-wann` (annotated tag): `...@refs/tags/fxtag-sq-wann`, and `workflow_sha` = `55c1d198...`, the TAG OBJECT
    (`git ls-remote`: `55c1d198 refs/tags/fxtag-sq-wann`, `8fe3fd15 refs/tags/fxtag-sq-wann^{}`), not the commit.
  - `@8fe3fd15...` (full SHA): `...@8fe3fd15...`, sha = the commit.
  - A nested `./.github/workflows/sq-leaf.yml` call inside the remote callee: `workflow_file_path` =
    `.github/workflows/sq-leaf.yml`, `workflow_repository` = `sankalphs/lci-difftest`, `workflow_sha` as above; its
    `workflow_ref` names the leaf file, but the ref part is not stable on GitHub (`@<sha>` in run 49205717914,
    `@refs/tags/fxtag-sq-wlw` for a call made `@fx/sq-wflib` in run 49206173701), so only the other three keys are
    reliable there.
  - Owner/repo in other case (`Sankalphs/LCI-Difftest/.github/workflows/sq-callee.yml@fx/sq-wflib`, run
    https://github.com/sankalphs/lci-difftest/actions/runs/49206576501, fixture `sq-wf-ownercase`): GitHub keeps the
    written case: `job.workflow_ref` = `Sankalphs/LCI-Difftest/.github/workflows/sq-callee.yml@refs/heads/fx/sq-wflib`,
    `job.workflow_repository` = `Sankalphs/LCI-Difftest`.
  `github.workflow_ref`, `github.workflow_sha`, `GITHUB_WORKFLOW_REF` in the callee name the caller and match.
- **#150** (checked on main 6a2dd183): an inner step of a REPOSITORY composite whose `uses:` path has no action file
  still runs green. `fx/sq-actlib` `badrun/action.yml` (and `badif/action.yml`, same step under `if: false`) has an inner
  step `uses: sankalphs/lci-difftest/noaction@fx/sq-actlib` (the directory has only a README). GitHub fails "Set up job"
  before any step: `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' for action
  'sankalphs/lci-difftest/noaction@fx/sq-actlib'.` (run https://github.com/sankalphs/lci-difftest/actions/runs/49206521302, fixture `sq-min-nestfile`; also run 49205710969
  job https://github.com/sankalphs/lci-difftest/actions/runs/49205710969/job/151373479987). lci (both OS) runs the job's
  steps and the composite's other inner steps, the inner step is a gap `unsupported:remote-action-missing`, the job is
  `success`. A nested ref that names nothing fails the leg on main (match), and a job-step path without an action file
  fails the leg (match): `internal/planner/steps.go` `nestedRefNotFound` checks only `ErrRefNotFound`, not a nested
  repository action without an action file.

- **#537** (checked on main 6a2dd183): the inner steps of a repository composite that runs INSIDE another composite read
  `github.action_ref`/`github.action_repository` (in their `env:`) of the inner action; GitHub gives them the values of
  the job step. The fix of #537 (`internal/runner/step.go` `stepEnvIn`, `lr.actionBefore`) gives an inner step the
  values of the step before; for the first inner step of a nested composite that is the nested action's own step
  (set at `step.go:206`), not the job step. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49207881451
  (fixture `sq-min-actref`, both OS). `info@fx/sq-actlib` prints `env: AR: ${{ github.action_ref }}`, `ARP: ${{
  github.action_repository }}` in its first inner run step:
  - job step `info@fx/sq-actlib` (tag `d`): `fx/sq-actlib`, `sankalphs/lci-difftest` (match).
  - local composite `./.github/actions/w` -> `info@fx/sq-actlib` (tag `l`): GitHub `''`, `''`; lci `fx/sq-actlib`,
    `sankalphs/lci-difftest`.
  - repository composite `wrapinfo@fx/sq-actlib3` -> `info@fx/sq-actlib` (tag `r`): GitHub `fx/sq-actlib3` (the outer
    action's ref; `wrapinfo`'s own first step prints `fx/sq-actlib3|sankalphs/lci-difftest`, match); lci `fx/sq-actlib`.
  The `l` shape is also in runs 49207220654 (sq-mov1) and 49207861194 (sq-mov2). `GITHUB_ACTION_REF`/`_REPOSITORY` in
  the run step match (`''`).

## Notes

- WSL restarted twice during the round (other children). `/tmp/sq` was wiped each time, so some WSL legs (sq-mov2 and
  later) ran with a cold actions cache. No result depends on the cache.
- sq-refs Windows stops at the case-variant step (#636, see Ruled out). `sq-refs2` is sq-refs without that step; it
  matched on both OS (run 49207206415).
- Moved ref, by hand on Windows with the leg cache on (`%TEMP%\sq\hand`, state `%TEMP%\sq\hstate`; not a harness run):
  run 1 at L1: `d.ver=v1`, `l.ver=v1`, not cached. Run 2: the `direct` leg came from the cache, the `local` leg ran
  again (`noCache` for a nested non-SHA ref). After `fx/sq-mov` moved to L2 (55b591a4), run 3: `d.ver=v2`, `l.ver=v2`,
  no leg from the cache. Correct. GitHub at L2: `d.ver=v2`, `l.ver=v2` (run 49207861194, sq-mov2); lci matched.
- `sq-calls3` (run 49207867898) had a `report` job that needs both calls; lci skips one call per OS (`skip:os-mismatch`)
  and so skips `report`. `sq-calls4` has one report job per OS.

## Checked and matching

GitHub = lci Windows and WSL on main unless noted (runs 49205710969 sq-refs, 49206173701 sq-calls2, 49206179805 sq-js,
49206547157/49206554107/49206568495/49206576501 sq-wf-*, 49208454525 sq-calls4).
- Action refs: branch with `/`, lightweight tag, annotated tag, full SHA, `@refs/heads/<b>`, `@refs/tags/<t>` (#149 fixed),
  a second branch of the same action in the same job (`info@fx/sq-actlib` then `info@fx/sq-actlib2`: v1 then v2, outputs
  `v1,v2`). Short SHA (`@bca4be2`) and a path without an action file as a JOB step fail the leg as GitHub's "Set up job"
  does. Linux legs for all forms; Windows legs only up to the case-variant step (see Notes), rest in sq-refs2.
- Paths: root action `owner/repo@ref`, `yamlonly/action.yaml`, `info/` (trailing slash), `nest1/../info` (`..` segment),
  `CaseDir` written `casedir`: GitHub Linux and lci WSL fail "Can't find 'action.yml'...", GitHub Windows and lci Windows
  run it.
- `GITHUB_ACTION_PATH` = `github.action_path` (last segment), `$GITHUB_ACTION_PATH/../ver.txt` (repo files beside the
  action), `github.action_ref`/`action_repository` in the `env:` of a job-step composite (a nested
  composite differs, see the #537 candidate), `GITHUB_ACTION_REF`/`_REPOSITORY` '' in the
  composite's run steps.
- Nested repository composites 3 levels deep (nest1 @branch -> nest2 @branch -> nest3 @annotated tag -> `./sq-local` of
  the workspace): action_path at each level, sibling-dir read at level 2, outputs through 3 levels
  (`consumer-l3-v1-l2`), `./` resolved against the consumer workspace.
- Nested ref that names nothing inside a repository composite under `if: false` (`badifref`): fails the leg (GitHub
  "Set up job"), match (#150 fixed on main).
- Exec bit of an action script (`run.sh` 100755 runs directly on Linux); symlink content and execution (only `-L`
  differs, finding 3).
- JS action: `runs.main: dist/index.js`, committed `node_modules` (require works), `__dirname`, cwd = workspace,
  `GITHUB_ACTION_PATH` empty in a job-step node action, the composite's path when inside a repository composite,
  `GITHUB_ACTION_REPOSITORY`/`REF`, outputs through a repository composite, the same composite twice (sq-js).
- Remote reusable workflows (no caller matrix): branch, lightweight tag, annotated tag, full SHA; `secrets: inherit`
  (`SQ_DUMMY` length 13), mapped `secrets: {s: ${{ secrets.SQ_DUMMY }}}` (#173 fixed), no secrets, nested
  `./.github/workflows/sq-leaf.yml` with `secrets: inherit` (gets `s` / `SQ_DUMMY` as the caller passed them);
  `uses: ./.github/actions/own` inside the callee runs the CALLER's action (`own=caller`); `github.workflow_ref`,
  `GITHUB_WORKFLOW_REF`, `github.workflow`, `github.workflow_sha == github.sha` name the caller. Workflow outputs of
  a remote callee (`val` from a job output, `lit` = `lit-${{ inputs.os }}`) reach `needs.<call>.outputs` (sq-calls4, run
  49208454525: `out-ok,lit-ubuntu-latest`, `out-ok,lit-windows-latest`).
- An action directory with both `action.yml` and `action.yaml` (`fx/sq-wflib2` `both/`): both sides run `action.yml`
  (sq-calls4).
- Remote callee refs GitHub refuses at startup: short SHA, `@refs/heads/<b>` (`reference to workflow should be either a
  valid branch, tag, or commit`), `.GitHub/Workflows/` dir case (`references to workflows must be rooted in
  '.github/workflows'`): lci `config.workflow_invalid` on both OS. Owner/repo in other case runs on both.

## Ruled out

- A matrix caller job with a remote callee that has a nested call (`sq-calls`): `unsupported:reusable-workflow` gap
  (known design, as XB `xb-gap-matrix`); retested without a matrix in `sq-calls2`.
- `sq-refs` Windows: the step `Sankalphs/LCI-Difftest/info@fx/sq-actlib` after the lower-case spelling failed
  `copy the action for the job: mkdir ...: Cannot create a file when that file already exists` = #636; its fix
  0be6bc99 is after 6a2dd183, so not a comment candidate.
- A symlink that leaves the action tree makes the leg run from the shared fetched copy (`copyTree` errUnsafeTree), so
  writes into the action dir persist: documented in ADR 0093 ("A tree with a link that leaves it is not copied and runs
  from the shared copy, as before"). Not run.
- Windows reserved names in an action repo (`aux.txt`, `con.md`): Go 1.27 `filepath.IsLocal` accepts them and Windows 11
  creates them; only exact device names fail on both sides. Not run.
- Leg cache and a moved ref: the key holds the plan-time SHA of each job-step remote action (`internal/runner/cache.go`
  legCacheKeys) and a nested non-SHA ref in any composite sets `noCache` (`internal/runner/action.go` remoteAction).
  Code read, and the hand runs in Notes agree.
- The `ref` part of `job.workflow_ref` for a `./` call nested in a remote callee is not stable on GitHub (`@<sha>` in
  one run, `@refs/tags/fxtag-sq-wlw` for a call made `@fx/sq-wflib` in another): not compared.
