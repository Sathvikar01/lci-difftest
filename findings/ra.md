# RA: workflow-command annotations, problem matchers, step summaries (main 6a2dd183)

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree as main 6a2dd183). Source main
138b83f2 has no change in `internal/runner/matcher.go` or `annotation.go` after 6a2dd183, so it was not built.
Each lci leg ran `lci run --json --os-policy strict --no-cache --parallel 1` (harness). GitHub annotations were read
with `gh api repos/sankalphs/lci-difftest/check-runs/<job id>/annotations`; lci annotations from `result.json`
(`annotations[]`) in the run dir of the clone. An annotation without a file has path `.github` and a log line
number on GitHub; that is not compared.

5b2d0a9 had no matcher engine (#96: `::add-matcher::` was only logged; #356: a bad matcher file passed). So a
matcher difference where GitHub makes no annotation, or where GitHub passes the step, is a regression of main.

## 1. (main only) `::add-matcher::` fails for a matcher file with a UTF-8 BOM, comments, a trailing comma, single quotes or unquoted names; GitHub accepts it

- OS: both. Severity: medium (false red: the step fails; a BOM is what Windows PowerShell `Out-File -Encoding utf8`
  and many editors write).
- Minimal fixture: `ra-min-mbom` (two `continue-on-error` steps, outcomes printed as markers).
  ```yaml
  - uses: actions/checkout@v5
  - id: bom
    continue-on-error: true
    run: |
      echo "::add-matcher::.github/m/bom.json"
      echo "MB1 bom matcher works"
  - id: comment
    continue-on-error: true
    run: |
      echo "::add-matcher::.github/m/comment.json"
      echo "MC1 comment matcher works"
  ```
  `bom.json` = bytes `EF BB BF` + `{"problemMatcher":[{"owner":"mb","severity":"notice","pattern":[{"regexp":"^MB1 (.*)$","message":1}]}]}`;
  `comment.json` = the line `// problem matcher for MC1` + the same JSON with owner `mc` and `^MC1 (.*)$`.
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228585792, jobs 151446871067
  ubuntu / 151446871346 windows): both steps `success`; notices `bom matcher works` and `comment matcher works`.
- Actual (lci, Windows and Linux): both steps `failure` (exit 1) with `Unable to process command
  '::add-matcher::.github/m/bom.json' successfully.` and `invalid character '﻿' looking for beginning of value`
  (comment file: `invalid character '/' looking for beginning of value`); no notice.
- More cases (`ra-mfile`, run https://github.com/sankalphs/lci-difftest/actions/runs/49227479046, jobs
  151443239456 ubuntu / 151443239909 windows): a trailing comma (`{"message": 1,},],}`), single-quoted strings
  and unquoted property names also pass on GitHub with a working matcher, and fail in lci (`invalid character '}'
  looking for beginning of object key string`, `invalid character '\''`, `invalid character 'p'`).
- Cause: `internal/runner/matcher.go:378` reads the file with Go `encoding/json` (strict). The runner loads it with
  `File.ReadAllText` (drops the BOM) and Newtonsoft.Json, which accepts comments, trailing commas, single quotes
  and unquoted names (the same reader rules as #81).
- Duplicate check: #356 (closed) is the opposite direction (bad file passes); #81 (closed) is fromJSON. None for
  matcher files that GitHub accepts.

## 2. (main only) A multi-line problem matcher keeps a partial match across an unrelated output line: lci makes an annotation that GitHub does not make

- OS: both. Severity: medium (false error annotations in `result.annotations` and the `step.annotation` events).
- Minimal fixture: `ra-min-mstate`. Matcher (3 patterns): `^ML1 FILE (\S+)$` (file 1), `^ML1 LINE (\d+)$`
  (line 1), `^ML1 MSG (.*)$` (message 1).
  ```yaml
  - uses: actions/checkout@v5
  - run: |
      echo "::add-matcher::.github/m/ml.json"
      printf '%s\n' 'ML1 FILE a.txt' 'ML1 LINE 2' 'ML1 MSG consecutive'
      printf '%s\n' 'ML1 FILE a.txt' 'ML1 LINE 3' 'other output' 'ML1 MSG after other line'
  ```
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228593959, jobs 151446899961 /
  151446900220): one error annotation, `consecutive` at `a.txt` line 2.
- Actual (lci, both hosts): two errors: `consecutive` (a.txt:2) and `after other line` (a.txt:3).
- `ra-match1` (run https://github.com/sankalphs/lci-difftest/actions/runs/49227469073, job m2) shows a second
  form: `ML1 FILE a.txt`, `ML1 LINE 7`, `ML1 FILE sub/a.txt`, `ML1 MSG refile2` gives no annotation on GitHub;
  lci gives `refile2` at `a.txt` line 7 (the stale pattern 2 match).
- Cause: `internal/runner/matcher.go:253` (`matcherRun.match`): when the running match of pattern `i-1` is nil,
  pattern `i` is skipped and its stored state stays, so a match of pattern 2 lives on after a line that matched
  nothing. On GitHub the patterns must match consecutive lines: the state of pattern `i` is cleared when the line
  before did not continue the match.
- Duplicate check: "matcher", "multi-line matcher" on both repos: none.

## 3. (main only) Problem matchers read output lines with ANSI color codes removed; GitHub matches the raw line, so a colored line makes an annotation only in lci

- OS: both. Severity: low-medium (extra annotations from colored compiler or linter output; ADR 0137 says the
  runner removes `ESC[...m`, but GitHub does not).
- Minimal fixture: `ra-min-mcolor`. Matchers: `^CL1 (.*)$`, `^CL2 (\w+) inside (\w+) end$`, `^CL3 (.*)$`
  (warning, message 1).
  ```yaml
  - run: |
      echo "::add-matcher::.github/m/color.json"
      printf '\033[31mCL1 red anchored\033[0m\n'
      printf 'CL2 \033[1;31mbold inside\033[0m end\n'
      printf 'CL3 plain control\n'
  ```
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228608241, jobs 151446949416 /
  151446948997): one warning, `plain control`. The GitHub log shows the CL1 line raw (`ESC[31mCL1 red anchored
  ESC[0m`), not as `##[warning]`.
- Actual (lci, both hosts): two warnings, `red anchored` and `plain control`. (CL2 matches on neither side.)
- Cause: `internal/runner/matcher.go:306-308` (`matchLine`) removes `\x1b\[[0-9;]*m` before matching.
- Duplicate check: "color", "ANSI" on both repos: none for matchers.

## 4. (main only) Legacy `##[group]`, `##[endgroup]` and `##[debug]` lines are read by problem matchers in lci; GitHub runs them as commands and matches nothing

- OS: both. Severity: low (extra annotations).
- Minimal fixture: `ra-min-mlegacy`. Matcher `LG1 (.*)$` (not anchored, notice, message 1).
  ```yaml
  - uses: actions/checkout@v5
  - run: |
      echo "::add-matcher::.github/m/lg.json"
      echo '##[group]LG1 legacy group'
      echo '##[endgroup]'
      echo '##[debug]LG1 legacy debug'
      echo '##[section]LG1 legacy section (not a command)'
  ```
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228616197, jobs 151446976879 /
  151446976649): one notice, `legacy section (not a command)` (`section` is no runner command). The log shows a
  real group `##[group]LG1 legacy group`; the debug line is hidden.
- Actual (lci, both hosts): three notices: `legacy group`, `legacy debug`, `legacy section (not a command)`. The same
  happens for `x ##[debug]...` in the middle of a line (`ra-match1`, job m1). The `::group::` and `::debug::` forms
  match on both sides (no annotation).
- Cause: `internal/runner/output.go:991-1004` at 6a2dd183 (1039-1054 at 138b83f2), `parseCommand`: the legacy form
  is a command only when its name is in `workflowCommands`, which has no `group`, `endgroup` or `debug`; so `isCmd`
  stays false and `matchLine` reads the line (`output.go:669` at 6a2dd183, 717 at 138b83f2). The runner's `ActionCommand.TryParse` accepts every registered
  command in the `##[name]` form.
- Duplicate check: #409 (closed) is about legacy commands over 64 KiB; none for this.

## 5. Two problem matchers of one file that both match a line: GitHub uses the last matcher of the file, lci the first

- OS: both. Severity: low (wrong level or message when two matchers of one file match the same line).
- Minimal fixture: `ra-min-morder`. `two.json` = matchers `first` (warning) and `second` (notice), both
  `^MO1 (.*)$` message 1.
  ```yaml
  - uses: actions/checkout@v5
  - run: |
      echo "::add-matcher::.github/m/two.json"
      echo 'MO1 which matcher'
  ```
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228601351, jobs 151446925633 /
  151446925272): one notice `which matcher` (matcher `second`).
- Actual (lci, both hosts): one warning `which matcher` (matcher `first`).
- Across files the order matches (newest file first, owner replace ignoring case, `::remove-matcher owner=` and by
  file: `ra-match1` job m2 step `order`).
- Cause: `internal/runner/matcher.go:157-166` (`problemMatchers.add`) keeps file order inside the new block; the
  runner's result is the reverse for matchers of one file.
- Duplicate check: none.

## 6. Problem matcher regexes use Go rules, not .NET: named groups are numbered in another order; `\s`, `.`, `[[:digit:]]`, `[a-z-[aeiou]]` and `(?i)` differ

- OS: both. Severity: medium for named groups (a matcher that mixes named and unnamed groups reads the wrong
  groups: wrong file, line and message), low for the rest. These patterns compile in both engines, so this is not
  the documented "Go cannot compile it" gap of ADR 0137.
- Minimal fixture: `ra-min-mregex` (one matcher per case):
  | regexp | line | GitHub | lci |
  |---|---|---|---|
  | `^RN1 (?<f>[^:]+):(\d+): (.*)$`, line 1, message 2, file 3 | `RN1 a.txt:4: named and numbered groups` | warning `named and numbered groups` at a.txt:4 (.NET numbers unnamed groups first, then named) | warning `4`, no file, no line (Go numbers left to right) |
  | `^RV1\s(.*)$` | `RV1` + `\v` + `vertical tab` | warning `vertical tab` | none (Go `\s` has no `\v`) |
  | `^RD1 (.)x$` | `RD1 😀x` | none (`.` is one UTF-16 unit) | notice `😀` |
  | `^RP1 ([[:digit:]]+) (.*)$`, message 2 | `RP1 12 posix class` | none | notice `posix class` |
  | `^RX1 ([a-z-[aeiou]]+)$` | `RX1 bcd` | notice `bcd` (class subtraction) | none |
  | `(?i)^RK2 s(.*)$` | `RK2 ſold` (U+017F) | none | notice `old` |
- Evidence: GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228623445 (jobs 151447001842 /
  151447002102). Unicode digits (`\d` on `١٢`), `\w` on `café` and `\s` on U+00A0 match on neither side
  (`ra-match1`), so GitHub's classes are ASCII here too.
- 5b2d0a9 made no matcher annotation at all, so the extra lci annotations (`.`, POSIX class, `ſ`) are new on main;
  the missing ones were part of #96.
- Cause: `internal/runner/matcher.go:392` compiles the .NET expression with Go `regexp.Compile`; the group
  indexes (`jsonIndex`) are used as Go submatch indexes.
- Duplicate check: none ("named group", "regexp matcher" on both repos).

## 7. (low) A negative annotation `line`, `endLine` or `col` is kept by GitHub; lci reports 0 (no location)

- OS: both. Severity: low.
- Minimal fixture: `ra-min-negline` (no checkout).
  ```yaml
  - run: |
      echo '::notice file=a.txt,line=-1::N1 line minus one'
      echo '::notice file=a.txt,line=2,col=-3::N2 col minus three'
      echo '::notice file=a.txt,line=-5,endLine=-2::N3 negative range'
  ```
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228630785, jobs 151447026885 /
  151447027305): N1 start_line -1, end_line -1; N2 line 2, start/end column -3; N3 start_line -5, end_line -2.
- Actual (lci, both hosts): N1 and N3 with line 0 and end_line 0; N2 with col 0. `line=0` matches (both 0).
- Cause: `internal/runner/annotation.go:146` (`annotationRange` `keep`) turns a negative value into 0; the runner's
  `int.TryParse` accepts the sign and passes the value on. Same code on 5b2d0a9 (not a regression).
- Duplicate check: #244 (closed, int32 overflow) is another value; none for negative values.

## 8. (low) An annotation `title` longer than 1024 characters: GitHub cuts it to 1024; lci keeps the whole title

- OS: both. Severity: low.
- Minimal fixture: `ra-ann2` (no checkout), step `long`:
  `echo "::notice title=$(head -c 1100 /dev/zero | tr '\0' t)::L5 longer title"`.
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228646331, jobs 151447080738 /
  151447081096): title of 1024 `t`.
- Actual (lci, both hosts): title of 1100 `t`. A title of 300, a file of 304 characters, and messages of 5000,
  70003, 4096 and 4097 characters match (messages cut to 4096 on both sides).
- Cause: `internal/runner/annotation.go:187` cuts only the message (`cutUTF16(..., maxAnnotationChars)`).
- Duplicate check: #203 (closed) is the message cut and the counts; none for the title.

## 9. (low) An annotation message cut at 4096 inside a surrogate pair makes GitHub fail the job and drop its annotations; lci cuts before the pair and passes

- OS: both. Severity: low (false green; the cause is a GitHub runner defect, but the job result differs).
- Minimal fixture: `ra-min-surrogate` (no checkout).
  ```yaml
  - run: |
      echo '::notice::S0 before'
      printf '::notice::S1-%s\xf0\x9f\x98\x80tail\n' "$(head -c 4092 /dev/zero | tr '\0' x)"
  - run: echo '::notice::S2 next step'
  ```
- Expected (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49228638695, jobs 151447054000 /
  151447053568): every step `success`, but the job is `failure`. Its only annotation is an error
  `System.AggregateException: One or more errors occurred. (Unable to translate Unicode character \uD83D at index
  802 to specified code page.) ...` (`EncoderFallbackException` in the step record upload). S0, S1 and S2 are lost.
- Actual (lci, both hosts): job `success`; three notices (S1 cut to 4095 characters before the emoji).
- Cause: GitHub cuts the message to 4096 UTF-16 units and leaves a lone high surrogate. lci
  `internal/runner/annotation.go:216` (`cutUTF16`) cuts on a rune boundary. Whether lci should copy this failure is a
  design question; it is reported because a green lci run can be red on GitHub.
- Duplicate check: none.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| ra-match1 (matcher engine sweep) | markers MATCH; annotations: findings 2, 3, 4, 5, 6 + note fromPath `/` | same |
| ra-mfile (matcher file checks) | finding 1; #356 comment cases | same |
| ra-ann1 (annotation properties, caps, long) | props/caps/capcomp MATCH except finding 7; long job: finding 9 | same |
| ra-sum1 (step summaries) | MATCH | MATCH |
| ra-ann2 | finding 8 | finding 8 |
| ra-min-mbom | finding 1 | finding 1 |
| ra-min-mstate | finding 2 | finding 2 |
| ra-min-mcolor | finding 3 | finding 3 |
| ra-min-mlegacy | finding 4 | finding 4 |
| ra-min-morder | finding 5 | finding 5 |
| ra-min-mregex | finding 6 | finding 6 |
| ra-min-negline | finding 7 | finding 7 |
| ra-min-surrogate | finding 9 | finding 9 |

## Comment candidates

- **#356** (checked on main 6a2dd183): `::add-matcher::` still passes in lci (step `success`, matcher active) for
  matcher files that GitHub refuses with `Unable to process command '::add-matcher::<file>' successfully.` and the
  reason below (fixture `ra-mfile`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49227479046,
  jobs 151443239456 / 151443239909 / 151443239809 / 151443239944; each case is a `continue-on-error` step: outcome
  `failure` on GitHub, `success` in lci on Windows and Linux):
  - matcher `"severity": "fatal"`: `Matcher 'rf-sev' contains unexpected default severity 'fatal'`;
  - two patterns set `file`: `The property 'file' is set twice`;
  - `"message": 5` with one group: `The property 'message' is set to 5 which is out of range`; `"line": -1`:
    `The property 'line' is set to -1 which is out of range`;
  - last pattern `"loop": true` without `message`: `The loop pattern must set 'message'`;
  - two matchers with the same owner in one file, also in another case (`rf-dupc` / `RF-DUPC`):
    `Duplicate owner name 'rf-dup'` / `Duplicate owner name 'RF-DUPC'`;
  - `"loop": "yes"`: `Could not convert string to boolean: yes. Path 'problemMatcher[0].pattern[1].loop' ...`;
  - `"line": 1.5`: `Input string '1.5' is not a valid integer. Path '...line' ...`; `"line": "abc"`:
    `Could not convert string to integer: abc. ...`.
  lci `internal/runner/matcher.go:446` (`checkMatcher`) checks only owner, patterns, loop position, regex syntax and
  a message. Files that both sides refuse (bad JSON, `pattern` as an object, a directory, a missing file,
  `remove-matcher` with a bad or missing file) match in result; only the reason text differs (Go texts such as
  `read .../.github/rf: is a directory` and `json: cannot unmarshal object ...`, GitHub `Access to the path '...' is
  denied.` and `Cannot deserialize the current JSON object ...`).

## Notes

- `fromPath` of exactly `/`: GitHub's `Path.GetDirectoryName("/")` is null, so the file stays relative to the
  workspace (`from root slash` at `a.txt`); lci joins it to `/` and drops the file (`ra-match1`, job m1 step
  `from`, `internal/runner/matcher.go:546-553`). Contrived; not written as a finding.
- A matcher file name for a nested repository with `url = https://github.com/sankalphs/lci-difftest.git` (`.git`
  suffix) drops the file on both sides (runner pattern compare); `ssh` and upper-case URLs keep it on both.
- Step summary over 1 MiB: not tested (BRIEF: it hangs the GitHub job). Summary text cannot be read from GitHub, so
  `ra-sum1` compares only step results and annotations.
- A job without `actions/checkout`: on GitHub a matcher file under the workspace has no `.git/config` and is
  dropped; in lci the workspace is always the repository (ADR 0040, ADR 0137). Design, not tested as a finding.
- 138b83f2 changes in this area (`ed78ba36` shell-not-found annotation, `b25691a5` mask patterns) were not built
  or tested.

## Checked and matching

- Matchers (`ra-match1`, both OSes): file kept only when it exists; `./sub/../a.txt` and an absolute workspace path
  become `a.txt`; a file in `RUNNER_TEMP` is dropped; `007` is line 7, `+3` and `99999999999` give no line; a blank
  message gives no annotation; trailing spaces of the message stay; stderr lines and a `\r\n` line match; nested
  `.git/config` with the same URL (also upper case, `git@` form) gives a path relative to that dir, another URL
  drops the file; severity from a group (`ERROR`, `Notice`, `eRrOr`, empty = matcher default), unknown severity
  (`info`, ` warning`) falls through to the next matcher; a `code` group gives no title; `fromPath` with a dir,
  without a dir, empty, `../`, backslash, absolute dir, absolute file, trailing `/`; matchers stay for later steps
  and composite inner steps, a matcher added in a composite applies after it; no matcher in another job;
  `::debug::`, `::group::`, `::Debug::`, indented `::debug::` are not read; `::unknowncmd::` and lines while
  `::stop-commands::` is on are read; loop matchers (`loop: true`), owner replace ignoring case, newest file first,
  `::remove-matcher owner=` (case), `owner=nosuch`, remove by file, the same file added twice, `(?i)`, `\d`/`\w`/`\s`
  on non-ASCII (no match on both).
- Matcher files (`ra-mfile`): numeric owner, matcher severity `Warning`, `null` file content pass on both;
  backslash path on Linux fails on both, passes on Windows on both.
- Annotation properties (`ra-ann1` job props, 43 annotations, both OSes): ranges (lone `endLine`/`endColumn`,
  `endLine` < `line`, `endColumn` < `col`, cols dropped for multi-line or `03` vs `3`), `line=0`, `abc`, `+4`,
  ` 4 `, `1.5`, `1e3`, 2147483647 / 2147483648, property name case (`File=`, `LINE=`, `Title=`), unknown property,
  property escapes `%3A %2C %25 %0A`, data escapes (`%3A` stays), lower-case escapes stay, `::` in the message,
  empty and blank messages (none), empty `file=`, missing file, `./a.txt`, empty/spaced/repeated title, two spaces
  before properties, a space before a key, `::NOTICE::`, legacy `##[notice file=..;line=..;col=..]`, legacy
  escapes `%3B %5D`, legacy in mid line.
- Caps (`ra-ann1` jobs caps, capcomp): 12/11/11 in one step keep 10 per level; 70 in a job keep the first 50;
  a composite with 2 x 7 notices keeps 10.
- Step summaries (`ra-sum1`): composite inner summary, write then truncate, invalid UTF-8, blank only, UTF-16 with
  BOM, deleted file, summary plus annotation: same step results and annotations.

## Ruled out

- Error-text differences of refused matcher files (Go vs .NET messages): part of the #356 comment, not separate.
- `ra-ann1` job `long` failure on GitHub: finding 9 (surrogate cut), rerun without it as `ra-ann2`.
