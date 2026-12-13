# SB: neighbour cases of the runner fixes (workflow commands, file commands, masking, annotations)

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (both current main 6a2dd183).
Status: done.

## 1. (main only) Built-in mask patterns match more than GitHub's: a token, JWT, `Bearer` or `pwd=` inside a longer word is masked, and a job output that holds it is dropped

- OS: both (Windows lci abdb238b, WSL lci 6a2dd183). Severity: medium (a job output that GitHub passes is dropped,
  with a false "Skip output ... may contain secret" warning; the step log masks plain text). 5b2d0a9 had no built-in
  patterns and printed and passed all of these, as GitHub does: a regression of the #515 fix (cdf0e3aa, ADR 0130).
- GitHub runs: 49135296349 (minimal, `fixtures/sb-min-rxover`), 49134322136 (`sb-rx`), 49134959675 (`sb-rx2`). All the
  same on ubuntu-latest and windows-latest, and the same in lci on Windows and WSL.
- Text that GitHub leaves as is and lci masks (log lines, and job outputs):
  - a token with a letter, digit or `_` (also `é`) right before or after it: `x` + `ghp_` + 36 letters/digits,
    `ghp_` + 37 letters/digits, `_ghp_...`, `ghp_..._`, `npm_` + 37, `xv1.` + 40 hex, `v1.` + 41 hex
    (lci masks 36/40 characters and leaves the rest);
  - a JWT whose header does not start with `eyJhbGciOi` (base64 of `{"alg":`): `eyJhbGci.eyJzdWI.sig`,
    `eyJ` + 17 x `A` `.eyJ...` `.sig`; a JWT after a letter, digit, `_` or `é` (`x` + JWT);
  - `Bearer` after a letter, digit, `_` or `é`: `xBearer abc`, `1Bearer abc`, `_Bearer abc`;
  - `pwd=`/`password=` after a non-ASCII letter or digit (`épwd=x`, `Ñpwd=x`, fullwidth `１pwd=x`); an empty quoted
    value `password=""`; and the part of an unquoted value from a `'` or `"` on (`pwd=x'y` -> GitHub `***'y`, lci `***`).
- Job outputs (minimal fixture, job `r` prints the length of `needs.p.outputs.*`):
  `o_pre` = `x` + `ghp_` + 36: GitHub 41, lci 0; `o_xbearer` = `xBearer abc`: GitHub 11, lci 0;
  `o_emptyq` = `password=""`: GitHub 11, lci 0. lci logs `Skip output 'o_pre' since it may contain secret.`
- Minimal fixture (`fixtures/sb-min-rxover/.github/workflows/m.yml`, token built at run time):

```yaml
jobs:
  p:
    runs-on: ${{ matrix.os }}   # ubuntu-latest, windows-latest
    outputs:
      o_pre: ${{ steps.s.outputs.o_pre }}
      o_xbearer: ${{ steps.s.outputs.o_xbearer }}
      o_emptyq: ${{ steps.s.outputs.o_emptyq }}
    steps:
      - id: s
        shell: bash
        run: |
          T="gh""p_$(printf 'Ab1%.0s' {1..12})"     # ghp_ + 36 letters/digits
          echo "DIFF::over_prefix=[x$T]"            # GitHub: as is; lci: [x***]
          echo "DIFF::over_xbearer=[xBearer abc]"   # GitHub: as is; lci: [x***
          echo "DIFF::over_jwt=[ey""JhbGci.ey""JzdWI.sig]"   # GitHub: as is; lci: [***
          echo "DIFF::over_emptyq=[password=\"\" next]"      # GitHub: as is; lci: [*** next]
          { echo "o_pre=x$T"; echo "o_xbearer=xBearer abc"; echo 'o_emptyq=password=""'; } >> "$GITHUB_OUTPUT"
  r:
    needs: p
    runs-on: ${{ matrix.os }}
    steps:
      - env: {A: "${{ needs.p.outputs.o_pre }}", B: "${{ needs.p.outputs.o_xbearer }}", C: "${{ needs.p.outputs.o_emptyq }}"}
        shell: bash
        run: echo "DIFF::lens=${#A},${#B},${#C}"     # GitHub 41,11,11; lci 0,0,0
```

- Steps: `python harness/difftest.py all sb-min-rxover`, or in a clone of `fx/sb-min-rxover`: `lci run --json`.
- Rules seen on GitHub (`sb-rx`, `sb-rx2`): matches behave as .NET regexes with `\b` and Unicode `\w`/`\s`/`\d`
  (the runner's `RegexSecret` uses `new Regex(pattern)`): a token or JWT needs a non-word character (or the line
  start/end) on both sides; `-`, `.`, `:`, `/` count as boundaries (`-ghp_...-` -> `-***-`).
- Likely cause: `internal/runner/output.go` `maskPatterns` (about line 261): the token, JWT and Bearer regexes have no
  word boundaries; the JWT regex accepts any `eyJ` header; the pwd key check `(?:^|[^0-9a-z_])` is ASCII only; the
  quoted alternative `"[^"]*"` accepts `""`; the unquoted value `[^;\s]*` runs through `'` and `"`. Go's RE2 `\b`,
  `\w`, `\s` and `\d` are ASCII only, so the Unicode cases need explicit classes.
- Duplicate check: `gh issue list -R sankalphs/lci --state all` titles with mask/JWT/Bearer/pattern: only #512 and
  #515 (closed; they report the missing masks, not over-masking). ADR 0130 says "No run tested a longer token either:
  lci masks the first 36 (or 40) characters": an untested assumption, not a documented gap.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| sb-node | MATCH (markers, 12 annotations) | MATCH (same) | 49133662512 |
| sb-rx | finding 1 + #515 comment (18 of 65 cases differ) | same | 49134322136 |
| sb-jout | MATCH | MATCH | 49134328164 |
| sb-rx2 | finding 1 + #515 comment (29 of 68 cases + 4 job outputs) | same | 49134959675 |
| sb-ws | MATCH (exit-code row: lci result `exit_code` 1 for a step failed by a command, see Ruled out) | same | 49134966523 |
| sb-min-rxover | finding 1 (6 log cases, 3 job outputs), #515 comment (3 log cases, 1 job output) | same | 49135296349 |
| sb-comp | MATCH (markers); annotations: only the checkout@v4 Node 20 warning (#99) | MATCH (same) | 49133667354 |
| sb-echo2 | #241 comment (7 echo cases, 1 legacy echo line); raw legacy lines (Ruled out) | same | 49135461909 |
| sb-enc | key order only (Ruled out); python step fails on cp1252 on both, rerun as sb-enc2 | key order only | 49135466588 |
| sb-enc2 | key order only (Ruled out); values match for 6 shells | same | 49135740066 |
| sb-anncap | MATCH (markers); annotations: #359 comment (comp 22/34, nest 28/40, top MATCH 34) | same | 49135746618 |
| sb-min-ord | `toJSON` of a context sorts keys (ADR 0117, Ruled out); `.*` of step `m` matches | same | 49136151192 |
| sb-min-echo | #241 comment (`on` marker only on GitHub) | same | 49136159698 |
| sb-min-ord2 | #65 comment (`.*` of `::set-output` outputs sorted: `c`, `x` differ, `f` matches) | same | 49136489778 |
| sb-echo | broken (` #` YAML comment); replaced by sb-echo2, branch deleted | - | - |

## Comment candidates

- **#515** (checked on main 6a2dd183): some text that GitHub masks is still printed by lci, both OSes (GitHub runs
  49134322136, 49134959675, 49135296349; fixtures `sb-rx`, `sb-rx2`, `sb-min-rxover`):
  - `Bearer` and the token separated by any Unicode blank other than one space: a tab, two spaces, NBSP (U+00A0),
    U+3000, VT, FF (`Bearer<TAB>abc` -> GitHub `***`, lci as is). A job output `Bearer<TAB>abc` is dropped on GitHub,
    passed by lci (length 10).
  - `Bearer Bearer x`: GitHub `***` (the runner's `RegexSecret` restarts at match index + 1, so the second
    `Bearer x` overlaps the first match), lci `*** x`.
  - `ghs_` + 36 letters/digits followed by `.` and more: GitHub masks the dot and the rest (`ghs_...36.x` -> `***`,
    `ghs_...36.ghp_...36` -> `***`), lci `***.x`. Only `ghs_`: `ghp_`/`gho_`/`npm_`/`v1.` + `.x` keep `.x` on both.
  - URL credentials with a non-ASCII digit (.NET `\d`): `https://u٣:p@h`, `https://u:p٣@h`, `h٣tps://u:p@h`, fullwidth
    `https://u３:p@h`: GitHub `***h`, lci as is.
  - Over-masking in the other direction (lci masks what GitHub keeps) is finding 1 in `findings/sb.md` (main only).
- **#241** (checked on main 6a2dd183): `::echo::on` still has no effect on the log in lci, both OSes (GitHub runs
  https://github.com/sankalphs/lci-difftest/actions/runs/49136159698 (minimal, fixture `sb-min-echo`), 49135461909
  (fixture `sb-echo2`, 21 cases)). After `::echo::on` the runner (`ActionCommandManager.TryProcessCommand`) logs each
  later command line of the step except add-mask, debug and annotations, until `::echo::off` or the end of the step.
  lci never logs them: `internal/runner/output.go` `command()` only checks the value. Low (log text only; the
  commands still run, outputs match). Minimal case, `shell: bash`:

  ```yaml
      - id: on
        run: |
          echo '::echo::on'
          echo 'DIFF::on=x ##[set-output name=o]v'
      - id: off
        run: |
          echo 'DIFF::off=x ##[set-output name=o]v'
  ```

  GitHub logs the line `DIFF::on=x ##[set-output name=o]v`, lci does not; neither logs `DIFF::off=...`; both set
  `o=v` for both steps. sb-echo2 cases with the same cause: legacy set-output, save-state, set-env, add-path, a bad
  set-output, a V2 set-output, and a set-output after a stop/resume. One case goes the other way: a legacy
  `x ##[echo]on` line is logged raw by lci, not by GitHub. ADR 0033 names only the #241 value check. Log text only,
  like the raw legacy lines in Ruled out, so it can be dropped if log presentation is out of scope.
- **#65** (checked on main 6a2dd183): `steps.<id>.outputs.*` still lists the `::set-output` outputs in sorted order,
  not in write order, both OSes (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49136489778,
  fixture `sb-min-ord2`). ADR 0117 says the filter gives the outputs "in the order in which the step wrote them";
  GITHUB_OUTPUT entries do (`f`: `1,2` on both), command outputs do not:

  ```yaml
      - id: c
        run: |
          echo "::set-output name=zz::1"
          echo "::set-output name=aa::2"
      - id: x
        run: |
          echo "::set-output name=zz::1"
          echo "aa=2" >> "$GITHUB_OUTPUT"
          echo "::set-output name=mm::3"
      - run: |
          echo 'DIFF::c=${{ join(steps.c.outputs.*, ',') }}'
          echo 'DIFF::x=${{ join(steps.x.outputs.*, ',') }}'
  ```

  GitHub `c=1,2`, `x=1,3,2` (command outputs in write order, then the file entries); lci `c=2,1`, `x=3,1,2`. Likely
  cause: `internal/runner/step.go:718` `readFileCommands` adds `out.outputs` (a map) through `sortedKeys`, so
  `outputOrder` gets the command outputs sorted. Not a regression: 5b2d0a9 sorted all keys (the #65 case itself).
- **#359** (checked on main 6a2dd183): the post steps of a composite action still keep 10 annotations per level for
  each inner action, not for the whole post step, both OSes (GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49135746618, fixture `sb-anncap`). A local composite `c` uses
  a local node action `p` two times (tags `c1`, `c2`); the post of `p` writes 8 `::warning::` and 8 `::notice::` lines.
  GitHub keeps 10 warnings and 10 notices for the composite's posts together (all 8 of `c2`, whose post runs first,
  then 2 of `c1`), plus the 2 main warnings: 22 job annotations. lci keeps all 16 of each: 34 (`post warning c1 3..8` and
  `post notice c1 3..8` only in lci). The same with the composite one level deeper (the action at `.github/actions/c2`
  uses `c`, plus 6 run-step warnings): GitHub 28, lci 40. Two top-level uses of `p` (two post steps) match (34). Likely cause:
  `internal/runner/action.go` `runGroupPost`/`postExec` give each inner post its own `stepOutput`, so the `annCount`
  that step.go shares for a composite main step is not shared in the post group (the post group came with ef7c8313,
  after 5b2d0a9).

## Notes

- Keep branch `fx/sb-node`: its workflow uses the action from that branch (self reference).

- WSL additions: pwsh 7.5.4 user-local in `~/.local/pwsh` (185 MB, link `~/.local/bin/pwsh`), root apt `libicu78`.

## Checked and matching

- sb-node (remote node action `sankalphs/lci-difftest/.github/actions/n@fx/sb-node` with pre/main/post, two
  instances A and B, both OSes): STATE_ from pre (file command and `::save-state::`) is visible in main, main state in
  post (multi-line heredoc value too); pre GITHUB_ENV/GITHUB_PATH reach the next pre and main; a post's GITHUB_ENV and
  GITHUB_PATH reach the next post (reverse order); a main-step GITHUB_ENV reaches the posts; `::add-mask::` in pre,
  main and post masks all later steps; `::stop-commands::` without resume in pre ends with the pre (a later
  add-mask in pre is not run; main runs commands); pre and post step outputs do not reach `steps.<id>.outputs`
  (`pout`, `pout2`, `post_out` empty); annotations from pre/main/post (title, file, line) match.
- sb-comp (local composite with bash, pwsh, python, sh run steps and an inner node action; both OSes): masks from each
  inner step (stdout and pwsh stderr add-mask) apply to the next inner and outer steps; an unresumed
  `::stop-commands::` in an inner step ends with that inner step; `::set-output` after it is not run; GITHUB_ENV of
  inner steps reaches later inner steps (python sees bash and pwsh values) and outer steps; composite outputs from
  GITHUB_OUTPUT, `::set-output`, a python CRLF heredoc (`x\r\ny\r`), pwsh `Add-Content` non-ASCII, a node action
  heredoc; a node stdout command without a final newline; a node stderr `::warning::`.

## Ruled out

- sb-comp annotations: GitHub adds a Node 20 deprecation warning for `actions/checkout@v4` (runner-made annotation,
  open #99). Later fixtures use `actions/checkout@v5`.
- sb-ws exit-code row: a step that fails because of a bad command (`::echo::on\x1f`) has `exit_code` 1 in the lci
  result JSON; GitHub logs no exit code for it. The step result, the annotation and the markers match. This is a field
  of lci's own result, not a workflow-visible difference.
- Legacy `##[debug]`, `##[group]`, `##[endgroup]`, `##[warning]`, `##[notice]`, `##[error]` lines with text before the
  command (sb-echo2 e2, e6, e12-e17): lci logs the raw line, GitHub drops it or shows only the rendered command.
  Presentation only (same judgment as the earlier o and ym findings); the annotations and outputs match.
- `toJSON` of a context sorts its keys; GitHub keeps the runner's order (fixtures `sb-enc`, `sb-enc2`, `sb-min-ord`;
  GitHub runs 49135466588, 49135740066, 49136151192; both OSes). `toJSON(steps.<id>.outputs)`: GitHub lists the
  `::set-output` outputs first, then the GITHUB_OUTPUT entries, each in write order (`{"zz":"1","aa":"2"}`); lci sorts
  (`{"aa":"2","zz":"1"}`). Also `toJSON(env)` and `toJSON(steps.<id>)` (GitHub `outputs, outcome, conclusion`).
  ADR 0117 documents it: "`toJSON` of a context still sorts its keys". The `.*` filter order is a
  different case: see the #65 comment candidate. The values of all sb-enc/sb-enc2 outputs (non-ASCII through bash,
  pwsh, python, node, powershell 5, cmd) match.
- The harness splits marker lines on `\x0b`/`\x0c` (Python `splitlines`), so two sb-ws cases show a split marker on
  both sides. Harness artifact; the values match.
