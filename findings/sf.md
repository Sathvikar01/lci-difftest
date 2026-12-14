# SF findings: action shims on their current majors

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183).

Method:
- Fixtures are one job per case (`matrix.case` x `os`). Each case has 1-3 steps with ids `s<i>_<case>` and
  `continue-on-error: true`; a report step prints outcome, outputs and the tools on PATH as `DIFF::` markers.
  Generator: `findings/sf_gen.py`. Driver: `sh findings/sf_run.sh <fixture>...` (publish, lci Windows, lci WSL,
  GitHub, compare). Diff view: `python findings/sd_show.py <fixture>`; GitHub error lines:
  `python findings/sd_ghlog.py <fixture> <case>...`; Windows lci step log: `python findings/sf_logs.py <fixture> <case>`.
- The report step ends with exit 1 when its last output is empty, on both sides. This is harmless and the same
  everywhere; compare the markers, not the job conclusion.
- Logs: `findings/out_sf_1.log` (sf-ver), `out_sf_2.log` (sf-cache, sf-art, sf-co), `out_sf_3.log` (sf-min-*
  version fixtures), `out_sf_4.log` (sf-co-min-shared, sf-co-min-iso, sf-min-arthex, sf-java), `out_sf_5.log` (sf-min-java).
- No finding is "(main only)": the cause code is the same at 5b2d0a9 for each one (checked with `git show 5b2d0a9:...`:
  goLineRE/toolchainRE `(?m)^`, ToLower base name, `base == "pipfile"`, plainPythonVersions, the python-version
  line split, NormArch ToLower, GOTOOLCHAIN set only on success, parseInt, Call.Input TrimSpace, firstLine, toolVersions).

## 1. setup-go: a go.mod with CR-only or U+2028 line ends has no go line in lci; setup-go reads `go 1.21.13`

- GitHub: setup-go v6/v7 read the go line with JavaScript `/m` regexes, where `^` also matches after a lone CR
  and after U+2028/U+2029. They install go 1.21.13.
- lci: `internal/shims/versionfile.go:19-20` (`toolchainRE`, `goLineRE`, Go `(?m)^` matches only after `\n`) and
  `goModVersion` (`versionfile.go:243`) find no go line. The request is empty, so lci uses the go on PATH:
  Windows uses the host go 1.27.4 and passes; WSL has no go and the step fails.
- Repro: `go.mod` = `"module example.com/m\rgo 1.21.13\r"` (or the same with U+2028), `go-version-file: go.mod`.
- Minimal fixture: `fixtures/sf-min-gomodle`, run https://github.com/sankalphs/lci-difftest/actions/runs/49189710745
  (cr6 u151321717038 w151321717199, cr7 u151321716978 w151321717073, ls7 u151321717121 w151321717159).
  First seen in sf-ver g_cr/g_ls (run 49188667384).
- Related, not the same: #483 (tab or leading blanks in the go line).
- Severity: low (another go version; a false green on Windows).

## 2. Version file names are compared without case: `GO.MOD`, `.TOOL-VERSIONS` and `pipfile` get the special parsers

- GitHub: setup-go compares the base name exactly with `go.mod`, `go.work`, `.tool-versions`. `GO.MOD` is read as a
  plain file: "Unable to find Go version 'module example.com/up...'". setup-python detects a Pipfile with the
  case-sensitive `match('Pipfile')`: `pipfile` is a plain file and fails ("The version '[requires]' ... was not found").
- lci: `internal/shims/versionfile.go:54` and `:294` lower-case the base name
  (`strings.ToLower(path.Base(...))`), so these files get the go.mod / .tool-versions / Pipfile parsers and pass.
- Minimal fixture: `fixtures/sf-min-vfcase`, run https://github.com/sankalphs/lci-difftest/actions/runs/49189717447
  (gomod7 u151321738865 w151321738954, gotv7 u151321738966 w151321738860, piplow7 u151321738870 w151321738889).
- Severity: low (false green; on a case-insensitive file system the name is still what the YAML says).

## 3. setup-python: Pipfile detection is a path substring on GitHub; lci compares the base name

- GitHub (setup-python v7.1.0 `getVersionInputFromFile`): any path that contains `Pipfile` is read as a Pipfile.
  `pf/Pipfile.ci` gives 3.13. `Pipfile.d/.python-version` is TOML-parsed and fails
  ("Invalid character, expected "=" at row 1, col 6").
- lci: `versionfile.go:117` and `:295` test `base == "pipfile"`. `Pipfile.ci` is a plain file (unreadable request,
  mismatch warning, host python 3.11/3.14 used); `Pipfile.d/.python-version` is a plain file and passes.
- Minimal fixture: `fixtures/sf-min-pipfile`, run https://github.com/sankalphs/lci-difftest/actions/runs/49189723081
  (pipci7 u151321756640 w151321756673, pipdir7 u151321756576 w151321756696).
- Severity: medium-low (another python version or a false green).

## 4. setup-python: an indented `#` line in .python-version is a version on GitHub; lci skips it as a comment

- GitHub: the plain file reader tests `line.startsWith('#')` before the trim. `"  # pinned\n3.13\n"` gives the
  versions `# pinned` and `3.13`; the step fails ("The version '# pinned' ... was not found").
- lci: `versionfile.go:345-346` (`plainPythonVersions`) trims first and then skips `#`; the step passes with 3.13.
- Minimal fixture: `fixtures/sf-min-pyplain` hashsp7, run https://github.com/sankalphs/lci-difftest/actions/runs/49189728919
  (u151321775209 w151321775592).
- Related, not the same: #50 (a `#` comment at column 0, which both sides skip now).
- Severity: low (false green).

## 5. setup-python: a whitespace-only middle line in the `python-version` input fails on GitHub; lci drops it

- GitHub: `getMultilineInput` keeps whitespace-only lines and trims them to `''`. `"3.13\n   \n3.12"` installs 3.13
  (output `python-version` 3.13) and then fails: "versionSpec parameter is required".
- lci: `internal/shims/setup.go:495-498` drops blank lines; 3.12 is selected and the step passes.
- Minimal fixture: `fixtures/sf-min-pyplain` inblank7, run https://github.com/sankalphs/lci-difftest/actions/runs/49189728919
  (u151321775669 w151321775426).
- Severity: low (false green).

## 6. setup-go/node/python: `architecture: X64` (upper case) passes in lci; GitHub fails

- GitHub: the actions use the value as given. setup-go and setup-node fail on both OSes, setup-python fails on
  Linux ("Unable to find Go version '1.21.13' for platform linux and architecture X64", "The version '3.13' with
  architecture 'X64' was not found"). setup-python on Windows passes on both sides.
- lci: `internal/shims/setup.go:698` (`NormArch`) lower-cases the value; the step passes with no note.
  `architecture: foo` gives only a mismatch warning in lci; GitHub fails.
- Minimal fixture: `fixtures/sf-min-archcase`, run https://github.com/sankalphs/lci-difftest/actions/runs/49189735066
  (go7 u151321795403 w151321795365, node7 u151321795520 w151321795386, py7 u151321795400, pyfoo7 u151321795553 w151321795428).
- Related: closed #363 (aliases amd64/x86_64, same `NormArch`). This can be a comment on #363 instead of a new issue.
- Severity: low (false green).

## 7. setup-go v7: a step that fails on an invalid `cache:`/`check-latest:` boolean still exports GOTOOLCHAIN=local on GitHub

- GitHub (setup-go v7 run; v6 not run): setup-go `run()` calls `setGoToolchain()` (export GOTOOLCHAIN=local) before it reads the boolean inputs.
  `cache: maybe` or `check-latest: maybe` fails the step, but later steps see GOTOOLCHAIN=local.
- lci: `internal/shims/setup.go:1117` sets GOTOOLCHAIN only on success; later steps see no GOTOOLCHAIN. The same
  occurs when lci fails earlier than GitHub (sf-ver g_cr on Linux).
- Minimal fixture: `fixtures/sf-min-gotcexp`, run https://github.com/sankalphs/lci-difftest/actions/runs/49189742514
  (cache7 u151321818034 w151321818217, cl7 u151321818108 w151321818050).
- Severity: low (only with `continue-on-error`; a later go command can then switch toolchains in lci).

## 8. upload-artifact: `compression-level: '0xA'` passes in lci; GitHub fails (JavaScript parseInt reads hex)

- GitHub: upload-artifact v4 and v7 read the level with `parseInt(str)` (no radix), so `0xA` is 10:
  "Invalid compression-level. Valid values are 0-9" (sf-art also shows RangeError options.level 10).
- lci: `internal/shims/artifact_shims.go:176-177` and `parseInt` (`:477`) read decimal digits only: `0xA` is 0,
  the step passes and uploads.
- Minimal fixture: `fixtures/sf-min-arthex`, run https://github.com/sankalphs/lci-difftest/actions/runs/49190190749
  (hex7 u151323253708 w151323253733, hex4 u151323253630 w151323253627). First seen in sf-art a_hexcl (run 49189117888).
- Related, not the same: #154 (`abc` and other invalid values; fixed).
- Severity: low (false green).

## 9. checkout: `ref:` of NBSP + a commit SHA checks out the commit in lci; checkout v4.4.0+/v6/v7 fetch it as a branch and fail

- GitHub: checkout v4.4.0 (backport "allow-unsafe-pr-checkout", actions/checkout#2502 and actions/checkout#2524) and the current v6 and v7
  tags test the SHA form on an ASCII-only trim of the input. `" <sha>"` is not a SHA, so the action fetches
  `+refs/heads/<sha>*` and `+refs/tags/<sha>*` and fails ("The process '/usr/bin/git' failed with exit code 1").
  checkout v4.3.1 still trims NBSP and passes (sf-co k_nbsp4, run 49189123317).
- lci: passes in the shared workspace and with `--isolate`. `internal/shims/shims.go:130` (`Call.Input`) uses
  `strings.TrimSpace`, which removes U+00A0, so both modes see the bare SHA (`checkout.go:88` shared, `:143` isolate).
- Minimal fixtures: `fixtures/sf-co-min-shared`, run https://github.com/sankalphs/lci-difftest/actions/runs/49190176464
  (nbsp7 u151323207760 w151323207744, nbsp6 u151323207756 w151323207640, nbsp4 u151323207541 w151323207629);
  `fixtures/sf-co-min-iso` (`--isolate`), run https://github.com/sankalphs/lci-difftest/actions/runs/49190183771
  (nbsp7 u151323231279 w151323231368, nbsp4 u151323231167 w151323231257).
- Severity: low (false green; the upstream change is a security fix for refs named like a SHA).

## 10. setup-java: a `.java-version` with a number in a `#` comment line; GitHub selects the comment number

- GitHub: setup-java reads `.java-version` with a regex without `/m`: the first number after the start, a blank
  or `-` counts, also in a comment. `"# was 21\n25\n"` installs Java 21.
- lci: `internal/shims/versionfile.go:457` (`firstLine`) skips `#` lines and requests 25; on Windows it uses the
  host Java 25.0.2 with no mismatch warning.
- Minimal fixture: `fixtures/sf-min-java` cmt5 (`@v5`) and cmt6 (`@v6`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49191744132 (cmt5 w151328320318 u151328320325,
  cmt6 w151328320345 u151328320234). First seen in sf-java j_cmt (run 49190197822). Confirmed with Windows lci;
  the WSL lci legs fail for every Java case because WSL has no JDK (environment).
- Severity: low (another Java version, silently).

## 11. setup-java: `.tool-versions` with `JAVA` in upper case fails in lci; setup-java matches it without case

- GitHub: the `.tool-versions` regex has the `i` flag (`/^java\s+.../im`): `JAVA temurin-25` installs Java 25.
- lci: `internal/shims/versionfile.go:467` (`toolVersions`) compares the tool name exactly: "jv/tvup/.tool-versions
  has no java version", the step fails.
- Minimal fixture: `fixtures/sf-min-java` tvup5 (`@v5`) and tvup6 (`@v6`), run
  https://github.com/sankalphs/lci-difftest/actions/runs/49191744132 (tvup5 w151328320319 u151328320361,
  tvup6 w151328320373 u151328320352). First seen in sf-java j_tvup (run 49190197822). Confirmed with Windows lci.
- Severity: low (false red; rare file content).

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| sf-ver | yes | yes | 31 version-file / input cases (setup-go/node/python v7) |
| sf-cache | yes | yes | 16 actions/cache v4-v6 cases; all match |
| sf-art | yes | yes | 6 upload/download-artifact cases |
| sf-co | yes | yes | 16 checkout cases, `--isolate` |
| sf-min-gomodle | yes | yes | finding 1 |
| sf-min-vfcase | yes | yes | finding 2 |
| sf-min-pipfile | yes | yes | finding 3 |
| sf-min-pyplain | yes | yes | findings 4, 5 |
| sf-min-archcase | yes | yes | finding 6 |
| sf-min-gotcexp | yes | yes | finding 7 |
| sf-min-arthex | yes | yes | finding 8 |
| sf-co-min-shared | yes | yes | finding 9, filter and repository cases |
| sf-co-min-iso | yes | yes | finding 9 with `--isolate` |
| sf-java | yes | no JDK | findings 10, 11 (first seen) |
| sf-min-java | yes | no JDK | findings 10, 11 on setup-java v5 and v6 |

## Comment candidates

- **#147** (checked on main 6a2dd183): checkout `filter: nope:1` passes in lci (shared and `--isolate`; with
  `--isolate` lci sets `remote.origin.partialclonefilter` to `nope:1`). GitHub fails: "fatal: invalid filter-spec
  'nope:1'". sf-co-min-shared run 49190176464 (u151323207597 w151323207542); sf-co-min-iso run 49190183771.
- **#363** (checked on main 6a2dd183): see finding 6 (`X64` in upper case passes through the same `NormArch`).
- **#55** (checked on main 6a2dd183): `.nvmrc` `20 # LTS` and `.tool-versions` `golang 1.24.13 1.21.13` give only a
  mismatch warning; GitHub fails both. This is the designed warning of f0437013; mention only if the warning is
  thought too weak.

## Notes

- Free commit memory before each lci run: 21.6-24.8 GB. No waits were necessary.
- Nothing was installed on Windows or WSL. WSL has no JDK, node or go; the WSL Java legs fail for that reason.
- No secrets, variables, environments or tags were created.
- Fork search (Sathvikar01/lci): #-numbers there about multiline .python-version (778), Pipfile tables (689, 779),
  asdf Java distribution (812) and architecture (870, 903) were read; none covers a finding here.
- checkout v4.4.0+/v7 have the new input `allow-unsafe-pr-checkout`; I did not test how the lci shim reads it.
- github-script v9 is not shimmed (it needs remote actions); not tested.

## Checked and matching

- sf-ver: g_tc, g_tcloc, g_two (GOTOOLCHAIN=local of step 1 makes step 2 read the go line), g_work, p_multi,
  p_inmulti, p_venvptr, p_tvcmt, n_cmt, n_tv, n_clyes, g_clyes and g_cacheYes outcomes, Windows p_x64up.
- sf-cache: all 16 cases (prefix and restore-key order, lookup-only hit/miss, fail-on-cache-miss variants, path
  order, `./` paths, commas in key and restore-keys, duplicate save, key case, combined restore/save hit and
  partial hit, blank restore-key lines).
- sf-art: `compression-level: '0x9'` (hex 9, valid on both sides), retention-days 91 and 99999999999, a CJK
  artifact name, download with a name mismatch.
- sf-co: k_branch, k_fdneg, k_filter, k_ftags, k_heads, k_pathout, k_repocase, k_tabsha7, k_unsafe, k_upper,
  k_v6ftag, k_nbsp4 (v4.3.1); k_short fails on both sides.
- sf-java on Windows: j_sdkind (indented `java=`), j_sdkok, j_clyes.

## Ruled out

- p_pypy: lci notes "cannot check pypy3.10 (only CPython is checked)": a documented limit.
- n_inline, g_tvmulti: designed warning (see #55 above).
- checkout `repository: owner/repo/x`: GitHub fails "Invalid repository ... Expected format {owner}/{repo}."; lci
  reports the gap `unsupported:checkout-other-repo` and skips the step (ADR 0040 gap, reported to the user).
- Tool markers (host versions against runner versions) and WSL legs without a JDK: environment.
