# RD findings: hashFiles() and @actions/glob semantics on current main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Main 138b83f2
changes `internal/expr/hashfiles.go` only on Windows (82795493, #622: the walk root becomes a `\\?\` path). It was
built offline for Windows and run on the Windows legs of the fixtures that differ (see Notes). On Linux the
hashFiles code of 138b83f2 is the same as 6a2dd183, so it was not built for Linux.

Method:
- Regression sweep: 16 earlier hashFiles fixtures copied from their `fx/` branches as `rd-r-*`. Old results (5b2d0a9)
  are the `out/<old name>/report.md` files.
- Generated cases: `fixtures/rd-gen1/gen.py` writes one step per case (`continue-on-error: true`); each prints
  `DIFF::<case>=<hashFiles value>`, and a last step prints every outcome as `DIFF::o.<case>`. `mk.py` makes the
  tree at run time (fixed bytes). 128 cases: absolute patterns, Windows drive/rooted/UNC forms, classes and
  ranges, `**` forms, file-as-directory patterns, walk order, `!` order, comments/blank/multi-line text, dot
  files and `.git`, odd names, argument forms, links (Linux), case, permissions, composite action,
  working-directory, step if/name/timeout. `rd-gen2`: composite action without hashFiles in `outputs:`,
  `--follow-symbolic-links` with a link to an unreadable directory. `rd-jobctx`: hashFiles in job-level and
  workflow-level fields (one workflow file each).
- GitHub runs: rd-gen1 https://github.com/sankalphs/lci-difftest/actions/runs/49232522399, rd-r-xs-fuzz2
  https://github.com/sankalphs/lci-difftest/actions/runs/49231842368.

## 1. (main only) Linux: hashFiles fails on an unreadable directory that the pattern cannot match (`p/*.txt` beside an unreadable `p/locked/`); GitHub passes

- OS: linux (Windows has no unreadable directory from `chmod 000`).
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49232843535 (ubuntu job
  https://github.com/sankalphs/lci-difftest/actions/runs/49232843535/job/151460622294).
- Minimal fixture: `rd-min-permsib`

```yaml
on: push
jobs:
  m:
    runs-on: ubuntu-latest
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - run: |
          mkdir -p p/locked locked
          echo ok > p/ok.txt; echo x > p/locked/x.txt; echo r > root.txt; echo y > locked/y.txt
          chmod 000 p/locked locked
      - id: s1
        continue-on-error: true
        run: echo "DIFF::s1=${{ hashFiles('p/*.txt') }}"
      - id: s2
        continue-on-error: true
        run: echo "DIFF::s2=${{ hashFiles('*.txt') }}"
      - id: s3
        continue-on-error: true
        run: echo "DIFF::s3=${{ hashFiles('p/o?.txt') }}"
      - id: s4
        continue-on-error: true
        run: echo "DIFF::s4=${{ hashFiles('**/ok.txt') }}"
      - id: s5
        continue-on-error: true
        run: echo "DIFF::s5=${{ hashFiles('p/ok.txt') }}"
      - if: always()
        run: |
          echo "DIFF::o=${{ steps.s1.outcome }} ${{ steps.s2.outcome }} ${{ steps.s3.outcome }} ${{ steps.s4.outcome }} ${{ steps.s5.outcome }}"
          chmod 755 p/locked locked
```

- Repro: push the fixture; run `lci run --json --no-cache` in the clone on Linux.
- Expected (GitHub): `s1=5ea5055a...` (the file `p/ok.txt`), `s2=d5e3b3f9...` (`root.txt`), `s3=5ea5055a...`;
  `o=success success success failure success`. Only `**/ok.txt` fails (EACCES): GitHub reads a directory only when
  a pattern matches it or can still match below it (`partialMatch` in @actions/glob). `p/*.txt` cannot match below
  `p/locked`, and `*.txt` cannot match below `locked`, so GitHub never reads them.
- Actual (lci): `o=failure failure failure failure success`: s1, s2 and s3 fail the expression on the unreadable
  directory. Only a literal path (s5) passes. Step logs (`lci logs m.yml/m --leg 0 --step 3`, `--step 4`):
  `##[error]run: expression "hashFiles('p/*.txt')": hashFiles: open ~/<clone>/p/locked: permission denied`,
  `##[error]run: expression "hashFiles('*.txt')": hashFiles: open ~/<clone>/locked: permission denied`.
- Regression: lci 5b2d0a9 skipped unreadable directories and gave GitHub's values for s1-s3 (it passed s4 too,
  which #273 fixed). Commit 82e19245 "fix(expr): hashFiles fails on a directory it can not read" (#273) made every
  unreadable directory under a search path fail. The earlier xs-fuzz2 case `q04` (`hashFiles('p/*.txt')` beside
  `p/perm` with mode 000) matched on 5b2d0a9 and now fails on main
  (https://github.com/sankalphs/lci-difftest/actions/runs/49231842368).
- Same with `--follow-symbolic-links` (fixture `rd-gen2`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49233335117, ubuntu job
  https://github.com/sankalphs/lci-difftest/actions/runs/49233335117/job/151462200709): with `lk2` a link to a
  directory of mode 000 under RUNNER_TEMP, `hashFiles('--follow-symbolic-links', '*.txt')` is `d5e3b3f9...`
  (`root.txt`) on GitHub; lci fails the step (`f1`). `t/*.txt` and `root.txt` + `t/**` with the option match.
- Likely cause: `internal/expr/hashfiles.go` `keepDir` / `onSearchLine` (lines 223-226, 636-646): a directory is
  read when it lies under a search path. GitHub also needs the directory path to partly match an include pattern.
- Severity: medium (false red). A workspace often holds a directory that the job user cannot read, for example
  a database data directory that a service container made (mode 700, other owner). Then every hashFiles pattern
  with a wildcard in its first segment (`*.lock`, `requirements*.txt`) fails the step in lci, and passes on GitHub.
- Duplicates: #273 (closed; this is the other side of its fix). No open issue.

## 2. hashFiles ignores an absolute pattern that starts above the workspace (`${{ runner.workspace }}/*/x`, `${{ github.workspace }}*/x`); GitHub hashes the workspace files

- OS: both.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49232851442 (windows job
  https://github.com/sankalphs/lci-difftest/actions/runs/49232851442/job/151460647530, ubuntu job
  https://github.com/sankalphs/lci-difftest/actions/runs/49232851442/job/151460647951).
- Minimal fixture: `rd-min-absup`

```yaml
on: push
jobs:
  m:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p t; echo a > t/a.txt; echo u > "abs-$GITHUB_SHA.txt"
      - run: echo "DIFF::u1=${{ hashFiles(format('{0}/*/abs-{1}.txt', runner.workspace, github.sha)) }}"
      - run: echo "DIFF::u2=${{ hashFiles(format('{0}*/abs-{1}.txt', github.workspace, github.sha)) }}"
      - run: echo "DIFF::u3=${{ hashFiles('t/a.txt', 'abs-*.txt', format('!{0}/*/abs-{1}.txt', runner.workspace, github.sha)) }}"
      - run: echo "DIFF::u4=${{ hashFiles(format('{0}/abs-{1}.txt', github.workspace, github.sha)) }}"
      - run: echo "DIFF::u5=${{ hashFiles('t/a.txt') }}"
```

- Repro: push the fixture; run `lci run --json --no-cache` in the clone (Windows and Linux).
- Expected (GitHub, both OSes): `u1=u2=u4=a435696f...` (the file `abs-<sha>.txt` in the workspace),
  `u3=u5=225f1bbb...` (the `!` pattern takes `abs-<sha>.txt` out). @actions/glob walks the literal prefix of an
  absolute pattern (here `runner.workspace`, the parent of the workspace), and the runner's hashFiles script drops
  only the files that are not under GITHUB_WORKSPACE.
- Actual (lci, both hosts): `u1=''`, `u2=''`, `u3=ab461f7d...` (the exclusion is dropped, so `abs-<sha>.txt` is
  hashed too). `u4` (absolute pattern under the workspace) matches.
- Also (rd-gen1 `abs_up_dstar`, `abs_ws_glob`, `abs_up_neg`, same values on both OSes): a `**` form
  `format('{0}/*/**/abs-{1}.txt', runner.workspace, github.sha)` is `''` in lci.
- Likely cause: `internal/expr/hashfiles.go:125-141`: an absolute pattern that does not start with the workspace
  path is skipped (`continue`), for include and exclude patterns. ADR 0088 says "other absolute patterns match
  nothing (GitHub ignores files outside GITHUB_WORKSPACE)"; GitHub ignores only the files outside, not the
  patterns, so a pattern above the workspace still matches the workspace files.
- Related (same code, Linux, rd-gen1 `perm_out`): `hashFiles(format('{0}/rdun/**', runner.temp))` over a directory
  with mode 000 under RUNNER_TEMP fails on GitHub (EACCES); lci gives `''` and passes, because it does not walk an
  absolute pattern outside the workspace.
- Not a regression: 5b2d0a9 has the same skip (`internal/expr/hashfiles.go:86` of 5b2d0a9).
- Related, not confirmed on a minimal fixture: the `perm_out` case above is a false green.
- Severity: low.
- Duplicates: none (#277 is `~`; Sathvikar01/lci#809 was the case of the workspace prefix).

## 3. (low, Windows) hashFiles: a drive-relative pattern (`D:t/a.txt`, `D:`) is the workspace on GitHub; lci matches nothing

- OS: windows.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49232858464 (windows job
  https://github.com/sankalphs/lci-difftest/actions/runs/49232858464/job/151460670250).
- Minimal fixture: `rd-min-winroot`

```yaml
    runs-on: windows-latest
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - run: mkdir -p t; echo a > t/a.txt; echo b > t/b.txt
      - id: drv
        run: echo "d=${GITHUB_WORKSPACE:0:2}" >> "$GITHUB_OUTPUT"   # D: on GitHub, C: in lci on the host
      - run: echo "DIFF::d1=${{ hashFiles(format('{0}t/a.txt', steps.drv.outputs.d)) }}"
      - run: echo "DIFF::d2=${{ hashFiles(format('{0}t/*', steps.drv.outputs.d)) }}"
      - run: echo "DIFF::d3=${{ hashFiles(steps.drv.outputs.d) == hashFiles('.') }}"
      - run: echo "DIFF::d4=${{ hashFiles('t/*') }}"
      - id: unc
        continue-on-error: true
        run: echo "DIFF::unc=${{ hashFiles('//*/rdshare/x.txt') }}"
```

- Repro: push the fixture; run `lci run --json --no-cache` in the clone on Windows.
- Expected (GitHub): `d1=225f1bbb...` (`t/a.txt`), `d2=d4=6ec7b73f...`, `d3=true`. @actions/glob
  (`ensureAbsoluteRoot`) makes `<drive>:x` the path `x` under the current directory of that drive when the drive is
  the drive of the current directory (the workspace), and `<drive>:` the current directory. The `unc` step fails:
  `hashFiles('//*/rdshare/x.txt') failed` (@actions/glob refuses a glob in the UNC root segment).
- Actual (lci): `d1=''`, `d2=''`, `d3=false`; the `unc` step passes with `''`.
- Likely cause: `internal/expr/hashfiles.go:125-141`: `C:t/a.txt` is neither absolute nor rooted for Go, so it is a
  relative pattern for a file named `c:t/a.txt`; a UNC pattern outside the workspace is skipped without the
  root-segment check.
- Severity: low.
- Not a regression: 5b2d0a9 reads the pattern the same way (same `IsAbs` test, `internal/expr/hashfiles.go:86` of 5b2d0a9).
- Duplicates: #631 (closed) is the same drive-relative form for `working-directory`.

## 4. (low) hashFiles: a reversed range `[z-a]` matches the character `z` in lci; minimatch reads the invalid class as literal text

- OS: both.
- GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/49232866685 (windows job
  https://github.com/sankalphs/lci-difftest/actions/runs/49232866685/job/151460696438, ubuntu job
  https://github.com/sankalphs/lci-difftest/actions/runs/49232866685/job/151460696787).
- Minimal fixture: `rd-min-revrange`

```yaml
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: |
          mkdir -p r; for n in '[z-a].txt' z.txt a.txt m.txt -.txt '[.txt' 'x[z-a]y'; do printf '%s\n' "$n" > "r/$n"; done
      - run: echo "DIFF::v1=${{ hashFiles('r/[z-a].txt') }}"
      - run: echo "DIFF::v2=${{ hashFiles('r/x[z-a]y') }}"
      - run: echo "DIFF::v3=${{ hashFiles('r/[z-a]*') }}"
      - run: echo "DIFF::v4=${{ hashFiles('r/[m-a].txt', 'r/[b-a].txt') }}"
      - run: echo "DIFF::lit=${{ hashFiles('r/[[]z-a].txt') }} z=${{ hashFiles('r/z.txt') }}"
```

- Repro: push the fixture; run `lci run --json --no-cache` in the clone (Windows and Linux).
- Expected (GitHub, both OSes): `v1=v3=75793ed8...` (= `lit`, the file `r/[z-a].txt`), `v2=c6fe435d...` (the file
  `r/x[z-a]y`), `v4=''`. minimatch 3 tests each class with `RegExp('[' + set + ']')`; a class that is not a valid
  RegExp (a range out of order) becomes the literal text `[z-a]`.
- Actual (lci, both hosts): `v1=v3=6f5134df...` (= `z`, the file `r/z.txt`), `v2=''`, `v4=76651285...` (`r/m.txt`):
  doublestar reads `[z-a]` as a set that holds the first character.
- Not a regression: the earlier xs-fuzz2 case `r03` (`hashFiles('n/[z-a].txt')`) gave the same lci value on 5b2d0a9
  (`6f87dbf1...`, the step passed) as on 6a2dd183; GitHub `d0da536a...`.
- Likely cause: `internal/expr/hashfiles.go` `literalBrackets` (374-424) passes a reversed range to doublestar; it
  should escape the `[` as for an unclosed one (Sathvikar01/lci#349).
- Severity: low.
- Duplicates: #276 (closed, `[!]`/`[^]` refused), #171 (closed, reversed ranges in `paths` filters). None for
  hashFiles.

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| rd-gen1 | 13 diffs | 11 diffs | absolute pattern above the workspace, drive-relative, reversed range, `perm_out`; Windows fold/`[A-z]`/`::$DATA` (#239); `dot_root` not verified |
| rd-gen2 | MATCH | 2 diffs | unreadable directory, `--follow-symbolic-links` variant; composite steps lost (action_path `.` segment, both fail) |
| rd-gen3 | MATCH | MATCH | composite action: input default, step env, relative/workspace/action.yml patterns, working-directory, step if, `<action_path>/in.txt` (fails on both: `./act2` has a `.` segment) |
| rd-jobctx | MATCH | MATCH | 9 workflow files; GitHub and lci refuse hashFiles in job if/env/outputs/name/timeout/concurrency/defaults and workflow env |
| rd-min-permsib | MATCH | 4 diffs | unreadable directory beside the match (main only) |
| rd-min-absup | 3 diffs | 3 diffs | absolute pattern above the workspace |
| rd-min-winroot | 5 diffs | MATCH | drive-relative pattern, UNC glob root |
| rd-min-revrange | 4 diffs | 4 diffs | reversed range |
| rd-r-d-hash | MATCH | MATCH | |
| rd-r-m-hash | MATCH | MATCH | |
| rd-r-up-hash1 | MATCH | MATCH | |
| rd-r-xd-min-hfoperand | MATCH | MATCH | |
| rd-r-xs-big | MATCH | MATCH | |
| rd-r-xs-min-astral | MATCH | MATCH | was 4 diffs on 5b2d0a9 (#279 fixed) |
| rd-r-xs-min-dots | MATCH | MATCH | (#280 fixed) |
| rd-r-xs-min-linkpfx | MATCH | MATCH | (#274 fixed) |
| rd-r-xs-min-rootdir | MATCH | MATCH | (#278 fixed) |
| rd-r-xs-min-tilde | MATCH | MATCH | (#277 fixed) |
| rd-r-xs-min-trim | MATCH | MATCH | (#280 fixed) |
| rd-r-xs-min-badclass | 2 diffs | MATCH | `[A-z]`, `[Z-a]` Windows case: as on 5b2d0a9 (#239 comment) |
| rd-r-xs-min-winfold | 6 diffs | MATCH | Unicode case fold / order / `::$DATA`: as on 5b2d0a9 (#239 comment) |
| rd-r-xs-fuzz2 | 24 diffs | 3 diffs | Windows: as on 5b2d0a9 (fold/order/ranges, #239 comment); Linux: `q04` (unreadable directory, main only), `r03` (reversed range, as on 5b2d0a9) |
| rd-r-tc-min-hashsp | 3 diffs | MATCH | #622 (closed): differs on 6a2dd183, MATCH on main 138b83f2 (fixed by 82795493) |
| rd-r-za-hash | 2 diffs | MATCH | as on 5b2d0a9; the 2 symlink values are environment per findings/za.md (committed symlink on the Windows host) |

## Comment candidates

- **#239** (checked on main 6a2dd183, and on 138b83f2 for Windows): Windows hashFiles still differs from GitHub as
  on 5b2d0a9 and 4b225af1. (a) Unicode case folds: lci lower-cases the pattern with Go's Unicode rules (the Kelvin
  sign, long s, dotless i fold to ASCII), the runner's minimatch uses a RegExp `i` flag without `u`: fixture
  `xs-min-winfold` keys f01-f03 are `''` on GitHub and a hash in lci. (b) File order of non-ASCII names: f04/o01
  differ (NTFS upper-case order). (c) `[A-z]` and `[Z-a]` are lower-cased to `[a-z]`/`[z-a]`, so `_ ^ [ ] \` and
  backticks drop out of the range (`xs-min-badclass` r04/r05, rd-gen1 `cls_Az`, `cls_invAZ`). (d)
  `hashFiles('t/a.txt::$DATA')` hashes `t/a.txt` on GitHub and is `''` in lci (w01, rd-gen1 `wads`). GitHub runs
  (copies of the earlier fixtures): https://github.com/sankalphs/lci-difftest/actions/runs/49231911695
  (xs-min-winfold), https://github.com/sankalphs/lci-difftest/actions/runs/49231858963 (xs-min-badclass),
  https://github.com/sankalphs/lci-difftest/actions/runs/49232522399 (rd-gen1). Linux legs match.

## Notes

- Main 138b83f2 (Windows build): the Windows legs of rd-gen1, rd-r-xs-fuzz2, rd-min-absup, rd-min-winroot,
  rd-min-revrange and rd-min-permsib give the same diffs as 6a2dd183. rd-r-tc-min-hashsp (#622) differs on
  6a2dd183 and matches on 138b83f2. No Windows regression from the `\\?\` walk root.
- Logs: `out_rd_1.log` (rd-r-* sweep), `out_rd_2.log` (rd-gen1, rd-jobctx), `out_rd_3.log` (rd-min-*),
  `out_rd_4.log` (Windows main reruns), `out_rd_5.log` (rd-gen2, tc main rerun), `out_rd_6.log` (rd-gen3).
- The harness could not delete the old Windows clone of rd-r-tc-min-hashsp (a file `s/x ` with a trailing
  space); it was removed by hand before the main rerun.

- Not copied: tc-min-hashnames (it makes files named `nul`, `con.txt`, `aux.txt`, which the rules forbid),
  zl-glob (paths filters, not hashFiles), zc-re-m-hash (copy of m-hash), zx-min-gitglobal (not glob).
- rd-r-xs-fuzz2 makes `st*r.txt` and `q?.txt` at run time on Linux only (as the original fixture); nothing with
  these characters is committed.
- A composite action with hashFiles in `outputs.<id>.value` cannot load on GitHub ("Unrecognized function:
  'hashFiles'"); lci fails that step too (rd-gen1 `comp`). rd-gen2 tests hashFiles inside a composite action
  without it.

## Checked and matching

rd-gen1 (both OSes unless noted; same on Windows main 138b83f2):
- Absolute patterns under the workspace (`<ws>/t/a.txt`, `<ws>/` = `.` (Windows only, see below), `<ws>/**/x`), a `!<ws>/t/sub/**`
  exclusion, an absolute pattern under RUNNER_TEMP (`''`, also beside a workspace pattern), rooted `/t/a.txt`,
  a lower-case drive (`d:t/a.txt` is `''` on GitHub too, the runner keeps the drive case and its prefix check
  fails), another drive `Q:t/a.txt`, `t\a.txt` (separator on Windows, escape on Linux).
- Windows `t/a.txt.`, `t./a.txt`, `t/a.txt..`: `''` on GitHub too (the walk compares names; Win32 trimming does not
  apply).
- Classes: `[[:digit:]]`/`[[:alpha:]]` (minimatch 3 has no POSIX classes: `[\[:digt]` + `]`), `[!a-z]`, `[^a]`,
  `[-_]`, `[_-]`, `[a/b]` (split at `/`), `\[z-a\]` (Linux), unclosed `x[.txt`, `[é]`, `[à-ÿ]`, `[Z]`, `?`.
- Stars: `a**b` (= `a*b`), `**.txt`, `s**/x/ab.txt`, `***`, `***/ab.txt`, `**/ab.txt`, `x/**`, `**/**/ab.txt`,
  `**/?b.txt`; a file used as a directory: `fil.txt/**` hashes the file on both, `fil.txt/`, `fil.txt/*`,
  `fil.txt/**/x` are `''`; `t/sub/`, `t/*/`, `t/**/`, `t/sub`.
- Walk order (22 names with `_ - . ~ + [`, digits, upper/lower, `é`, `Äz`, dirs `a`, `a0`, `A1`): `o/**`, `o/*`,
  an explicit list, two overlapping includes, `!` then re-include.
- `!` order: re-include after an excluded directory, `!` first then include, `!dir/`, `!file/` (keeps the file),
  only `!`, `!dir`, `!*`, `!**`; comments `#x`, `x #c` (literal), `!#x`; padded text; a multi-line `env:` block
  with blank, indented comment and trailing blanks; `\t` and `\n` from a YAML double-quoted string; an empty
  argument between patterns.
- Dot files: `*/x.txt` takes `.hidden/x.txt`, `?hidden/x.txt`, `*dotfile`, `./t/a.txt`; `.git/HEAD` and `*/HEAD`
  match; on Windows `./` = `.` and `.git` is hashed (`**` differs from `**` + `!.git/**`). On Linux the whole-workspace
  cases (`.`, `./`, `<ws>/`, `**`) fail on both sides because of the mode 000 file `pf/secret.txt`, so they were not
  compared there.
- Names with a space, `é`, `[x]` (`[[]x]`), an empty file; `T/A.TXT` and `t/[A]*` (case: Windows only matches).
- Arguments: `''` alone and between, `null`, `--follow-symbolic-links` alone (`''`), as a second argument (a
  pattern), twice, with a leading space (a pattern), `--follow-symbolic-links=true` (fails on both), `--x` as a
  second argument, `-x`, `1.50`, `true`, 11 arguments, `HASHFILES(...)`, `hashFiles('t/a.txt') == hashFiles('T/a.txt')`.
- Linux links: link to a file, literal path through a dir link, `lk/dt/**` and `lk/dt` without the option (`''`),
  with the option, `lk/**` with/without the option, link + target, a link to a file/dir outside the workspace,
  `!` of the target, `!` of a link dir; case-only twins `lc/Ab.txt`/`lc/ab.txt`; an unreadable file (`pf/secret.txt`
  fails on both); a name with a backslash (`a\\b.txt`).
- working-directory does not change the root (`a.txt` is `''`, `t/a.txt` hashes); step `if:`, step `name:` and
  `timeout-minutes` with hashFiles.
rd-jobctx: hashFiles in job `if:`, job `env:`, job `outputs:`, job `name:`, job `timeout-minutes`, job
`concurrency`, `defaults.run.working-directory` and workflow `env:`: GitHub fails each of the 8 files (runs
49232540652, 49232538998, 49232537486, 49232536044, 49232534429, 49232531183, 49232532794, 49232529627; `ok.yml`
49232542307 passes); lci reports "8 invalid workflow file(s)".

## Ruled out

- Not verified: rd-gen1 `dot_root` (`hashFiles('.*')`, both OSes differ). The pattern takes `.git`, whose content
  differs between the GitHub checkout and the local clone; no control without `.git` was run.
- Windows `[A-z]`, `[Z-a]`, `[a-Z]` lower-casing, Unicode case folds and NTFS order, `t/a.txt::$DATA`: see the #239
  comment candidate.
