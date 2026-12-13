# SD findings: neighbours of the setup-* and action shim fixes

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183). Every finding
below was checked in the 5b2d0a9 source too (`git show 5b2d0a9:internal/shims/setup.go`): 5b2d0a9 had the same
behaviour (`setup.go`, `versionfile.go`, `toml.go` of 5b2d0a9 read the same way), so none is a regression
("main only"). No ADR sets a lowest supported tag: ADR 0010 matches shims "with any ref", and the per-tag rules of
#596-#603 are the model.

Method:
- Area: the per-tag input/output rules that #596-#603 added (`inputSince`, `pythonDeclared`, `actionBefore`)
  cover tags from v3 on. This round tests the tags they do not cover (setup-node v1/v2, setup-python v2-v4.5,
  setup-java v1/v2, setup-go v3.0-v3.2) and the minor-tag changes of the setup-node version-file parser
  (v3.5.0, v4.0.1, v4.0.2). The input lists and the code of every tag were read from the action repos
  (`gh api repos/actions/<a>/contents/<file>?ref=<tag>`).
- Fixtures are one job per case (`matrix.case` x `os`). Each case has one shim step with
  `continue-on-error: true`, then a report step. The report step prints the outcome, the outputs and the tool on
  PATH as `DIFF::` markers. Generator: `findings/sd_gen.py`. Driver: `sh findings/sd_run.sh <fixture>...`
  (publish, lci Windows one fixture at a time, lci WSL one at a time, GitHub, compare). Diff view:
  `python findings/sd_show.py <fixture>`; GitHub error lines: `python findings/sd_ghlog.py <fixture> <case>...`.
  Logs: `findings/out_sd_1.log` (sd-nodeold, sd-pyold, sd-archold), `out_sd_2.log` (sd-pyenv), `out_sd_3.log`
  (sd-javaold), `out_sd_4.log` (minimal fixtures), `out_sd_5.log` (sd-min-pydef).
- The gaps and step warnings of lci were compared by hand (windows.json / linux.json, `lci logs`), not only the
  markers.
- GitHub runs (full fixtures): sd-nodeold https://github.com/sankalphs/lci-difftest/actions/runs/49134148925,
  sd-pyold https://github.com/sankalphs/lci-difftest/actions/runs/49134154910, sd-archold
  https://github.com/sankalphs/lci-difftest/actions/runs/49134161439, sd-pyenv
  https://github.com/sankalphs/lci-difftest/actions/runs/49134528368, sd-javaold
  https://github.com/sankalphs/lci-difftest/actions/runs/49134585672. Job URLs below are
  `.../runs/<run>/job/<id>`.

## 1. setup-node shim ignores the deprecated `version:` input of setup-node v1 and v2: GitHub installs that node, lci uses the node on PATH (Linux: fails)

- OS: both. lci 6a2dd183 (and 5b2d0a9).
- setup-node v1.x reads `version` first, then `node-version` (`src/setup-node.ts@v1.4.6`:
  `let version = core.getInput('version'); if (!version) version = core.getInput('node-version')`). v2.x reads
  `node-version`, then `version` (`src/main.ts@v2.5.2:77`). v3.0.0 removed the input.
- GitHub (sd-nodeold, cases `n252ver` = `@v2.5.2` `version: '18'`, `n146ver` = `@v1.4.6` `version: '18'`):
  warning `Input 'version' has been deprecated ...`, node 18.20.8 on PATH (`is18=y`). Jobs: n252ver ubuntu
  151143915533, windows 151143915800; n146ver ubuntu 151143915689, windows 151143915798 (run 49134148925).
- Actual (lci): no version request. Windows: host node 24 (`is18=n`), step passes with no note. Linux (no node
  on PATH): the step fails (`node is not installed or not on PATH`), `outcome=failure`.
- Minimal fixture `sd-min-nodever` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/49134922335: `ver252`/`ver146` `is18` y vs n (both OSes), Linux `outcome` success vs failure.
- Repro: `sh findings/sd_run.sh sd-min-nodever` (minimal fixture, see "Fixtures").
- Minimal workflow:

```yaml
      - uses: actions/setup-node@v2.5.2
        with:
          version: '18'
      - run: node --version   # GitHub v18.20.8; lci: the host node (or none)
```

- Likely cause: `internal/shims/setup.go:54` (`Tools`: setup-node has only `node-version` / `node-version-file`;
  `requestFrom` never reads `version` for node).
- Severity: medium (wrong node, silent; false red on hosts without node).
- Duplicates: none. Related closed #603 (setup-node inputs/outputs by tag, v3+ only), #50.

## 2. setup-node shim reads `node-version-file` with the v4.0.2+ parser on every tag: v3.0-v3.4 and v4.0.0 fail on GitHub for a package.json, v4.0.1 has no `volta.extends`

- OS: both. lci 6a2dd183 (and 5b2d0a9).
- setup-node history of `parseNodeVersionFile`: v3.0.0-v3.4.x read the whole trimmed file as the version (no
  JSON); v3.5.0 added `volta.node` / `engines.node` and the `nodejs` line regex, but a JSON file with neither
  falls through to the regex, which matches the line `{`; v4.0.1 returns no version for a JSON object without
  the fields (warn, fall back); v4.0.2 added `volta.extends`. lci applies the v4.0.2+ rules to every tag; only
  `devEngines` has a major rule (`packageJSONNode`, v6).
- GitHub (sd-nodeold run 49134148925):
  - `n341pkg` `@v3.4.1` `node-version-file: vf/eng/package.json` (`engines.node: "18"`): `##[error]Unable to
    find Node version '{' for platform linux and architecture x64.` (ubuntu 151143915926, windows
    151143915699). lci: node 18, step passes (`n341pkg_outcome` failure vs success, `nv` '' vs v18).
  - `n400none` `@v4.0.0` `node-version-file: vf/none/package.json` (no version fields): same `'{'` error
    (ubuntu 151143915885, windows 151143915696). lci: warns `Could not determine node version` and passes with
    the node on PATH (Windows `outcome` failure vs success; on Linux lci fails only because WSL has no node).
  - `n401ext` `@v4.0.1` `node-version-file: vf/ext/package.json` (`volta.extends: ../base.json`, base has
    `volta.node: 18.20.4`): `Could not determine node version ... Falling back`, runner node (v22 Windows, v24
    ubuntu) (ubuntu 151143915943, windows 151143915751). lci: node 18 (`is18` n vs y).
  - Controls match: `n402ext` (`@v4.0.2` extends: 18), `n341tv` / `n350tv` (`.tool-versions` `nodejs 18.20.4`).
- Minimal fixture `sd-min-nodefile` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/49134927871: `pkg341` failure vs success (both), `none400` failure vs success (Windows), `ext401` `is18` n vs y (both).
- Repro: `sh findings/sd_run.sh sd-min-nodefile`.
- Minimal workflow:

```yaml
      - uses: actions/checkout@v4      # vf/eng/package.json = {"name":"eng","engines":{"node":"18"}}
      - uses: actions/setup-node@v3.4.1
        with:
          node-version-file: vf/eng/package.json   # GitHub: Unable to find Node version '{'; lci: node 18
```

- Likely cause: `internal/shims/versionfile.go:583` `nodeManifestVersion` / `:494` `packageJSONNode` take only
  the major (`t.Major`), not the tag (`t.Uses`).
- Severity: low-medium (false green on v3.0-v3.4 / v4.0.0 with a package.json; wrong node on v4.0.1).
- Duplicates: none. Related closed #50 (major rules), #368, #580, #581, #582 (setup-node version files).

## 3. setup-node shim on v2 tags applies inputs the tag lacks: `cache:` before v2.2.0 (false red), `node-version-file` before v2.5.0 (other node)

- OS: both. lci 6a2dd183 (and 5b2d0a9).
- Tags (action.yml and src/main.ts per tag): `architecture` and `check-latest` came in v2.1.x, `cache` in v2.2.0,
  `cache-dependency-path` in v2.4.0, `node-version-file` and the `cache-hit` output in v2.5.0. An older tag
  warns `Unexpected input(s)` and ignores the input.
- GitHub (sd-nodeold run 49134148925):
  - `n215cache` `@v2.1.5` `node-version: '18'`, `cache: npm`, no root lock file: `##[warning]Unexpected input(s)
    'cache', valid inputs are [...]`, step passes (ubuntu 151143915775, windows 151143915989). lci: the cache
    check fails the step (text from source `setup.go:1769`: `Dependencies lock file is not found in <workspace>.
    Supported file patterns: ...`), `outcome` success vs failure.
  - `n240file` `@v2.4.0` `node-version-file: vf/.nvmrc` (`v18`): no version request, the runner node (ubuntu
    151143915776, windows 151143915886). lci: installs node 18 (`is18` n vs y).
- Minimal fixture `sd-min-nodein` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/49134932825: `cache215` success vs failure, `file240` `is18` n vs y (both OSes).
- Repro: `sh findings/sd_run.sh sd-min-nodein`.
- Minimal workflow:

```yaml
      - uses: actions/setup-node@v2.1.5   # no package-lock.json in the repo
        with:
          node-version: '18'
          cache: npm                       # GitHub: Unexpected input warning, passes; lci: fails
```

- Likely cause: `internal/shims/setup.go:1403` `inputSince` has no `node` entry (cache 2.2, cache-dependency-path
  2.4, node-version-file 2.5); `nodeAutoCache`/`cache` read for every tag.
- Severity: medium (false red for `cache:` on v2.0-v2.1; wrong node for v2.0-v2.4 `node-version-file`).
- Duplicates: none. Related closed #603 (setup-node v3.x outputs), #596-#602 (same rule for other actions).
  Alternative: comment on #603.
- Note: `cache:` on v2.2-v2.5 (and every setup-node before the cache service v2 client) fails on GitHub with
  `Cache service responded with 400`: see "Comment candidates" (#320).

## 4. setup-python shim on v2-v4.5 tags: no `3.x` default on v2/v3; applies inputs, outputs and env the tag lacks (python-version-file, allow-prereleases, python-path, env)

- OS: both. lci 6a2dd183 (and 5b2d0a9).
- Tags (action.yml and source per tag): v2.x and v3.x give `python-version` the default `'3.x'` (v4.0.0 removed
  it); `cache` + `cache-dependency-path` v2.3.0; `cache-hit` output v3.1.1;
  `python-version-file`, the default `.python-version` and the `python-path` output v4.0.0 (v4.0.0 throws when
  neither input is set and `.python-version` is missing; v4.1.0 warns); `PKG_CONFIG_PATH` env v4.0.0;
  `Python_ROOT_DIR` / `Python2_ROOT_DIR` / `Python3_ROOT_DIR` env v4.1.0; `allow-prereleases` v4.6.0.
  `pythonDeclared` knows only update-environment, check-latest, freethreaded, pip-install, pip-version.
- GitHub (sd-pyold run 49134154910, sd-pyenv run 49134528368):
  - `def222` `@v2.2.2` and `def310` `@v3.1.0` with no inputs (sd-min-pydef run
    https://github.com/sankalphs/lci-difftest/actions/runs/49135715310, def222 ubuntu 151148872423, windows
    151148872280; def310 ubuntu 151148872225, windows 151148872252): GitHub sets up the newest python 3.x (3.15):
    `python-version` output 3.15, `pythonLocation` set. lci: no request, no output, no PATH or env change
    (`pv` 3.15 vs '', `loc` set vs ''). Control `def410` (`@v4.1.0`, warning, PATH python) matches.
  - `p450pre` `@v4.5.0` `python-version: '3.13'`, `allow-prereleases: maybe`: `Unexpected input(s)
    'allow-prereleases'`, python 3.13 set up (ubuntu 151143934280, windows 151143934355). lci: fails the step
    (text from source `setup.go:390` `requestEarlier`: `input allow-prereleases "maybe" is not a YAML 1.2 Core
    Schema boolean ...`), `outcome` success vs failure
    (false red). Control `p460pre` (`@v4.6.0`) fails on both.
  - `p400none` `@v4.0.0` with no inputs and no `.python-version`: `##[error]The specified python version file
    at: .../.python-version does not exist` (ubuntu 151143934200, windows 151143934237). lci passes (false
    green). Control `p410none` (`@v4.1.0`) passes on both.
  - `p310file` `@v3.1.0` `python-version-file: pyver.txt` (`3.13`): GitHub reads no file and uses the
    default `3.x` (output 3.15, not 3.13; ubuntu 151143934079, windows 151143934274). lci: python 3.13 (`pv` 3.15 vs 3.13, `is313` n vs y).
  - `python-path` output on `@v2.2.2` / `@v3.1.0` (`p222cache`, `p310path`, ubuntu 151143934350, windows
    151143934417): GitHub '' , lci set. `p222cache` (`@v2.2.2` `cache: pip`): GitHub `Unexpected input(s)
    'cache'`, no `cache-hit`; lci `cache-hit=false`.
  - Env (sd-pyenv `e310` `@v3.1.0`, ubuntu 151145092899, windows 151145092832): GitHub sets neither
    `PKG_CONFIG_PATH` nor `Python_ROOT_DIR`/`Python3_ROOT_DIR`; lci sets all. `e400` (`@v4.0.0`, ubuntu
    151145093023, windows 151145093110): GitHub sets `PKG_CONFIG_PATH` only; lci also the `*_ROOT_DIR` vars.
    Control `e410` matches.
- Minimal fixture `sd-min-pyold` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/49134938359: `pre450` success vs failure, `none400` failure vs success, `file310` 3.15 vs 3.13, `env310`/`env400` env and `python-path` (both OSes).
- Repro: `sh findings/sd_run.sh sd-min-pyold`.
- Minimal workflow:

```yaml
      - uses: actions/setup-python@v4.5.0
        with:
          python-version: '3.13'
          allow-prereleases: maybe   # GitHub: Unexpected input warning, passes; lci: fails
      - uses: actions/setup-python@v4.0.0   # no .python-version: GitHub fails; lci passes
```

- Likely cause: no default version for v2/v3 (`Tools`, `setup.go:55`); `internal/shims/setup.go:1354` `pythonDeclared` (no python-version-file / allow-prereleases /
  cache rule), `setup.go:390` `requestEarlier` reads `allow-prereleases` for every tag, `setup.go:1659`
  `pythonEnv` and the `python-path` output (`setup.go:1097`) set for every tag.
- Severity: medium (false red for allow-prereleases; false green for v4.0.0; wrong python for v3 version files).
- Duplicates: none. Related closed #597 (setup-python v4.0+ inputs by tag; this is the same rule on the tags
  and inputs it missed, alternative: a comment there), #50, #116.

## 5. (low) setup-python: a pyproject.toml whose requires-python (or poetry python) is not a string passes in lci; setup-python fails `version.split is not a function`

- OS: both. lci 6a2dd183 (and 5b2d0a9).
- GitHub (sd-pyenv run 49134528368, `@v5.6.0`): `t_num` `[project] requires-python = 3.13` (TOML float) and
  `t_tbl` `[tool.poetry.dependencies] python = { version = "^3.13" }` fail with `##[error]version.split is not a
  function` (t_num ubuntu 151145092840, windows 151145093057; t_tbl ubuntu 151145092872, windows 151145092890).
- Actual (lci): no version request (the python on PATH), step passes (false green).
- Minimal fixture `sd-min-pytoml` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/49134943815: `num`/`tbl` failure vs success (both OSes).
- Repro: `sh findings/sd_run.sh sd-min-pytoml`.
- Minimal workflow:

```yaml
      - uses: actions/checkout@v4     # pyproject.toml: [project] / requires-python = 3.13
      - uses: actions/setup-python@v5
        with:
          python-version-file: pyproject.toml
```

- Likely cause: `internal/shims/versionfile.go:108` `doc.str(...)` (`toml.go:89`) gives "" for a value that is not
  a string; the action calls `.split(',')` on it.
- Severity: low (invalid project metadata).
- Duplicates: none (also searched Sathvikar01/lci). Related closed #364, #366, Sathvikar01/lci#780 (malformed
  TOML refused, not a non-string value).

## 6. setup-java shim on v1/v2 tags: `@v1` without `distribution` fails (GitHub v1 installs Zulu); `cache:` on v2.0-v2.2 runs the dependency-file check (GitHub ignores it)

- OS: both (the Windows legs show it; on WSL the report step also fails because WSL has no java).
- Tags: v1.x has no `distribution` input (Zulu only) and reads `version`, then `java-version`; `cache` came in
  v2.3.0.
- GitHub (sd-javaold run 49134585672):
  - `j144` `@v1.4.4` `java-version: '25'`: passes, java 25 on PATH, `version` output 25.x (ubuntu 151145273626,
    windows 151145273345). lci: `##[error]distribution input is required` (outcome success vs failure).
  - `j220cache` `@v2.2.0` `distribution: temurin`, `java-version: '25'`, `cache: maven`, no pom.xml: `Unexpected
    input(s) 'cache'`, passes (ubuntu 151145273326, windows 151145273461). lci: `No file in ... matched to
    [**/pom.xml,...]`, step fails. Control `j230cache` (`@v2.3.0`) fails on both.
- Minimal fixture `sd-min-javaold` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/49134954053: `v144` and `cache220` success vs failure (Windows; Linux the same plus no java).
- Repro: `sh findings/sd_run.sh sd-min-javaold`.
- Minimal workflow:

```yaml
      - uses: actions/setup-java@v1.4.4
        with:
          java-version: '25'          # GitHub: Zulu 25; lci: distribution input is required
```

- Likely cause: `internal/shims/setup.go:2179` `javaInputs` requires `distribution` for every tag (added in
  feb8b60b); `inputSince["java"]` (`setup.go:1408`) has no `cache` (2.3) entry; `version` input not read on v1.
- Severity: medium (false red on old pinned tags).
- Duplicates: none. Related closed #599 (setup-java v3/v5 inputs by tag), #42. The v1 case comes from the fix
  of Sathvikar01/lci#330 (feb8b60b, `distribution` required): right for v2+, wrong for v1. Alternative: comment on
  #599.

## 7. (low) setup-go shim on v3.0-v3.2: `architecture:` (input from v3.3.0) gives a version-mismatch warning and gap; GitHub ignores it

- OS: both. lci 6a2dd183.
- GitHub (sd-archold run 49134161439, `g320arch` `@v3.2.0` `go-version: '1.21'`, `architecture: x86`):
  `Unexpected input(s) 'architecture'`, go 1.21 amd64, passes (ubuntu 151143955488, windows 151143955501).
- Actual (lci): `##[warning]go 1.21.13 is x64, architecture x86 was requested`, and the result has the gap
  `version:actions/setup-go failure:version-mismatch` (`result.gaps`). The step passes and the Windows exit code
  is 0 (ADR 0041: a mismatch is a warning; with `--strict` the step fails). So the effect is a false warning and
  gap record, and a false red with `--strict`.
- Minimal fixture `sd-min-goarch` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/49134949332: `arch320`: lci `version:actions/setup-go failure:version-mismatch` gap on both OSes, GitHub passes.
- Repro: `sh findings/sd_run.sh sd-min-goarch`.
- Likely cause: `inputSince["go"]` (`setup.go:1407`) has no `{"architecture", 3, 3}` entry.
- Severity: low.
- Duplicates: none. Alternative: comment on closed #598 (setup-go v3 inputs by tag; this entry was missed).

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| sd-nodeold | diffs (findings 1-3, #320 note) | diffs (same) | 14 cases |
| sd-pyold | diffs (finding 4, #320 note) | diffs (same) | 12 cases |
| sd-archold | diffs (finding 7; v3.3.0 / v2.1.5 x86 = mismatch gap, design) | same | 4 cases |
| sd-pyenv | diffs (findings 4, 5) | same | 8 cases |
| sd-javaold | diffs (finding 6) | report step fails (no java in WSL, environment) | 3 cases |

| sd-min-nodever | diffs (confirmed) | diffs (confirmed) | run 49134922335 |
| sd-min-nodefile | diffs (confirmed) | diffs (confirmed) | run 49134927871 |
| sd-min-nodein | diffs (confirmed) | diffs (confirmed) | run 49134932825 |
| sd-min-pyold | diffs (confirmed) | diffs (confirmed) | run 49134938359 |
| sd-min-pytoml | diffs (confirmed) | diffs (confirmed) | run 49134943815 |
| sd-min-javaold | diffs (confirmed) | diffs (confirmed) | run 49134954053 |
| sd-min-pydef | diffs (confirmed, finding 4) | diffs (confirmed) | run 49135715310 |
| sd-min-goarch | diffs (confirmed) | diffs (confirmed) | run 49134949332 |

## Comment candidates

- **#320** (checked on main 6a2dd183): old setup-* tags that GitHub now fails still run green in lci. (a) `cache:`
  on tags with the old `@actions/cache` client fails on GitHub with `##[error]Cache service responded with 400`:
  `actions/setup-node@v2.4.0` / `@v2.5.0` `cache: npm` (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49134148925, jobs 151143915727 ubuntu, 151143915807
  windows), `actions/setup-python@v2.3.0` / `@v3.0.0` / `@v3.1.1` `cache: pip` (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49134154910, jobs 151143934277, 151143934365 ubuntu,
  151143934343, 151143934443 windows; also `Cache folder path is retrieved for pip but doesn't exist on disk`).
  lci passes with `cache-hit=false`. (b) `actions/setup-node@v2.0.0` writes `::add-path::`, which the runner
  refuses (`The add-path command is disabled`), so the step fails (run
  https://github.com/sankalphs/lci-difftest/actions/runs/49134161439, jobs 151143955262 ubuntu, 151143955309
  windows); lci passes.

- Alternatives (if the orchestrator prefers comments to new issues): finding 3 on #603, finding 4 on #597,
  finding 6 on #599, finding 7 on #598 (each: the per-tag rule misses the tags or inputs listed in the finding).

## Notes

- Not tested in this round (time): current-major neighbours of go.mod go/toolchain lines, `.java-version`,
  `.tool-versions`; `check-latest` / `architecture` with invalid values on current majors; setup-* outputs in
  `if:` expressions; actions/cache and upload/download-artifact v4 invalid inputs; checkout inputs; github-script.
  Earlier waves covered most of them (YN, WX, UQ, UF, WF, WL, XO, YC, YH, VU, UJ).
- Fixtures sd-nodeold, sd-pyold, sd-archold: the generator changed their report env after the publish; the
  folders were restored from their fx/ branches (`sd_gen.py` regenerates them with two extra unused env lines).

- Free commit memory before each lci run: 22.9-25.5 GB (out_sd_*.log). WSL ran normally.
- GitHub forces the node12/node16/node20 actions (setup-* v1-v4) to Node.js 24 and warns; the old tags still
  run, so their behaviour is the reference.
- Tool cache: the runs added node 18.20.8, node 18.20.4 (`.tool-versions` / `volta` cases) and go 1.21.13 to the
  shared lci tool caches on both hosts (Windows about 362 MiB, WSL about 498 MiB); they stay for reuse. No java
  was downloaded (the WSL java legs fail before the setup).
- Cleanup: the 13 Windows clones (%TEMP%\lci-difftest-work\fx_sd-*, about 115 MB) and the 13 WSL clones
  (~/difftest-work/fx_sd-*, 116 MB) are deleted. No --isolate run, so no lci-slots entries; no xk-* dirs; no
  GitHub caches on fx/sd-* (the old-client cache saves failed). No tags, secrets, variables or environments made.
- Left behind: branches fx/sd-* (13, small), fixtures/sd-*, out/sd-* reports, the tool-cache entries above, lci
  run directories in the lci state dirs.

## Checked and matching

- setup-node: `@v2.5.2` `node-version-file` (.nvmrc), `@v3.4.1` / `@v3.5.0` `.tool-versions` `nodejs 18.20.4`,
  `@v4.0.2` `volta.extends`, `@v4.0.1` package.json without fields (Windows; WSL has no node).
- setup-python: `@v4.0.0` `python-version-file`, `@v4.1.0` no inputs (warning), `@v4.6.0`
  `allow-prereleases: maybe` (fails on both), `@v4.1.0` env, `@v5.6.0` `update-environment: false` (no PATH/env,
  `python-path` set), pyproject `requires-python = "==3.13.*"` (3.13 on both).
- setup-java `@v2.3.0` `cache: maven` without pom.xml (fails on both). setup-go `@v3.3.0` / setup-node `@v2.1.5`
  `architecture: x86`: GitHub fails (no x86 build), lci reports a version-mismatch gap (design).

## Ruled out

- Runner node / python versions (`n401none` v22 vs v24, `p310file` 3.15, pyproject `^3.13` 3.15 vs host 3.13 /
  3.14): environment, lci uses a local tool that fits the request (ADR 0073).
- WSL legs without node / java on PATH (`arch=none`, report step failures): environment.
- `cache-hit` / outcome of setup-node v2.4-v2.5 and setup-python v2.3-v3.1 `cache:`: GitHub fails on the cache
  service (old client), see #320 comment candidate, not a missing-input bug.
