# SR findings: artifacts and caches across jobs, matrix legs and reruns (main)

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Main 138b83f2 was
built from source (Windows) and run on sr-art1, sr-cache1, sr-cache2, sr-cache3, sr-min-cachebang and sr-rerun
(attempt 1 and `--rerun last --failed`): the same results as 6a2dd183, so both findings hold on 138b83f2 (Windows
results kept as `out/<fixture>/windows-138b83f2.json`, `out/sr-rerun/windows-rerun-138b83f2.json`).

Method:
- Harness `python harness/difftest.py all <fixture>` with `lci_args: ["--parallel", "1"]` (lci `--os-policy strict
  --no-cache`). Logs: `findings/out_sr_1.log` (sr-art1, sr-cache1), `out_sr_2.log` (sr-art2, sr-cache2),
  `out_sr_3.log` (sr-min-cachebang, sr-art3, sr-rerun), `out_sr_4.log` (sr-art4, sr-pa), `out_sr_5.log` (sr-pb),
  `out_sr_6.log` (sr-cache3).
- Rerun test (not in the harness): after `all`, GitHub "Re-run failed jobs" (`gh run rerun <id> --failed`) and lci
  `lci run --rerun last --failed --json --os-policy strict --no-cache --parallel 1` in the same work clone
  (`python findings/sr_rerun.py <work clone> <out.json> --parallel 1`; WSL the same with python3). Results:
  `out/sr-rerun/windows-rerun.json`, `linux-rerun.json`.
- Cache keys and artifact names hold the run id (and attempt), so GitHub reruns and repeated pushes do not reuse
  old entries. Markers replace the run id with `X`.

## 1. (main only) `lci run --failed`: the artifacts of a kept (passed) matrix leg are lost; a later job that downloads them fails, GitHub keeps the attempt-1 artifact

- OS: both. lci 6a2dd183 (main). 5b2d0a9 got it right (see below).
- Workflow: matrix job `up` (`n: [1, 2]`) uploads `sr-rr-<os>-<n>` and saves the cache `sr-rr-<os>-<run_id>-<n>`; leg 2
  fails on attempt 1 (`if: matrix.n == 2 && github.run_attempt == 1 → exit 1`). Job `down` (needs `up`) downloads
  `sr-rr-<os>-1` and `sr-rr-<os>-2` and restores the cache of leg 1.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49207111549): attempt 1 fails (leg 2), `down`
  skipped. "Re-run failed jobs" (attempt 2) runs leg 2 and `down` only. `down` gets the artifact that leg 1 uploaded
  in attempt 1: `DIFF::d1=success/n1-a1`, `DIFF::da=success/./sr-rr-Linux-1/v.txt:n1-a1|./sr-rr-Linux-2/v.txt:n2-a2|`,
  and the cache of leg 1: `DIFF::c1=success/[true]/n1-a1` (attempt-2 jobs: down ubuntu 151378651132, down windows
  151378651152). Leg 2 uploads its name again in attempt 2 with no conflict.
- Actual (lci main, Windows and WSL): `lci run` matches attempt 1. `lci run --rerun last --failed` keeps leg 1
  (`reason: success:cached`, `cached: true`, ADR 0141) and runs leg 2 and `down`. The new run's artifact store has
  only leg 2: `d1=failure/` (`download-artifact` fails: artifact not found), `da=success/./sr-rr-<os>-2/v.txt:n2-a2|`
  (leg 1 missing), `c1=success/[]/` (cache miss). Step error: `artifact "sr-rr-Windows-1" was not found in this run;
  an earlier step or a job in needs: must upload it`. `result.json` of the rerun has no warning, gap or note about
  the kept leg's artifacts (ADR 0141 and ADR 0097 say nothing about them). Without `continue-on-error` the job fails: false red after a fix
  of the failed leg.
- 5b2d0a9 (built from source, Windows, same fixture and commands): `--failed` reran both legs (#417), so `down`
  had `d1=success/n1-a2`, `c1=success/[true]/n1-a2`: green as on GitHub, but through the old #417 behaviour (leg 1
  ran again), so the content is `n1-a2`, not GitHub's `n1-a1`. The kept-leg rule of f73eeb3b
  ("fix(cli): run --failed runs only the failed legs of a matrix job", the fix of #417) brought the failure.
- Minimal fixture: `sr-rerun`.
- Repro: `python harness/difftest.py all sr-rerun`, then in the work clone `lci run --rerun last --failed --json
  --os-policy strict --no-cache --parallel 1`; read `down`'s report step (`lci logs`). Tested command:
  `--rerun last --failed` (plain `run --failed` takes the same kept-leg path, `keptLegs`, but was not run).
- Minimal workflow:

```yaml
jobs:
  up:
    strategy: {fail-fast: false, matrix: {n: [1, 2]}}
    runs-on: ubuntu-latest
    steps:
      - run: mkdir -p u && echo "n${{ matrix.n }}-a${{ github.run_attempt }}" > u/v.txt
      - uses: actions/upload-artifact@v4
        with: {name: 'rr-${{ matrix.n }}', path: u}
      - if: matrix.n == 2 && github.run_attempt == 1
        run: exit 1
  down:
    needs: up
    runs-on: ubuntu-latest
    steps:
      - uses: actions/download-artifact@v4   # GitHub attempt 2: n1-a1; lci --failed: artifact not found
        with: {name: rr-1, path: d1}
```

- Likely cause: `internal/runner/runner.go:440` (`KeepLegs`: a kept leg is filled by `cachedLeg` from the earlier
  run record) and `internal/cli/cmd_run.go:393` `keptLegs`: the artifacts (and actions/cache entries) of the kept
  leg stay in the earlier run's directory (`<run-dir>/artifacts`, ADR 0042; the run-scoped cache store, ADR 0082);
  nothing copies them into the rerun. ADR 0042 keeps a leg that stores an artifact out of the leg cache for this
  reason ("a cache hit would not store the artifact"), but the kept-leg path skips that rule.
- Severity: medium (false red in the agent fix loop `run --failed`; the partial run never posts, but the loop reports
  a failure that GitHub's rerun does not have).
- Duplicates: none open. Related closed #417 (`--failed` reruns all matrix legs; its fix causes this), #423, #201.
- Note: the cache miss alone would be ADR 0082 design (the run store is per lci run); it is listed because 5b2d0a9
  restored it (leg 1 saved again in the same run) and GitHub restores it.

## 2. (low) actions/cache: a `! path` line gives another cache version than `!path` (GitHub normalizes it): a restore with the other spelling hits on GitHub, misses in lci

- OS: both. lci 6a2dd183. Not a regression: 5b2d0a9 (`git show 5b2d0a9:internal/shims/cache.go`) reads `path` with
  `splitLines` and keeps a workspace line as written in `scopedVersion`, so it misses too.
- actions/cache reads `path` with `getInputAsArray` (`src/utils/actionUtils.ts@v4`):
  `.split("\n").map(s => s.replace(/^!\s+/, "!").trim()).filter(x => x !== "")`, and the cache version is the hash of
  those lines. So `! c/skip.txt` and `!c/skip.txt` are one version.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49207096909): save with `c/*.txt` + `! c/skip.txt`,
  restore in a later job with `c/*.txt` + `!c/skip.txt`: `DIFF::hit=[true]`, `DIFF::files=a.txt ` (both OSes).
  Also in sr-cache2 (run https://github.com/sankalphs/lci-difftest/actions/runs/49206876082, `q1=success/[true]`).
- Actual (lci, Windows and WSL): `hit=[]`, `files=` (miss). With the same spelling in save and restore lci hits.
  The exclusion itself works in lci (`globLine` trims the blanks after `!`); only the version text differs.
- Minimal fixture: `sr-min-cachebang`.
- Repro: `python harness/difftest.py all sr-min-cachebang` (marker `hit`: GitHub `[true]`, lci `[]`).
- Minimal workflow:

```yaml
      - uses: actions/cache/save@v4          # job 1
        with:
          key: k-${{ github.run_id }}
          path: |
            c/*.txt
            ! c/skip.txt
      - uses: actions/cache/restore@v4       # job 2 (needs job 1): GitHub hit, lci miss
        with:
          key: k-${{ github.run_id }}
          path: |
            c/*.txt
            !c/skip.txt
```

- Likely cause: `internal/shims/cache.go:811` / `:891` read `path` with `splitLines`
  (`internal/shims/artifact_shims.go:575`: `TrimSpace` only), and `scopedVersion`/`cacheVersion` (`cache.go:404-451`)
  hash those lines; the `^!\s+` → `!` step of `getInputAsArray` is missing. (Source reading, not tested:
  `restore-keys` also go through `getInputAsArray` on GitHub and through `splitLines` in lci.)
- Severity: low (needs two spellings of one exclusion line).
- Duplicates: none. Related closed #324 (`#` comment lines and `!!` in cache paths), #436 (path text in the version).

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| sr-art1 | MATCH | MATCH | 12 uploads, 11 downloads, same name from two legs; run 49206419089 |
| sr-cache1 | MATCH | MATCH | 30 cache cases; run 49206425348 |
| sr-art2 | MATCH | MATCH | hidden, LCA, excludes, symlinks, input combos; run 49206867829 |
| sr-cache2 | diff `q1` (`! path` version) | diff `q1` (`! path` version) | path text forms, post save rules; run 49206876082 |
| sr-min-cachebang | diffs (confirmed) | diffs (confirmed) | `! path` cache version; run 49207096909 |
| sr-art3 | diffs (GitHub order, ruled out) | MATCH (called jobs `call1`/`call2` "only in lci" is harness name pairing; `rw` markers compared by hand: equal) | upload-artifact/merge, reusable calls; run 49207104455 |
| sr-rerun | MATCH (attempt 1); rerun diffs (kept-leg artifacts) | same | kept-leg artifacts; run 49207111549 (attempts 1, 2) |
| sr-art4 | MATCH | MATCH | modes, overwrite on download, symlinked dir root, globs; run 49207972199 |
| sr-pa | MATCH | MATCH | cache scope, branch A; run 49207979114 (attempt 2 = hit) |
| sr-pb | MATCH | MATCH | cache scope, branch B (GitHub miss); run 49208235136 |
| sr-cache3 | MATCH | MATCH | runner.temp / absolute workspace paths, key from GITHUB_ENV; run 49208500049 |

## Comment candidates

- **#324** (checked on main 6a2dd183; alternative to filing the `! path` cache version finding): actions/cache
  path lines are read with `getInputAsArray`, which also rewrites a leading `!` plus blanks to `!` before the cache
  version is hashed; lci keeps `! c/skip.txt` as written, so a restore written `!c/skip.txt` misses in lci and hits on
  GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49207096909, fixture `sr-min-cachebang`).

## Notes

- Cache scope across branches with `--actions-cache persist` (ADR 0095), Windows only, one clone
  (`python findings/sr_scope.py <clone of fx/sr-pa> <sha of fx/sr-pb>`): fx/sr-pa run 1 miss + save, run 2 hit;
  fx/sr-pb run 1 miss, run 2 hit (own save); `main` (default branch, origin/HEAD) miss + save; a new branch
  fx/sr-pc hits the `main` entry. GitHub: fx/sr-pb misses the fx/sr-pa entry (run 49208235136), a rerun of fx/sr-pa
  hits (run 49207979114 attempt 2). Same rules; the default-branch case was not run on GitHub (the harness keeps
  workflows off `main`).
- Not tested: `artifact-ids` with real ids (the ids in sr-art2 were empty), `--parallel` above 1 (two legs uploading or saving at the same moment), `--isolate` with artifacts,
  a full `--rerun last` (not `--failed`) with same-name uploads (GitHub accepted a re-upload of the name in attempt 2),
  download-artifact `repository`/`run-id` of another run (ADR 0042: unsupported gap), artifacts and caches over 1 MB.
- Not a finding (design): a cache entry saved in an earlier lci run misses in a later run without
  `--actions-cache persist` (ADR 0082), also for `--rerun`.
- Free commit memory before each harness batch: 20.3-22.3 GB (not checked before the manual rerun, scope and
  5b2d0a9 runs). WSL ran normally.
- Cleanup: GitHub artifacts of the 11 fx/sr-* runs (72 deleted) and caches with `sr` keys on fx/sr-* refs (54
  deleted); 0 left. Windows clones `%TEMP%\lci-difftest-work\fx_sr-*` (11 x 13 MB) and WSL clones
  `~/difftest-work/fx_sr-*` (11 x 13-14 MB) deleted. The 5b2d0a9 build and its clone (scratch, about 45 MB) deleted.
  No --isolate runs (no lci-slots entries), no xk-* dirs, no secrets, variables, environments or tags.
- Left behind: branches fx/sr-* (11, small) on sankalphs/lci-difftest, fixtures/sr-* (11, 98 KB), out/sr-* reports
  (1.3 MB; windows.json holds the work path), findings/sr_rerun.py (2 KB), findings/sr_scope.py (2 KB), lci run
  directories in the deleted clones only (none left). The 138b83f2 build and its clones are deleted.

## Checked and matching

All on both OSes (Windows host legs and WSL legs), outcome and outputs compared by `DIFF::` markers.

- upload-artifact@v4 (sr-art1, sr-art2, sr-art4): a dir (hidden files left out), `include-hidden-files: true`,
  `**/*.txt` with `!` dir excludes, two files (least common ancestor root), a single absolute file under
  `runner.temp`, a dir with only an empty dir + `if-no-files-found: error` (fails), a missing path (warn, no
  outputs), `*.none` + `ignore`, the same name again in one job (fails, 409) and with `overwrite: true` (new id),
  `retention-days` 0 / 91 / 100000, `compression-level` 0 and 10 (10 fails), an explicit hidden file / a hidden
  dir as the path (no files, no id), a missing line inside / outside the other line's dir (LCA `sub/b.txt` vs
  `g/sub/b.txt`), `!x` before `g/**` (order: x.log kept), `g` + `!g/keep` + `g/keep/k.txt`, `./g/sub`, Linux
  symlinks to a file / a dir / a dangling link (followed; dangling left out), a name with a blank and `ü`, a file
  named twice, files with a blank and `ünï` in the name; outputs `artifact-id` / `artifact-url` /
  `artifact-digest` set or empty as on GitHub (digest value differs by design, ADR 0042 / Sathvikar01/lci#44).
- The same artifact name from two legs of one matrix job, from two reusable-workflow calls, and again in attempt 2
  of a GitHub rerun: all pass on GitHub and in lci (#85 rule).
- download-artifact@v4: by name with no `path` / relative / absolute path, all (no name) to `path/<name>/`,
  `pattern` with `merge-multiple: true/false`, a single pattern match (v4 keeps `path/<name>/`), a missing name
  (fails), a pattern with no match (passes), `run-id` of this run with `github-token: ${{ github.token }}` (lci has no token: gap
  `vars:GITHUB_TOKEN`, so only the no-token path was compared), `name` + `pattern`,
  `name` + `merge-multiple`, `name` + an empty `artifact-ids` (name wins), `artifact-ids: ,` (fails), `download-path`
  output (workspace-relative form).
- upload-artifact/merge@v4 (sr-art3): flat, `separate-directories` + `include-hidden-files`, no match (fails, no
  id), merge into the name of another job's artifact, `delete-merged` of reusable-call artifacts, a merged name
  uploaded twice in one job (fails).
- actions/cache@v4, cache/restore, cache/save (sr-cache1, sr-cache2): miss gives `cache-hit` `''` and no matched
  key; exact hit `true`; restore-key prefix `false` with the newest entry of the same version (path text filters
  entries); `lookup-only` (hit, no files); `fail-on-cache-miss` (fails, `cache-primary-key` set);
  `enableCrossOsArchive` on Windows (miss without it, hit with it; Linux hits both); a `hashFiles` of a missing
  pattern in the key; an upper-case key (miss); a restore key equal to another entry's key (`false`); a key with a
  comma and a key over 512 chars in cache/save (GitHub only warns: step passes, as lci); a key of exactly 512;
  11 restore keys (fails); a key with blanks around it (trimmed); upper-case key + lower prefix (`cache-hit`
  `true` by `isExactKeyMatch`); path `./c`, `c/`, a `# note` line, swapped line order (misses), blank lines and a
  trailing tab (hit); two legs saving one key (both pass); save of an existing key (passes); actions/cache post
  save after a restore-key hit and after a `lookup-only` miss (later job hits); no post save in a failed job; post
  save in a job whose failing step has `continue-on-error`; post save when the path is gone (nothing saved);
  restore in the same job right after cache/save (hit).

## Ruled out

- sr-art3 `art_sr-mg1-<os>` (flat merge of two artifacts with the same file `common.txt`) and `art_sr-m-<os>-1`
  (merge into the name of an artifact of another job, then download by name): GitHub's Windows run got `n1` / the
  original artifact, its Linux run `n2` / the merged artifact. GitHub has no stable order (ADR 0042, #85); lci keeps
  the later name / the newest artifact.
