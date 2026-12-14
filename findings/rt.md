# RT findings: actions/checkout inputs other than ref/repository (combinations), shared and --isolate

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main 138b83f2
has 3 commits on `internal/shims/fresh.go` after 6a2dd183 (01f5f2e0 sparse lines without `--`, #633; 15f17f0d and
4c179c91 Windows slot scrub, #621/#623). A 138b83f2 build (Windows + Linux) ran the sparse jobs again (see Notes).

Method: one job per case (matrix ubuntu-latest + windows-latest), each checkout with `continue-on-error` and an id, then
a report script (written to `$RUNNER_TEMP` before the checkout) that prints `DIFF::` markers: outcome, outputs, commit
count, shallow, own tags, `core.repositoryformatversion`, promisor keys, missing objects
(`git rev-list --objects --missing=print HEAD`), local config key names (OS keys and the extraheader left out), status,
files, sparse state, and per submodule its files, count, shallow, config key names and status. Publisher
`findings/rt_pub.py`: a history of 3 commits that change `hist.txt`, tags `fxtag-<fixture>-c1..c4a` (lightweight and
annotated, at HEAD~3..HEAD), gitlinks `lib` (`branch = ...`), `nolib` (`update = none`, URL `../lci-difftest` without
`.git`) and `shal` (`shallow = true`) to the tip of `fx/rt-subtgt`, which has a nested submodule `inner` ->
`fx/rt-subtgt2` (relative URL `../lci-difftest`). Generator `findings/rt_gen.py`; main-build rerun `findings/rt_main.py`.

## 1. (low) Shared workspace: checkout `submodules: true` with a `.gitmodules` submodule `update = none` is always an `unsupported:checkout-submodules` gap; GitHub passes

OS: both. Mode: shared workspace (`lci run` default; `lci push --isolate=false` / `isolate: false`). lci: Windows
abdb238b, WSL 6a2dd183; the same code is in 5b2d0a9 and in main 138b83f2 (`internal/shims/checkout.go`
`pendingSubmodules`), so it is no regression. Severity: low (a false gap: `ok` stays true, but under ADR 0090 `post` and
`push` refuse a success status, `guard.incomplete`, until `.lci.yml` `accept_skips` lists the gap; nothing the user does
in the clone removes it). `--isolate` (the `lci push` default, ADR 0109) matches GitHub.

A `.gitmodules` entry with `update = none` tells git not to check out that submodule. On GitHub, actions/checkout runs
`git submodule sync` and `git -c protocol.version=2 submodule update --init --force --depth=1`; git registers the
submodule (`submodule.<name>.url`, `.active`, `.update` in the local config), prints nothing for it and leaves the
directory empty. The checkout step passes; `git submodule status` shows `-` for it.

lci shared mode: `pendingSubmodules` (`checkout.go:298`) runs `git submodule status` and treats any line that starts
with `-` as "not initialized", so the step is skipped with `unsupported:checkout-submodules`. The note tells the user to
run `git submodule update --init --recursive`, but git skips such a submodule ("Skipping submodule 'nolib'"), so the
status stays `-` and the gap never goes away. The user's clone already has the state that GitHub makes.

Why this is not the ADR 0040 gap: ADR 0040 makes a gap of a submodule that is "not initialized" in the user's tree,
because actions/checkout would check it out and lci would test other content. With `update = none` actions/checkout
checks nothing out either, so the user's tree is what GitHub tests; ADR 0040, ADR 0082 and the shim tests do not mention
the `update` mode.

Evidence:
- Minimal fixture: `rt-min-subnone` (one gitlink `nolib`, `.gitmodules` `update = none`, job `sub` = `actions/checkout@v4`
  with `submodules: true`, then a step that prints the outcome, `git submodule status | cut -c1` and `ls -A nolib`).
  GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49280826987 (job 151622903663 ubuntu, 151622903667
  windows): checkout `success`, status `-`, `nolib` empty.
- lci, both OSes, in a clone of `fx/rt-min-subnone` after `git submodule update --init --recursive` (git: "Skipping
  submodule 'nolib'", status `-`): `lci run --json --no-cache --parallel 1 --os-policy strict --job sub` skips the
  checkout as `unsupported:checkout-submodules` (`ok` true, the gap in `result.skipped`).
- Control in the same clone: `submodule.nolib.update` removed from `.gitmodules` (local commit) and from the local config,
  `git submodule update --init --recursive` checks `nolib` out, and the same `lci run` gives no gap (`skipped` empty),
  both OSes.
- The same gap in a larger clone (`rt-co2-iso` with `lib` and `shal` initialized, Windows): both submodule jobs are gaps;
  GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49275646853 (sub1: 151604988502 ubuntu,
  151604988059 windows) passes with ` lib,-lib/inner,-nolib, shal,-shal/inner,`.
- `--isolate` matches GitHub (it runs the same `git submodule update`): `nolib` empty, `-nolib`, step success.

```yaml
# .gitmodules:
# [submodule "nolib"]
#   path = nolib
#   url = ../lci-difftest.git
#   update = none
on: {push: {branches: ['fx/**']}}
jobs:
  sub:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: {submodules: true}   # GitHub: success, nolib empty; lci shared: skipped (unsupported:checkout-submodules)
      - run: git submodule status   # -<sha> nolib on both
```
Repro: commit a gitlink with such an entry, `git submodule update --init --recursive`, then `lci run --json --no-cache`
(the gap stays; `lci post`/`push` with `isolate: false` refuse green, ADR 0090). Likely fix: in `pendingSubmodules`, read `submodule.<name>.update` (config, then
`.gitmodules`) and do not count a `-` submodule whose update mode is `none`. Duplicate check: none on sankalphs/lci or
Sathvikar01/lci (searched `submodule`, `update none`); the nearest are #584 (closed, malformed `.gitmodules`),
Sathvikar01/lci#71 (closed, the gap itself) and Sathvikar01/lci#321 (closed, submodule at another commit = gap).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| rt-co1-iso (`--isolate`, 23 jobs: depth 3, depth 3 + fetch-tags, depth 0, sparse + fetch-tags, filter blob:none + depth 0, filter tree:0, filter then plain checkout, sparse + path, sparse + clean: false, sparse `--no-cone` / `--sparse-index` lines, planted failure) | 25 diffs: `core.repositoryformatversion` with `filter:`/sparse (#147 comment), missing objects (intended, Ruled out), `spnc` fails (#633, fixed on main) | 25 (same) |
| rt-co1 (shared, 8 jobs; published before the gitlink fix, so its submodule jobs had no submodules) | 4 diffs: `path: p/q` is the `unsupported:checkout-path` gap (ADR 0040) | 4 (same) |
| rt-co1-iso-main (138b83f2 build, sparse jobs + base) | 12 diffs: only `core.repositoryformatversion` and missing objects; `spnc` now matches | 12 (same) |
| rt-co2-iso (`--isolate`, 12 jobs: submodules true/recursive, depth 3, depth 0, sparse, filter, path, twice with clean: false, twice with clean, plain then recursive) | 26 diffs: `gc.auto` missing in every submodule clone (#69 comment), repositoryformatversion (#147 comment) and missing objects with sparse/filter | 26 (same) |
| rt-min-subnone (shared) | 2 diffs: the `update = none` gap (finding "(low) Shared workspace: checkout `submodules: true` with a `.gitmodules` submodule `update = none` is always an `unsupported:checkout-submodules` gap; GitHub passes"); also run by hand after `git submodule update --init --recursive` with a control (`findings/rt_shared.sh`, `findings/out_rt_5.log`) | same |
| rt-min-filt-iso (`--isolate`) | 3 diffs (#147 comment) | 3 (same) |

GitHub runs: rt-co1-iso https://github.com/sankalphs/lci-difftest/actions/runs/49275259380, rt-co1
https://github.com/sankalphs/lci-difftest/actions/runs/49275285572, rt-co2-iso
https://github.com/sankalphs/lci-difftest/actions/runs/49275646853, rt-min-subnone
https://github.com/sankalphs/lci-difftest/actions/runs/49280826987, rt-min-filt-iso
https://github.com/sankalphs/lci-difftest/actions/runs/49280838474.

## Comment candidates

- **#147** (checked on main 6a2dd183): an `--isolate` checkout with `filter:` (or with `sparse-checkout`, whose default
  filter is `blob:none`) leaves `core.repositoryformatversion` at `0`; on GitHub it is `1`. git's `partial_clone_register`
  upgrades the repository format when `git fetch --filter=...` adds the promisor remote; lci only writes
  `remote.origin.promisor` and `remote.origin.partialclonefilter` with `git config` (`fresh.go` `freshCheckout`), so the
  format stays 0. The same on a main 138b83f2 build (sparse jobs). Seen for `filter: blob:none` + `fetch-depth: 0`,
  `filter: tree:0`, `filter:` then a plain second checkout (the key stays 1 on GitHub), cone and non-cone
  `sparse-checkout`, and `submodules: true` with `filter:` or `sparse-checkout`. Minimal fixture: `rt-min-filt-iso`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49280838474 (f0: 151622941372 ubuntu, 151622940993 windows;
  ftree: 151622941293 ubuntu, 151622941384 windows; marker `a.rfv` GitHub `1`, lci `0`); `lci run --json --no-cache
  --isolate`, both OSes. Low: only a step that reads the repository format sees it.
- **#69** (checked on main 6a2dd183): the submodule part of the 2026-12-08 comment still differs (`updateSubmodules` on
  main 138b83f2 has no such step either). After an `--isolate` checkout with `submodules: true` or `recursive`,
  actions/checkout runs `git submodule foreach [--recursive] git config --local gc.auto 0`, so each submodule clone (also
  a nested one with `recursive`) has `gc.auto`; lci's submodule clones have no `gc.auto` (`updateSubmodules`,
  `fresh.go:925`, runs sync, update and the insteadOf `foreach` only). The other submodule config keys match
  (`url.https://github.com/.insteadof`, `submodule.inner.*`, `core.worktree`, `branch.main.*`). Fixture `rt-co2-iso`
  (jobs sub, sub1, sub3, sub0, subsp, subf, subpath, subtwice, subclean, subrev), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49275646853 (sub: 151604988430 ubuntu, 151604988657 windows;
  markers `a.lib.cfg`, `a.lib_inner.cfg`, `a.shal.cfg`), both OSes.

## Notes

- 138b83f2 build: `rt_main.py rt-co1-iso <build> --isolate --job spt,sspath,spclean,spnc,spsi,subsp,base` on both OSes.
  The sparse line `--no-cone` (closed #633) now gives a non-cone checkout as on GitHub (files `ci,`, `sparse=true/false/9`);
  `--sparse-index` passes on both. No main-only difference was found. The two Windows slot commits (#621/#623) are not in
  this area and were not exercised (no reused slot runs).
- LFS was not run: WSL has no git-lfs, and ADR 0082 documents that an isolated `lfs: true` fetches no LFS objects (a note).
  `lfs: false` is #287 (closed). No LFS object was pushed to lci-difftest.
- `show-progress` changes only the log; `set-safe-directory` and `persist-credentials` were covered by RB, YH, WK and VV
  (#450) and not repeated. The extraheader key is not compared (ADR 0082: written only with `--secret GITHUB_TOKEN`).
- The first publishes (rt-co1-iso and the shared rt-co1) had no gitlinks (my publisher dropped them with a later
  `git add -A`; fixed), so their submodule jobs ran with empty `.gitmodules` paths; the submodule cases were rerun as
  rt-co2-iso (isolated) and by hand in a shared clone (`findings/rt_shared.sh`). Its `subtwice` and
  `subclean` jobs fail on both sides for that reason (the `lib` directory is missing), not because of lci.
- Left behind on purpose: branches `fx/rt-co1`, `fx/rt-co1-iso`, `fx/rt-co2-iso`, `fx/rt-min-filt-iso`,
  `fx/rt-min-subnone` and the submodule targets `fx/rt-subtgt`, `fx/rt-subtgt2` (keep: the gitlinks of the rt fixtures
  point at them); fixture dirs `fixtures/rt-*` (5, a few KB each); `out/rt-*` (6 dirs incl. `rt-co1-iso-main`, ~7 MB);
  `findings/out_rt_{1..5}.log`, `rt_pub.py`, `rt_gen.py`, `rt_main.py`, `rt_shared.sh` (~145 KB). Deleted: the 15
  `fxtag-rt-*` tags (`git ls-remote --tags` shows none), the Windows clones `%TEMP%\lci-difftest-work\fx_rt-*` (5 x 16 MB),
  the 35 `%TEMP%\lci-slots` entries that held only `fx/rt-*` clones, `%TEMP%\rt-scratch` (119 MB: the 138b83f2 builds,
  source clone, shared repro clones), WSL `~/difftest-work/fx_rt-*` (5 x ~17 MB) and `~/rt-lci` (the Linux build). WSL had
  no `lci-slots` dir left. No secrets, variables or environments were made.
- WSL worked for all runs. Free commit memory stayed above 17 GB; no waits.
- The `fxtag-rt-*` tags were deleted at the end; to rerun a fixture that reads them (rt-co1-iso, rt-co1, rt-co2-iso), copy it to a new name and run `python findings/rt_pub.py all <new>`, which pushes them again.

## Checked and matching

`--isolate`, both OSes, checkout v4 (lci 6a2dd183 tree):
- `fetch-depth: 3` (count 3, shallow), `fetch-depth: 3` + `fetch-tags: true` (tags `c2,c3,c4,c4a` at the fetched commits,
  lightweight and annotated, not `c1` beyond the depth), `fetch-depth: 0` (all 5 tags, count 4), sparse + `fetch-tags`.
- `filter: blob:none` + `fetch-depth: 0`, `filter: tree:0`, a `filter:` checkout then a plain checkout (promisor keys
  stay on both), `git show HEAD~2:hist.txt` after a filtered depth-0 checkout.
- `sparse-checkout` with `path: p`; sparse, then a junk file and a changed tracked file, then a sparse checkout with
  `clean: false` (junk kept, tracked file reset); sparse `--sparse-index` line; config key names (incl.
  `extensions.worktreeconfig`), skip-worktree counts, status and branch line.
- Submodules (`fx/rt-subtgt` + nested `fx/rt-subtgt2`): `submodules: true` (nested stays `-`), `recursive`, with
  `fetch-depth: 3` (submodule count 3, nested checked out), `fetch-depth: 0` (submodule count 3, full history), with sparse (`lib`, `shal` checked out, nested `-`), with `filter: blob:none`, with
  `path: p/q`, two checkouts (`clean: false`: untracked file inside the submodule and at the top kept, status ` M lib`;
  default clean: top file removed, submodule file kept), a plain then a `recursive` checkout. `update = none` (empty, `-`),
  `shallow = true`, `branch =`, a relative URL without `.git` (top and nested), submodule status lines, files, counts,
  shallow state, status and config key names other than `gc.auto`.
Shared workspace: outcomes and `ref`/`commit` outputs for plain, depth 3, filter + depth 0, sparse with `--no-cone` /
`--sparse-index` lines (rt-co1); `submodules: true` with the submodule initialized gives no gap (the control run of
`findings/rt_shared.sh`, both OSes).

## Ruled out

- `fetch-depth: 0` in an isolated leg fetches the local branches and the source's `origin/*` (a local branch wins over a
  remote one of the same name, so a stale local `main` gives a stale `origin/main`): documented in ADR 0082 (#120). Not
  tested further.
- Shared workspace: `path:` other than the root (`unsupported:checkout-path`), history/tags/sparse/filter of the user's
  clone (notes), uninitialized submodules in a plain clone: ADR 0040.
- The isolated workspace folder is named after the local clone folder, not the repository (`internal/executor/fresh.go`
  `wsName`): design; `path: ../<repo>/x` forms were not tested.
- `--stdin` as a cone sparse line: not run (git would read patterns from stdin; what stdin the action gives git was not
  checked).
- The missing-object count (`git rev-list --objects --missing=print HEAD`: GitHub `2` for `filter: blob:none` +
  `fetch-depth: 0` and for a cone sparse checkout, `8` for non-cone `/ci/*`; lci `0`): the shim fetches every object on
  purpose (`fresh.go` comment "the local fetch takes all objects, but git config shows the partial clone as on GitHub",
  #147 fix), and GitHub fetches a missing blob lazily (`git show HEAD~2:hist.txt` works on both). Intended, not filed.
