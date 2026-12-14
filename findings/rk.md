# RK: masked values in clear text in lci outputs (secrets, `::add-mask::`)

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (both main 6a2dd183); main 138b83f2 built from source.
Status: done.

Dummy secrets (repository secrets, deleted at the end): `RK_DUMMY` = `rk.Dm/y+v&q"x<z>'w 9`, `RK_PATH` = `rkpath/a/b`,
`RK_WDC` = `rkwdctl`, `RK_W1` = `rkw1dir/`, `RK_W2` = `/rkw2abs`, `RK_W3` = `rkw3dir/./sub`, `RK_S1` = `Z`,
`RK_S2` = `Qj`, `RK_S3` = `k7%`, `RK_ML` = `rk-ml-one\n  rk-ml-two  \n}`, `RK_CR` = `rk-cr-one\r\nrk-cr-two`,
`RK_PW` = `rk-pw-0123456789-abcdef`, `RK_ART` = `rkartv7`, `RK_ARTP` = `rkartp/q/none.txt`, `RK_ARTB` = `rkb:ad`.
lci gets the same values from `.lci.yml` `secret_file: rk.env` in each fixture (`--secret NAME=value`
does not exist: `--secret NAME` reads the value from lci's environment).

## 1. (Windows) A secret in `working-directory` leaks in the "does not exist" error: lci turns `/` into `\` (and cleans the path) before it masks the text

- OS: Windows only (WSL masks it). lci abdb238b (= main 6a2dd183), main 138b83f2 and 5b2d0a9: all the same (not a
  regression). Severity: medium (the secret value is printed in clear text, with `\` for `/`, in the step log, in
  `result.json` `jobs[].legs[].steps[].error` and `failures[].error`/`tail`, in `last/<sha>.json` and in the terminal
  output of `lci run` without `--json`).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49246935463 (minimal, `rk-min-wdpath`),
  49245783255 (`rk-err`, jobs `wd`/`wdf`), 49246945305 (`rk-wdvar`: a trailing `/`, a rooted value and a `./`
  segment; GitHub masks all three on both OSes: `...\***`, `'***'`, `...\***`).
- Expected (GitHub, windows-latest): `##[error]An error occurred trying to start process 'C:\Program Files\Git\bin\bash.EXE'
  with working directory 'D:\a\lci-difftest\lci-difftest\***'. The directory name is invalid.` The runner joins the
  value with `Path.Combine`, which keeps the `/`, so the secret is in the text as it is and the masker finds it.
  ubuntu-latest: `... with working directory '/home/runner/work/lci-difftest/lci-difftest/***'. No such file or directory`.
- Actual (lci on Windows): `##[error]working-directory %TEMP%\lci-difftest-work\fx_rk-err-fd579a60\rkpath\a\b does not
  exist or is not a directory` for the secret `rkpath/a/b`. The same text is in `steps[].error`, `failures[].error`
  and `failures[].tail`. A control secret without a separator (`rkwdctl`) is masked (`...\***`). WSL: `.../***`.
- Likely cause: `internal/runner/step.go` `joinWorkDir` (about line 1206): on Windows it runs `filepath.FromSlash` and
  `filepath.Join` (which cleans) or `filepath.Abs` for a rooted value; then `runRunStep` (about line 445) puts the
  changed path into the error, which `lr.masker.mask` no longer matches. Other forms that change on Windows: a
  trailing `/` (`rkw1dir/` -> `...\rkw1dir`), a rooted value (`/rkw2abs` -> `C:\rkw2abs`), a `./` segment
  (`rkw3dir/./sub` -> `...\rkw3dir\sub`); all three leak on Windows (fixture `rk-wdvar`), WSL masks them.
- Minimal fixture: `rk-min-wdpath`. The secret comes from `.lci.yml` `secret_file: rk.env` (`RK_PATH=rkpath/a/b`);
  without the file: `RK_PATH=rkpath/a/b lci run --json --no-cache --secret RK_PATH`.

```yaml
name: rk-min-wdpath
on: push
jobs:
  w:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - working-directory: ${{ secrets.RK_PATH }}
        shell: bash
        run: echo "DIFF::ran=yes"
```

- Duplicate check: #345 (closed; `%q` quoting of `"`/`\`), #346 (closed; OEM code page), #174 (closed; trimming): other
  causes. #90/#631/#329 are about where the directory is, not about masking. No issue names a path form of a secret.

## 2. (main only) (low, Linux) `::add-matcher::` with a secret path that ends in `/`: the "Could not find file" error drops the `/`, so the secret is not masked

- OS: Linux (WSL lci 6a2dd183 and main 138b83f2). On Windows GitHub prints the normalized path in clear too, so
  there both leak (see Ruled out). Severity: low (a matcher path read from a secret is rare, but the value is in clear
  text in the step log, the error annotation in `result.json` and the terminal output). 5b2d0a9 had no matcher
  engine: it logged `::add-matcher::***` and printed no error and no value; the error came with e8679148 (#356).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49247881070 (minimal, `rk-min-matcherslash`), 49247498297 (`rk-matcher`, step `b`).
- Expected (GitHub, ubuntu-latest, secret `RK_W1` = `rkw1dir/`): `##[error]Unable to process command '::add-matcher::***'
  successfully.` and `##[error]Could not find file '/home/runner/work/lci-difftest/lci-difftest/***'.` The runner
  combines the workspace and the value with `Path.Combine`; .NET keeps the trailing `/`, so the masker finds the secret.
- Actual (lci, WSL): `##[error]Could not find file '~/difftest-work/fx_rk-min-matcherslash-4733d06d/rkw1dir'.`, also as
  an error annotation in `result.json`.
- Other forms in `rk-matcher`: `rkpath/a/b` is masked on both; `rkw3dir/./sub` leaks on both (GitHub's .NET message
  gives the full path `.../rkw3dir/sub`), so only a trailing separator differs.
- Likely cause: `internal/runner/matcher.go` `matcherPath` (about line 501): `filepath.Join(ws, filepath.FromSlash(file))`
  cleans the path (drops the trailing `/`); `loadMatchers` (line 76) puts it into the error text, which the masker no
  longer matches. Keeping a trailing separator (as `Path.Combine` does) would fix it.
- Minimal fixture: `rk-min-matcherslash` (`.lci.yml` `secret_file: rk.env`, `RK_W1=rkw1dir/`; or
  `RK_W1=rkw1dir/ lci run --json --no-cache --secret RK_W1`):

```yaml
name: rk-min-matcherslash
on: push
jobs:
  m:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env: {S: "${{ secrets.RK_W1 }}"}
        run: echo "::add-matcher::$S"
```

- Duplicate check: #356 (closed; invalid matcher files passed) and #704-#709 (open; matcher parsing): none is about
  masking. Same cause class as the Windows `working-directory` error leak (the path is cleaned before the mask), in another function.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| rk-forms | MATCH (73 markers: 27 value forms x 2 + toJSON/format/split/stderr/env; job outputs); annotation title/file: see Notes | MATCH | 49245774044 |
| rk-err | MATCH (markers, conclusions); working-directory error leak | MATCH (error masked) | 49245783255 |
| rk-min-wdpath | working-directory error leak (markers MATCH) | MATCH | 49246935463 |
| rk-wdvar | working-directory error leak, 3 more path forms (markers MATCH) | MATCH | 49246945305 |
| rk-short | MATCH (1-, 2- and 3-character secrets, base64 and URL forms, step name, job outputs) | MATCH | 49246954797 |
| rk-ml | MATCH (multi-line and CRLF secrets: lines, padding, JSON, base64, step name, job outputs, summary) | MATCH | 49246965531 |
| rk-matcher | `::add-matcher::` error: matcher trailing-slash leak is Linux only; Windows: both print the cleaned path (Ruled out); exit-code row (Ruled out) | matcher trailing-slash leak | 49247498297 |
| rk-pswidth | MATCH (pwsh/powershell console 120 columns, same `Format-Table` cut on both) | (windows-only fixture) | 49247508408 |
| rk-min-matcherslash | both print the path in clear (Ruled out); exit-code row (Ruled out) | matcher trailing-slash leak | 49247881070 |
| rk-envfile | MATCH (env-file error texts with a secret, bash and pwsh) | MATCH | 49248151128 |
| rk-artifact | MATCH (upload/download-artifact messages with a secret in `name:`/`path:`) | MATCH | 49249348404 |
| rk-matrix | MATCH (matrix value equal to a secret: job name, step names, group, tail, job output) | MATCH | 49250855979 |

## Comment candidates

- None new. Annotation `title=`/`file=` values that hold a secret: GitHub's check-run API keeps them in clear text
  (`t[rk.Dm/y+v&q"x<z>'w 9]`), lci masks them (`t[***]`), both OSes (fixture `rk-forms`, run 49245774044). This is the
  part of #358 that a comment on #358 (fix verification on main 4b225af1) already reports as still open; not repeated.

## Notes

- `--secret NAME=value` does not exist: `--secret NAME` reads the value from lci's environment (ADR 0034). In a clone
  with workflows, `lci run --json --no-cache --parallel 1 --secret RK_X=rkxval` stops with `usage.flag_value`:
  `--secret: "RK_X=rkxval" is not a secret name (letters, digits and _)`. The message echoes the value that the user
  typed in clear text; GitHub has no such flag, so this is not a difference (main 6a2dd183). Each fixture gives lci the secrets with `.lci.yml` `secret_file: rk.env`, so lci
  gets only the secrets of that fixture; GitHub has all `RK_*` repository secrets but masks only the ones a job reads.
- The harness `all` runs the Windows leg, the WSL leg and the GitHub wait at the same time. To keep one lci run at a
  time, every fixture ran with a driver that runs `publish`, then `win` and `linux` one after the other, then `gh` and
  `compare`. Free commit memory was over 18 GB before every run.
- Builds: main 138b83f2 (Windows and Linux) and 5b2d0a9 (Windows and Linux) built offline in the scratch dir; deleted
  at the end. The compare script for these builds strips ANSI codes only on the lci side, so it shows false `*_ansi`
  differences in `rk-forms`; the harness compare of the installed builds shows these rows as MATCH.
- The `secrets` context is not allowed in job `name:`, `strategy`/`matrix` or `uses:` (GitHub docs). A matrix
  literal can still equal a secret; `rk-matrix` tests that case (see Checked and matching).
  Leading and trailing blanks of a secret are covered only by the padded line of `RK_ML`.
- Builds per fixture: main 138b83f2 ran `rk-forms`, `rk-short`, `rk-ml`, `rk-envfile`, `rk-err`, `rk-wdvar` (Windows
  and WSL), `rk-artifact` and `rk-matrix` (Windows), `rk-min-wdpath` (Windows) and `rk-min-matcherslash` (WSL).
  `rk-matcher` and `rk-pswidth` ran on the installed builds only.
- `lci logs`: the Windows leg of `rk-min-wdpath` prints the same clear path as the step log
  (`lci logs w --leg 1`: `##[error]working-directory %TEMP%\...\rkpath\a\b does not exist ...`); a masked step
  (`lci logs f --leg 1 --step 2` in `rk-forms`) prints `::group::g[***]`. `lci logs` only reads the stored, masked log.

## Checked and matching

- Value forms of a secret and of an `::add-mask::` value (`rk-forms`, both OSes, 27 forms each): plain, stdout and
  stderr, a value written in two `printf` parts of one line, `toJSON()`, `format()`, `GITHUB_ENV` read in a later step,
  base64 at byte offsets 0/1/2 with 0-2 bytes or a newline after it (GitHub masks only the forms that end at the end of
  the value: offset 0 alone, offsets 1 and 2 as a `***` inside the text), URL encoding (upper hex masked; lower hex,
  `quote_plus` and a kept `/` not), JSON (`\"` masked; `\u003c` and `\u0027` forms not), XML `&apos;` (masked) vs
  HTML `&#x27;` (not), `\"` and `''` escapes, the PowerShell parts before/after `&`, upper case, ANSI codes inside,
  `\` for `/`, Python `repr`, `shlex.quote`. Job outputs: the same 8 outputs dropped or passed on both
  (`0,0,28,0,0,0,36,20`). Step names with a secret (`n1 ***`), with `env.E` from `GITHUB_ENV`, and with an
  `::add-mask::`ed step output (`n2 ***`) match. Group titles are masked on both (`##[group]g[***]` on GitHub,
  `::group::g[***]` in lci's step log).
- Short secrets (`rk-short`): GitHub masks 1-, 2- and 3-character secrets and their base64 (`Wg==`, `UWo=`, `azcl`)
  and URL (`k7%25`) forms, as lci does; job outputs that hold them are dropped on both.
- Multi-line secrets (`rk-ml`): each trimmed line is masked (a 1-character line `}` too), the joined text, the JSON
  form, the base64 of the whole value, a CR LF secret; the step name `n ***`; job outputs dropped the same
  (`0,0,0,0,5`); the stored step summary keeps the lines (`sum ***\n  ***  \n***`).
- Expression errors (`rk-err`): `timeout-minutes: ${{ secrets.X }}` (GitHub: error annotation `Unexpected value '***'`,
  step runs; lci the same), `continue-on-error: ${{ secrets.X }}` (no error on both), `fromJSON(secrets.X)` and
  `fromJSON(format(...))` errors (both name only the first character `r`, no value).
- `.lci.yml` `secret_file` parse errors (unterminated quotes, junk after a quote, a line without `=`, a bad name, a
  blank in the name, `export` alone): `config.invalid` with file and line, never the value (ADR 0034), main 138b83f2.
- Scans of all lci outputs (`rk_scan.py` over the state dir: `runs/<id>/result.json`, step logs, summaries,
  `last/<sha>.json`, `last/<sha>.full.json`, and the `lci run` text output without `--json`, 3 builds): no clear value
  except the two findings above and the values GitHub also prints (Ruled out). The Windows scan covers all files of
  the state dirs and file names, with needles for every dummy secret of 4 or more characters. Hits: `DIFF::` marker
  lines that match GitHub (forms GitHub does not mask either; `rk-forms`: 41 in logs and summaries), the
  working-directory and matcher paths of the two findings (2 log lines per `rk-err` run), the pwsh `Format-Table`
  prefix, default step names `Run V='...'`, a job leg name (`rk-matrix`) and an artifact directory name (`rk-artifact`).
  On WSL the scan used the needles of `RK_DUMMY`, `RK_PATH`, `RK_WDC`, the `::add-mask::` value and `RK_ML` only; the
  other values were checked there by the marker compare and the step logs.
- `timeout-minutes: ${{ secrets.X }}`: 5b2d0a9 writes the clear value into `steps[].error` of `result.json` and
  `last/<sha>.json` (`the expression gives the string "rk.Dm/..."`); abdb238b and main 138b83f2 write `"***"`.
  Fixed, not reported.
- Main 138b83f2 (built from source), own state dir per run: `rk-forms`, `rk-short`, `rk-ml`, `rk-envfile`, `rk-err`,
  `rk-wdvar` (Windows and WSL), `rk-artifact`, `rk-matrix` (Windows) give the same markers and scan hits as the
  installed builds.
- Matrix value equal to a secret (`rk-matrix`, run 49250855979, both OSes): job `name: j ${{ matrix.v }} ...` stays
  in clear on both (GitHub jobs API `j rkwdctl windows-latest`; lci `legs[].name`, `failures[].leg_name` and the text
  output `failed x.yml/j leg 1 (j rkwdctl windows-latest) step 2 (fail ***)`). Step names (`s ***`, `fail ***`, also
  in GitHub's jobs API), group title, log lines and the failure tail are masked on both. A job output that holds the
  value is dropped on both (`k_olen=0`).
- `GITHUB_ENV`/`GITHUB_OUTPUT`/`GITHUB_STATE` errors with a secret in an invalid line or a heredoc delimiter
  (`rk-envfile`, bash and pwsh): the error texts are the same as GitHub's and masked, both OSes, also on main 138b83f2.
- `hashFiles()` with odd patterns that hold a secret (local Windows probe, main 138b83f2): no error and no leak.
- Artifacts (`rk-artifact`, both OSes): a secret in upload `name:` (`rk-***-<os>` in the log on both), in `path:`
  with no file (`No files were found with the provided path: ***` / `no files were found with the provided path: ***`),
  in a name with `:` (error names `rk-***` on both) and in a download `name:` that is not there (`rkmiss-***` on both).
  The artifact name stays in clear text in GitHub's artifacts API (`rk-rkartv7-windows-latest`) and in the name of
  lci's artifact directory (`runs/<id>/artifacts/a.yml/rk-rkartv7-windows-latest`); no file content in lci's state
  dir holds the value.

## Ruled out

- `::add-matcher::` on Windows: GitHub prints the .NET full path, also in clear text (`Could not find a part of the
  path 'D:\a\...\rkpath\a\b'`, `Could not find file 'D:\a\...\rkw1dir\'`), lci prints the cleaned path in clear text
  too. Both leak; only the message text and the trailing `\` differ.
- pwsh `Format-Table` cuts a long value at the console width (120 columns on both here) and prints the start of the
  secret (`rk-pw-01234567…`) on GitHub and in lci alike. lci steps share lci's console, so under a terminal of another
  width the cut is in another place (host console, ADR 0032); not a masking bug.
- Step name `Run V='am.Q/...'`: the default name of the step that runs `::add-mask::` holds the value in its script
  text, on GitHub too.
- A job that does not read a multi-line secret: lci masks its lines (`}`) in that job's step names and logs, GitHub
  does not (ADR 0034, #176 design).
- Exit-code rows (`rk-matcher`, `rk-min-matcherslash`): a step failed by a workflow command has `exit_code` 1 in
  lci's result; GitHub logs none (as in findings of the SB round).
- `last/<sha>.json` holds the job outputs that passed (for example the base64 of the secret with a newline): GitHub
  passes the same outputs.
