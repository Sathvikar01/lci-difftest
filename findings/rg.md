# RG: real-world CI, round 4 (lci main 6a2dd183: Windows abdb238b, WSL 6a2dd183)

Area: CI of small upstream projects copied into fixtures (Python tox/nox, local reusable workflows, a node action
self-test with `uses: ./`, tj-actions/changed-files, shell projects with bats/shellcheck, npm workspaces with
setup-node cache), green and red (planted bug) variants. Driver: `python findings/rg_tool.py run <fx>` (copy of
sg_tool.py: Windows then WSL in sequence, shared lci tool cache, git http.postBuffer=1 MiB, waits for 1500 MB free
commit memory). `findings/rg_envstep.py` inserts a first step that moves tool/package caches (npm, pip, virtualenv
app-data, XDG, uv, pre-commit, GIT_CONFIG_GLOBAL, Linux HOME, Windows APPDATA/LOCALAPPDATA) under `runner.temp`.
`findings/rg_home.py stamp|check` is the home-write check.

Upstream projects:

| fixture | upstream | commit | license |
|---|---|---|---|
| rg-pluggy2 | https://github.com/pytest-dev/pluggy | 7e2c0657f372c4e721e92fdeeb7a70be97fe5dd9 | MIT |
| rg-installer | https://github.com/pypa/installer | d8b9c446604811a3e3e3b2eec6d0223f51cd867a | MIT |
| rg-zipp | https://github.com/jaraco/zipp | dc7de0b7207f8bd4321317c8900d22f36289f86b | MIT |
| rg-mdl | https://github.com/DavidAnson/markdownlint-cli2-action | 43213749550a578ed5491917c9f25d5f19fcb12d | MIT |
| rg-rbenv2 | https://github.com/rbenv/rbenv | 305403b95d9676f60218904ea7bdd33694ba366e | MIT |
| rg-micromark | https://github.com/micromark/micromark | 84cf0ee41a4ca5763dd0784c209962dbb63b18f7 | MIT |

Each fixture keeps the upstream license file; each workflow file starts with a comment that lists every change.

## 1. setup-python: lci's cached CPython (python-build-standalone) has no stdlib `test` package, so tests that import `test.support` fail; GitHub's Python has it

- OS: both. lci main 6a2dd183 (Windows abdb238b, WSL 6a2dd183); same code on 138b83f2 and on 5b2d0a9 (not a
  regression)
  (`internal/toolcache/python.go:181` still runs `uv python install --install-dir <cache>/python --no-bin`).
- Found in: upstream jaraco/zipp (`tests/test_path.py:11`: `from test.support.os_helper import FakePath, temp_dir`),
  fixture `rg-zipp`. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49237593089: all test legs
  green (3.12/3.13 on ubuntu and windows). lci Windows (3.12 leg) and WSL (3.12 leg): tox `pytest` stops at
  collection, `ModuleNotFoundError: No module named 'test'`, `1 error`; the other legs are cancelled by fail-fast and
  the alls-green `check` job is red (GitHub green).
- The cached interpreters on both hosts have no `Lib/test` (Windows `%LOCALAPPDATA%\lci\toolcache\python\
  cpython-3.12.11-windows-x86_64-none`, `cpython-3.13.7-...`; WSL `~/.cache/lci/toolcache/python/cpython-3.1x.y-linux-
  x86_64-gnu/lib/python3.1x/`): python-build-standalone strips the test suite. actions/python-versions builds (what
  setup-python installs on GitHub) keep it.
- Minimal fixture: `rg-min-stdlibtest` (`.github/workflows/stdlib.yml`):
  ```yaml
  on: push
  jobs:
    mods:
      runs-on: ${{ matrix.os }}
      strategy:
        fail-fast: false
        matrix: {os: [ubuntu-latest, windows-latest], py: ['3.12', '3.13']}
      steps:
        - uses: actions/setup-python@v5
          with: {python-version: '${{ matrix.py }}'}
        - shell: bash
          run: |
            for m in test test.support test.support.os_helper test.test_zipfile _testcapi _testinternalcapi idlelib tkinter turtledemo ensurepip venv lib2to3 sqlite3 ctypes; do
              python -c "import $m" >/dev/null 2>&1 && r=yes || r=no; echo "DIFF::${{ runner.os }}_${{ matrix.py }}_$m=$r"
            done
        - shell: bash
          run: python -c "from test.support.os_helper import FakePath, temp_dir; print('ok')"
  ```
  GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49242175377: all four legs green, every module
  `yes` (except `lib2to3` on 3.13, removed in 3.13). lci (`lci run --json --no-cache --parallel 1`): every leg red
  at `zipp-style import` (`ModuleNotFoundError: No module named 'test'`); probe on Windows (3.12 and 3.13):
  `test`, `test.support`, `test.support.os_helper`, `test.test_zipfile` = `no`, the rest as GitHub; on WSL (3.12 and
  3.13) also `_testcapi=no`, `_testinternalcapi=no`.
  Repro: `git clone -b fx/rg-min-stdlibtest https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --no-cache`.
- Not documented: ADR 0073 says "the python-build-standalone builds have pip and venv"; no ADR names the missing
  test package. ADR 0150 is about site-packages of the base, not stdlib content.
- Duplicate check (2026-12-14, `--state all`, sankalphs/lci and Sathvikar01/lci: "test.support", "test support",
  "regrtest", "stdlib test", titles with stdlib/standalone/uv python): none. Related only: #565 (fast venv .pth).
- Severity: medium. Real projects import `test.support` in their tests (jaraco/zipp and other jaraco/skeleton
  projects, backports of stdlib modules such as `importlib_metadata`/`importlib_resources`/`zipp`); the run is a
  false red, and the only way around it is a different Python.

## Fixtures

| fixture | GitHub run(s) | windows | linux |
|---|---|---|---|
| rg-min-stdlibtest | 49242175377 | finding 1 (`test*` modules `no`, both legs red) | finding 1 (`test*`, `_testcapi`, `_testinternalcapi` `no`, both legs red) |
| rg-mdl (--isolate) | 49237562003, 49237562014, 49237562039, 49237562072 | MATCH (18 Windows legs: 14 `uses: ./` jobs with continue-on-error + `exit 1` checks, npm test-script with ncc build + `git diff --exit-code`, linkinator offline, spellchecker composite, remote markdownlint-cli2-action, tj-actions/changed-files) | MATCH (18 ubuntu legs); `exit_code` [] vs [1] on failing node-action steps is the harness artifact. tj-actions stops at the root commit on both ("Initial commit detected"): see rg-tjcf-* |
| rg-pluggy2 (--isolate) | 49238090273 | all jobs skipped: `check-package` is ubuntu-only, so the Windows test legs are `skip:needs-skipped` (os-mismatch design) | MATCH (baipp remote composite, include-only matrix leg named `test (windows-py313, 3.13, windows-latest, py313)` on both, `if: "! matrix.use_coverage"`, tox `TOX_ENV`; 229 passed per leg on both, coverage TOTAL 99% on both) |
| rg-installer (--isolate) | 49237585133 | MATCH (`runs-on: ${{ matrix.os }}-latest` with `Windows`/`Ubuntu`, folded multi-line concurrency group, setup-python `cache: pip`, nox sessions `test-3.1x`/`doctest-3.1x` with `--error-on-missing-interpreters`; 150 passed, 13 doctests, coverage 100% on both) | MATCH (same counts) |
| rg-zipp (--isolate) | 49237593089 | finding 1: test (3.12, windows-latest) red at collection (`No module named 'test'`), 3.13 leg cancelled by fail-fast; GitHub all green | finding 1: test (3.12, ubuntu-latest) red the same way, 3.13 and 3.16 legs cancelled, `check` (alls-green) red; `collateral (docs)` green on both (local reusable workflow, matrix call, `continue-on-error: ${{ inputs.python == '3.16' }}`, `secrets: inherit`); `3.x` gives 3.14 vs GitHub 3.15 (ADR 0073: a cached match wins) |
| rg-micromark (--isolate) | 49237605021 | MATCH (npm workspaces: 23 packages, `npm install` + `npm test` = tsc build, rollup, prettier/xo/remark format, c8 --100; setup-node `cache: npm` with `cache-dependency-path: package.json`) | MATCH |
| rg-rbenv2 | 49238077282, 49238077313 | MATCH (build red on both: the same 25 of 179 bats tests fail under Git Bash, upstream does not test Windows); `bin_rbenv_link` link vs nolink: host Git core.symlinks=false (harness clone, see Ruled out) | MATCH (build green; shellcheck red on both with the same SC2115 warning in libexec/rbenv-rehash) |
| rg-mdl-bug (README heading `#RG planted bug`) | 49238317329, 49238317364, 49238317278, 49238317297 | MATCH (markdownlint and spellcheck legs red on both) | MATCH |
| rg-rbenv2-bug (`rbenv-version-origin` prints `environment var`) | 49238336018, 49238336020 | MATCH (build red, same failing tests) | MATCH (build red on both) |
| rg-pluggy2-bug (failing test `testing/test_rg_plant.py`) | 49238348595 | all skipped (os-mismatch design, as rg-pluggy2) | MATCH (ubuntu-py312 and ubuntu-py313 red on both) |
| rg-installer-bug (`canonicalize_name` drops `.`) | 49238361381 | lci `Windows 3.12` failure vs GitHub cancelled: fail-fast order (GitHub's Ubuntu 3.12 leg failed first) | MATCH (Ubuntu 3.12 red, 3.13 cancelled on both) |
| rg-zipp-bug (`is_dir` tests `endswith("\\")`) | 49238370517 | 3.12 leg red by finding 1 before the planted bug shows; the rest cancelled | 3.12 red by finding 1, 3.13/3.16 cancelled; GitHub 3.13 ubuntu red first. `check` red on both |
| rg-micromark-bug (`asciiDigit` = `/[1-9]/`) | 49238383515 | MATCH (Windows legs red on both) | MATCH (ubuntu legs red on both) |
| rg-tjcf-ff (u_pub plan `ff`: push of 3 commits on top of an existing branch) | 49239463603 | MATCH: tj-actions/changed-files (SHA 24d32ffd) all/added/deleted/modified, `files: data/**` with `dir_names`, `**/*.md` none, `event.before` not zero, all with backslash paths on Windows as on GitHub | MATCH (same markers with `/`) |
| rg-tjcf-new (u_pub plan `new`: first push of a new branch with 3 commits) | 49239492268 | MATCH (`event.before` all zeros, changed files = last commit only, `data/side.txt`, count 1) | MATCH |
| rg-pfgs-ff (u_pub plan `ff`; dorny/paths-filter v3.0.2 and actions/github-script v7.0.1 pinned by SHA, `github-token: ${{ github.token || 'rg-dummy-not-a-token' }}`) | 49268349774 (earlier 49254804971: ubuntu red on GitHub, `Argument list too long`, see rg-min-bigenv; 49265718737: without the token fallback, lci red, see Ruled out) | MATCH (all markers except the two whole-repo counts `deleted_any_count` 21412 vs 21472 and `md_count` 1544 vs 1545: paths-filter compares with `main` of lci-difftest, which got new commits between the GitHub run and the local clone) | MATCH (same) |
| rg-pfgs-new (u_pub plan `new`, same workflow) | 49268385824 | MATCH (`before` zeros, `payload.commits` 3; same two count differences) | MATCH (same) |
| rg-min-bigenv (step outputs of 100/200/500 KB passed in `env:` to bash and pwsh steps) | 49268284876 | MATCH (all four steps pass, lengths 100000/200000/500000) | MATCH (100 KB passes; 200 KB and 500 KB steps fail at start with E2BIG, outcomes `success,failure,failure,failure` on both) |

## Comment candidates

None.

## Notes

- First publish of rg-rbenv and rg-pluggy (runs 49237551502, 49237551528, 49237571663) had CRLF files: the
  upstream clones were made with the host Git (`core.autocrlf=true` in the system config) and both projects have
  their own `.gitattributes`, so the harness did not add `* text=auto eol=lf`. GitHub rbenv tests failed with
  `env: 'bash\r'`. All rg fixtures were converted to LF and the two were republished as rg-rbenv2 and rg-pluggy2.
  The other fixtures were normalized by the harness `.gitattributes`. Fixture artifact, not lci.
- Old branches fx/rg-pluggy and fx/rg-rbenv (CRLF) stay on GitHub; the fixtures are rg-pluggy2 and rg-rbenv2.
- All runs used the shared lci tool cache (`%LOCALAPPDATA%\lci\toolcache`, WSL `~/.cache/lci/toolcache`) with
  `--parallel 1`. rg_tool.py prints "(private tool cache)" after WSL legs: stale text from sg_tool.py.
- lci commands other than `lci run --json --parallel 1`: `--isolate` (difftest.json of rg-mdl, rg-pluggy2,
  rg-installer, rg-zipp, rg-micromark), `--no-cache` (rg-min-stdlibtest), `lci logs <job> --leg N --step N --tail 0`
  (called reusable job key is `main.yml/test/run`), `GITHUB_TOKEN=rg-dummy-not-a-token lci run --json --no-cache
  --parallel 1 --secret GITHUB_TOKEN` (first rg-pfgs-* check, run in the harness work repo with
  `refs/remotes/origin/fx/<name>` set to `before` (ff) or deleted (new), as harness/u_local.py does; the published
  fixture now has the token fallback in the workflow, so the plain harness run shows the MATCH).
- Home check (stamp 2026-12-14 13:12, `findings/rg_home.py`): `~/.gitconfig` unchanged (sha256 prefix and mtime
  2026-12-07), no new top-level entry under `%USERPROFILE%`, `%USERPROFILE%\.cache` and `AppData\Local|Roaming`.
  Changed: `AppData\Local\npm-cache` (`_logs` 13:38, from a host `npm outdated --global` with cwd = home, not an lci
  step), `AppData\Local\go-build` (no Go in rg fixtures; other children / host builds), `AppData\Local\lci\toolcache`
  (`__pycache__` written into the cached CPython by the stdlib probe; lci's own cache).
  Final check (2026-12-14 16:25) also shows `AppData\Local\pip\cache` (8 http-v2 files and `selfcheck`, dated
  13:16:42-47, 8 s after the Windows rg-rbenv2 run started; the first check with the same stamp did not list them),
  `.local\share\opencode` and `go\pkg\mod\cache\download\github.com\sankalphs\lci`. Not attributed to an rg step
  (rg-rbenv2 has no pip step, and rg_envstep.py sets `PIP_CACHE_DIR` under `runner.temp`); left in place.
- WSL home check (since 2026-12-14 13:00): no `~/.gitconfig`. Changed: `~/.cache/pip/http-v2` (25 files at 13:22:03-05,
  while the Windows rg-mdl leg ran and no WSL rg leg ran), `~/.cache/powershell`, `~/.cache/ubuntu-pro`, `~/work`
  (empty, 13:37). Not attributed to an rg step; left in place. `~/difftest-work/fx_rg-*` (harness work dirs) deleted.
- WSL restarted at 14:14 and again before 16:40 (`uptime -s`, new systemd dirs in `/tmp`). `/tmp` is tmpfs, so the
  WSL lci slots of the rg `--isolate` runs were gone at cleanup; no `lci-slots` dir was left.
- Features not covered this round: EndBug/*, peter-evans/*, hatch. Time went to finding 1 and the multi-commit
  fixtures (tj-actions, paths-filter, github-script).
- rg-pfgs-*: on a push to a non-default branch, dorny/paths-filter compares with the default branch (`main` of
  lci-difftest), so its counts (21334 deleted, 1526 md) reflect the repository, not the fixture. lci gives the same
  numbers because the harness work repo is a full clone with `origin/main`.
- Free commit memory was 17782 MB or more before every leg (rg_tool.py `wait_mem`); no wait was needed.

## Checked and matching

- Local reusable workflow called from a matrix (`uses: ./.github/workflows/test-suite.yml` with `with:` from
  `matrix`, `secrets: inherit`, `continue-on-error` from `inputs`), alls-green style `check` job with
  `needs.*.result` (rg-zipp).
- `uses: ./` node action self-test with 14 continue-on-error jobs and `steps.x.outcome` checks, ncc build +
  `git diff --exit-code`, linkinator offline, composite spellchecker action, remote markdownlint-cli2-action pinned
  by SHA (rg-mdl, rg-mdl-bug).
- tox with `TOX_ENV` from matrix, coverage, include-only matrix leg naming, `if: "! matrix.use_coverage"`,
  hynek/build-and-inspect-python-package composite (rg-pluggy2 on WSL).
- nox sessions with `--error-on-missing-interpreters`, `runs-on: ${{ matrix.os }}-latest` with capitalized labels
  (lci matches labels case-insensitively), folded multi-line `concurrency.group`, setup-python `cache: pip`
  (rg-installer).
- npm workspaces (23 packages), setup-node `cache: npm` with `cache-dependency-path`, `fail-fast: false`
  (rg-micromark).
- bats on Git Bash and Ubuntu (same 25 Windows failures as GitHub), ludeeus/action-shellcheck pinned by SHA
  (rg-rbenv2).
- tj-actions/changed-files pinned by SHA on a new-branch push (`event.before` = zeros) and a fast-forward push of 3
  commits: all/added/deleted/modified lists, `files:` filter with `dir_names`, empty match, backslash paths on
  Windows (rg-tjcf-ff, rg-tjcf-new).
- dorny/paths-filter pinned by SHA (`list-files: shell`, `added:`/`deleted:` filters, `changes` JSON, `_count`) and
  actions/github-script pinned by SHA (`context.payload.before`/`commits`/`ref`/`repo`, `core.setOutput`,
  `core.exportVariable`, `result-encoding: string` return value), with a dummy token (rg-pfgs-ff, rg-pfgs-new).
- Large env values: a 500 KB step output in `env:` passes on Windows (bash and pwsh) and fails at step start on
  Linux over 128 KiB, the same in lci and on GitHub (rg-min-bigenv).

## Ruled out

- Windows legs of ubuntu-only workflows (`skip:os-mismatch`, `skip:needs-skipped`): lci design.
- rg-installer-bug Windows 3.12 `failure` vs GitHub `cancelled`, rg-zipp-bug leg order: fail-fast cancel order
  with `--parallel 1` (which leg fails first).
- `exit_code` [] vs [1] on failing node-action steps: harness artifact.
- `bin_rbenv_link` nolink on Windows: rg-rbenv2 ran without `--isolate`, so the tree is the harness clone made by
  host Git with `core.symlinks=false`. Not an lci checkout result. Upstream does not test Windows.
- `3.x` resolves to 3.14 locally vs 3.15 on GitHub: ADR 0073 (a cached match wins).
- 25 red bats tests on Windows: upstream rbenv does not support Git Bash; same on GitHub.
- rg-zipp-bug: the planted bug does not show locally because finding 1 stops the 3.12 legs first.
- rg-pfgs-*: actions/github-script fails `Input required and not supplied: github-token` without a token: ADR 0034
  (no `GITHUB_TOKEN` by default, lci never makes up a token). `result.missing_secrets` lists
  `{name: GITHUB_TOKEN, jobs: [pf.yml/pf]}` (the #272 fix works for an action input default); `gaps` has no entry.
