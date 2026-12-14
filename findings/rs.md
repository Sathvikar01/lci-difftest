# Findings rs: `shell: cmd` on windows-latest and file-command parsing (main)

lci builds: installed Windows abdb238b / WSL 6a2dd183 (= main 6a2dd183), and main 138b83f2 built from source in
`%TEMP%\rs-scratch` (deleted after). Driver: `python findings/rs_tool.py all|local <fixture>` (copy of `th_tool.py`;
`RS_MAIN=1` runs the 138b83f2 build; it also copies lci's `result.json` to `out/<fixture>/<os>-result.json`).
Logs: `out_rs_1.log` to `out_rs_3.log`.

Result: no new bug. Every fixture matches GitHub on both builds and both OSes, except one case in the area of a
closed issue (comment candidate on #243) and one low annotation-text difference from a main-only commit (comment
candidate on #632).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| rs-cmd1 (cmd.yml, defs.yml) | MATCH (installed and 138b83f2) | MATCH (only ubuntu control jobs) | 49273862978 (cmd), 49273863097 (defs) |
| rs-fc1 | diff `o`: GITHUB_PATH as a directory (comment #243); rest MATCH (both builds) | same diff; rest MATCH (both builds) | 49273874253 |
| rs-st1 (GITHUB_STATE via a local node24 action, Windows legs) | MATCH (both builds) | MATCH (ubuntu control job) | 49274257476 |
| rs-min-pathdir | diff `o` (comment #243), both builds | diff `o` (comment #243), both builds | 49275039753 |

## Comment candidates

- **#243** (checked on main 6a2dd183 and on source main 138b83f2): the earlier comments on this issue (5b2d0a9,
  4b225af1) say that a directory in place of GITHUB_PATH fails the step in lci, while GitHub ignores it and the
  step passes (`AddPathFileCommand` reads the file only when `File.Exists` is true; it is false for a directory).
  This still occurs on 6a2dd183 and on 138b83f2, on Windows and Linux. GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49275039753 (fixture `rs-min-pathdir`, both legs):
  `o=success,failure`; lci (both builds): `o=failure,failure`. New on 138b83f2 (from c5208223): the step also gets
  two error annotations that GitHub does not make: `Unable to process file command 'path' successfully.` and
  `open %TEMP%\lci-temp-0\_runner_file_commands\add_path_1: Access is denied.` (Linux:
  `read /tmp/lci-temp-0/_runner_file_commands/add_path_1: is a directory`). Minimal steps:

  ```yaml
  - id: pd
    continue-on-error: true
    shell: bash
    run: |
      echo "/rs-none" >> "$GITHUB_PATH"
      rm -f "$GITHUB_PATH"
      mkdir "$GITHUB_PATH"
  - if: always()
    shell: bash
    run: echo "o=${{ steps.pd.outcome }}"   # GitHub success, lci failure
  ```

  Likely cause: `readFileCommands` in `internal/runner/step.go` (138b83f2: line 809, `read("GITHUB_PATH")`): the
  `read` closure skips only `fs.ErrNotExist`. For GITHUB_PATH, a path that is not a regular file should be skipped
  as the runner does (`File.Exists`), as the GITHUB_STEP_SUMMARY branch already does with `os.Stat` +
  `Mode().IsRegular()`.

- **#632** (checked on main 6a2dd183 and on source main 138b83f2; low, 138b83f2 only, from c5208223): when a file command file cannot be read for a reason other than a
  sharing violation, the second error annotation is Go's error text, not the runner's .NET text. Directory in place
  of GITHUB_ENV (`rm -f "$GITHUB_ENV"; mkdir "$GITHUB_ENV"`): GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49273874253 (fixture `rs-fc1`, step `ed`; the same step is
  in `rs-min-pathdir`) gives
  `Unable to process file command 'env' successfully.` and
  `Access to the path 'D:\a\_temp\_runner_file_commands\set_env_<guid>' is denied.` (Linux:
  `Access to the path '/home/runner/work/_temp/_runner_file_commands/set_env_<guid>' is denied.`). 138b83f2 gives
  the first text, then `open %TEMP%\lci-temp-0\_runner_file_commands\set_env_2: Access is denied.` (Windows) or
  `read /tmp/lci-temp-0/_runner_file_commands/set_env_2: is a directory` (Linux). The step result matches (failure
  on both). `readCause` in `internal/runner/step.go` returns the wrapped `*fs.PathError`; a mapping of
  access-denied / is-a-directory to `Access to the path '<path>' is denied.` would match the runner. lci texts are
  from fixture `rs-min-pathdir` (step `ed`) on 138b83f2. The installed 6a2dd183 makes no annotation here (#99 class, fixed by c5208223).

## Notes

- Prior coverage that I did not repeat: XH, XJ, WD, WN, VQ, TH (file commands; TH has a coverage map), SL, RF, SJ,
  UN, TG, YY, VT (cmd), RL (cmd at a step timeout on 138b83f2), #670 (open: `chcp` in one step changes later steps;
  code-page markers are not reliable while other children run lci).
- Main-only commits in this area since 6a2dd183: c5208223 (file command read share mode / flock, #632), 9e91f217
  (drive-relative working-directory, #631), ed78ba36 (shell-not-found annotation). 9e91f217 not tested: the
  result is lci's own current directory per drive (documented in the commit), host data.
- Planted bugs: `rs-fc1` step `plan` (version check wants 2.x; `src/version.txt` is 1.4.0) fails on all sides;
  `rs-cmd1` steps `nonl` (`exit /b 3`), `call1` (`exit 5` in a called .bat), `call2`/`call3` (`exit /b 6`), `comp`
  (`exit /b 4` in a composite) fail with the same exit codes on GitHub and lci (`[3, 5, 6, 6, 1, 4]`).
- WSL ran normally for all runs. Free commit memory was over 1500 MB before each run (about 21 GB at the start).
- Not tested: the lci annotation text of the failing GITHUB_STATE heredocs (`rs-st1` `st-c` unclosed, `st-d` end
  line `EOF `; only the outcome and the applied entries were compared, and the lci `result.json` copies were deleted
  with the scratch dir); files written by pwsh / Windows PowerShell 5.1 on 138b83f2 (covered on older builds by SL
  `sl-enc`, WN); ed78ba36 (shell-not-found annotation); 9e91f217 (see above).
- lci's `result.json` is in LCI_STATE_DIR (not `.git/lci`), so `findings/o_annot_cmp.py` showed `lci 0` for these
  runs; I read the copied `result.json` instead.

## Checked and matching

All on GitHub windows-latest and lci Windows, installed abdb238b and 138b83f2 (rs-cmd1, run 49273862978 /
49273863097). Each cmd step hashed its own script file (`certutil -hashfile "%~f0" SHA256`) and printed its size, so
any byte difference in the written `.cmd` file would show. All hashes and sizes match:

- A literal line over 8191 characters from `${{ env.L9000 }}` (9000 chars; cmd writes 8191 bytes, errorlevel 0,
  step success); `echo %L9000%` (expanded line over the limit: 14-byte file, success).
- `run:` without a trailing newline ending in `exit /b 3` (failure, 3) and ending in `echo a^` (prints `a`).
- Expression values in the script: lone CR (`[ab]`), U+FEFF, CRLF and LF (split lines), U+001A, U+1F600 (65001),
  `&`, `|`, `"`, `%%RUNNER_OS%%`, NUL (`m` then the rest of the file line), composite input `p%%q^^r`.
- `run: ' '` and `run: "\n\n"` (success on both).
- `call` of a workspace `.bat` that does `exit 5` (step exit 5, later lines not run), `exit /b 6` (errorlevel 6,
  later lines run), a `.bat` started without `call` (control does not return, exit 6).
- GITHUB_ENV / GITHUB_OUTPUT written by cmd: `echo.`, `(echo A=1&echo B=2)`, `echo C=3 >>` (trailing blank kept),
  `>>file echo D=4`, a CRLF heredoc with a trailing empty line (`l1\r\n`), a last line without newline via
  `<nul set /p "=E=5"` (applies). Values compared as hex.
- `set /p X=` from the step stdin (errorlevel 1, X empty); `working-directory: C:\Windows\System32` (other drive
  than the GitHub workspace) and `D:\`.
- Composite action `shell: cmd` (`%~x0` = `.cmd`, exit 4); workflow-level `defaults.run.shell: cmd` (script
  `.cmd`, hash equal, errorlevel after a failing `dir`), a step `shell: bash` under it, a job `defaults.run.shell:
  pwsh` over it.

File commands, both OSes (rs-fc1, run 49273874253; values as `toJSON`):
- GITHUB_OUTPUT names `sp name`, `tr ` (heredoc name with a trailing blank; `outputs.tr` is null), `td<<EOF `
  (delimiter with a trailing blank, end line `EOF `), `Ünï`, `  lead`, `tab\t`, `n.dot`; empty heredoc; value ending
  in an empty line (`a\n`); `eq=a=b==c`; `dup` twice (last wins); heredoc then `dh=plain` (last wins); `Case` then
  `case` (one output, value `8`, read by both spellings).
- GITHUB_ENV `RS SP` (`env['RS SP']` and `printenv`), `RS_TR ` heredoc, `RS_EQ==x` (`=x`), a heredoc of 2 empty lines
  (`\n`), delimiter text inside value lines (`EOFX`, `xEOF`).
- GITHUB_ENV replaced by a directory: step fails on both (only the annotation text differs on 138b83f2, see #632).

GITHUB_STATE via a local node24 action (rs-st1, run 49274257476, Windows legs), post prints every `STATE_*` as hex:
CRLF heredoc (`v`), empty heredoc, value ending in an empty line, `s 4=x`, `s5 <<EOF` (`STATE_s5 `), `S6=1` +
`s6=2` (one variable `STATE_S6` = `2`), `s7=a=b`, delimiter text in value lines; a UTF-8 BOM at the file start
(`STATE_s0`); an unclosed heredoc (main step fails, the entry before it applies); a CRLF heredoc whose end line is
`EOF ` (unclosed: main fails, no state). All equal.

## Ruled out

- Nothing else differed.
