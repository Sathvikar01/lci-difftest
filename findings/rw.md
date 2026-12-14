# RW: upload-artifact / download-artifact / upload-artifact/merge inputs and outputs (difftest child RW)

lci builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (both = main 6a2dd183). Source main 138b83f2
has no artifact shim change after 6a2dd183 (`git log 6a2dd183..138b83f2 -- internal/shims/artifact*` only touches
setup-java), so 138b83f2 was not built.

## 1. upload-artifact fails on an unreadable dir or a symlink loop that no `path:` pattern can match (lci walks the whole search path); GitHub skips it and uploads

- OS: Linux (shown on GitHub and in lci). Windows: lci fails the same way (`Access is denied.`); GitHub's Windows
  runner could still list the directory that the fixture denied, so Windows is not compared.
- lci version: 6a2dd183 (WSL), abdb238b (Windows); source main 138b83f2 unchanged. 5b2d0a9 also differs (same
  `walkFollow` in `collect`): not a regression.
- Minimal fixture: `rw-min-walk`

Minimal workflow:

```yaml
on: push
jobs:
  up:
    runs-on: ubuntu-latest
    steps:
      - run: |
          rm -rf t && mkdir -p t/locked && echo a > t/a.txt && echo l > t/locked/l.txt
          chmod 000 t/locked
          ln -s loop t/loop
      - id: u
        uses: actions/upload-artifact@v4
        continue-on-error: true
        with:
          name: rw-min-walk
          path: t/*.txt
      - run: echo "DIFF::u=${{ steps.u.outcome }}"
      - if: always()
        run: chmod 755 t/locked
```

Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/49286059180): the upload passes and
the artifact holds `a.txt` (`DIFF::u=success`). `@actions/glob` tests each entry against the patterns before it
stats it (`match` / `partialMatch` in `internal-globber.ts`); `t/locked` and `t/loop` cannot match `t/*.txt` (nor the
implicit `t/*.txt/**`), so GitHub never reads them.

Actual (lci, WSL): the step fails, `DIFF::u=failure`, no artifact:
`##[error]open ~/difftest-work/<clone>/t/locked: permission denied`. With only the symlink loop
(`ln -s loop t/loop`, pattern `t/*.txt`) the step fails with
`##[error]stat <clone>/w2/t/loop: too many levels of symbolic links`.

More cases from fixture `rw-walk` (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49285494677,
Linux; GitHub `success` with the files listed, lci `failure` and no artifact):

| path: | tree | GitHub | lci |
|---|---|---|---|
| `w1/t/*.txt` | `w1/t/locked` mode 000 | success, `a.txt` | failure, `open …/w1/t/locked: permission denied` |
| `w2/t/*.txt` | `w2/t/loop -> loop` | success, `a.txt` | failure, `stat …/w2/t/loop: too many levels of symbolic links` |
| `w1/t/[as]*` | `w1/t/locked` mode 000 | success, `a.txt sub/b.txt` | failure (same text) |
| `w3/t/s*` | `w3/t/lnk -> ../locked-target` (mode 000) | success, `sub/b.txt` | failure, `open …/w3/t/lnk: permission denied` |
| `w1/t/**/*.txt` (control) | `w1/t/locked` mode 000 | failure (EACCES) | failure |
| `w1/t/sub` + `w1/t/a.txt` (control) | `w1/t/locked` mode 000 | success | success |

Steps to reproduce: `python harness/difftest.py all rw-min-walk` (or push the workflow and run `lci run --json`).

Likely cause: `internal/shims/artifact_shims.go` `collect` (about line 960) calls `walkFollow(g.base, …)` and walks
the whole search-path directory; `walkFollow` (about line 1001) stats every link and reads every directory, and any
error ends the walk (`return fn(p, d, err)` → `collect` returns it). @actions/glob skips an entry that neither
matches nor partially matches a pattern before it stats or reads it. A fix: prune directories (and skip links) that
cannot partially match any include pattern before `os.Stat` / `os.ReadDir`, as `internal/expr/hashfiles.go`
`walkFollow` does with its `keep` function.

Severity: medium. A false red: a workflow that uploads `build/*.log` next to a root-owned or 000 directory (for
example a Docker volume dir, a `lost+found`, or a socket dir of a test service), or next to a dangling
self-referencing link, passes on GitHub and fails locally.

Duplicate check: `gh issue list -R sankalphs/lci --state all --search "upload-artifact unreadable"` and
`"symlink loop"`: none. #273 (closed) is hashFiles over an unreadable directory (the opposite direction, hashFiles).
Earlier artifact rounds tested only a directory loop (`ln -s . l2/loop`), which both sides skip. Related, not the
same: #460 (closed; a `path:` line below a file, GitHub never stats that line), Sathvikar01/lci#303 (upload fails
on a Windows junction).

## 2. (low) upload-artifact/merge `delete-merged: true` with a `name` that exists and matches `pattern`: lci deletes the merged artifact too; GitHub keeps one of that name

- OS: both (Linux and Windows workflows).
- lci version: 6a2dd183 (WSL), abdb238b (Windows). Not a regression: 5b2d0a9 had no merge shim (#153).
- Minimal fixture: `rw-min-mergeself`

Minimal workflow:

```yaml
on: push
jobs:
  up:
    runs-on: ubuntu-latest
    steps:
      - run: rm -rf s && mkdir -p s/1 s/2 && echo one > s/1/one.txt && echo two > s/2/two.txt
      - uses: actions/upload-artifact@v4
        with: {name: cov-all, path: s/1}
      - uses: actions/upload-artifact@v4
        with: {name: cov-2, path: s/2}
  merge:
    needs: up
    runs-on: ubuntu-latest
    steps:
      - uses: actions/upload-artifact/merge@v4
        with: {name: cov-all, pattern: 'cov-*', delete-merged: true}
  dl:
    needs: merge
    runs-on: ubuntu-latest
    steps:
      - id: d
        uses: actions/download-artifact@v4
        continue-on-error: true
        with: {name: cov-all, path: got}
      - run: |
          echo "DIFF::d=${{ steps.d.outcome }}"
          echo "DIFF::files=$(cd got 2>/dev/null && ls | tr '\n' ' ')"
```

Expected (GitHub): an artifact `cov-all` is left and the download passes. Run
https://github.com/sankalphs/lci-difftest/actions/runs/49286078909 kept the merged one (`one.txt two.txt`);
in fixture `rw-merge` (runs https://github.com/sankalphs/lci-difftest/actions/runs/49285523115 and
https://github.com/sankalphs/lci-difftest/actions/runs/49285522921, name `self`, pattern `sel*`, Linux and Windows)
GitHub kept the original (`c.txt`). The merge action lists the matches first, uploads `name` (allowed: another job
uploaded it, #85 rule), then calls `deleteArtifact(name)` once per matched name; each call deletes one artifact of
that name. actions/toolkit `deleteArtifactInternal` lists the artifacts of the name and deletes one of them (the
newest by `databaseId` in the source), so one `cov-all` stays. Which one stays was not stable: the API listing after
the runs shows one `cov-all` of 246 bytes (the merged one) in run 49286078909, and one `self` of 128 bytes (the
original `c.txt`) in each `rw-merge` run.

Actual (lci, Windows and WSL): the merge step passes, then `Artifacts.remove` deletes the store directory of every
matched name, including the merged `cov-all` it just stored. The later download fails (`DIFF::d=failure`,
`DIFF::files=`); "download all" lists no `self` in `rw-merge`.

Likely cause: `internal/shims/artifact_merge.go` (about line 105-112): `storeArtifact` replaces the old `cov-all`
(the store keeps one artifact per name, ADR 0042 #85 rule), then `c.Artifacts.remove(got)` removes `cov-all` again.
A fix: leave `name` out of the delete list when it is in `got` (GitHub then still has one artifact of the name).

Severity: low (needs a merge target name that already exists from an earlier job and matches the pattern).

Duplicate check: `gh issue list -R sankalphs/lci --state all --search "delete-merged"`: none; #153 (closed) is the
missing merge shim. SR (sr-art3) covered `delete-merged` of other names and a merge into another job's name
without `delete-merged`.

## 3. (low) Artifact shim error texts differ from upload-artifact, download-artifact and merge (wording, case, no `Unable to download artifact(s):` prefix, no 409 text)

- OS: both. lci version: 6a2dd183 (WSL), abdb238b (Windows). 5b2d0a9 has the same texts: not a regression.
- Minimal fixture: `rw-msg2` (all cases in one job, `continue-on-error: true`); merge texts from `rw-merge`.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/49287360729 (rw-msg2),
  https://github.com/sankalphs/lci-difftest/actions/runs/49285523115 and
  https://github.com/sankalphs/lci-difftest/actions/runs/49285522921 (rw-merge).

The step outcomes match (except the `retention-days: '-0x5'` steps, a #661 case); only the error annotation / `##[error]` texts differ:

| case | GitHub (error annotation) | lci (error annotation) |
|---|---|---|
| upload, `if-no-files-found: error` | `No files were found with the provided path: nope/*.txt. No artifacts will be uploaded.` | `no files were found with the provided path: nope/*.txt; no artifact is stored` |
| upload, same name twice in one job | `Failed to CreateArtifact: Received non-retryable error: Failed request: (409) Conflict: an artifact with this name already exists on the workflow run` | `an artifact named "rw-ok-Linux" already exists in this run; set overwrite: true to replace it` |
| upload, name `rw:x-Linux` | `The artifact name is not valid: rw:x-Linux. Contains the following character:  Colon :` + list of invalid characters | `artifact name "rw:x-Linux" is not valid: it must not contain " : < > \| * ? \ / or a line break` |
| download, missing name | `Unable to download artifact(s): Artifact not found for name: rw-missing-Linux` + FAQ lines | `artifact "rw-missing-Linux" was not found in this run; an earlier step or a job in needs: must upload it` |
| download, `artifact-ids: '999999999'` | `Unable to download artifact(s): None of the provided artifact IDs were found` | `none of the provided artifact IDs were found in this run: 999999999` |
| download, `name` + `artifact-ids` | `Unable to download artifact(s): Inputs 'name' and 'artifact-ids' cannot be used together. Please specify only one.` | `name and artifact-ids cannot be used together` |
| download, `artifact-ids: 'x1'` | `Unable to download artifact(s): Invalid artifact ID: 'x1'. Must be a number.` | `artifact-ids: "x1" is not a number` |
| merge, `pattern: 'zz*'` | `No artifacts found matching pattern 'zz*'` | `no artifacts found matching pattern 'zz*'` |
| merge, only a hidden dir matched (`.c`, `separate-directories: true`) | `No files were found to upload` | `the artifacts that match pattern '.c' have no files to upload` |
| merge into a name this job uploaded | the 409 text above | `an artifact named "m-sep" already exists in this run; …` |

Steps to reproduce: `python harness/difftest.py all rw-msg2`, then compare the error annotations of job `up` (GitHub
check-run annotations against `result.json` of the lci run).

Likely cause: the `fmt.Errorf` texts in `internal/shims/artifact_shims.go` (uploadArtifact, downloadArtifact,
validateArtifactName), `internal/shims/artifacts.go` `free` and `internal/shims/artifact_merge.go`. Severity: low
(scripts or problem matchers that grep the text, and the annotation text users see). Same kind as #485
(setup-node texts). Duplicate check: `gh issue list -R sankalphs/lci --state all --search "artifact error text"`: none.

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| rw-walk | diffs (upload walk; lci side only: GitHub Windows could read the denied dir) | diffs (upload walk) | run 49285494677 |
| rw-misc | MATCH | MATCH | run 49285511678 |
| rw-merge | diffs (merge delete-merged of its own name) | same | runs 49285523115, 49285522921 |
| rw-min-walk | (ubuntu only) | diffs (upload walk) | run 49286059180 |
| rw-min-mergeself | (ubuntu only) | diffs (merge delete-merged of its own name) | run 49286078909 |
| rw-msg | not run (flow mapping with `${{ }}` is invalid YAML; GitHub refused it too) | same | run 49286094806; renamed rw-msg2 |
| rw-msg2 | diffs (#661 retention case; error texts) | same | run 49287360729 |
| rw-min-hashloop | (ubuntu only) | MATCH | run 49287724675 |

## Comment candidates

- **#661** (checked on main 6a2dd183): the same JavaScript `parseInt` hex rule also hits `retention-days`.
  upload-artifact@v4 and upload-artifact/merge@v4 with `retention-days: '-0x5'`: GitHub reads -5 and fails the step
  (`Failed to CreateArtifact: Received non-retryable error: Failed request: (400) Bad Request: artifact expiration
  artifact expiration must be between 0 and 90 days`, no `artifact-id`); lci reads `-0` = 0, passes and stores the
  artifact (`artifact-id` set). Linux and Windows, fixture `rw-msg2` (steps `rneg`, `mneg`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49287360729. Cause: `parseInt` in
  `internal/shims/artifact_shims.go` (about line 477) reads decimal digits only; `uploadLimits` uses it for both
  inputs (merge too).
## Notes

- Fixtures put `runner.os` in artifact names and patterns (one GitHub run holds both legs' artifacts). Merge
  defaults (`*`, `merged-artifacts`) and "download all" use one workflow per OS (`rw-merge`: merge-l.yml,
  merge-w.yml).
- GitHub's Windows runner listed a directory with a deny ACE for Everyone (`icacls /deny *S-1-1-0:(OI)(CI)(RD)`);
  the host lci could not. So the upload-walk difference is compared on Linux only.

- Duplicate searches ran on sankalphs/lci and Sathvikar01/lci ("upload-artifact permission denied", "upload-artifact
  symlink", "delete-merged", "artifact error message", "artifact walk"): no match; Sathvikar01/lci#303 (Windows
  junction in the upload path) is related to the upload walk only.
- 5b2d0a9 was read (`git show 5b2d0a9:internal/shims/artifact_shims.go`): same `walkFollow` walk and the same error
  texts, so no finding here is a regression.
- Not tested here (covered earlier or skipped): the same name from two jobs plus a download by the older ID (UM/SR,
  #85 rule), `path: .`, `~` paths on Linux (L/W/WL), `compression-level` 1-8.

## Checked and matching

- rw-misc (both OS): `path:` with only a `#` comment line or only a `!` line (warning, success, no artifact-id);
  padded lines with blanks/tabs, `   !   m/a.txt` after `m/a.txt`, an indented `# c` line; literal hidden dir
  `m/.rwh` (no files), `m/.rwh/sub` and `m/.rwh/sub/*.txt` (uploaded, root `sub`); file names `#a.txt`, `%41.txt`,
  `sp ace.txt`, `ü.txt`, `a+b.txt`, `[x].txt`, `a;b,c=d.txt`, `~t.txt`, `$x.txt`, an empty file (round trip and
  contents); files on three levels (LCA `m`) and a missing line in the LCA; Windows `m\sub\*.txt` and
  `m\lvl/a\1.txt`; artifact names `rw-%41-<os>` and `rw-a%2Fb+c-<os>` (pattern download + `merge-multiple`);
  `download-path` for `dlp1/`, `dlp2//x/./y/`, `dlp3/a/../b`, `${{ runner.temp }}/rw-p4/` (normalized as
  `path.resolve`); `artifact-digest` length 64.
- rw-merge (both OS): default merge (`merged-artifacts`, `*` leaves out `.c`, flat, hidden files dropped);
  `separate-directories` + `include-hidden-files`; `.c` with `separate-directories` (hidden dir: fails, no id) and
  flat (passes); `delete-merged` (later "download all" has no `d`); merge with no match (fails, no id);
  `retention-days: abc` (fails, artifact uploaded, id set); `compression-level: -1` (fails, artifact uploaded);
  merge of a name uploaded and deleted in the same job, then a new upload of that name (passes, new content);
  merge into a name the same job uploaded (fails, no id); merge outputs set (id, url, digest length 64);
  annotations `Invalid retention-days` / `Invalid compression-level` match.

- rw-min-hashloop (Linux): `hashFiles('h/*.txt')` with a self-loop link `h/loop` beside `h/a.txt`: same hash, step
  passes on both (hashFiles prunes before it reads, unlike the upload walk).
- rw-msg2 (both OS): `if-no-files-found` warn (success), error (failure), ignore (success); `retention-days: '0x5'`
  (passes on both); download step outcomes for a missing name, an unknown id, `name` + `artifact-ids`, `x1` ids.

## Ruled out

- upload-artifact `if-no-files-found: warn` with no match: lci writes `##[warning]no files were found ...` to
  the step log but makes no warning annotation (GitHub does). ADR 0042 documents the warning "in the log and in
  `result.shimmed`", so not a comment on #99 (rw-msg2 step `w`).

- rw-walk Windows `locked_ls` / u1 / u3 / u4: GitHub's runner could read the denied directory (environment).
