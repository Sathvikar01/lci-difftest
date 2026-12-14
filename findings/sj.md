# SJ findings: job and step life cycle on main (timeouts, fail-fast, background processes, exit codes)

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source in
`D:\Coding\lci` is 51 commits later (138b83f2): every claim below about code is from `git show 6a2dd183:<path>`,
and a difference that a later commit fixes is listed under "Notes" as "fixed after the build", not as a finding.

Status: done (4 waves, 13 fixtures; 12 dirs kept). One finding; no comment candidates.

Method: one job chain per OS (`_l` ubuntu, `_w` windows) so each host runs a full chain. Background processes
are `python tools/sjbg.py run <s> - sjbg_<case>` (end by themselves, <= 100 s); a later step checks them by the
exact argument `sjbg_<case>` (Linux `/proc/*/cmdline`, Windows `Win32_Process.CommandLine`). Generators:
`findings/sj_gen.py`, `findings/sj_gen_exit.py`. Driver: `sh findings/sj_run.sh <fixture>...` (publish; per
fixture lci Windows, host leftover check, lci WSL, leftover check; GitHub; compare). Early compare:
`python findings/sj_cmp.py <fixture> windows|linux`. Logs: `findings/out_sj_1.log` (wave 1),
`findings/out_sj_2.log` (wave 2), `findings/out_sj_3.log` (wave 3), `findings/out_sj_4.log` (wave 4).

## 1. (main only) (Windows) A native background process of a Git bash step (`cmd &`, stdout or stderr not redirected) is killed 5 s after its step; GitHub keeps it running

- OS: Windows. lci abdb238b (= main 6a2dd183); HEAD 138b83f2 has the same code. 5b2d0a9 kept the process
  until the leg ended (no `afterExit` there), as GitHub does, so this is a regression of the #74 fix (by source: 4604a094 is not an ancestor of 5b2d0a9; no 5b2d0a9 run of
  this fixture).
- GitHub (sj-min-gbbg, run https://github.com/sankalphs/lci-difftest/actions/runs/49196172748, job `gbbg`): a
  `shell: bash` step runs `python tools/sjbg.py run 60 - sjbg_mplain &` and `sleep 120 &`. The step takes about
  5 s (the runner waits for the output streams). In the next step both processes are alive
  (`gbbg_mplain=1`, `gbbg_sleep=1`).
- Actual (lci): the step also takes about 5 s, but then the native `python` background process is gone
  (`gbbg_mplain=0`); the MSYS `sleep` is alive (`1`). In sj-bg (run 49193316216, job `bg_w`) the same process is
  alive on GitHub in the next step and still after a later step's timeout (`bg_w_alive_gbplain`,
  `bg_w_after_gbplain` 1 vs 0). All other Windows cases match: `Start-Process` (with or without
  `-NoNewWindow`, redirect, hidden), `start /b`, `start ""`, Git bash `nohup ... > file 2>&1 &` (see "Checked and matching").
- Scope (sj-gbvar, run https://github.com/sankalphs/lci-difftest/actions/runs/49199061696; GitHub 1 for all
  eight): lci 0 for `> file &` (stderr still open), `2> file &` (stdout still open), a bash step in a local
  composite action, `node -e ... &` (any native program), `shell: bash {0}`, and `cmd &` followed by `sleep 1` in
  the same step. lci 1 (match) for `> file 2>&1 &` (no output held, so no 5 s wait) and for `shell: sh`
  (`skipGitLauncher` acts only on `bash.exe`: `gitLauncherRoot` checks the base name, so a `sh` step is not
  changed; this fits the cause below).
- Minimal fixture: `sj-min-gbbg`. Repro: `sh findings/sj_run.sh sj-min-gbbg`.
- Minimal workflow:

```yaml
jobs:
  gbbg:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: python tools/sjbg.py run 60 - sjbg_mplain &    # a server started for later steps
      - shell: pwsh
        run: ./tools/alive.ps1 gbbg mplain                 # GitHub: 1, lci: 0
```

- Likely cause: `internal/executor/proc_windows.go` `afterExit` -> `proctree.KillDescendants`
  (`internal/proctree/proctree_windows.go:201`) kills the descendants of the step process by parent process id
  when the output is still open 5 s after the exit (commit 4604a094, ADR 0140). On the runner the step process
  for `shell: bash` is the Git launcher `C:\Program Files\Git\bin\bash.exe`; it starts `usr\bin\bash.exe`, whose
  background child is the server. When that inner bash exits, the server's parent is gone, so the runner's
  `KillProcessTree` (by parent id from the launcher) does not reach it. lci starts `usr\bin\bash.exe` itself
  without the launcher (ADR 0124, `internal/executor/gitbash_windows.go` `skipGitLauncher`), so the server is a
  direct child of the step process and `KillDescendants` kills it. ADR 0140 says "A process whose parent already
  exited has no link ... and lives", and also "A launcher between the step and its shell breaks the link"; the
  missing Git launcher is the opposite case. An MSYS program (`sleep`) is not killed (its Windows parent link
  differs), only native programs (python, node, a server binary). Check: the same lci run of sj-min-gbbg with
  `LCI_GIT_BASH_LAUNCHER=1` in the host environment (the launcher is used) gives `gbbg_mplain=1`, as GitHub.
- Severity: medium. A workflow that starts a test server with `some-server &` in a Git bash step on Windows and
  uses it in later steps fails in lci only (false red).
- Duplicates: none (searched open and closed, also Sathvikar01/lci: `background bash`, `launcher`,
  `KillDescendants`, `afterExit`, `background process`, `bash &`). Closed #237 (5 s output read) and #632 are not
  about killing. Related closed #74
  (start /b), #143 (Git bash without launcher).

## Fixtures

| fixture | windows | linux | GitHub run |
| --- | --- | --- | --- |
| sj-bg | 2 diffs (finding 1) | 2 diffs (ruled out: ADR 0140 group kill) | 49193316216 |
| sj-exit | MATCH (harness lists lci `-1` of `cmd exit /b -1` as missing: harness drops `-1`; the lci log has `exit code -1`) | MATCH | 49193324393 |
| sj-tmo | MATCH | MATCH | 49193331070 |
| sj-tmx (dir not kept; branch `fx/sj-tmx`) | both refuse the file (my `null:` output key, #281 area) | same | 49193336699 |
| sj-tmx2 | MATCH (7 jobs with a bad job `timeout-minutes`: GitHub makes no job and fails the run, lci fails the job) | MATCH (same) | 49196191840 |
| sj-ff (`--parallel 3`: legs must run at once) | MATCH | MATCH | 49193343281 |
| sj-tmc | MATCH | MATCH | 49196185381 |
| sj-conc | both refuse the file (`runner` in a job `concurrency` group) | same | 49196199230 |
| sj-min-gbbg | 1 diff (finding 1) | no Linux jobs | 49196172748 |
| sj-min-tochild | no Windows jobs | 2 diffs (ruled out: ADR 0140 group kill) | 49196178949 |
| sj-wto | MATCH | MATCH | 49197726927 |
| sj-gbvar (scope of finding 1) | 6 diffs (finding 1) | no Linux jobs | 49199061696 |
| sj-conc2 (`--parallel 3`: two runs of one group must overlap) | MATCH | MATCH | 49197734223 |

## Comment candidates

## Notes

- HEAD (138b83f2, after the build) sends Ctrl-Break at a Windows step stop also to the process groups of earlier
  steps (6ca41090, ADR 0163). In sj-bg on GitHub, two Git bash background processes of earlier steps
  (`python ... &` and `nohup python ... > file 2>&1 &`) are still alive after a later `pwsh` step's timeout
  (`bg_w_after_gbplain=1`, `bg_w_after_gbnohup=1`, run 49193316216, job `bg_w`). The build sends only Ctrl-C to
  them and they live (`gbnohup` 1 = 1). A Ctrl-Break that reaches them on HEAD would end them (python has no
  `SIGBREAK` handler). Not testable with the installed build; worth a check in the fix verification of ADR 0163.
- The fail-fast cancel annotation (ADR 0168, fd4bbf3f) is after the build: not tested.

## Checked and matching

GitHub = lci on both hosts unless noted (lci 6a2dd183).

- **Job timeout** (`sj-tmo` jt_*, `timeout-minutes: 1`, long step `sleep 100`): job `cancelled`;
  `if: always()` step sees `job.status=cancelled`, `steps.long.outcome/conclusion=cancelled/cancelled`, a later
  default step `skipped`, `GITHUB_ENV` value from before the timeout kept; `cancelled()` runs, `failure()` and
  `!cancelled()` do not. A composite with `if: always()` after the timeout runs all its inner
  steps (`job.status=cancelled` inside). A node action with a post: post runs, `with: status` re-evaluated to
  `cancelled`, state kept. Job outputs: the value written before the timeout and the one written by an
  `always()` step after it are both set; dependants: `if: always()` runs (`needs.X.result=cancelled`), default,
  `failure()` and `cancelled()` dependants are skipped.
- **Step timeout** (`sj-tmo` st_*): with `continue-on-error: true` `success/failure/success`, the output written
  before the timeout is set, `failure()` does not run; without it the job is `failure`, `failure()` runs,
  `cancelled()` does not, post sees `failure`, job output from the timed-out step kept. `timeout-minutes:
  ${{ fromJSON('1') }}` works. Job `timeout-minutes: 0.05` + step `0.9`: no limit (an 8 s step passes).
- **Timeout values** (`sj-tmx2`): step `timeout-minutes` from `fromJSON` of null, true, false, -1, 0, 0.5, "1",
  "x", {}, [], 1e-9, 1.9: every step runs and passes (errors for null/bool/string/object/array on GitHub:
  "An error occurred when attempting to determine the step timeout"). Called workflow `timeout-minutes:
  ${{ inputs.t || inputs.n }}` with string '1'/'x', number 0.5/-2/1: all pass. Job `timeout-minutes` from needs
  outputs: -1, 0, 0.5, 1e-9, 1.9 run; null/true/false/"1"/"x"/{}/[] fail (GitHub: no job, run failed).
- **Composite and node action steps with `timeout-minutes: 1`** (`sj-tmc`): composite step
  `success/failure/success` with c-o-e, its output written before the timeout kept, no inner step after the
  sleeping one runs (also not `always()`/`failure()`/`cancelled()` inner steps); node action gets SIGINT
  (Ctrl-C on Windows) and its handler runs, its post runs with the state.
- **fail-fast** (`sj-ff`, `--parallel 3`): running legs `cancelled` with `job.status/outcome/conclusion =
  cancelled/cancelled/cancelled`, their `cancelled()` step and post (`cancelled`) and `always()` composite run;
  `needs.X.result=failure`, `failure()` dependant runs, `cancelled()` dependant skipped. A failed leg with job
  `continue-on-error` does not cancel the other leg (`needs` = success). fail-fast starts when the failed leg
  ends, not at its failed step (a leg that needs 10 s finishes while the failed leg runs a 45 s `always()` step).
  A leg cancelled by its own job timeout does not start fail-fast (the other leg finishes; `needs` = cancelled).
- **Exit codes and shell defaults** (`sj-exit`, 37 Linux and 34 Windows cases): bash `exit 256/-1/300`, sh
  `exit 256/-1`, self `kill -TERM/-INT/-KILL/-HUP $$` (143/130/137/129), python `sys.exit("text")/300/-2` and self
  SIGTERM, pwsh `exit 2147483648/-1/256/4294967295`, `throw`, native exit code then output (`$LASTEXITCODE` wins),
  `$global:LASTEXITCODE = 9`, `Write-Error`, `Get-Item` missing, `$ErrorActionPreference` (`Stop`),
  `$PSNativeCommandUseErrorActionPreference`; Windows PowerShell `exit 3/-1`, `throw`, native exit; cmd
  `exit /b 3`, `exit 4`, `exit /b -1`, `dir` missing, failing command then `echo` (errorlevel kept); Git bash
  `exit 256/-1`, `kill -TERM $$`, pipefail, `yes | head` (141); default shell `bash -e` without pipefail, sh `-e`,
  `set -e` inside a function used in `if`, custom `bash -e {0}` / `bash {0}`; stderr-only step, closed stdout,
  closed stderr, both closed. Host pwsh 7.6 (Windows) and 7.5 (WSL) vs runner pwsh: same results.
- **Background processes** (`sj-bg`): Linux `&`, `nohup`, `setsid`, signal-ignoring, file writer, stderr-only
  holder: alive in later steps, step waits about 5 s for held output, all gone in the next job (lci kills them at
  leg end, also `setsid`). Windows: `Start-Process` with and without `-NoNewWindow`, redirected, hidden, file
  writer, `start /b`, `start "" /b > file`, `start ""` (new window): gone in the next step on GitHub too; Git bash
  `nohup ... > file 2>&1 &` alive in later steps and after a later pwsh step's timeout; foreground and
  `Start-Process` children of a timed-out pwsh step gone.
- **Step timeout signal handling per shell** (`sj-wto`, step `timeout-minutes: 1`): bash and sh `INT` traps run;
  python gets `KeyboardInterrupt` and its handler runs; cmd goes on with the next batch line after Ctrl-C (on
  both sides); all markers of the fixture match.
- **`concurrency` with `cancel-in-progress` inside one run** (`sj-conc2`, `--parallel 3`): job c2 with the same
  literal group cancels the running c1; c1's `cancelled()` step, node post and `always()` composite run; the
  output c1 wrote before the cancel is kept; a dependant with `if: always()` sees `needs` = cancelled/success.
- Host leftovers: after every lci run, no `sjbg.py` process on Windows and no `sjbg_` process in WSL.

## Ruled out

- (was draft finding 2) Linux: a step timeout kills the step's whole process group; GitHub signals only the step process, so its foreground and background children live until the job's orphan cleanup (sj-min-tochild, run https://github.com/sankalphs/lci-difftest/actions/runs/49196178949: `tochild_tinner`, `tochild_tfg` 1 vs 0; the GitHub job log ends with `Terminate orphan process: pid (2189) (python3)` and `(2190)`; sj-bg `bg_l_after_fg`, `bg_l_after_inner`). Documented design: ADR 0140 Decision "then SIGKILL to the group" (its Context notes that the runner's KillProcessTree off Windows kills only the step process) and ADR 0035 "A timeout stops the process tree". Round H ruled out the same case (findings/h.md, h-steptimeout). Not reported.
- `sj-exit` Windows exit-code list: the harness does not list lci's `-1` (it skips `-1` as "no process"), but
  the lci step log has `Process completed with exit code -1.` as GitHub.
