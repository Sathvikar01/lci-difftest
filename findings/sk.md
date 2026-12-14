# SK: task cache round 2 (ADR 0103): lci reuse across commits vs fresh GitHub runs

Build: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (both = main 6a2dd183; `internal/cli/taskcache.go`,
`internal/runner/taskcache.go` and ADR 0103 are the same at 138b83f2).
Driver: `findings/sk_tool.py` (copy of `si_tool.py`). Additions: `screen <fx> [seq]` / `lscreen <fx> [seq]` (local
commits, no GitHub; Windows / WSL), seq items `+NAME=value` (a host env var for that lci process only) and `@branch`
(check the commit out on another branch). Remote action check: `findings/sk_act.sh`.

State dirs (all private, all deleted at the end): Windows `%TEMP%\sk-state\<fx>-win`, screens
`%TEMP%\sk-state\scr-<fx>`, remote action `%TEMP%\sk-state\act`; WSL `/var/tmp/sk-state/<fx>-linux`,
`/var/tmp/sk-state/scr-<fx>`. Clones: `%TEMP%\sk-work\*`, `/var/tmp/sk-work/*`.

Both findings are in the **task cache** (`.lci.yml` `task_cache`). In each, the `--no-cache` run at c2 equals
GitHub at c2, and the first run at c1 equals GitHub at c1 (or, for host env cases, `--no-cache` without the env var
equals GitHub). Each fixture uses `fail-fast: false`, so GitHub has a result for every leg. On each host, the leg of
the other OS is `skip:os-covered` (lci runs one leg per job when the job has a leg for the host OS).

## 1. task_cache: a script path with `$GITHUB_WORKSPACE`, `${{ github.workspace }}`, `${{ matrix.X }}` or `$VAR` is not a key file; a changed script reuses the pass

- OS: both. lci 6a2dd183.
- ADR 0103 puts "each repository file that a `run` step names as a word" in the key. `scriptWords`
  (`internal/cli/taskcache.go:326`) splits the run text at `$`, `{`, `}` and blanks, and `repoFile`
  (`internal/cli/taskcache.go:518`) drops a word that starts with `/`. So these common forms name no file:
  - `bash "$GITHUB_WORKSPACE/ci/ws1.sh"` (word `GITHUB_WORKSPACE/ci/ws1.sh`, no such file);
  - `bash "${GITHUB_WORKSPACE}/ci/ws3.sh"` (word `/ci/ws3.sh`, dropped);
  - `python "${{ github.workspace }}/ci/ws2.py"` (words `/ci/ws2.py` and `${{ github.workspace }}/ci/ws2.py`);
  - `bash ci/${{ matrix.n }}.sh` (words `ci/`, `matrix.n`, `.sh`);
  - `bash "$SK_S"` with job `env: SK_S: ci/e1.sh`.
  The script is not in the key, and no guard turns the job off. A changed script reuses the pass of c1.
- Why this is not the documented "file that a script reads and that ... no `run` step names as a word"
  (ADR 0103 "The contract"): the run step runs the script itself. The workflow names it completely; the path only
  has the workspace root in front, or a matrix value that lci already knows (ADR 0103 expands `${{ matrix.NAME }}` in
  a working directory, `stepDirs`, but not in a run word). `$GITHUB_WORKSPACE/...` and `${{ github.workspace }}/...` are
  the usual way to run a repository script from another directory. The env-var form (`bash "$SK_S"`) is the weakest
  case: the file name is in the workflow, but only through a variable; keep it or drop it.
- Fixture `sk-task` (branch `fx/sk-task`): c1 fbc4f62a155192e05df1ad557ea829165dcca57a, c2
  7f37e54a1e45befba2bcd8302f61bb80345e959f. c2 changes only `ci/ws1.sh`, `ci/ws2.py`, `ci/ws3.sh`, `ci/m1.sh`,
  `ci/e1.sh`, `ci/p.sh` (print `v2`, `exit 3`) and `.nvmrc`. The workflow file and `.lci.yml` do not change. Each job
  is declared with `inputs: [src/a.txt]` (unchanged).
- GitHub c2 (run https://github.com/sankalphs/lci-difftest/actions/runs/49195288285, `failure`): every leg fails with
  `DIFF::<name>=v2` and exit 3: `wsenv` ubuntu 151339684839 / windows 151339684891, `wsexpr` ubuntu 151339684748 /
  windows 151339684828, `wsbrace` ubuntu 151339684732 / windows 151339684742, `mxword` ubuntu 151339684764 / windows
  151339684782, `envword` ubuntu 151339684498 / windows 151339684756. GitHub c1 (run 49195238881): all `success`,
  `DIFF::<name>=v1`.
- Actual (lci, run 3 at c2, Windows and WSL): `wsenv`, `wsexpr`, `wsbrace`, `mxword`, `envword` are `success`,
  `success:cached`, warning `task cache: ci.yml/wsenv: hit: reused the pass of run 20261214T020017Z-8c21 (2 input files
  unchanged)` (WSL: run 20261214T020042Z-b225). Control `plainword` (`bash ci/p.sh`) misses with
  `miss: 1 input file(s) changed: ci/p.sh` and fails, as on GitHub. Run 4 (`--no-cache`) at c2: all five fail with
  `v2`, as on GitHub.
- Repro: clone `fx/sk-task`, check out c1 (fbc4f62a15) on branch `fx/sk-task`; `lci run --json --parallel 1`
  (stores the passes); check out c2 (7f37e54a1e); `lci run --json --parallel 1` -> the five jobs are
  `success:cached`; `lci run --json --parallel 1 --no-cache` -> they fail. Or
  `python findings/sk_tool.py win sk-task "c1,c2,c2:--no-cache"` / `linux sk-task ...`.
- Minimal workflow:

```yaml
# .lci.yml
task_cache:
  - job: ci.yml/wsenv
    inputs: [src/a.txt]
# .github/workflows/ci.yml
jobs:
  wsenv:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: cat src/a.txt
      - run: bash "$GITHUB_WORKSPACE/ci/ws1.sh"   # c1: exit 0; c2: exit 3
```

  The same with `python "${{ github.workspace }}/ci/ws2.py"`, `bash "${GITHUB_WORKSPACE}/ci/ws3.sh"`, or a matrix
  `n: [m1]` and `bash ci/${{ matrix.n }}.sh`.
- Likely cause: `internal/cli/taskcache.go:238` (`runInputs`) and `scriptWords` (`:326`): a word that starts with
  `$GITHUB_WORKSPACE/`, `${GITHUB_WORKSPACE}/` or `${{ github.workspace }}/` could be read relative to the root, and a
  `${{ matrix.NAME }}` in a word could expand to each matrix value, as `stepDirs` does for working directories. A word
  that holds any other expression or variable and names a path (`ci/${{ ... }}`, `"$VAR"`) could turn the job off.
- Severity: medium (false green; `lci push` posts green for a commit that fails on GitHub).
- Duplicates: none (sankalphs/lci and Sathvikar01/lci searched). Related: closed #563 (`cd sub && bash ./check.sh`),
  open #664 (script in `defaults.run.shell`), Sathvikar01/lci#818, Sathvikar01/lci#819, Sathvikar01/lci#848,
  Sathvikar01/lci#875 (other word forms, all closed).

## 2. task_cache: a custom `shell:` (step or defaults) is not scanned for `$GITHUB_SHA` or host env vars; the job replays the old SHA (false red) or an old pass

- OS: Linux (WSL). The jobs are ubuntu-only: on Windows, GitHub and lci both put a backslash path for `{0}` into
  `bash -c "... bash {0}"` and bash drops the backslashes (see Notes).
- ADR 0103 turns the task cache off when "a script reads `$GITHUB_SHA`, `$GITHUB_EVENT_PATH`, ...", and keys "each
  variable that a `run` script reads". The checks read only `run:`:
  - the guard `taskEnvRE` (`internal/runner/taskcache.go:140`) and `taskCmdRE` (`:143`) scan `s.Run` only; the
    `shell:` of the step and `defaults.run.shell` of the job or workflow are scanned only by `taskExprRE` (`${{ }}`
    names, `:111`, `:130`);
  - the env key `runEnvRE` (`internal/cli/taskcache.go:231`) scans `s.Run` only.
  A custom shell is a command line that the runner runs for the step, with the step's env. On GitHub it reads
  `$GITHUB_SHA` and host vars as the run script does.
- Fixture `sk-task2` (branch `fx/sk-task2`): c1 531a42d2fc43c81eb3c06533041a41c4fa46612b, c2
  166eb038fc99125af60999ffc701e281eae0d692 (c2 changes only `README.md`).
  - `shsha` (declared): step `id: x`, `shell: bash -c "echo s=$GITHUB_SHA >> $GITHUB_OUTPUT; bash {0}"`, job output
    `s: ${{ steps.x.outputs.s }}`. `shsha_check` (not declared) needs it and runs
    `test "${{ needs.shsha.outputs.s }}" = "${{ github.sha }}"`.
  - `dshsha` / `dshsha_check`: the same shell as job `defaults.run.shell`.
  - `runsha` / `runsha_check` (control): `run: echo "s=$GITHUB_SHA" >> "$GITHUB_OUTPUT"`.
  - `shenv` (declared): `shell: bash -c "[ x$SK_HOST_OK = x1 ] && bash {0}"`.
- GitHub c2 (run https://github.com/sankalphs/lci-difftest/actions/runs/49195474114): `shsha_check` 151340317517 and
  `dshsha_check` 151340308275 `success`, `DIFF::shsha_is_head=true`, `DIFF::dshsha_is_head=true`; `shenv`
  151340272517 `failure` (SK_HOST_OK is unset on GitHub). GitHub c1 (run 49195414923): the same (`shenv` 151340091756
  `failure`).
- Actual (lci WSL, state `/var/tmp/sk-state/sk-task2-linux`):
  - run 1 at c1 with host `SK_HOST_OK=1`: all pass (stored).
  - run 2 at c2 without `SK_HOST_OK`: `shsha`, `dshsha`, `shenv` are `success:cached`
    (`task cache: ci.yml/shsha: hit: reused the pass of run 20261214T020213Z-ecd5 (2 input files unchanged)`).
    `shsha_check` and `dshsha_check` get the c1 SHA, print `*_is_head=false` and fail (false red). `shenv` passes
    (false green: GitHub and `--no-cache` fail). Control `runsha` is `off: step 2 reads $GITHUB_SHA, which changes with
    each commit` and `runsha_check` passes.
  - run 3 at c2 `--no-cache`: `*_check` pass, `shenv` fails, as on GitHub.
  - `taskCmdRE` side (WSL screen only, fixture `sk-off2`, no GitHub run): a declared job with
    `shell: bash -c "git rev-parse HEAD; bash {0}"` is not turned off (`run: git ...` would be `off: step N runs git`);
    at a README-only c2 it is `success:cached` (`hit: reused the pass of run 20261214T020755Z-efd0`).
- Repro: clone `fx/sk-task2`, check out c1 (531a42d2fc) on branch `fx/sk-task2`;
  `SK_HOST_OK=1 lci run --json --parallel 1`; check out c2 (166eb038fc); `lci run --json --parallel 1` ->
  `shsha_check`, `dshsha_check` fail, `shenv` `success:cached`; `lci run --json --parallel 1 --no-cache` -> as GitHub.
  Or `python findings/sk_tool.py linux sk-task2 "c1:+SK_HOST_OK=1,c2,c2:--no-cache"`.
- Minimal workflow:

```yaml
# .lci.yml: task_cache: [{job: ci.yml/shsha, inputs: [src/a.txt]}]
jobs:
  shsha:
    runs-on: ubuntu-latest
    outputs:
      s: ${{ steps.x.outputs.s }}
    steps:
      - uses: actions/checkout@v4
      - run: cat src/a.txt
      - id: x
        shell: bash -c "echo s=$GITHUB_SHA >> $GITHUB_OUTPUT; bash {0}"
        run: echo stamped
  shsha_check:
    needs: shsha
    runs-on: ubuntu-latest
    steps:
      - run: test "${{ needs.shsha.outputs.s }}" = "${{ github.sha }}"
```

- Likely cause: `internal/runner/taskcache.go:140-145` (scan `s.Shell`, `j.Defaults.Shell` and `w.Defaults.Shell`
  with `taskEnvRE` and `taskCmdRE` too) and `internal/cli/taskcache.go:231` (scan the effective shell with
  `runEnvRE`). Open #664 is the key-file side of the same field (a script named in `defaults.run.shell`).
- Severity: low (custom shells that read the commit or host env are rare; the stale output crosses commits).
- Duplicates: none. Related: open #664, closed #191 (commit read through `toJSON(github)` / checkout output).

## Fixtures

| Fixture | Branch | c1 / c2 | GitHub runs c1 / c2 | Purpose |
|---|---|---|---|---|
| `fixtures/sk-task` | `fx/sk-task` | fbc4f62a15 / 7f37e54a1e | 49195238881 (ci), 49195239012 (henv) / 49195288285 (ci), 49195288276 (henv) | finding 1; host env forms (comment on #564); controls `plainword`, `nvm`, `gitfile`, `h_dollar` |
| `fixtures/sk-task2` | `fx/sk-task2` | 531a42d2fc / 166eb038fc | 49195414923 / 49195474114 | finding 2 (+ control `runsha`) |
| `fixtures/sk-off` | not published | local screen only (Windows) | - | guards that turn the task cache off; `.lci.yml` vars and branch name |
| `fixtures/sk-off2` | not published | Windows same-commit pair (`findings/sk_outside.py`), WSL screen | - | file outside the repository; exact setup-node version; `git` in a custom shell |
| `fixtures/sk-act` | `fx/sk-act` (action), `fx/sk-actuse` | action A1 664b6393 -> A2 131549c1; fixture 199415e4 | 49195547122 (after the move) | remote action ref moved (`findings/sk_act.sh`) |

Each fixture has `c1/` (full tree) and `c2/` (overlay). Logs: `findings/out_sk_1.log` (sk-task: screen, Windows and
WSL runs vs GitHub), `findings/out_sk_2.log` (sk-task2: Windows screen, WSL screen and WSL runs vs GitHub),
`findings/out_sk_3.log` (sk-off screen), `findings/out_sk_4.log` (sk-act). In the logs, legs `skip:os-covered` are
left out.

sk-task sequence on both hosts: `c1:+SK_HOST_OK=1, c1, c2:+SK_HOST_OK=1, c2:+SK_HOST_OK=1:--no-cache, c1:--no-cache`.

## Comment candidates

- **#564** (checked on main 6a2dd183): more shell forms read a host env var and are not in the task key (`runEnvRE`,
  `internal/cli/taskcache.go:215`, needs a `$`, `%` or `env:`): bash `${#NAME}`, `$((NAME))` (arithmetic without `$`)
  and `[[ -v NAME ]]`, and cmd `if defined NAME`. Repro (`fixtures/sk-task`, workflow `henv.yml`, each job
  declared with `inputs: [src/a.txt]` and passing only when `SK_HOST_OK` is set): run 1 at c1 fbc4f62a15 with host
  `SK_HOST_OK=1` passes and stores; run 2 at the same commit without the var: `h_len`, `h_arith`, `h_v` (Windows and
  WSL) and `h_defined` (Windows) are `success:cached` (`hit: reused the pass of run ... (2 input files unchanged)`);
  `lci run --no-cache` without the var fails them, as GitHub does (run 49195239012: `h_len` 151339521735 /
  151339521412, `h_arith` 151339521782 / 151339521831, `h_v` 151339521651 / 151339521710, `h_defined` 151339521759,
  all `failure`). Control `h_dollar` (`test -n "$SK_HOST_OK"`) misses with `changed: env SK_HOST_OK` and fails. Same
  as #564's ruled-out pair: `printenv NAME` and pwsh `[Environment]::GetEnvironmentVariable('NAME')` also hit (programs
  that read the env by themselves, ADR 0103 contract).

## Notes

- Windows host, finding 2 fixture: the ubuntu-only jobs with `shell: bash -c "... bash {0}"` fail at c1 when they
  run substituted on Windows: lci gives `{0}` as a backslash path (`%TEMP%\lci-*.sh`), and `bash -c` drops the
  backslashes (`No such file or directory`). GitHub also passes a backslash path on Windows (closed #91), so a
  windows-latest leg would fail the same; that is why the jobs are ubuntu-only. Not a finding.
- `henv.yml/h_getenv` (`runs-on: windows-latest`, `shell: pwsh`) also ran as a substituted leg on WSL and passed with
  the var set. Not looked at (Windows-only job, out of area).
- No downloads: node 18.17.1 and 18.20.4 were already in both tool caches (`nvm` job).

## Checked and matching

Task cache. Rows with a GitHub run are named; the others are local screens (Windows host, or WSL where named) of
ubuntu jobs with no GitHub run (`findings/out_sk_3.log`, `out_sk_1.log`):

| Case | Result |
|---|---|
| plain script word `bash ci/p.sh` changed (sk-task `plainword`, both OSes, GitHub run) | miss `ci/p.sh`, fails as on GitHub |
| host env read as `$NAME` changed (`h_dollar`, both OSes) | miss `changed: env SK_HOST_OK`, fails as on GitHub |
| setup-node `node-version-file: .nvmrc` (`nvm`), file changed at c2 | `off: ... with toolchains: download it can resolve to a new release` (ADR 0103 line 64); runs and fails as on GitHub |
| file under `.git/` named as a word (`cat .git/HEAD`, `gitfile`) | `off: .git/HEAD exists but git does not track it` |
| local composite action (`uses: ./.github/actions/comp`), local JS action | `off: step 2 uses ./.github/actions/...` |
| reusable workflow call (caller declared) and its called job (`callee.yml/inner` declared) | caller `off: a reusable workflow call or a called job`; callee job not task-keyed |
| `hashFiles(` in a run step; step `if: github.event...`; `git describe` in a run step | `off` with the reason each |
| `working-directory: ${{ github.workspace }}/sub` | `off: step 2 has a working-directory that cannot be resolved` |
| `.lci.yml` `vars:` value changed (`${{ vars.SK_V }}`) | miss (config part and run settings), fails as expected |
| branch name changed at the same commit (`github.ref_name`, `@fx/sk-off-b`) | miss (`no stored pass yet` for the new run settings), fails as expected |
| workflow `env:`, matrix, `strategy`, job `outputs` (code, not run) | whole workflow file is a key part (`taskSpecs`, `fileDigest(w.Path)`) |
| setup-node `node-version: 18.17.1` (exact, in the tool cache), README-only c2 (`sk-off2` `nodex`, Windows pair and WSL screen) | hit; `--no-cache` passes the same |
| `$GITHUB_SHA` / `${{ github.sha }}` in `run:` (`runsha`, WSL, GitHub run) | `off: step 2 reads $GITHUB_SHA`; consumer passes as on GitHub |
| remote action `@fx/sk-act` moved between two runs at one commit (`remote_actions: true`, declared) | task cache `off: step 3 uses sankalphs/lci-difftest@fx/sk-act`; leg cache misses, run 2 resolves A2 and fails; GitHub run 49195547122 (after the move, downloads 131549c1) fails the same |

## Ruled out

- `printenv NAME` and pwsh `[Environment]::GetEnvironmentVariable('NAME')`: programs that read the env by themselves
  (ADR 0103 contract; also ruled out in #564).
- A file outside the repository named as a word (`grep -q o1 ../sk-outside.txt`, `sk-off2` `outside`, Windows,
  `findings/sk_outside.py`): run 1 with the file `o1` passes; the file is changed to `o2` at the same commit; run 2 is
  `success:cached` (`task cache: ci.yml/outside: hit: reused the pass of run 20261214T020748Z-060b (2 input files
  unchanged)`); `--no-cache` fails. `repoFile` drops `../` words. ADR 0103 contract "host state outside the
  repository". Note for the orchestrator: for other named files that the key cannot hold lci turns the job off
  (`.git/HEAD`: `off: .git/HEAD exists but git does not track it`; a symlink that leaves the repository; a checkout
  `path` outside the workspace), but a named `../` file gets a silent hit. Your call whether that is a finding.
- A cd into a variable path (`cd "$GITHUB_WORKSPACE/sub" && bash ./t.sh`): ADR 0103 says a cd target with a variable
  is not followed. Not run.
- Tags or refs read as a directory listing under `.git/` (`ls .git/refs/tags`): not a file word, contract. A file
  under `.git/` turns the job off (Checked).
- A script file (not the run text) that reads `$GITHUB_SHA` or runs `git`: ADR 0103 contract (a wrapper script).
- The tool identity of a setup-* step is the program on the host PATH, not the tool-cache entry that the shim uses;
  with `toolchains: download` only exact `x.y.z` requests are allowed, so the entry is fixed. Host state, not run.
- `LCI_TOOL_CACHE` not in the key: lci's own setting, host state, not run.
