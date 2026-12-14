# RB findings: the actions/checkout shim (v4 and v5) on main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main
138b83f2 has no change in `internal/shims/checkout.go`, `fresh.go` or `internal/gitfacts` after 6a2dd183
(`git log 6a2dd183..138b83f2 -- internal/shims internal/gitfacts`: only setup-* shim commits), so no
138b83f2 build was needed.

Method: one job per case, the checkout step with `continue-on-error: true` and an id, then a report step that
prints `DIFF::` markers (outcome, outputs, HEAD form, remotes, shallow, log and tag counts, config keys present).
Each fixture runs twice: shared workspace (default `lci run`) and `-iso` (`--isolate`, as `lci push` runs).
Drivers: `findings/rb_gen_refs.py <sh|iso> [name] [case,...]`, `findings/rb_gen_twice.py iso` (generators; the report
script is `findings/rb_report.sh`), `python findings/rb_pub.py all <fixture>...` (publish with the extra commits, tags
and branches of `fixtures/<name>/rb.json`, then difftest win, linux, gh, compare), `python findings/rb_show.py <fixture>`
(diff view). The `fxtag-rb-*` tags were deleted at the end: to rerun a fixture that reads them, copy it to a new name
(a re-published orphan branch starts no GitHub run) and run `rb_pub.py all` on it, which pushes them again.
Logs: `findings/out_rb_1.log` (rb-sh-refs, rb-iso-refs), `out_rb_2.log` (rb-sh-refs2, rb-iso-twice), `out_rb_3.log`
(minimal fixtures, rb-iso-more).

Wave runs (GitHub): rb-sh-refs https://github.com/sankalphs/lci-difftest/actions/runs/49228948116, rb-iso-refs
https://github.com/sankalphs/lci-difftest/actions/runs/49228964510, rb-sh-refs2 (shared rerun) and rb-iso-twice
https://github.com/sankalphs/lci-difftest/actions/runs/49230362776, rb-iso-more
https://github.com/sankalphs/lci-difftest/actions/runs/49231740962. Job URLs below are `.../runs/<run>/job/<id>`.
Fixtures were published by a small driver that makes 3 commits (2 history commits + the fixture), a lightweight tag
`fxtag-<fixture>` at the fixture commit, an annotated tag `fxtag-<fixture>-2` at the root commit and a branch
`fx/<fixture>-pfx` at the root commit, pushed before the fixture branch (the workflows run on `push: branches: ['fx/**']`
only, so the tag and the `-pfx` branch, which has no workflow, start no run). The local clone of the harness has all of
them.

Regression check: every finding below has the same code in 5b2d0a9 (`git show 5b2d0a9:internal/shims/fresh.go`: the
same fetch specs `+<sha>:refs/remotes/origin/<branch>` / `<sha>` / `+<tag>:<tag>`, the same `checkout -q --force <sha>`
for a tag, `dropStaleRefs`, and `checkout.go` the same EqualFold repository check, and the same origin URL `server + "/" + c.Git.Repository`;
`dropStaleRefs` of 5b2d0a9 also deletes every local branch with `update-ref -d`). None is "main only".

## 1. --isolate: checkout `ref:` with a plain branch or tag name fetches only that ref; actions/checkout fetches every branch and tag whose name starts with it

OS: both. Mode: `--isolate` (also `lci push`, ADR 0109). Severity: low/medium (a step that lists remote branches or
tags, or that checks out or diffs against a sibling branch or tag, works on GitHub and fails in lci).

actions/checkout v4/v5 `ref-helper.ts` `getRefSpec(ref, commit)`: with an explicit `ref:` the commit is empty, and an
unqualified name (not `refs/...`) is fetched with the two wildcard refspecs
`+refs/heads/<ref>*:refs/remotes/origin/<ref>*` and `+refs/tags/<ref>*:refs/tags/<ref>*`. The GitHub log shows:
`git -c protocol.version=2 fetch --no-tags --prune --no-recurse-submodules --depth=1 origin
+refs/heads/fx/rb-iso-refs*:refs/remotes/origin/fx/rb-iso-refs* +refs/tags/fx/rb-iso-refs*:refs/tags/fx/rb-iso-refs*`.
So after `ref: fx/rb-iso-refs` (the tested branch, at the tested commit) GitHub has
`origin/fx/rb-iso-refs origin/fx/rb-iso-refs-pfx` (a second branch whose name starts with the ref, at another commit);
lci has only `origin/fx/rb-iso-refs`. After `ref: fxtag-rb-iso-refs` (a tag at the tested commit) GitHub has the tags
`fxtag-rb-iso-refs fxtag-rb-iso-refs-2` (`git tag | wc -l` = 2, also with `fetch-depth: 2`); lci has only
`fxtag-rb-iso-refs`.

lci (`internal/shims/checkout.go` `checkoutFresh`, `fresh.go` `freshCheckout`): a ref name that is the tested commit
becomes `branch` or `tag`, and the fetch specs are only `+<sha>:refs/remotes/origin/<branch>` (or `<sha>`) plus
`+<tag>:<tag>`. `fetch-depth: 0` matches (all heads and tags are fetched on both).

Evidence (wave run, fixture rb-iso-refs, https://github.com/sankalphs/lci-difftest/actions/runs/49228964510):
cases c03 (`ref: fx/rb-iso-refs`, jobs 151448105048 ubuntu, 151448105123 windows), c06 (same ref with blanks around it,
151448105032, 151448105055), c07 (`ref: fxtag-rb-iso-refs`, 151448105013, 151448105212), c26 (tag ref,
`fetch-depth: 2`). Markers `remotes` and `tags_mine`/`tagn` differ on Windows and Linux legs.

Minimal fixture: `rb-min-pfx` (job `branch`: `ref: ${{ github.ref_name }}` with a second branch `fx/rb-min-pfx-x`;
job `tag`: `ref: fxtag-rb-min-pfx` with a second tag `fxtag-rb-min-pfx-2`), confirmed on both OSes:
https://github.com/sankalphs/lci-difftest/actions/runs/49231699722 (branch: job 151456881282 ubuntu, 151456880858
windows: `origin/fx/rb-min-pfx origin/fx/rb-min-pfx-x` vs lci `origin/fx/rb-min-pfx`; tag: 151456881109 ubuntu,
151456881281 windows: tags `fxtag-rb-min-pfx fxtag-rb-min-pfx-2` vs lci `fxtag-rb-min-pfx`).

```yaml
on: {push: {branches: ['fx/**']}}
jobs:
  branch:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {ref: '${{ github.ref_name }}'}   # another branch <name>-x exists on the remote
      - run: git branch -r                      # GitHub: origin/<name>, origin/<name>-x; lci: origin/<name>
```
Repro: push branch `fx/x` and a branch `fx/x-y`, run `lci run --json --no-cache --isolate` on `fx/x`.
Duplicate check: no issue on sankalphs/lci or Sathvikar01/lci (searched checkout prefix/wildcard/refspec; closed
Sathvikar01/lci#735 is a branch/tag name collision, another case).

## 2. (low) --isolate: checkout `ref:` of a tag checks out the SHA, not `refs/tags/<tag>`: git says "HEAD detached at <sha>", GitHub "HEAD detached at <tag>"

OS: both. Mode: `--isolate`. GitHub runs `git checkout --progress --force refs/tags/fxtag-rb-iso-refs` (for `ref:
fxtag-rb-iso-refs` and `ref: refs/tags/fxtag-rb-iso-refs`), so the HEAD reflog names the tag; lci runs
`git checkout -q --force <sha>` (`fresh.go` `freshCheckout`, `co := []string{"checkout", "-q", "--force", sha}`).
`git branch` gives `(HEAD detached at fxtag-rb-iso-refs)` on GitHub and `(HEAD detached at 92bdeff)` in lci; the
first line of `git status` differs the same way. Cases c07, c08, c26 of rb-iso-refs (run https://github.com/sankalphs/lci-difftest/actions/runs/49228964510: c07
ubuntu 151448105013, windows 151448105212; c08 ubuntu 151448105093, windows 151448105110).

Minimal fixture: `rb-min-pfx` (job `tag`, markers `detached` and `status1`), confirmed on both OSes: run
https://github.com/sankalphs/lci-difftest/actions/runs/49231699722 jobs 151456881109 (ubuntu), 151456881281 (windows).
`git describe --all --exact-match HEAD` matches (`tags/fxtag-rb-min-pfx`). Repro: `lci run --json --no-cache --isolate`
with `actions/checkout@v4` `ref: <tag at the tested commit>`, then `git status | head -1`.

## 3. (low) --isolate: checkout `repository:` in another letter case keeps lci's canonical origin URL; GitHub sets origin to the input as written

OS: both. Mode: `--isolate`. `repository: SANKALPHS/LCI-DIFFTEST` (the repository under test): GitHub `git remote
get-url origin` = `https://github.com/SANKALPHS/LCI-DIFFTEST`; lci `https://github.com/sankalphs/lci-difftest`
(`fresh.go`: `origin = server + "/" + c.Git.Repository`; the input is only compared with EqualFold). Case c17 of
rb-iso-refs (151448105162 ubuntu, 151448105199 windows).

Minimal fixture: `rb-min-repocase` (`repository: SANKALPHS/LCI-DIFFTEST`, print `git remote get-url origin`),
confirmed: https://github.com/sankalphs/lci-difftest/actions/runs/49231708382 jobs 151456909229 (ubuntu), 151456908756
(windows). The shared workspace keeps the user's own origin (design). Repro: `lci run --json --no-cache --isolate`.

## 4. checkout `repository:` not of the form owner/repo, and (shared) `path:` outside the workspace, are only gaps, run ok; actions/checkout fails the step

OS: both. Mode: shared and `--isolate` (`repository:`); shared only (`path:`).

actions/checkout checks these inputs before it fetches anything (input-helper.ts, no network): the repository must
split on `/` into exactly two non-empty parts, and the path must be under the workspace. GitHub then fails the step:
`##[error]Invalid repository 'foo'. Expected format {owner}/{repo}.` (also `'sankalphs/'` and `'a/b/c'`), and
`##[error]Repository path '<work>/lci-difftest/outside' is not under '<work>/lci-difftest/lci-difftest'` (Windows:
`Repository path 'D:\a\lci-difftest\outside' is not under 'D:\a\lci-difftest\lci-difftest'`). lci: `checkout.go`
`checkout` and the planner (`steps.go` `sameRepository`, `rootPath`) only compare the value with the repository under
test or the workspace root, so these values are `unsupported:checkout-other-repo` / `unsupported:checkout-path`: the
step is skipped, the job passes, `lci run` exits 0 with the gap (false green; `--strict` refuses it).

Why this is not ADR 0040 items 1-2: those items make a gap of a checkout that lci cannot reproduce (another real
repository, another path). Here GitHub fails on the input itself, whatever the network or the clone, so lci can know
the result, as it already does for an empty `token:` (#339) and for a short SHA or revision `ref:` (#337) of the same
shim. Similar: Sathvikar01/lci#891 (closed: download-artifact treated a malformed `repository:` as another run).
`--isolate` already fails `path: ../outside` as GitHub does (`fresh.go` `checkoutDir`), but still skips a malformed
`repository:` as a gap (rb-iso-refs case c23: https://github.com/sankalphs/lci-difftest/actions/runs/49228964510 jobs
151448105088 ubuntu, 151448105311 windows; step outcome GitHub `failure`, lci `skipped`). Shared `path: ../outside`:
rb-sh-refs2 case c20.

Minimal fixture: `rb-min-repobad` (shared, plain `lci run --json --no-cache`): job `bad` with `repository:` `foo`,
`sankalphs/` and `a/b/c`, job `outside` with `path: ../outside`, then a run step. GitHub: every leg fails at the
checkout step (`Invalid repository 'foo'. Expected format {owner}/{repo}.`, the same for the other two; `Repository path
'.../outside' is not under '...'`) and the next step is skipped; lci: every leg passes, the checkout is skipped as a gap
(`unsupported:checkout-other-repo`, `unsupported:checkout-path`) and the next step runs; `lci run` exit 0. Run
https://github.com/sankalphs/lci-difftest/actions/runs/49231716529 (bad foo: 151456936088 ubuntu, 151456936147 windows;
outside: 151456935987 ubuntu, 151456935944 windows). `--isolate` fails `path: ../outside` as GitHub does, but still
skips the bad `repository:` values as a gap (rb-iso-refs c23). Severity: medium-low (false green with a gap; `--strict`
refuses it). A well-formed other
repository (`sankalphs/lci-difftest.git`, GitHub: `Not Found` from the API) is a real other-repository gap: not part of
this finding.

## 5. (low, Windows) --isolate: a second checkout of a commit SHA deletes the local branch of the first checkout; on GitHub Windows runners actions/checkout keeps it

OS: Windows legs. Mode: `--isolate`. Steps: `actions/checkout@v4`, then `actions/checkout@v4` with
`ref: ${{ github.sha }}`. GitHub Linux: `git branch --delete --force fx/rb-iso-twice` runs and `git branch` shows only
`(HEAD detached at <sha>)`. GitHub Windows: `prepareExistingDirectory` runs `checkout --detach` but never
`git branch --delete` (its `branchList` returns nothing there; seen in all 9 Windows logs of rb-iso-twice with a second
checkout, 0 deletes, and 1 delete per second checkout in every Linux log), so `git branch` shows
`(HEAD detached at <sha>) fx/rb-iso-twice`. lci (`fresh.go` `dropStaleRefs`) deletes every local branch on both OSes.
rb-iso-twice job brsha: https://github.com/sankalphs/lci-difftest/actions/runs/49230362776/job/151452614668 (windows),
.../job/151452614699 (ubuntu).

Minimal fixture: `rb-min-brsha` (checkout, then checkout `ref: ${{ github.sha }}`, print `git branch
--format='%(refname)'`): https://github.com/sankalphs/lci-difftest/actions/runs/49231723966 job 151456958685 (windows:
`(HEAD detached at 0a825ab) refs/heads/fx/rb-min-brsha`; lci `(HEAD detached at 0a825ab)`); the ubuntu leg
151456958911 matches. Repro: `lci run --json --no-cache --isolate` on a Windows host. Low: it is a quirk of
actions/checkout on Windows (probable cause, not proven: `git-command-manager.ts` `branchList` reads the `stdline`
listener of a silent git call, which seems to stay empty there; the logs prove only the behaviour), but it is what
GitHub does.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| rb-sh-refs (shared; no usable data: its `path:` expression read `runner.temp`, so every case was a plan-time gap, see Ruled out; rerun as rb-sh-refs2) | 419 diffs (all from that gap) | 419 |
| rb-iso-refs (`--isolate`, 26 cases) | 80 diffs: extraheader (design), the prefix fetch, the tag HEAD form, the origin URL case, the malformed repository gap, failed-step state (Notes) | 80 (same) |
| rb-sh-refs2 (shared, 25 cases) | 321 diffs: shared-workspace design, the `../outside` path gap | 321 (same) |
| rb-iso-twice (`--isolate`, 15 jobs: second checkout, clean, depth changes, nested paths, composite, set-safe-directory) | 18: extraheader, the kept local branch (Windows) | 17: extraheader |
| rb-iso-more (`--isolate`: upper-case SHA, `REFS/HEADS/`, absolute `${{ github.workspace }}/sub`, `./sub/`, tag + fetch-tags, `refs/heads/` + depth 0) | 32: extraheader, the tag prefix fetch and HEAD form (c31), failed-step state | 32 (same) |
| rb-min-pfx | 4 (prefix fetch, tag HEAD form) | 4 |
| rb-min-repocase | 1 (origin URL case) | 1 |
| rb-min-repobad | 12 (malformed repository / outside path gaps) | 12 |
| rb-min-brsha | 1 (kept local branch) | MATCH |

## Comment candidates

None. The closed issues of the area that these cases exercise match on main 6a2dd183: #67 (`ref` output empty
for a SHA ref), #120 (`fetch-depth: 0` has `origin/main`), #121 (`fetch-tags: true` on v4/v5 follows only the tag at
HEAD), #147 (`filter:` promisor keys), #452 (`sparse-checkout-cone-mode: false` is non-cone), Sathvikar01/lci#118 (a
second checkout with `fetch-depth: 0` unshallows).

## Notes

- `extraheader` differs in every `--isolate` case with persist-credentials on: lci writes it only with
  `--secret GITHUB_TOKEN` (ADR 0082). `persist-credentials: false` matches (unset on both).
- (very low, not a finding) After a checkout that fails (`ref: no-such-rb-ref`, `ref: REFS/HEADS/<branch>`), GitHub
  leaves an initialized repository in the workspace (origin, `gc.auto 0`, no commits); lci `--isolate` leaves no `.git`.
  Only a later step under `continue-on-error`/`if: always()` sees it.
- Not tested: `repository:` of this repository at another branch into `path:` (by source reading a gap:
  `checkoutFresh` gives `unsupported:checkout-ref` when the ref is not the tested commit, ADR 0040), `refs/pull/...`
  (needs a PR; ADR 0086 Consequences), `lfs`, `ssh-key`, `show-progress`. v5 was covered by 4 cases (default, fetch-tags,
  a second checkout, a second path); the other cases ran on v4.
- Submodules were not retested: YV, VV and UK covered `submodules:` (shared and isolated) on recent builds.
- 138b83f2 was not built: no checkout code changed after 6a2dd183.
- WSL worked for all runs. No memory waits were needed (free commit memory stayed above 20 GB).

## Checked and matching

`--isolate`, both OSes, v4 and v5: default checkout (outputs `ref`/`commit`, branch, upstream `origin/<branch>`,
`branch.<b>.remote/merge`, fetch refspec, origin URL, `gc.auto`, shallow, log count, tags), `ref: refs/heads/<b>`,
`ref: <sha>` and an upper-case SHA (detached), `ref:` with blanks around it, `refs/tags/<t>` (tag fetched),
`fetch-depth: 2` (shallow, 2 commits) and `0` (full history, `origin/main`, tags), `fetch-tags: true` with depth 1 on v4
and v5 (follows only the tag at HEAD), `filter: blob:none` (promisor keys), sparse cone and non-cone (files, config),
`persist-credentials: false`, `path: sub/dir`, `x/../y`, `./sub/`, `${{ github.workspace }}/sub`, `path: ../outside`
and `path: ${{ runner.temp }}` (both fail), missing ref and `REFS/HEADS/...` (both fail), `set-safe-directory`
(no global safe.directory entry is left after the step on GitHub, none in lci), two checkouts into two paths, a nested
path then a root checkout (root emptied) and the reverse, the same path twice with `clean: false` (untracked file kept),
`clean: false` / `clean: no` / default clean after a dirty step (untracked, ignored, staged and modified files), depth
1 then 0 (unshallowed), 0 then 1 and 0 then 2 (shallow again), SHA then branch, checkout twice on v5, a composite
action's inner checkout into `path:` and into the root (outputs, outcome, files).
Shared workspace: outputs `ref`/`commit` for every ref form that names the tested commit.

## Ruled out

- Shared workspace: `path:`/`repository:` read from a run-time value (`runner.temp`, steps, needs) is
  `unsupported:checkout-path`/`-other-repo` at plan time even when it gives `''`: ADR 0027 ("or not known at plan time").
- Shared workspace: a ref that names another commit or is missing, `fetch-depth`, `fetch-tags`, `filter`, sparse,
  HEAD form, remotes and tags of the user's clone: ADR 0040 (notes / `unsupported:checkout-ref`).
- `--isolate`: a missing ref fails as on GitHub; `refs/pull/...` refs that the local clone lacks fail in lci (ADR 0086
  Consequences: fetch it first). Not tested with a real PR.
- `repository: sankalphs/lci-difftest.git`: GitHub reads it as another repository (API `Not Found` for the default
  branch); lci's other-repository gap is the design of ADR 0040.
- `extraheader` with persist-credentials on: ADR 0082.
