# SL findings: Windows host specifics on main 6a2dd183

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Each cause below
was checked in the 6a2dd183 source and is unchanged on origin/main 138b83f2.

Method:
- Area: Windows host specifics after the Windows fixes since 5b2d0a9: shell wrappers (cmd, pwsh, powershell,
  python, bash, sh, custom templates), env var name case, GITHUB_PATH entry forms, file-command encodings, odd
  working-directory names, long paths, the console (code page, size, handles).
- One windows-latest job per theme with many `continue-on-error` case steps; a report step prints
  `steps.<id>.outcome` and values as `DIFF::` markers. Path values go through `tools/norm.py` (temp dir, workspace,
  user dir, script file name and program dirs become tokens). A small ubuntu-latest job is the control.
- Logs: `findings/out_sl_1.log` (sl-wrap, sl-envpath, sl-enc, sl-names), `out_sl_2.log` (sl-console, sl-min-cp,
  sl-min-tempexp, sl-min-trailsp, sl-min-longshell), `out_sl_3.log` (sl-shellpath, sl-min-cpstep).
- Marker view: `python findings/sl_show.py <fixture> <key regex>`. By-hand repros: `sh findings/sl_cppersist.sh`,
  `sh findings/sl_cp2.sh`.

## 1. (main only) (Windows) A `%TEMP%` GITHUB_PATH entry is expanded with lci's own TEMP, not the leg's TEMP: a custom shell or `shell: python` shim in it is not found (false red)

- OS: windows. Severity: medium (false red; the step runs another program or fails "not on PATH").
- Minimal fixture: `sl-min-tempexp`. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49198468938
  (job https://github.com/sankalphs/lci-difftest/actions/runs/49198468938/job/151350054052).

```yaml
steps:
  - shell: pwsh
    run: |
      New-Item -ItemType Directory -Force "$env:TEMP\sltempexp" | Out-Null
      Set-Content -Encoding ascii -Path "$env:TEMP\sltempexp\sltE.cmd" -Value "@echo DIFF::ran_sltE=1"
      '%TEMP%\sltempexp' >> $env:GITHUB_PATH
  - id: e
    continue-on-error: true
    shell: sltE {0}
    run: echo x
  - if: always()
    shell: pwsh
    run: |
      Write-Output "DIFF::outcome=${{ steps.e.outcome }}"
      Remove-Item -Recurse -Force "$env:TEMP\sltempexp"
```

- Steps: `python harness/difftest.py all sl-min-tempexp`.
- Expected (GitHub, windows-latest): `ran_sltE=1`, `outcome=success`. The runner's WhichUtil expands `%TEMP%` in
  each PATH entry with its own environment; the runner's TEMP is the TEMP that the steps get.
- Actual (lci, Windows): `outcome=failure`, no `ran_sltE` (the shell program is not found).
- Same in `sl-envpath` (`shE`) and `sl-shellpath` (`b1`: a `python.cmd` in a `%TEMP%\x` GITHUB_PATH entry runs
  for `shell: python` on GitHub; lci runs the host python).
- Regression: on 5b2d0a9 the steps got the host TEMP, so `%TEMP%\x` was found on both (issue #568 text,
  `uc-pathlook`: "`%TEMP%\x` (found on both)"). Since 93e74b64 (each leg gets its own TEMP and TMP) the step env
  has the leg temp dir, but the lookup still expands with the host env.
- Likely cause: `internal/executor/local.go:487` `host := w.environ()` (the lci process env, without `tempEnv`);
  `ExpandVars(dir, host)` at `local.go:542` (findInPath), `local.go:561` (jobPathShell, bash/sh/pwsh) and
  `local.go:597` (absPathEntries). `Environ()` (`local.go:213`) applies `tempEnv`; the lookup does not.
- Duplicates: none open. Related: #429 (closed, per-leg temp dir), Sathvikar01/lci#843 (closed, expand PATH
  entries), #568 (closed, other entry forms).

## 2. (Windows) A step's `chcp`, or another lci run on the same console that ends, changes the code page of every later step; GitHub gives each step 65001

- OS: windows. Severity: low-medium (later steps decode or print non-ASCII text in the wrong code page; a
  non-ASCII secret in OEM bytes is not masked, the #346 class).
- Minimal fixture: `sl-min-cpstep` (single run) and `findings/sl_cp2.sh` (two runs). GitHub runs:
  sl-min-cpstep https://github.com/sankalphs/lci-difftest/actions/runs/49198812352 (harness: `s3_chcp` GitHub 65001,
  lci 437; `s4_native` GitHub `é€`, lci `�?`; `s5_cp` GitHub `65001_65001`, lci `437_437`), sl-min-cp https://github.com/sankalphs/lci-difftest/actions/runs/49198462194,
  sl-envpath https://github.com/sankalphs/lci-difftest/actions/runs/49197738244 (`cp1` runs `chcp 437`, `cp2` reads
  65001 on GitHub).

```yaml
steps:
  - shell: cmd
    run: for /f "tokens=2 delims=:." %%a in ('chcp') do echo DIFF::s1_chcp=%%a
  - shell: cmd
    run: chcp 437
  - shell: cmd
    run: for /f "tokens=2 delims=:." %%a in ('chcp') do echo DIFF::s3_chcp=%%a
  - shell: pwsh
    run: Write-Output "DIFF::s4_out=$([Console]::OutputEncoding.CodePage)"
```

- Steps: `python harness/difftest.py all sl-min-cpstep`, or by hand `sh findings/sl_cppersist.sh` (same workflow
  in a scratch repo); for the two-run case `sh findings/sl_cp2.sh` from a 437 console.
- Expected (GitHub): `s1_chcp=65001`, `s3_chcp=65001`, `s4_out=65001`. A `chcp` in one step does not reach the next
  step.
- Actual (lci, by hand, from a console with code page 437): `s1_chcp=65001`, `s3_chcp=437`, `s4_out=437`,
  python `GetConsoleCP/GetConsoleOutputCP` `437_437`, pwsh reads `cmd /c echo é€` as `�?`.
- Second trigger (`findings/sl_cp2.sh`): run A starts from a 437 console, sets 65001 and saves 437. Run B starts on
  the same console 1 s later, sees 65001 and saves nothing. A ends and puts back 437 while B runs: B's first step
  reads 65001, its third step (after an 8 s step) reads 437. This also made the code page markers of the parallel
  harness runs unreliable (sl-wrap `c1_cp`, `p1_outcp`, `w1_outcp`, sl-min-cp `py_cp` read 437 in lci; other
  children ran lci on the same console at the time).
- Likely cause: `internal/runner/console_windows.go:36` `utf8Console` sets 65001 once per lci process (`runner.go:261`
  `defer utf8Console()()`), and the counter `consoleCP.runs` is per process. The steps share lci's console, so a
  step (or another process on that console) can change it for the rest of the run. Setting 65001 before each step
  start would match GitHub in both cases.
- Not "(main only)": 5b2d0a9 ran every step with the host code page (#144). Related: #144 and #346 (both closed; this
  is a new trigger of the #144 difference after its fix 0e7d89cd/8ab679b5). The orchestrator may prefer a comment on
  #144.
- Duplicates: none open.

## 3. (low, Windows) A custom shell program (`.cmd`) whose path is longer than 260 characters runs in lci; GitHub cannot start it (false green)

- OS: windows. Severity: low.
- Minimal fixture: `sl-min-longshell`. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49198482274
  (job .../job/151350098812). Also `sl-names` step `L8` (run 49197751753).

```yaml
steps:
  - shell: pwsh
    run: |
      $d = Join-Path $env:RUNNER_TEMP "deep\<30 chars>\... (9 segments, > 260 chars)"
      New-Item -ItemType Directory -Force $d | Out-Null
      Set-Content -Encoding ascii -Path (Join-Path $d "sltL.cmd") -Value "@echo DIFF::ran_sltL=1"
      $d >> $env:GITHUB_PATH
  - id: l
    continue-on-error: true
    shell: sltL {0}
    run: echo x
```

- Expected (GitHub): the runner finds `sltL.cmd` and fails: `##[error]An error occurred trying to start process
  'D:\a\...\sltL.cmd' ... The system cannot find the file specified.` `outcome=failure`.
- Actual (lci): the step runs (`ran_sltL=1`), `outcome=success`.
- `& sltL` in pwsh fails on both (`L7`); `call sltL` in cmd passes on both (`L6`).
- Likely cause: `internal/executor/proc_windows.go:41` starts `<system32>\cmd.exe /c ""<path>" <args>"` for a
  `.cmd`/`.bat` program (path quoted since #408); cmd.exe runs a long batch path, while .NET's CreateProcess with the `.cmd`
  path as the command line fails for a path over MAX_PATH.
- Duplicates: none. Related: #477 (closed, long paths in the isolate slot).

## 4. (low, Windows) A custom shell program written as `%ComSpec%` or as a rooted path without an extension runs in lci; GitHub cannot resolve it (false green)

- OS: windows. Severity: low.
- Minimal fixture: `sl-min-shellprog`. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49199171195.

```yaml
steps:
  - {id: x1, continue-on-error: true, shell: "%ComSpec% /c type {0}", run: echo DIFF::x1=ran}
  - {id: x4, continue-on-error: true, shell: "C:\\Windows\\System32\\cmd /c type {0}", run: echo DIFF::x4=ran}
  - {id: x5, continue-on-error: true, shell: "C:\\Windows\\System32\\cmd.exe /c type {0}", run: echo DIFF::x5=ran}
  - if: always()
    shell: pwsh
    run: Write-Output "DIFF::o=${{ steps.x1.outcome }}-${{ steps.x4.outcome }}-${{ steps.x5.outcome }}"
```

- Expected (GitHub): `o=failure-failure-success`. x1: `##[error]%ComSpec%: command not found` (the runner does not
  expand `%VAR%` in the program name). x4: `##[error]Second path fragment must not be a drive or UNC name.
  (Parameter 'expression')` (WhichUtil does not add PATHEXT to a rooted name).
- Actual (lci, Windows): `o=success-success-success`. x1 expands `%ComSpec%` to `C:\Windows\system32\cmd.exe`; x4
  finds `C:\Windows\System32\cmd.exe` with PATHEXT.
- Controls: `%SystemRoot%\System32\cmd.exe`, `%windir%\...` and `%NOSUCHVAR%\cmd.exe` fail on both (`sl-shellpath`).
- Likely cause: `internal/executor/local.go` `LookPath` (line 478) expands a whole-name `%NAME%` with
  `ExpandVars` and tries PATHEXT on a rooted name without an extension; the runner does neither.
- ADR 0030 says `LookPath` "expands a `%NAME%` program (`%ComSpec%`)" and tries "a path with a directory part
  ... with the `PATHEXT` extensions ..., as the runner's `WhichUtil` takes it" (Sathvikar01/lci#500). It gives both
  as runner behaviour, not as a gap. This GitHub run shows the runner does neither for these forms. If the
  orchestrator reads the `%ComSpec%` half as a documented gap, the rooted path without an extension (x4) still
  stands.
- Not main only: the whole-name `%NAME%` lookup is in 5b2d0a9 (commit 028ee163).
- Duplicates: none open (searched open issues for `ComSpec`, `PATHEXT`, `rooted`, `command not found`).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| sl-wrap | diffs: code page (code page, shared console), PYTHONIOENCODING from my shell (ruled out), Git bash paths under %TEMP% (environment) | MATCH |
| sl-envpath | diffs: `shE` (`%TEMP%` PATH entry), `shI` (comment #568), code page (code page), Git MSYSTEM/PATH (environment) | MATCH |
| sl-enc | MATCH | MATCH |
| sl-names | diff: `L8` (long shell path) | MATCH |
| sl-console | diffs: env name case (harness from Git Bash, ruled out by hand), `c4_cols` (ruled out, see Ruled out) | MATCH |
| sl-min-cp | diff `py_cp` (code page, concurrent runs) | MATCH |
| sl-min-tempexp | diff (`%TEMP%` PATH entry) | MATCH |
| sl-min-trailsp | diff (comment #568) | MATCH |
| sl-min-longshell | diff (long shell path) | MATCH |
| sl-min-cpstep | diff (code page, `chcp` in a step) | MATCH |
| sl-shellpath | diffs: `b1` (`%TEMP%` PATH entry), `b2` (comment #568); `a1`-`a14` MATCH | MATCH |
| sl-min-shellprog | diff (shell program form) | MATCH |
| sl-envnames | MATCH (GITHUB_ENV names with `=`, leading/trailing blanks, `;`, 300 chars, readers) | MATCH |

Logs: `findings/out_sl_1.log` (batch 1), `out_sl_2.log` (sl-console and minimal fixtures), `out_sl_3.log`
(sl-min-cpstep, sl-shellpath), `out_sl_4.log` (sl-min-shellprog, sl-envnames).

## Comment candidates

- **#144** (checked on main 6a2dd183): the code page finding above is a new trigger of the #144 difference after its
  fix. A `chcp` in one step, or the end of another lci run on the same console, gives later steps the host code page
  (437); GitHub gives each step 65001. The orchestrator can file it as an issue or as a comment on #144.

- **#568** (checked on main 6a2dd183): a GITHUB_PATH entry with trailing blanks (`C:\...\spdir  `) is still used for
  a custom shell or `shell: sh` and runs in lci, but the step fails on GitHub. lci trims the trailing blanks
  (`internal/executor/local.go:738`, `:563`, `:597`, "Win32 drops the trailing spaces of a name") and starts the
  program. GitHub's WhichUtil finds `D:\a\_temp\spdir  \sltI.CMD` too, but the process start fails:
  `##[error]An error occurred trying to start process 'D:\a\_temp\spdir  \sltI.CMD' with working directory '...'. The
  system cannot find the file specified.` (Win32 drops trailing blanks only in the last path segment). `call sltI` in
  cmd and `Get-Command sltI` in pwsh do not find it on either side. Fixture `sl-min-trailsp`, GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49198475363: GitHub `shell_outcome=failure` (no `ran_sltI`),
  lci `shell_outcome=success`, `ran_sltI=1` (false green). Same in `sl-envpath` `shI` and `sl-shellpath` `b2` (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49198806619: an `sh.cmd` in a trailing-blank entry runs for
  `shell: sh` in lci; GitHub fails to start `D:\a\_temp\slshim2  \sh.CMD`).

## Notes

- The harness runs lci from Python started in Git Bash: env names are upper case (`PATH`, `COMSPEC`, `SYSTEMROOT`)
  and HOME is set. sl-console `k1`-`k6` showed `PATH` in lci and `Path` on GitHub. By hand, with the Windows
  spellings given back (`Path`, `ComSpec`, `SystemRoot`, `windir`, ...) and no HOME, lci gives the steps the same
  names as GitHub, also after GITHUB_PATH (`Path`) and a step `env: Path:` (`k1_names`, `k2_cmd_path=Path`,
  `k3_spread_PATH=false_Path=true`, `k4`-`k6` `Path`). Not a finding.
- I ran the first harness batch with `PYTHONIOENCODING=utf-8` in my shell; lci passes host env to steps (ADR 0032),
  so sl-wrap `y1` (stdout encoding utf-8, GitHub cp1252) and `y2` (`print("\u2713")` fails on GitHub) are my
  environment. Not a finding.
- Code page markers of harness runs are unreliable while other children run lci on the same console (code page).
- Host: LongPathsEnabled=1, Windows PowerShell 5.1.26100, pwsh 7 (MSI), Git 2.55 MINGW64 (GitHub 2.56.1 UCRT64).

## Checked and matching

sl-wrap (run https://github.com/sankalphs/lci-difftest/actions/runs/49197732875; Windows and WSL):
- cmd built-in: `%CMDCMDLINE%` text after the program (`/D /E:ON /V:OFF /S /C "CALL "<script>.cmd""`), `%~f0`,
  `%~x0` (`.cmd`), `%0` quoting, empty `%*`, `100%%`, `!` literal (V:OFF), `%~dp0` = RUNNER_TEMP\, `%CD%`, echo off,
  non-ASCII literal, `setlocal enabledelayedexpansion` `!X!`, `^^`, `exit /b 3` (3), `call :sub` + `exit /b 5` from a
  `call :fail` as last command (5), `exit 7` without `/b` (7), `cmd /c exit 2` + `if errorlevel 2`.
- pwsh: `[Environment]::CommandLine`, `$PSCommandPath`, InvocationName, `$PWD`, CurrentDirectory,
  `$ErrorActionPreference` `stop`, `$PSNativeCommandUseErrorActionPreference`, host name, redirected stdin/stdout/
  stderr, UserInteractive, language mode, `exit 3` (failure on both), PSNativeCommandUseErrorActionPreference + a
  failing native command, last native command fails (6), `Continue` + `Write-Error`.
- Windows PowerShell 5.1: command line, version 5, a non-ASCII literal read without BOM on both (`195,169`),
  `$PSCommandPath`, `exit 3`.
- python: argv, exe, utf8 mode, preferred encoding, cwd, `__file__`, isatty, `sys.exit(3)`.
- bash/sh: `$0` (backslashes), `$-` (`ehB`), pipefail on, `false | true` fails, sh `exit 4`.
- Custom templates: `cmd /c {0}` (fix-up `@echo off`, `.cmd`), `cmd /v:on /c "{0}"` (`!X!`), `pwsh -NoProfile -File
  {0}` (fix-ups, exit 3), `powershell ... -File {0}` (exit 4), `pwsh -command "& '{0}'"`, `python -u {0} a "b c"`
  (argv), `bash --noprofile --norc {0}` (`$-` `hB`, exit 3), `node {0}` (no extension), `python {0} {0}`,
  `CMD /D /C {0}` (no fix-up: `ECHO is on.`, `.cmd`), `cmd.exe /c {0}` (no extension: fails on both),
  `cmd /c {0} arg1 "a b"` (`%*`), `pwsh -NoProfile -Command {0}`, `pwsh -File {0} -x "y z"` (`$args`).
- Note: the program path in the command line ends in `.EXE` on GitHub (WhichUtil takes the PATHEXT spelling) and in
  `.exe` in lci (`cmd.EXE` vs `cmd.exe`). Not reported (no effect seen).

sl-enc (run https://github.com/sankalphs/lci-difftest/actions/runs/49197745054): GITHUB_OUTPUT/GITHUB_ENV/GITHUB_PATH
written by Windows PowerShell 5.1 `Out-File` (UTF-16 LE BOM), `Add-Content` (ANSI é = 0xE9), `-Encoding utf8`
(BOM), `bigendianunicode`, `utf32`, `oem`, UTF-16 then UTF-8 bytes in one file, UTF-16 heredoc, two `Out-File
-Append`, `Set-Content -Encoding UTF8`; pwsh `utf8BOM` then plain, `unicode`, BOM-less UTF-16, UTF-32 BE with BOM;
cmd `echo` with trailing blank, `chcp 1252` bytes, CRLF heredoc; python lone CR, `\r\r\n`, a U+FEFF inside a value;
UTF-16 and ANSI GITHUB_PATH entries with non-ASCII names. All match.

sl-names (run https://github.com/sankalphs/lci-difftest/actions/runs/49197751753): working-directory `dir with space`,
`ünï`, `trail.`, `trail..`, `trail` + blank (expression), `sub\`, `sub/`, `SUB`, `./sub/../ünï`, `sub` + `.`
(expression) run in the same dir; `aux`, `nul` fail on both ("The directory name is invalid"); a working-directory
over 260 chars fails on both for pwsh, cmd, bash, python; hashFiles over a > 260-char tree, names with blanks and
non-ASCII; `call` of a `.cmd` on a long GITHUB_PATH entry passes on both, `& sltL` in pwsh fails on both.

sl-envpath (run https://github.com/sankalphs/lci-difftest/actions/runs/49197738244): GITHUB_PATH entry forms seen by
pwsh `Get-Command`/`&`, cmd `call`, bash `command -v`, python `shutil.which` and the custom shell lookup:
forward slashes, trailing `\`, quoted (not found by any; #568 fixed), `a;b` in one line, lower-case drive with `/`,
`\\?\` prefix (found; custom shell fails to start on both), `x\..\dir`, trailing `.` (found on both),
`%RUNNER_TEMP%\x` (not found on both), entry with a trailing `;`, step `env: PATHEXT: .EXE` (custom shell `.cmd`
still found on both). Step env `temp`/`Tmp` and GITHUB_ENV `tmp` keep the upper-case names `TEMP`/`TMP` on both.

sl-console (run https://github.com/sankalphs/lci-difftest/actions/runs/49198454700): `[Console]::WindowWidth`/
`BufferWidth` throw on both, RawUI width 120, title readable, KeyAvailable throws, Format-Table/Format-List widths
(pwsh 304, PowerShell 5.1 119), python terminal size (80, 24) and `os.get_terminal_size` errno 9, no console window,
console processes > 0, `mode con` exit 0, bash `tput cols` 80, no tty, TERM, `Start-Process -NoNewWindow/-Hidden
-Wait` exit codes.

sl-shellpath (run https://github.com/sankalphs/lci-difftest/actions/runs/49198806619): custom shell program
`%SystemRoot%\System32\cmd.exe`, `%windir%\...\powershell.exe`, `%NOSUCHVAR%\cmd.exe` fail on both (GitHub "Could
not find a part of the path"); `C:\Windows\System32\cmd.exe /c {0}`, `C:/...`, `c:\...\CMD.EXE`, `cmd.EXE`
(script without extension) fail on both; `bash.exe {0}`, `powershell.exe -command "& '{0}'"`,
`cmd /c {0} & echo x` pass on both.

## Ruled out

- sl-envpath `ec1v_TMP`/`ec2v_TMP`: Git bash on GitHub shows `TMP=/tmp` when the step env or GITHUB_ENV sets a
  relative `Tmp`/`tmp`; lci shows the converted value. pwsh and cmd see the same `TMP` value on both. The host Git
  2.55 launcher and `usr\bin\bash.exe` convert a relative TMP the same way (`/tmp/steptmp`): Git version (#143 class).
- Paths under `/tmp/...` in Git bash markers: the lci clone and RUNNER_TEMP are under %TEMP%, which Git mounts as
  `/tmp` (environment).
- sl-console `c4_cols`: `mode con` prints `Columns: 120` on GitHub and no Columns line in lci. lci steps have no
  console screen buffer of their own (redirected output); other console probes (`c1`-`c6`) match. Not checked
  further; no effect on a step result seen.
- sl-wrap argv0: GitHub starts `C:\Windows\system32\cmd.EXE` (the PATHEXT spelling), lci `cmd.exe`. No effect.
- A background process that holds a file open in the leg TEMP after the job: lci passes and removes the dir, as on
  GitHub. Not a finding.
