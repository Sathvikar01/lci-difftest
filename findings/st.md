# ST: shells, file commands and workflow commands on current main

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (both = main 6a2dd183). Source main 138b83f2
(built in scratch for a main-only pass). Earlier rounds used 5b2d0a9.

## 1. A custom shell with `{0}` in its program word (`shell: 'bash{0} {0}'`) runs `bash` in lci; GitHub fails the step: "bash{0}: command not found"

- OS: both (Windows abdb238b, WSL 6a2dd183; same code on 138b83f2 and on 5b2d0a9, so not a regression).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49211883596 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49210831509 (`tpl` job, steps `progfmt`, `progmid`, `progpy`).
- Expected (GitHub, both legs): the step fails at start with `##[error]bash{0}: command not found`
  (`ba{0}sh: command not found`, `python{0}: command not found`). The runner splits the shell at the first space
  (`ParseShellOptionString`) and looks up the first word as it is; only the argument part goes through
  `string.Format`. The job is red.
- Actual (lci, both OSes): the step runs `bash` (or `python`) and passes; `DIFF::ran=1` is printed; job green
  (false green). `shell: '{0}'` alone fails on both sides, as lci looks up an empty name.
- Minimal fixture: `st-min-progfmt`

```yaml
on: push
jobs:
  progfmt:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: 'bash{0} {0}'
        run: echo "DIFF::ran=1"
```

- Repro: `python harness/difftest.py all st-min-progfmt` (or `lci run --json` in a repo with the file above).
- Likely cause: `internal/shell/script.go` `Line` replaces `{0}` in the program word too
  (`strings.ReplaceAll(program, "{0}", script)`), and `lookShell` (`internal/runner/step.go:1135`) calls `Line` with
  an empty script, so it looks up `bash` for `bash{0}`. The runner does not format the program (the code comment on
  `Resolve` says so too, from Sathvikar01/lci#900). Fix: keep the program word as written.
- Duplicates: none. Close: #331 (relative custom shell path, closed), #165 (no `{0}`), Sathvikar01/lci#900
  (malformed braces in the arguments, closed), Sathvikar01/lci#844 (`{1}`).
- Severity: low-medium (false green; odd template, but a typo such as `bash{0}` passes locally).

## 2. Windows: lci writes `shell: bash`/`sh` step scripts with LF line ends; GitHub writes CRLF, so a step that reads its own script file differs

- OS: Windows only (abdb238b; same on 138b83f2; 5b2d0a9 also wrote LF, so not a regression). Linux matches.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49213841830 (minimal),
  https://github.com/sankalphs/lci-difftest/actions/runs/49210831509 (`st-tpl`: `bash`, `sh`, `bash -e {0}`,
  `bash.exe {0}`, `BASH {0}` all CRLF).
- Expected (GitHub, windows-latest): the runner writes every script file with CRLF, bash and sh too. The minimal
  2-line step reads its own file `$0`: `DIFF::bash_cr=2`, `DIFF::bash_bytes=117`.
- Actual (lci, Windows): `bash_cr=0`, `bash_bytes=115`. lci writes LF for POSIX shells (ADR 0031).
- Minimal fixture: `st-min-bashcr`

```yaml
on: push
jobs:
  cr:
    runs-on: windows-latest
    steps:
      - shell: bash
        run: |
          echo "DIFF::bash_cr=$(tr -cd '\r' < "$0" | wc -c | tr -d ' ')"
          echo "DIFF::bash_bytes=$(wc -c < "$0" | tr -d ' ')"
```

- Repro: `python harness/difftest.py all st-min-bashcr`, or `lci run --json` on Windows with the file above.
- Impact: Git bash strips each CR before LF, on GitHub and on the host (checked with Git 2.55 `bin\bash.exe` and
  `usr\bin\bash.exe`: unquoted and quoted multi-line strings, `$'..'`, quoted heredoc, `\` continuation all equal).
  So the difference shows only when a step reads its script file (`$0` size, hash, `tr -cd '\r'`, a self-extracting
  script). A non-Git MSYS2/Cygwin bash without CR stripping was not compared (not on the host).
- Cause: `internal/shell/script.go` `Script()` picks LF for POSIX shells on Windows. ADR 0009 says LF "as GitHub
  does"; ADR 0031 gives the reason "MSYS shells fail on CR" (Sathvikar01/lci#505). That fork issue is, by its title, about container (Linux)
  scripts on a Windows host, where LF is right; for a host Git bash GitHub uses CRLF. Fix: CRLF for host shells on
  Windows, LF only for container steps; or record the difference in ADR 0031 as a gap.
- Duplicates: none. Close: #252 (Linux keeps CR from the workflow text, closed), Sathvikar01/lci#505 (container CRLF,
  closed).
- Severity: low (only self-reading scripts; the ADR may mark it as a deliberate gap).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| st-r-c-shells | MATCH | MATCH |
| st-r-c-envfiles | MATCH | MATCH |
| st-r-c-cmds | MATCH | MATCH |
| st-r-h-exitcodes | exit-code list only (harness drops lci -1) | MATCH |
| st-r-h-pwsh-exit | MATCH | MATCH |
| st-r-d-shells2 | python3 Store stub (environment) | MATCH |
| st-r-yy-shells1 | MATCH | MATCH |
| st-r-wn-state | step order of pre steps only (harness) | same |
| st-r-ww-cmds | both refuse the file (duplicate id): 0 jobs, tests nothing | same |
| st-r-ww-cmds2 | exit-code lists only (see Ruled out); fewer diffs than the stored baseline report | same |
| st-r-ww-cmds3 | `keycase` job, same 4 rows as the stored baseline report (comment candidate on #360) | `keycase` exit-code list only, same as the stored baseline report |
| st-r-yc-summary | MATCH | MATCH |
| st-r-o-summary | MATCH | MATCH |
| st-r-th-fc1 | held GITHUB_OUTPUT/ENV/PATH: same 4 rows as the stored baseline report of 2026-12-09 (#632); MATCH on 138b83f2 | MATCH |
| st-r-th-min-held | held file: same as the stored baseline report (#632); MATCH on 138b83f2 | MATCH |
| st-r-th-min-flock | MATCH | flock-held file: same as the stored baseline report (#632); MATCH on 138b83f2 |
| st-min-bashcr | script CR count (bash LF finding) | MATCH |
| st-envpath | MATCH | MATCH |
| st-r-zg-cmd | MATCH | MATCH |
| st-r-zg-pwsh | execution policy (host) | MATCH |
| st-r-d-oldcmds | exit-code list only (harness) | same |
| st-tpl | `{0}` in program word; bash/sh script CR count (bash LF finding) | `{0}` in program word |
| st-envov | GITHUB_ACTOR, GITHUB_RETENTION_DAYS overridable (known: #58, ADR 0085) | same |
| st-defs | MATCH | MATCH |
| st-defx | MATCH | MATCH |
| st-fc | MATCH | MATCH |
| st-min-progfmt | `{0}` in program word | `{0}` in program word |
| st-fake | MATCH | MATCH |
| st-fc2 | MATCH | MATCH |

All new fixtures except `st-defx`, and the `st-r-*` copies listed in Notes, also ran with the 138b83f2 build (Windows
and WSL; `st-fc2` Windows only): same reports, except the three `st-r-th-*` held-file fixtures, which match on 138b83f2 (fixed by
c5208223, #632).

## Comment candidates

- **#360** (checked on main 6a2dd183 and 138b83f2): the two cases of the 2026-12-08 comment (posted before the close)
  still differ on Windows. `st-r-ww-cmds3` job `keycase`, run https://github.com/sankalphs/lci-difftest/actions/runs/49213899305:
  step env `actions_allow_unsecure_stopcommand_tokens: 'true'` + `::stop-commands::pause-logging` gives GitHub
  `success`, lci `failure`; `::set-env name=actions_allow_unsecure_commands::false` then `::set-env name=WW_K1::k1`
  gives GitHub `failure` with WW_K1 unset, lci `success` with `WW_K1=k1`. Linux: the step results match. The
  upper-case switches and the job `env:` case of the issue body were not re-run.

## Notes

- The 138b83f2 build (scratch build) ran 23 fixtures on Windows and WSL: `st-tpl`, `st-envov`, `st-fc`, `st-fc2`
  (Windows), `st-defs`, `st-fake`, `st-min-progfmt`, `st-min-bashcr`, `st-envpath`, `st-r-c-envfiles`, `st-r-c-cmds`,
  `st-r-c-shells`, `st-r-yy-shells1`, `st-r-wn-state`, `st-r-h-exitcodes`, `st-r-zg-cmd`, `st-r-yc-summary`,
  `st-r-o-summary`, `st-r-ww-cmds2`, `st-r-ww-cmds3`, `st-r-th-fc1`, `st-r-th-min-held`, `st-r-th-min-flock`. Same
  report as the installed 6a2dd183 builds, except the `st-r-th-*` held-file rows, which match GitHub on 138b83f2
  (c5208223, #632). No main-only difference in these fixtures. Not run on 138b83f2: `st-defx`, `st-r-h-pwsh-exit`,
  `st-r-d-shells2`, `st-r-zg-pwsh`, `st-r-d-oldcmds`, `st-r-ww-cmds`.
- Not tested: bash lookup order on WSL (it follows the host PATH, not the GitHub image); relative GITHUB_PATH
  entries; Windows step exit code -1 (the harness drops it); a non-Git MSYS2/Cygwin bash on Windows.
- WSL has no pwsh: pwsh/powershell/cmd cases ran on Windows legs only.

## Checked and matching

- Regression re-runs on main 6a2dd183 (19 old shell/file-command fixtures copied as `st-r-*`): no regressions.
  Each remaining diff was also in the 5b2d0a9 baseline report, or is environment/harness. Fixed since 5b2d0a9 and
  now matching: Windows negative exit codes (#72: -5), console code page 65001 and non-ASCII pwsh output (#144),
  GITHUB_STATE empty name `=x` (#462) in run steps, composites and node posts, stop-commands/echo/set-output
  forms of `c-cmds`. `st-r-ww-cmds2` lost all its marker rows since the stored baseline report (2026-12-08) (only exit-code lists remain).
  `st-r-ww-cmds` tests nothing (both refuse the file).
- GITHUB_ENV `PATH` and GITHUB_PATH together (`st-envpath`, run 49213847749): the fake tool in the GITHUB_PATH entry
  wins over the one in the GITHUB_ENV `PATH` on both OSes (Linux: GITHUB_PATH entry first); default shell, python, cmd
  and powershell steps run and pass; the Windows `shell: bash` step runs and ends `failure` on both.
- Step summaries (`st-r-yc-summary`, `st-r-o-summary`): MATCH, as in the stored baseline reports.
- Custom templates (`st-tpl`, both OSes unless noted): `bash {0} {0}` (`$1` = `$0`, argc 1), `bash   -e   {0}`
  (extra spaces), `python {0}` (`.py`, CR count), `PYTHON {0}` / `BASH {0}` / `bash.exe {0}` / `sh.exe -e {0}`
  (Linux: not found on both; Windows: found, no extension), `{0}` alone (fails on both), `bash {0}` exit 3,
  `exit 257` (1). Windows: `pwsh -File {0}` (`.ps1`, exit 3 kept), `pwsh -NoProfile -Command "& '{0}'"` (exit 4 ->
  1), `pwsh -File` + `Write-Error` (EAP stop fix-up), `pwsh.exe -File {0}` (no fix-ups, exit 6), `powershell
  -NoProfile -File {0}` (`.ps1`, EAP, native exit 9 via `$LASTEXITCODE`), the cmd template spelled out
  (`.cmd`, `exit /b 7`), `cmd /c {0}` (exit 5), `CMD /D /S /C "CALL "{0}""` (no `@echo off` fix-up; exit 2), cmd `%ERRORLEVEL%` after a failing `dir`.
- Workflow-level `defaults.run` (`st-defs`, `st-defx`): literal `shell: bash` inherited on Windows/Linux, `$-`, pipefail;
  a job `defaults.run` with only `working-directory` drops the workflow shell (pwsh on Windows) on both; job shell from
  a matrix expression. Workflow-level `shell: ${{ 'bash' }}` runs on both; `shell: ${{ env.SH }}` and
  `working-directory: ${{ github.workspace }}` are refused on both (GitHub fails the run with no jobs, lci lists 2
  invalid files and runs the rest).
- Runtime variables (`st-envov`): a step `env:` or `GITHUB_ENV` cannot change RUNNER_TEMP/OS/ARCH/NAME/TOOL_CACHE/
  WORKSPACE/ENVIRONMENT, GITHUB_SHA/WORKSPACE/JOB/REF/REF_NAME/EVENT_NAME/EVENT_PATH/ACTION/RUN_ID/RUN_NUMBER/REPOSITORY/
  SERVER_URL/API_URL/WORKFLOW/HEAD_REF/BASE_REF/ACTION_REPOSITORY/STEP_SUMMARY/STATE/OUTPUT/ENV/PATH and
  GITHUB_ACTIONS on both; CI, ImageOS, AGENT_TOOLSDIRECTORY and HOME can be changed on both. A step `env: GITHUB_OUTPUT` /
  `GITHUB_ENV` / `GITHUB_PATH` or the same names in `GITHUB_ENV` do not redirect the file commands (output, env and
  path still applied, no file made in the workspace). `${{ runner.temp }}` / `env.RUNNER_TEMP` after a `GITHUB_ENV`
  write match.
- Shells on GITHUB_PATH (`st-fake`, run 49212130968): a fake `bash`, `sh`, `python` (Linux: scripts; Windows: `.cmd`
  files, plus `pwsh`, `powershell`, `cmd`) in a GITHUB_PATH entry under RUNNER_TEMP runs for the default shell
  (Linux bash, Windows pwsh), each named shell and `bash -e {0}`, on both.
- RUNNER_TEMP between jobs (`st-envov` `tmpa`/`tmpb`, a567e558 temp slots on 138b83f2 too): a file and a directory that
  job A leaves in RUNNER_TEMP are gone in job B; `_runner_file_commands` holds one `set_env_` file in each job's first
  step.
- File commands per shell (`st-fc`, values as hex): a powershell 5 GITHUB_OUTPUT with `Out-File -Encoding utf8` (BOM)
  lines and then a `>>` (UTF-16) line fails the step on both (`Invalid format` of a NUL line, then the step and the
  rest of the job stop on both). `st-fc2` (run 49213035476, one job per shell; 138b83f2 too): powershell 5
  `Out-File -Encoding utf8` heredoc and env value with a space, `Set-Content`/`Add-Content`, `>>` to a new GITHUB_ENV
  (UTF-16 with BOM); pwsh 7 `utf8BOM` then `utf8` lines, CRLF heredoc with an empty line, CR-only heredoc, `>>` (the
  step fails on both); cmd `echo j=8>>` (handle 8: empty on both), `echo k=  9  >>` (blanks kept), a
  `(echo l^<^<E& ...)` heredoc, a GITHUB_PATH line `C:\st dir;x` and one with a trailing blank. bash: heredoc end lines `EOF `/` EOF`/`xEOF`, a `n2<<EOF` line inside a value, `o = sp` (name `o `), `p=a=b=c`,
  `q<<EOF=x`, GITHUB_ENV names with a space, `A=B<<EOF`, a delimiter line inside the value followed by `bar`;
  `::set-output` with a name with a space, `::save-state`, `::echo::on/off`, `::stop-commands::sttok1234` + resume,
  multi-line `::add-mask::mk1%0Amk2`.

## Ruled out

- `st-fc` (Windows): for the mixed UTF-8/UTF-16 GITHUB_OUTPUT, GitHub's annotation reads `Invalid format '^@'`, lci's
  holds the raw NUL (`Invalid format '\x00'`). The GitHub log also shows `^@`: the log/annotation service renders
  the control character. Display only; not filed.
- The annotation compare helper on `st-tpl` listed "Process completed" annotations as lci-only; the check-run API shows
  them on GitHub too (9 in the `win` job). Helper data, not lci.
- `st-envov`: a step `env:` or `GITHUB_ENV` value of `GITHUB_RETENTION_DAYS` or `GITHUB_ACTOR` wins in lci; GitHub
  keeps its own. Known: lci does not set `GITHUB_RETENTION_DAYS` (comment already on #58, checked on 6a2dd183), and
  `GITHUB_ACTOR` is unset without `--hosted` (ADR 0085). Not filed again.
- `st-r-d-shells2` (Windows): `shell: python3 -u {0}` gets exit 9009 in lci. The host `python3` is the Microsoft Store
  stub; GitHub has a real python3. Environment.
- `st-r-zg-pwsh` (Windows): `Get-ExecutionPolicy` is RemoteSigned on the host, Unrestricted on GitHub. Host policy.
- `st-r-d-oldcmds`: lci lists exit code 1 for the two steps that a disabled `::set-env::`/`::add-path::` fails
  (process exit 0); GitHub logs no "Process completed" line for them. The harness reads lci's step `exit_code`.
  Same in the 5b2d0a9 baseline. Not a step-result difference.
- `st-r-h-exitcodes` (Windows): GitHub logs exit code -1 twice; the harness leaves -1 out of lci's list by design (no process). Not compared.
- `st-r-wn-state`: lci lists the pre steps after the main steps in result.json; the step results and all markers
  match. Harness order only.
- `st-r-ww-cmds2`, `st-r-ww-cmds3` (exit-code lists): lci lists exit code 1 for steps that a workflow command fails
  (refused stop-commands token, disabled set-env); the step results match. Same reason as `st-r-d-oldcmds`.
