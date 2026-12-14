# RF findings: Windows leg parity on current main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Source main is
138b83f2.

Method:
- Area: the form of path values in contexts and env on Windows legs, env var name case, PATHEXT and command
  lookup, the pwsh/powershell prelude and epilogue, script and file-command encodings, cmd `%`/`!`, Git bash
  path forms, `working-directory` forms, long working directories, RUNNER_TEMP between steps and jobs,
  TEMP/TMP/USERPROFILE shapes, console code pages.
- Markers print only the form of a path (drive letter case, `/` or `\`, trailing separator, `~N` short name,
  `.`/`..` segments, exists), or a relation between two values (`same`, `case`, `diff`), never host data.
- Driver: `findings/rf_run.sh` (publish, lci Windows, lci WSL, one run at a time, then GitHub, compare).
  `difftest.json` has `--parallel 1`.

## 1. (Windows) Shell program lookup takes PATHEXT order (`tool.exe` before `tool.cmd`); the runner's WhichUtil takes the first file of the directory listing (`tool.cmd`)

- OS: Windows. lci abdb238b (= 6a2dd183); same code in 138b83f2 and in 5b2d0a9 (`findInPath`), so not a regression.
- The runner's `WhichUtil.Which` (src/Runner.Sdk/Util/WhichUtil.cs) lists each PATH directory with
  `Directory.EnumerateFiles(dir, "<name>.*")` and returns the first file whose extension is in PATHEXT. NTFS lists
  names in sorted order, so `tool.bat` and `tool.cmd` come before `tool.com` and `tool.exe`. lci tries the PATHEXT
  extensions in PATHEXT order for each directory (`.COM;.EXE;.BAT;.CMD`), so it takes `tool.com` / `tool.exe`.
- Tested: a custom shell (`shell: tool {0}`) and the default `pwsh` found on a GITHUB_PATH entry. By source
  reading the same holds for `bash` and `sh` on a GITHUB_PATH entry (`jobPathShell`, `internal/executor/local.go:590`,
  calls `findInPath` per entry; ADR 0009, #254) and for other names looked up on PATH (`python`).
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49235387526):
  - job `tool` (https://github.com/sankalphs/lci-difftest/actions/runs/49235387526/job/151468901993): a GITHUB_PATH
    directory holds `rftool.cmd` and `rftool.exe` (a copy of cmd.exe). The runner runs
    `D:\a\...\sbin\rftool.CMD /D /C echo DIFF::tool_picked=exe& rem {0}`: `tool_picked=cmd`.
  - job `pwsh` (https://github.com/sankalphs/lci-difftest/actions/runs/49235387526/job/151468901640): a GITHUB_PATH
    directory holds `pwsh.cmd` and `pwsh.exe`. The default-shell step runs `D:\a\_temp\pb\pwsh.CMD -command ". '{0}'"`:
    `pwsh_picked=cmd`.
- Actual (lci): `tool_picked=exe` (lci runs `rftool.exe`). In job `pwsh` lci runs `pwsh.exe` (the cmd.exe copy;
  `lci logs pathext.yml/pwsh --step 3` shows the cmd banner), so no `pwsh_picked` marker. On both sides the step
  body does not run in real pwsh; the difference is which program runs.
- Earlier wide fixture `rf-shells` (job `lookup`, run https://github.com/sankalphs/lci-difftest/actions/runs/49234706184):
  same with `rfsh.cmd` + `rfsh.com` (GitHub `cmd`, lci `com`).
- Minimal fixture: `rf-min-pathext`. Repro (cmd): `git clone -b fx/rf-min-pathext
  https://github.com/sankalphs/lci-difftest %TEMP%\pe && cd /d %TEMP%\pe && lci run --json --no-cache --parallel 1`,
  then `lci logs` for the markers.
- Minimal workflow:

```yaml
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - shell: cmd
        run: |
          copy /y "%ComSpec%" "%GITHUB_WORKSPACE%\sbin\rftool.exe" >nul
          echo %GITHUB_WORKSPACE%\sbin>>"%GITHUB_PATH%"
      # sbin\rftool.cmd is committed: @echo DIFF::tool_picked=cmd
      - shell: rftool /D /C echo DIFF::tool_picked=exe& rem {0}
        run: echo x      # GitHub: tool_picked=cmd; lci: tool_picked=exe
```

- Likely cause: `internal/executor/local.go:728` `findInPath` (the `cands` loop tries the extensions in PATHEXT
  order per directory; the runner takes the directory listing order and checks each file against PATHEXT).
- Severity: medium (another program than on GitHub runs the step when a PATH directory has two launchers of one
  name, as `tool.cmd` shims beside a real `tool.exe`).
- Duplicates: none found (searched "WhichUtil", "PATHEXT order", "pwsh.cmd", "lookup order extension"). Related
  closed #231, #254, #568, #330 (other lookup rules). Close match: Sathvikar01/lci#500 (FindInPath and PATHEXT;
  about explicit paths and .bat/.cmd start, not the order).


## 2. (Windows) An 8.3 short name in the start directory or in TEMP stays in `github.workspace` / `RUNNER_TEMP`; pwsh `$PWD` then differs from `GITHUB_WORKSPACE`

- OS: Windows. lci abdb238b (= 6a2dd183) and 138b83f2 (built from source); 5b2d0a9 reads the start directory the
  same way (`os.Getwd()`, no long-name step), so not a regression.
- On GitHub every runner path is in long form (`D:\a\<repo>\<repo>`, `D:\a\_temp`). A Windows user with a long
  or non-ASCII user name often has an 8.3 TEMP (`C:\Users\FIRSTN~1\AppData\Local\Temp`, as GitHub's own
  `RUNNER~1`), and a shell can stand in an 8.3 directory.
- Case A, start directory in 8.3 form (`cd /d` to the `%~sI` form of the clone):
  - `GITHUB_WORKSPACE`, `github.workspace`, `RUNNER_WORKSPACE`, `runner.workspace`, `GITHUB_ACTION_PATH` and
    `github.action_path` keep the `~N` form;
  - the step starts in that 8.3 directory (cmd `%CD%` and bash `cygpath -w "$PWD"` equal `GITHUB_WORKSPACE`), but
    pwsh shows the long form: `(Get-Location).Path -eq $env:GITHUB_WORKSPACE` is False; git
    (`rev-parse --show-toplevel`) and node started from pwsh also give the long form, so
    `path.relative(process.env.GITHUB_WORKSPACE, process.cwd())` is `..\..\<dir>\<clone>` (GitHub: `''`).
- Case B, `TEMP`/`TMP` in 8.3 form: `RUNNER_TEMP`, `runner.temp`, `GITHUB_ENV`, `GITHUB_OUTPUT`, `GITHUB_PATH`,
  `GITHUB_STATE`, `GITHUB_STEP_SUMMARY`, `GITHUB_EVENT_PATH` and the bash `$0` keep the `~N` form, and pwsh's
  `Split-Path $PSCommandPath -Parent` is not equal to `RUNNER_TEMP` (GitHub: equal).
- `LCI_TOOL_CACHE` in 8.3 form gives the same in `RUNNER_TOOL_CACHE` / `runner.tool_cache` (a user setting, low).
- GitHub (minimal fixture, run https://github.com/sankalphs/lci-difftest/actions/runs/49235971337, job
  https://github.com/sankalphs/lci-difftest/actions/runs/49235971337/job/151470768002): `ws_tilde=0`, `rt_tilde=0`,
  `cwd_eq_ws=1`, `gittop_eq_ws=1`, `node_rel=|`. Wide fixture `rf-paths` (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49234692757, job .../job/151466635014): `rel_ws_pwd=same`,
  `script_in_rt=same`, no `tilde=1` in any runner path.
- Actual (lci, both builds): case A `ws_tilde=1`, `cwd_eq_ws=0`, `gittop_eq_ws=0`,
  `node_rel=..\..\rf-scratch\clone_rf-min-short_longname|...`; case B `rt_tilde=1` (rf-paths: `script_in_rt=diff`,
  17 path markers with `tilde=1`). With a long start directory and a long TEMP everything matches.
- Minimal fixture: `rf-min-short`.
- Repro (cmd; any directory with a long name has a short name when 8.3 names are on for the volume):

```bat
git clone -b fx/rf-min-short https://github.com/sankalphs/lci-difftest %TEMP%\rf-scratch\clone_rf-min-short_longname
rem Case A: start lci from the 8.3 form of the clone
for %I in ("%TEMP%\rf-scratch\clone_rf-min-short_longname") do cd /d %~sI
lci run --json --no-cache --parallel 1
rem Case B: long start directory, 8.3 TEMP/TMP
mkdir %TEMP%\rf-scratch\tempdir_longname
cd /d %TEMP%\rf-scratch\clone_rf-min-short_longname
for %I in ("%TEMP%\rf-scratch\tempdir_longname") do set TEMP=%~sI& set TMP=%~sI
lci run --json --no-cache --parallel 1
```

  Then read the markers with `lci logs` (GitHub: `cwd_eq_ws=1`, `ws_tilde=0`, `rt_tilde=0`).
- Minimal workflow:

```yaml
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - run: |
          $ws = $env:GITHUB_WORKSPACE; $here = (Get-Location).Path
          Write-Output "DIFF::cwd_eq_ws=$([int]($here -eq $ws))"          # GitHub 1, lci (8.3 start dir) 0
          Write-Output "DIFF::ws_tilde=$([int]($ws -match '~\d'))"        # GitHub 0, lci 1
          Write-Output "DIFF::rt_tilde=$([int]($env:RUNNER_TEMP -match '~\d'))"  # GitHub 0, lci (8.3 TEMP) 1
```

- Likely cause: `internal/cli/app.go:181` `resolveDir` (only `upperDrive`, no `GetLongPathNameW`), and the
  RUNNER_TEMP base `os.TempDir()` in `internal/executor/tempslot.go:35` / `internal/executor/local.go:134`. ADR
  0030 puts RUNNER_TEMP under the host temp dir, but it does not say that its spelling is kept; GitHub's runner
  paths are always long form.
- Severity: medium for case A (`$PWD`/`process.cwd()` vs `GITHUB_WORKSPACE` comparisons and relative paths
  break); low for case B (form only, paths still resolve).
- Duplicates: none found ("8.3", "short name", "tilde", "RUNNER~1"). Related closed #441 (lower-case drive of the
  start directory; fixed by `upperDrive`).

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| rf-paths | diffs: host/design only (see Ruled out) | diffs: TMPDIR, `_github_home` (design) | run 49234692757; manual variants in out_rf_3.log (finding 2, #441 comment) |
| rf-envcase | `lp_names` only (host, see Ruled out) | MATCH | run 49234698339; 24 Windows markers |
| rf-shells | `rfsh_picked` (finding 1); 3 jobs stopped early on both sides (fixture bugs, redone in rf-shells2) | no jobs | run 49234706184 |
| rf-shells2 | MATCH (37 markers) | no jobs | run 49235380262 |
| rf-min-pathext | diffs (finding 1, confirmed) | no jobs | run 49235387526 |
| rf-min-short | MATCH from a long cwd; diffs with 8.3 cwd / TEMP (finding 2, confirmed) | no jobs | run 49235971337 |
| rf-jobs | `rt_ab` (6a2dd183 only, fixed on 138b83f2 by ADR 0162), `tmp_ab` (design) | no jobs | run 49235978883 |
| rf-casepair | MATCH | MATCH | run 49236123641; published with xu_pub.py |
| rf-casepair-iso | MATCH (`--isolate`) | MATCH | run 49236130702 |

## Comment candidates

- **#441** (checked on main 6a2dd183, and 138b83f2 built from source): the start directory is fixed, but a
  lower-case drive in `TEMP`/`TMP` still gives lower-case runner paths. With `TEMP` and `TMP` set to
  `c:\Users\<you>\AppData\Local\Temp\rf-scratch\tempdir_longname` (lower-case `c:`; directory exists) and
  `lci run --json --no-cache --parallel 1` in a clone of `fx/rf-paths`: `RUNNER_TEMP`, `runner.temp`,
  `GITHUB_ENV`, `GITHUB_OUTPUT`, `GITHUB_PATH`, `GITHUB_STATE`, `GITHUB_STEP_SUMMARY`, `GITHUB_EVENT_PATH`,
  `github.env`, `github.path`, `github.event_path` and the bash `$0` start with `c:`, and pwsh's
  `Split-Path $PSCommandPath -Parent` differs from `RUNNER_TEMP` only in case (`-ceq` False). GitHub (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49234692757, job 151466635014): all upper-case `D:`,
  `-ceq` True. `LCI_TOOL_CACHE` with a lower-case drive does the same for `RUNNER_TOOL_CACHE`. Likely place:
  `os.TempDir()` in `internal/executor/tempslot.go:35` and `local.go:134` gets no `upperDrive`.

## Notes

- Builds: installed Windows lci abdb238b and WSL lci 6a2dd183 for the harness runs; lci 138b83f2 built from source
  in `%TEMP%\rf-scratch` (deleted at the end) for the manual runs (`rf_manual.py --lci`). The diff 6a2dd183..138b83f2
  touches `internal/executor` (RUNNER_TEMP slots, ADR 0162) but not `findInPath` or `resolveDir`.
- Manual runs (`findings/rf_manual.py`; clones in `%TEMP%\rf-scratch`): one clone per fixture, lci started with another cwd spelling
  (lower-case drive, 8.3 form), another `TEMP`/`TMP` spelling (8.3, lower-case drive, trailing `\`, forward
  slashes), another `LCI_TOOL_CACHE` spelling, or with `Path` (not `PATH`) in its env block. Markers are compared to
  the GitHub job markers. Log: `findings/out_rf_3.log`.
- Free commit memory before each lci run: 21.5-24.6 GB. All lci runs one at a time (`--parallel 1`).
- The 138b83f2 build also ran rf-shells, rf-shells2, rf-min-pathext and rf-casepair (Windows legs, manual runs):
  same markers as abdb238b, so no main-only difference in this area.
- Helpers: `findings/rf_run.sh` (driver), `findings/rf_manual.py` (manual variants), `findings/rf_show.py`
  (per-job conclusions and marker counts).
- Not tested: a BOM inside a `shell: powershell` script body; committed paths over 260 characters (the host Git
  has no `core.longpaths`, the harness clone would fail first; #477 covers the `--isolate` slot); the 8.3 cases
  with `--isolate`; `chcp` in one step changing later steps (open #670).
- WSL legs are a control only: most jobs are `windows-latest`, so WSL skips them (os-mismatch).
- 8.3 names are on for C: (GetShortPathNameW gives `RF-SCR~1\CLONE_~1`); `fsutil 8dot3name query` needs admin.

## Checked and matching

- Path forms on a normal start (long cwd, long TEMP): drive letter upper case, only `\`, no trailing separator,
  no `.`/`..`, for `runner.temp`, `runner.tool_cache`, `runner.workspace`, `github.workspace`, `github.event_path`,
  `github.env`, `github.path`, every `GITHUB_*` file path, `RUNNER_*`, `USERPROFILE`, `HOMEDRIVE`, `APPDATA`,
  `LOCALAPPDATA`; file-command files in `RUNNER_TEMP\_runner_file_commands`; script in `RUNNER_TEMP`, `.ps1`;
  cmd `%CD%` and `%~dp0`; bash forms of the same values. Lower-case drive cwd (#441 fixed), trailing `\` or `/` in
  TEMP or LCI_TOOL_CACHE: normalised as on GitHub.
- `github.action_path` / `GITHUB_ACTION_PATH` for `uses: ./.github/actions/ap` and `./.github/actions/ap/` (keeps
  `./` and the mixed separators as GitHub).
- Env name case (Windows): workflow `Wf_Var`, job `WF_VAR`, step `wf_var`/`WF_var`; GITHUB_ENV `mix_a`, `Dup_X` +
  `DUP_X`, `wF_vAR`; step env over GITHUB_ENV in other case: names seen by bash `env`, pwsh `env:` drive, cmd
  `%x%` and `${{ env.X }}` all match (24 markers). Linux: names stay distinct, match.
- GITHUB_ENV `path=<dir>;$env:PATH` (lower case) plus a GITHUB_PATH entry: order, lookup from pwsh/cmd/bash, and
  `${{ contains(env.PATH, ...) }}` match; the variable name is `Path` when lci starts with `Path` (see Ruled out).
- pwsh/powershell prelude and epilogue: `$ErrorActionPreference` Stop, script first/last line, no BOM, CRLF;
  native exit 3 then a cmdlet (pwsh and powershell 5.1) fails with 3; non-terminating error stops; native 5 then
  native 0 passes; `exit 0` wins.
- Encodings: pwsh/powershell `[Console]::OutputEncoding`/`InputEncoding` 65001, `$OutputEncoding`, non-ASCII
  literal read by pwsh (UTF-8) and powershell 5.1 (ANSI), native output read back, cmd `chcp` 65001, cmd file
  bytes, python stdout/preferred encoding, Git bash raw output.
- cmd `%%`, `!` with `/V:OFF`, `set "V=x!y"`, env values with `!` and `%NAME%`, `^^`, expression-inserted `%`,
  delayed expansion after `setlocal EnableDelayedExpansion`.
- GITHUB_OUTPUT/GITHUB_ENV written by cmd (CRLF, trailing blank, heredoc with a trailing blank line), pwsh 7
  (`>>`, `Out-File`, value with a CR), powershell 5.1 (`>>` UTF-16LE with BOM, `Add-Content` ANSI, `Out-File
  utf8` with BOM, UTF-8 BOM + UTF-16 in one file): values, keys and outcomes match.
- `working-directory`: `wd/sub`, `wd/sub/`, `./wd/./sub`, `wd\sub`, `wd//sub`, `WD/Sub` (case kept as written in
  pwsh, cmd and bash), `${{ github.workspace }}/wd/sub`, `wd/sub/../sub`; a working directory longer than 260
  characters (step outcome and cwd length).
- A Git bash GITHUB_PATH entry in `/c/...` form: pwsh and cmd do not find the tool, bash does, a custom shell from
  it fails: same on both.
- RUNNER_TEMP: a file stays between steps of a job and is gone in the next job; `RUNNER_TEMP` path is the same in
  the next job on 138b83f2 (ADR 0162).
- Case-only file name pair in one commit (`Readme.txt`/`README.txt`): shared workspace and `--isolate`, both OSes.

## Ruled out

- `env_TEMP`/`env_TMP` `tilde=1` on GitHub: GitHub's TEMP is the 8.3 profile path (`RUNNER~1`); lci gives a
  per-leg temp dir (ADR 0030). Host data. Also `rel_gettemp_temp` and `tmp_ab` (per-leg TEMP differs between
  jobs; ADR 0030, #429).
- `rt_ab` (RUNNER_TEMP differs between jobs) on 6a2dd183: fixed on 138b83f2 (ADR 0162, #642).
- `bash_tmp_eq_temp` (Git bash `/tmp` != TEMP) and `bash_PWD` `posix` (workspace under the user temp dir shows as
  `/tmp/...`): ADR 0030 documents `/tmp` as the user temp dir; the second is the harness clone location.
- `HOMEPATH` / `bash_HOMEPATH` exists: host data (GitHub's cwd drive is `D:`, the profile is on `C:`).
- `rt_dirs` with `_github_home`: ADR 0139 (per-leg global git config in `RUNNER_TEMP/_github_home`).
- `fcname_*`: file-command file names `set_env_<n>` vs `set_env_<GUID>`: runner implementation detail, the
  directory and prefix match.
- `lp_names` (`PATH` vs `Path` after GITHUB_ENV `path=`): the harness starts lci from Git bash, which gives the
  env block `PATH`; with `Path` in lci's env block the name is `Path` as on GitHub (both builds).
- Linux `lin_TMPDIR` set and `_github_home`: ADR 0030, ADR 0139.

## Cleanup

- Deleted: the 9 Windows harness clones (`%TEMP%\lci-difftest-work\fx_rf-*`, including the over-260-character tree
  of rf-shells; removed with `\\?\` paths, checked gone), the 9 WSL clones (`~/difftest-work/fx_rf-*`, 119 MB), the
  `--isolate` slot of rf-casepair-iso (`%TEMP%\lci-slots\2f7c4a8eb50190f7`), and `%TEMP%\rf-scratch` (132 MB:
  lci 138b83f2 source and build, manual clones, `tempdir_longname`, `toolcache_longname`).
- Not mine, left: `%TEMP%\lci-temp-0.lock` and `lci-temp-1.lock` (0 bytes, dated before this round).
- Left behind: branches `fx/rf-*` (9: rf-paths, rf-envcase, rf-shells, rf-shells2, rf-min-pathext, rf-min-short,
  rf-jobs, rf-casepair, rf-casepair-iso; small), `fixtures/rf-*`, `out/rf-*` reports, lci run directories in the
  lci state dirs, Go build cache entries from the 138b83f2 build. No secrets, variables, environments, tags or
  caches made; no tool downloads.
