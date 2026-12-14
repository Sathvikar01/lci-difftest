# RM: pull_request simulation (lci main 6a2dd183 vs real pull requests on GitHub Actions)

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree as main 6a2dd183). Source main 138b83f2:
the code of the finding is the same there (`internal/cli/replay.go:909` and `internal/planner/plan.go:85` at 138b83f2;
`git log 6a2dd183..138b83f2` on `internal/cli/replay.go`, `internal/planner/{plan,events,replay}.go` and
`internal/workflow/skipmarker.go` lists only fd4bbf3f, a fail-fast annotation). No 138b83f2 build was needed.

Method: real draft PRs between `fx/rm-base-N` and `fx/rm-head-N` on sankalphs/lci-difftest, head pushes one at a time.
After each push: the GitHub runs of that head SHA (`gh api "repos/sankalphs/lci-difftest/actions/runs?head_sha=<sha>"`)
and lci in a fresh clone of the head branch: `--pr <n>` in the shared workspace (detached at `refs/pull/<n>/merge`) and
with `--isolate` (on the head branch), Windows only (WSL has no `gh`); `--event-file` with the API payload
(`{action, number, pull_request}` from `gh api repos/sankalphs/lci-difftest/pulls/<n>`) at the merge commit on Windows
and WSL; plain `--event pull_request` on the head branch on both. Linux `--isolate` was not run. Common flags: `lci run --json --no-cache --parallel 1 --os-policy strict`.

## 1. A pull request replay (`--pr`, `--event-file`) ignores a skip marker in the PR head commit: lci runs every pull_request workflow, GitHub starts none

- OS: both (`--pr` Windows; `--event-file` Windows and WSL; the code is OS-independent).
- Minimal fixture: `rm-min-skippr`.
- GitHub evidence, PR sankalphs/lci-difftest#41 (`fx/rm-base-2` <- `fx/rm-head-2`), opened with the single head commit
  `7a790b6` "docs: add notes [skip ci]": no run for that SHA (`actions/runs?head_sha=7a790b6f11ce7bb044032ac7431017ffb3031354`
  gives `total_count: 0`; `commits/7a790b6.../check-runs` gives `total_count: 0`). Control: the next push `ab33744` "add ok.txt" (same PR, same body) started
  https://github.com/sankalphs/lci-difftest/actions/runs/49247978149 (jobs
  https://github.com/sankalphs/lci-difftest/actions/runs/49247978149/job/151510612250 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49247978149/job/151510612596), green.
- Same on the broad fixture `rm-skip`, PR sankalphs/lci-difftest#40 (`fx/rm-base-1` <- `fx/rm-head-1`, synchronize pushes):

  | head commit | GitHub runs for the SHA | lci `--pr 40` / `--event-file` | lci plain `--event pull_request` |
  |---|---|---|---|
  | `1d188a1` plain (control) | 49246802573, 49246802586 | run (`--pr --isolate`, Windows) | not run |
  | `226f23c` "add feature two [skip ci]" | none | **run**: `plan --pr`, `run --pr` shared and `--isolate` (Windows), `--event-file` (WSL) | `skip:marker` (`plan`, Windows and WSL) |
  | `3f66330` plain (control) | 49247441335, 49247441299 | not run | not run |
  | `51944fc` "add feature four", then two empty lines and `skip-checks: true` | none | **run** (`plan --pr`, Windows) | `skip:marker` (`plan`, Windows) |
  | `39421bc` "[skip ci]" + `996153d` plain, pushed together | 49247970631, 49247970725 (for `996153d`) | run (`plan --pr` Windows, `--event-file` Windows and WSL) | run (`plan`, Windows and WSL) |

  On PR sankalphs/lci-difftest#41 (head `7a790b6`): `plan`/`run --pr` shared and `--isolate` (Windows) and `--event-file`
  (Windows and WSL) run the job; plain `plan --event pull_request` gives `skip:marker` (Windows).

  So GitHub reads the markers of ADR 0125 from the PR head commit for `pull_request` (opened and synchronize), and only
  the head commit counts. This is the first GitHub evidence for `pull_request` (ADR 0125: "The issue has no evidence for
  `pull_request`; lci follows the docs"): lci's plain mode is right, the replay modes are not.

```yaml
# .github/workflows/pr.yml (fixture rm-min-skippr; base branch has no ok.txt)
on: pull_request
jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: |
          echo "DIFF::event=${{ github.event_name }}"
          echo "DIFF::head_sha=${{ github.event.pull_request.head.sha }}"
          test -f ok.txt
```

Reproduce (a PR whose head commit message has `[skip ci]`; `--pr` takes the head from the GitHub API, so the PR head must
be the marker commit. sankalphs/lci-difftest#41 is closed and its head moved on, so open a new one the same way: base
branch = the fixture, head branch = one commit `docs: add notes [skip ci]` that adds `notes.txt`):
1. `git clone -b <head branch> https://github.com/<owner>/<repo> && cd <repo>` (for the old PR:
   `git clone -b fx/rm-head-2 https://github.com/sankalphs/lci-difftest && cd lci-difftest && git checkout -B fx/rm-head-2 7a790b6`).
2. `lci plan --json --event pull_request`: `pr.yml` is `skip` / `skip:marker`, note "the head commit message has
   [skip ci]; GitHub starts no workflow for this pull_request" (matches GitHub).
3. `lci plan --json --pr <n>`: `pr.yml` is `run`. `lci run --json --no-cache --pr <n> --isolate` runs the job; it fails
   (`test -f ok.txt`), exit 1, `run.job_failed` (false red; GitHub has no run and no check for this head).
   Steps 3 and 4 need an open PR whose head is the marker commit (`fx/rm-head-2` is now at `ab33744`, PR closed).
4. `git fetch origin refs/pull/<n>/merge && git checkout --detach FETCH_HEAD`, then `lci run --json --no-cache --pr <n>`
   (shared): same, exit 1. `--event-file <payload>` with the PR object of `gh api repos/<owner>/<repo>/pulls/<n>`
   (`{"action": "opened" or "synchronize", "number": n, "pull_request": {...}}`): same on Windows and WSL.

- Expected (GitHub): no workflow run for a PR head commit with `[skip ci]` (or the other markers, or the `skip-checks: true`
  trailer); lci should give every selected workflow `skip:marker`, as the plain mode does.
- Actual (lci): `--pr` and `--event-file` plan and run all `pull_request` workflows (`status: run`); a red one makes the
  replay exit 1, a green one passes for a commit that GitHub never tests.
- Likely cause: `internal/cli/replay.go:909` (`applyReplay`) sets `opt.Git.Head = nil` for a PR replay (the merge commit
  is `github.sha`), and `planner.HeadSkipMarker` (`internal/planner/plan.go:84-88`) returns `""` for a nil head. It
  should read the message of the PR head commit (`pr.HeadSHA`, `git log -1 --format=%B <head sha>`; the merge commit
  is fetched with it, its second parent) and pass it to `workflow.SkipMarker`.
- Severity: low (a `[skip ci]` PR head is usually a docs or WIP commit; the replay gives a red or a green that GitHub
  does not give, and `lci run --pr` disagrees with `lci run --event pull_request` on the same commit).
- Not documented design: ADR 0111 does not mention skip markers. ADR 0125 says the markers apply to `pull_request`
  and, under Consequences, "An `--event-file` replay uses the HEAD commit message"; the code reads no message at all in a
  PR replay (`Head = nil` since dcf3ae21, the commit that added `--pr`, before ADR 0125). With `--pr --isolate` on the head
  branch HEAD is the `[skip ci]` commit itself and lci still runs. For a PR event file at the merge commit, reading HEAD
  would also miss the marker: GitHub reads the PR head commit (`pull_request.head.sha`), the second parent. No test in
  `internal/planner/skipmarker_test.go` or `internal/cli/run_test.go` covers a replay.
- Duplicate check: area of #433 (closed 2026-12-08, push skip markers; fixed with ADR 0125, which also covers
  `pull_request` for the plain mode). #433 is about push and the push case works on 6a2dd183, so this is a new code path
  (PR replay); the orchestrator may post it as a comment on #433 instead. No match on sankalphs/lci or Sathvikar01/lci
  for "skip ci pull request", "skip marker", "skip ci", "skip-checks". Not a regression: 5b2d0a9 had no skip-marker code.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| rm-skip (PR sankalphs/lci-difftest#40: `pr.yml` 37 context markers + payload key lists, `depth.yml` checkout `fetch-depth: 2`) | opened state: `action` opened vs synchronize, `has_before`, `after_is_head` (design, see Ruled out); synchronize state `--pr --isolate`: MATCH except `top_keys` without `sender` (ADR 0085); skip heads: replay ignores the PR head skip marker | `--event-file` at `996153d`: 35/37 MATCH (`before` missing from my hand-built payload); skip head: replay ignores the PR head skip marker; plain plan `skip:marker` MATCH |
| rm-min-skippr (PR sankalphs/lci-difftest#41) | `--pr` shared and `--isolate`, `--event-file`: run, red (replay ignores the PR head skip marker); plain: `skip:marker` | `--event-file`: runs, red (same) |
| rm-sel (15 `sel-*.yml` added to PR sankalphs/lci-difftest#40 at `39b8ffd`) | `plan --pr 40`: same 8 workflows run as on GitHub, MATCH | `plan --event-file`: same 8, MATCH |
| conflict PR sankalphs/lci-difftest#42 (no fixture folder; base and head edit `conflict.txt`) | `plan --pr 42` and `run --pr 42 --isolate`: exit 2 `usage.no_merge_commit`; GitHub: no run. MATCH | not run (no `gh`) |

The folder `fixtures/rm-skip` has the final `pr.yml` (body marker read through env); branch `fx/rm-base-1` has the first
`pr.yml`, whose `body_json` line broke the step on both sides (the opened run 49246452057 failed on GitHub and lci alike).
`fx/rm-head-1` has the final `pr.yml` and the `sel-*.yml` files of `fixtures/rm-sel`. Branch `fx/rm-head-2` also has
`notes.txt` and `ok.txt`; `fx/rm-base-3`/`fx/rm-head-3` are `rm-min-skippr` plus `conflict.txt`.

## Comment candidates

None. (The PR-replay skip-marker case is in the area of the closed #433; see its duplicate check.)

## Notes

- GitHub reads the `skip-checks: true` trailer (after two empty lines) for `pull_request` too (head `51944fc` of
  sankalphs/lci-difftest#40: no run); a marker in an older commit of the same push does not skip (`39421bc` + `996153d`:
  run). Both as ADR 0125 says for push; lci's plain mode matches both.
- The PR body `Head commit has [skip ci].` did not skip: the control head of sankalphs/lci-difftest#41 ran with the same body.
- `pull_request_target`: not run on GitHub (the workflow file is taken from the default branch `main`, harness only, and
  GitHub blocks the event by default since 2026-12-02, see zo.md). lci 6a2dd183: `lci plan --event pull_request_target`
  is `usage.flag_value` (not in the `--event` list). That `--pr` skips such workflows is from zo.md on 5b2d0a9, not rerun
  on 6a2dd183. Enhancement area, no run URL.
- GitHub runs used: sankalphs/lci-difftest#40: 49246452057/49246452049 (opened, `544f008`), 49246802573/49246802586
  (`1d188a1`), 49247441335/49247441299 (`3f66330`), 49247970631/49247970725 (`996153d`), 8 runs for `39b8ffd`
  (rm-depth, rm-pr, sel-bi-head, sel-bpi, sel-br-base, sel-p-self, sel-p-src, sel-t-sync); sankalphs/lci-difftest#41:
  49247978149 (`ab33744`); sankalphs/lci-difftest#42: none.
- Logs: `findings/out_rm_1.log` (PR 40 states s1-s7; lci JSON summaries and GitHub markers), `findings/out_rm_2.log`
  (PR 41), `findings/out_rm_3.log` (PR 42). Drivers: `findings/rm_run.py` (Windows lci legs), `findings/rm_wsl.sh`
  (WSL legs), `findings/rm_gh.py` (GitHub runs, markers, compare). Free commit memory: 21.9 GB and 19.8 GB at the two checks.

## Checked and matching

Synchronize head `1d188a1` of sankalphs/lci-difftest#40, GitHub run 49246802573 / 49246802586 vs Windows
`lci run --pr 40 --isolate` (windows-latest leg only: 36 of 37 `pr.yml` markers and 9 of 9 `depth.yml` markers equal).
Head `996153d`, GitHub run 49247970631 vs `--event-file` on WSL (ubuntu-latest leg) and Windows: 35 of 37 `pr.yml` markers
equal; `has_before` and `top_keys` differ only because my payload (from `GET pulls/40`) has no `before`.
- `event_name`, `action` synchronize, `ref` `refs/pull/40/merge`, `ref_name` `40/merge`, `head_ref`, `base_ref`,
  `event.number == pull_request.number`, `before` present, `after == head.sha`, `head.sha`, `sha != head.sha`, checkout
  HEAD = `github.sha`.
- `pull_request.commits`, `changed_files`, `additions`, `deletions`, `merged` false, `merged_at` null, `draft` true,
  `state` open, `locked` false, `author_association` OWNER, `head.repo.fork` false, `auto_merge` null, `milestone` null,
  `requested_reviewers` empty, `labels` empty, `user.login` set, `html_url` ends with `/pull/40`, `maintainer_can_modify`,
  `title`, multi-line `body` (JSON and line count), `github.event.label` null.
- Payload key lists: all keys of `pull_request` and of `pull_request.head` equal (API object = webhook object).
  Top-level keys: GitHub `action,after,before,number,pull_request,repository,sender`, lci without `sender` (identity).
- `--isolate` checkout with `fetch-depth: 2`: shallow true, `rev-list --count` 3, 2 parents, `HEAD^1` = base.sha,
  `HEAD^2` = head.sha, no `HEAD^2^1`, detached, subject `Merge <sha> into <sha>`, `git diff --name-only HEAD^1 HEAD`.
- Skip markers in the plain mode (`lci plan --event pull_request` on the head branch): `[skip ci]` head gives
  `skip:marker` (Windows and WSL), `skip-checks: true` trailer gives `skip:marker` (Windows), a marker only in an older
  commit runs (Windows and WSL). All as GitHub.
- Workflow selection at `39b8ffd` (`fixtures/rm-sel`, a commit that changes only `.github/workflows/`; the PR changes
  `src/feature*.txt` too): `branches: ['fx/rm-base-*']`, `branches-ignore: ['fx/rm-head-*']`, `paths: ['src/**']`,
  `paths:` the workflow file itself, `types: [synchronize]`, `branches: [fx/rm-base-1]` + `paths-ignore: ['docs/**']` run;
  `branches: [main]`, `branches: ['fx/rm-head-*']` (head name), `branches-ignore: ['fx/rm-base-1']`, `paths: ['docs/**']`,
  `paths-ignore: ['.github/**', 'src/**']`, `paths: ['src/**', '!src/feature*.txt']`, `types: [opened, reopened]`,
  `types: [labeled]`, `branches` + `paths: ['docs/**']` do not. Same 8 runs on GitHub, `lci plan --pr 40` (Windows) and
  `lci plan --event-file` (WSL).
- Merge conflict (sankalphs/lci-difftest#42, `mergeable: false`, `dirty`, no `refs/pull/42/merge`): GitHub started no run
  for head `edefd92`; `lci plan --pr 42` and `lci run --pr 42 --isolate` exit 2 `usage.no_merge_commit` (Windows).

## Ruled out

- `action` opened (GitHub, first run of a PR) vs synchronize (lci `--pr`), `before` absent on GitHub for opened:
  ADR 0023 (a local pull_request run is the synchronize activity) and #344/#76 (closed).
- Shared-workspace `--pr` / `--event-file` with `fetch-depth: 2`: lci not shallow, `rev-list --count` 9 (GitHub 3),
  `HEAD^2^1` present (user clone): ADR 0040.
- Workflow files of a PR replay come from the work tree, not from the merge commit (a workflow added on the base
  after the fork point): ADR 0111 ("Workflow files and `.lci.yml` come from the work tree"). Not run.
- Plain `lci plan --event pull_request` on the conflicting head runs `pr.yml`: synthetic mode tests the head alone
  (ADR 0032), as WR ruled out.
- Not rerun on 6a2dd183 (earlier rounds on 5b2d0a9 matched): paths rename (old and new path), the 3000-file limit,
  base-only files, non-empty labels, closed and merged replays (k, zo, zl, wr, yi rounds).

## Left behind

- PRs sankalphs/lci-difftest#40, #41, #42: drafts, closed, not merged.
- Branches on sankalphs/lci-difftest (a few KB each): `fx/rm-base-1`, `fx/rm-head-1` (8 commits), `fx/rm-base-2`,
  `fx/rm-head-2` (repro of the finding), `fx/rm-base-3`, `fx/rm-head-3` (conflict).
- Fixture folders `fixtures/rm-skip` (10 KB), `fixtures/rm-min-skippr` (2 KB), `fixtures/rm-sel` (19 KB); findings files
  `rm.md`, `out_rm_1..3.log`, `rm_run.py`, `rm_gh.py`, `rm_wsl.sh` (69 KB in total).
- Deleted: `%TEMP%\rm-scratch` (2.8 MB: clones, payloads, JSON outputs), 3 `%TEMP%\lci-slots` entries of my `--isolate`
  runs (~280 KB), WSL `~/rm-work` (1.5 MB). No other temp dirs of my runs were found (Windows `%TEMP%` and WSL `/tmp`
  checked for entries of the run window). No secrets, variables, labels or environments were created. No 138b83f2 build.
