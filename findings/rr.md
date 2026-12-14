# RR: real-world CI, round 5

Area: CI of small open-source projects with real workflows that earlier rounds (RG, SG, UW, UH) did not use,
copied into fixtures with workflows close to upstream, plus one planted-bug variant each. lci builds: Windows
abdb238b, WSL 6a2dd183 (both = main 6a2dd183). Driver: one fixture at a time (publish, win, linux, gh, compare),
`--parallel 1`, home-dir mtime snapshots before and after each local run.

Upstream projects:

| fixture | upstream | commit | license |
|---|---|---|---|
| rr-hatch, rr-hatch-bug | https://github.com/jllorencetti/pytest-deadfixtures (hatch, pipx, `pypa/hatch@install`) | 4639f64b58a6fd7472f62fe0e2f80d2e0686d142 | MIT |
| rr-ktw, rr-ktw-bug | https://github.com/oliver-zehentleitner/keep-the-why (lychee-action, local composite `uses: ./`, python build) | 6350e8cd4f5e61ddc10d985d946936668ab2b7f0 | MIT |
| rr-itoa, rr-itoa-bug | https://github.com/dtolnay/itoa (remote reusable `dtolnay/.github/.../pre_ci.yml@master`, dtolnay/rust-toolchain) | 9339ca99a43c550b5ee36e2afe524d1c90413461 | MIT OR Apache-2.0 |
| rr-aac, rr-aac-bug | https://github.com/mephiles/torntools_extension (setup-bun, oxfmt/oxlint, EndBug/add-and-commit@v11) | e627e6dcb2bce0ef8159234d9eb81f29f339a561 | GPL-3.0 |
| rr-async, rr-async-bug | https://github.com/jsr-core/asyncutil (setup-deno@v1, deno publish --dry-run, npx jsr + tsx) | 7fae845caa82553fb74b4d26c3de3cc9381b1837 | MIT |

Each fixture keeps the upstream license file; each workflow file starts with a comment that lists every change.

## 1. (main only) lci sets GIT_CONFIG_GLOBAL in every step env (per-leg git config, ADR 0139); simple-git actions such as EndBug/add-and-commit refuse it and fail

GitHub runs: minimal fixture 49282803301 (jobs 151629705172 commit windows, 151629705225 commit ubuntu,
151629705199 env windows, 151629704639 env ubuntu; all green); upstream fixture rr-aac
49276221271 (`code-quality-writing.yml`, jobs 151606963202 windows, 151606963655 ubuntu) and rr-aac-bug
49276480501 (jobs 151607849649 ubuntu, 151607850257 windows). Earlier minimal fixture `rr-min-gitcfgenv`
49277465520 shows the same env difference (its commit job uses v9, see Ruled out).

Expected (GitHub): no step env has `GIT_CONFIG_GLOBAL`. `EndBug/add-and-commit@v11` with `push: false` makes the
commit: outcome `success`, output `committed=true`, `git log -1 --format=%s` is the commit message.

Actual (lci main 6a2dd183, Windows and WSL Linux): every step env has `GIT_CONFIG_GLOBAL=<RUNNER_TEMP>/_github_home/.gitconfig`
(marker `git_config_global_set`: GitHub `''`, lci `yes`, on both OSes). add-and-commit uses simple-git, and
simple-git refuses to run git when the env has `GIT_CONFIG_GLOBAL`:

```
::error::Error: Use of "GIT_CONFIG_GLOBAL" is not permitted without enabling allowUnsafeConfigPaths
```

The step fails (outcome `failure`, `committed=false`, HEAD unchanged), so the upstream job
`code-quality-writing.yml` of torntools_extension is a false red on both OSes. Any action that runs git through
simple-git fails the same way (in these runs simple-git refused `GIT_CONFIG_GLOBAL`, `GIT_CONFIG_COUNT` and `GIT_EDITOR`).

Cause: `internal/runner/gitconfig.go:85` (`setGitConfig`, added in d25a68fb "give each leg its own global git
config", the #209 fix, ADR 0139) sets `GIT_CONFIG_GLOBAL` in the step env when the host has a global git config
file (the usual case). 5b2d0a9 does not have d25a68fb (d25a68fb is after it). A/B on the minimal fixture, Windows,
same clone and host env: main 6a2dd183 gives the error above and `git_config_global_set=yes`; a 5b2d0a9 build gives
`aac_outcome=success`, `committed=true`, `head_subject=test commit` and an empty `git_config_global_set`, as
GitHub does. 138b83f2 still has the same line. ADR 0139 says every step process gets `GIT_CONFIG_GLOBAL`; its
Consequences do not name tools that refuse that env name, so this is not a documented gap. A fix must keep the per-leg config of #209
without an env name that simple-git blocks.

Related: #676 (open, a different symptom of the same per-leg config: a step that empties RUNNER_TEMP deletes it).
#209 (closed) is the bug that d25a68fb fixed.

Repro:

```
git clone -b fx/rr-min-gitcfgenv2 https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json
```

Job `commit`: step `Add & Commit (no push)` fails with the error above; markers `aac_outcome=failure`,
`committed=false`. Job `env`: marker `git_config_global_set=yes` (GitHub: empty). Run it from a shell without
`GIT_CONFIG_COUNT` or `GIT_EDITOR` in the env: host env passes into steps (ADR 0032) and simple-git refuses those
names too (an agent shell often sets `GIT_EDITOR`).

Minimal fixture: `rr-min-gitcfgenv2`

Severity: high. add-and-commit is a common action (formatting/auto-fix workflows); the job is a false red on every
host that has a global git config, on Windows and Linux. Regression: 5b2d0a9 passed this step.

## Fixtures

| fixture | GitHub run(s) | windows | linux |
|---|---|---|---|
| rr-hatch | 49272224786 | MATCH (2 Windows legs green) | MATCH (lint + 2 legs green) |
| rr-hatch-bug | 49274865079 | MATCH (both legs red: 6 failing tests, same pytest annotations) | MATCH (lint red: ruff F401; both legs red) |
| rr-ktw | 49274450173, 49274450087 | MATCH (both tests legs red on both sides: upstream test expects `/` paths on Windows) | MATCH (5 jobs green; lychee offline green) |
| rr-ktw-bug | 49275943582, 49275943485 | MATCH | MATCH (lychee red; tests red; dogfood, action-smoke green) |
| rr-aac | 49276221271, 49276220592 | DIFF: add-and-commit red (`GIT_CONFIG_GLOBAL`); testing.yml MATCH | same DIFF; testing.yml MATCH |
| rr-aac-bug | 49276480501, 49276480506 | DIFF: add-and-commit red, GitHub commits the oxfmt fixes; testing.yml MATCH (green: plant not caught) | same |
| rr-min-gitcfgenv | 49277465520 | DIFF: `git_config_global_set` (add-and-commit@v9 stops earlier on empty `GITHUB_ACTOR`, ADR 0085) | same |
| rr-min-gitcfgenv2 | 49282803301 | DIFF: `git_config_global_set`; add-and-commit@v11 red on `GIT_CONFIG_GLOBAL` (5b2d0a9 build: green) | same DIFF |
| rr-async | 49277665903, 49277665882 | MATCH | after a rerun with `NODE_OPTIONS=--network-family-autoselection-attempt-timeout=2000` (WSL network, see Notes): check (Format red on `difftest.json`, both sides), test and test-node MATCH; jsr-publish red only in lci (shared work tree, ADR 0079: `.coverage/` and `coverage.lcov` from the test job) |
| rr-async-bug | 49278325096, 49278324897 | MATCH (test red on both) | same rerun: check, test and test-node MATCH (test and test-node red on both: plant caught); jsr-publish as rr-async |
| rr-itoa | 49278795588 | MATCH (all jobs ubuntu-only: skipped) | MATCH (pre_ci reusable call, test stable + 1.86.0, msrv 1.68, clippy green) |
| rr-itoa-bug | 49280842119 | MATCH (skipped) | MATCH (test legs red; msrv build-only and clippy green; same annotations) |

## Comment candidates

None.

## Notes

- Workflow changes so that no step writes the user home on purpose (same on both sides, listed in each workflow
  header): rr-hatch sets `HATCH_DATA_DIR`, `HATCH_CACHE_DIR`, `PIPX_HOME`, `PIPX_BIN_DIR`, `PIP_CACHE_DIR` and
  `UV_CACHE_DIR` under `runner.temp`; rr-itoa sets `CARGO_HOME`, `RUSTUP_HOME` and `HOME` under `runner.temp`;
  rr-async sets `DENO_DIR` and `npm_config_cache`; rr-aac sets `BUN_INSTALL_CACHE_DIR`. Jobs that need secrets
  or publish were dropped (codecov, push of add-and-commit: `push: false`).
- Home writes, Windows (`%USERPROFILE%`, `%LOCALAPPDATA%`): none in any run (mtime snapshots before and after each
  lci run).
- Home writes, WSL (`~`), all also made by the GitHub runner in its own home, so not findings:
  - rr-hatch: `~/.local/share/pyapp` (170 MB, the hatch binary that pypa/hatch@install unpacks), `~/.cache/pyapp`
    (12 KB), `~/.local/share/man` (pipx man pages; `PIPX_MAN_DIR` was not redirected).
  - rr-aac: `~/.bun/install/cache` (7 MB; bun writes it although `BUN_INSTALL_CACHE_DIR` is set).
  - Tool cache: `~/.cache/lci/toolcache/.hatch` (3.9 MB): pypa/hatch@install writes into `RUNNER_TOOL_CACHE`, as
    on GitHub; the lci tool cache is shared and kept (ADR 0073, 0144).
  - Deleted at the end: `~/.local/share/pyapp`, `~/.cache/pyapp`, the empty `~/.local/share/man` and `~/.bun`
    (birth times in my run windows), the private bun `~/rr-bun` (103 MB) and `~/difftest-work/fx_rr-*` (1.8 GB).
    `~/.profile` and `~/.bashrc` unchanged.
- Tool cache growth (shared; the figures include other children): Windows `%LOCALAPPDATA%\lci\toolcache`
  2,934,623,224 to 3,042,527,200 bytes (+108 MB; `deno/1.46.3`, 103 MB, is from rr-async); WSL
  `~/.cache/lci/toolcache` 1033 to 1176 MB (+143 MB; `deno` 137 MB from rr-async, `.hatch` 4 MB from rr-hatch). Left
  in place: the tool cache is shared and kept (ADR 0073, 0144).
- The 5b2d0a9 A/B build (`go build` in `%TEMP%`) used the shared Go build cache in `%LOCALAPPDATA%\go-build`;
  growth not measured. The build, its source and its `LCI_STATE_DIR` were deleted.
- Host env passes into steps (ADR 0032). The driver exports `GIT_CONFIG_COUNT` (difftest rule) and this agent shell
  sets `GIT_EDITOR`; simple-git (EndBug/add-and-commit) refuses both. The rr-aac and rr-min-gitcfgenv* legs ran
  without them on WSL and without `GIT_CONFIG_*` on Windows. On Windows the harness legs still had `GIT_EDITOR`; the
  error there names `GIT_CONFIG_GLOBAL` first, and an A/B without `GIT_EDITOR` (see the finding) gives the same
  result.
- setup-bun on WSL: the shim uses the host bun only (ADR 0069) and WSL has none; the rr-aac legs ran with a private
  bun 1.4.5 in `~/rr-bun` first on PATH (not in `~/.local/bin`), deleted at the end.
- WSL network: IPv6 has no route and IPv4 connects are slow, so node's happy-eyeballs fetch (250 ms per attempt)
  times out (`TypeError: fetch failed`, `ETIMEDOUT` for `https://deno.com/versions.json`; curl works). setup-deno
  failed in all 3 Linux jobs of rr-async*. The rr-async* Linux legs were rerun with
  `NODE_OPTIONS=--network-family-autoselection-attempt-timeout=2000`; then setup-deno and `npx jsr` work. (A rerun
  with `--no-network-family-autoselection` made `npx jsr` time out on release-assets.githubusercontent.com:
  that option drops the IPv4 fallback; not used for the results.)
- Plant not caught: the rr-aac-bug plant in `device.ts` (regex replaced with `"NT"`) is not caught by the upstream
  tests (GitHub testing.yml green); the `browser.ts` format plant is caught by oxfmt (GitHub commits the fix).
- The Windows host has no `7z`, so pypa/hatch@install (it unpacks a `.zip`) runs only on non-Windows legs in
  rr-hatch; Windows uses `pip install hatch`.
- rr-ktw: the Windows tests legs are red on GitHub and in lci (an upstream test expects `/` paths).
- rr-async: the Format step of the check job is red on both sides on the fixture's own `difftest.json`.
- The first fixture name `rr-deadfix` was published without `.lci.yml` (`remote_actions: true`, ADR 0093) and
  renamed to `rr-hatch`; its branch `fx/rr-deadfix` was deleted.

## Checked and matching

- pypa/hatch@install, `pipx install hatch`, hatch envs and coverage, setup-python cache outputs (rr-hatch).
- lycheeverse/lychee-action@v2 offline link check, local composite action `uses: ./` twice with
  `continue-on-error`, `python -m build` (rr-ktw).
- Remote reusable workflow `dtolnay/.github/.github/workflows/pre_ci.yml@master`, dtolnay/rust-toolchain with a
  matrix toolchain, MSRV 1.68, clippy, `RUSTFLAGS` and the `cachekey` output (rr-itoa).
- setup-bun@v2 with a host bun, `bun install`, oxfmt, oxlint, `tsc`, `bun test` (rr-aac testing.yml).
- denoland/setup-deno@v1 outputs (`deno-version`, `release-channel`, `is-canary`), `deno fmt --check`, `deno
  lint`, `deno check`, `deno test --coverage`, lcov summary (rr-async, after the WSL network fix);
  setup-node 22 with npm cache under `runner.temp`, `npx jsr` + tsx (rr-async test-node.yml).
- Annotations of all fixtures match after normalization (timings, addresses), except the rows below.

## Ruled out

- GitHub-only warning "Node.js 20 is deprecated. The following actions target Node.js 20 ...": known, the runner
  notice of #62; the missing annotation was already reported on #99 by an earlier round.
- lci-only "Process completed with exit code N" annotation lines: a gap of the compare helper data, not lci.
- add-and-commit@v9 in rr-min-gitcfgenv fails on an empty `GITHUB_ACTOR`: without `--hosted` lci stays offline and
  the actor is empty (ADR 0085).
- add-and-commit warning "No github_token has been detected": lci gives no automatic token (ADR 0034).
- setup-python post warning "Cache folder path is retrieved for pip but doesn't exist on disk" (GitHub only): the
  GitHub VM has no pip cache dir; the host has one.
- jsr-publish (`deno publish --dry-run`) red only in lci on `.coverage/` from the test job: `lci run` uses the
  shared work tree by default (ADR 0079, 0091; `--isolate` gives a fresh tree).
- setup-deno `TypeError: fetch failed` on WSL: host network (see Notes).
- Harness rows "only in lci" for the reusable-workflow caller job `pre_ci` and for needs-skipped matrix jobs with
  an unexpanded name: the GitHub job list has no such rows (harness mapping).
