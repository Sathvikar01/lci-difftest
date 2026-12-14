# ln findings (.NET)

lci version: 0.1.1-1907-g138b83f2 (Windows and WSL Ubuntu 24.04). Second host (laptop).
Result: no new lci bug found in the .NET area. All differences were environment, design, harness artifacts or races (see "Ruled out").

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ln-test-trx (xunit fail/skip/theory, trx logger, upload/download-artifact, --blame crash, step summary) | MATCH except `dl_files` (other OS leg not run: os-mismatch, design) | same | https://github.com/Sathvikar01/lci-difftest/actions/runs/49311246539 |
| ln-build-diag (warnings, -warnaserror, TreatWarningsAsErrors, CS errors, manual annotations) | MATCH | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49311272308 |
| ln-run-exit (Environment.Exit via bash/pwsh/cmd, stderr, UTF-8 bytes, stdin, env passthrough) | diffs: `ok` job (SDK 11 on GitHub), pwsh_capture_types (race) | `ok` job (SDK 11 on GitHub) | https://github.com/Sathvikar01/lci-difftest/actions/runs/49311289884 |
| ln-format-tool (dotnet format --verify-no-changes, local tool manifest + csharpier, dotnet new) | MATCH | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49313067708 |
| ln-ci-env (GITHUB_ACTIONS/CI seen by MSBuild, SourceRevisionId=GITHUB_SHA, step env override, GITHUB_ENV) | image/design diffs only (see below) | same | https://github.com/Sathvikar01/lci-difftest/actions/runs/49313095264 |
| ln-setup-remote (remote_actions: setup-dotnet@v4 multi-version, global-json-file, bad inputs, source-url) | only DOTNET_MULTILEVEL_LOOKUP (image) and harness exit-code list | same | https://github.com/Sathvikar01/lci-difftest/actions/runs/49313116391 |
| ln-min-pwsh-order (30x pwsh `2>&1` order) | MATCH | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49323048805 |

7 fixtures, all behaviors that matter MATCH: step outcomes with continue-on-error, dotnet test/format/build exit codes, xunit/trx output and counters, blame sequence files, warning/error codes, UTF-8 bytes (LF vs CRLF equal on both OS), setup-dotnet outputs, SDK list, DOTNET_ROOT/PATH, global-json-file, invalid-input failures (all 4 outcomes equal), tool restore/list, dotnet new file sets, MSBuild property pickup of GITHUB_ACTIONS/CI/GITHUB_SHA, GITHUB_ENV.

## Ruled out

- GitHub default SDK is 11 (preview) in ubuntu-latest and windows-latest (`DIFF::sdk_major=11`); host SDKs are 10 (Windows) and 8 (WSL). `dotnet run -tl:off -- exit 0` drops the app args on SDK 8/10 (rc 99) but passes them on SDK 11: SDK behavior, environment.
- `pwsh_capture_types` String,ErrorRecord vs ErrorRecord,String: GitHub itself is non-deterministic (30 runs: 23/7 and 27/3, run 49323048805).
- `dl_files` of download-artifact pattern: the other OS leg is skipped locally (os-mismatch, design).
- `DOTNET_MULTILEVEL_LOOKUP=0`, `ImageOS`, `ImageVersion`: set by the runner image (#68 covers ImageOS with --hosted). `RUNNER_ENVIRONMENT` self-hosted without --hosted: design (ADR 0083).
- `GITHUB_ACTOR_ID` unset: lci sets it only when the identity resolves (internal/runner/identity.go:91); design.
- `ln-setup-remote` "failing exit codes" diff: lci lists exit code 1 for failed (continue-on-error) node-action steps; GitHub logs only `##[error]<message>` for those. Harness-level, no visible effect.
- Annotation compare (`ln_annot_cmp.py`, copy of o_annot_cmp.py with this repo and distro): extra "Process completed with exit code N" only on the lci side is a filter in the script (GitHub does create them: check-run 151729164028); Node 20 deprecation warnings are #99.
- Fixture bugs (same on both sides): `grep -c` with 0 matches fails under `bash -e`; setup-dotnet `cache: true` without packages.lock.json fails both sides ("Some specified paths were not resolved").
- Known: #772 (no setup-dotnet shim; used remote_actions), #209, #96, #427, #57 not re-tested.
- Timing note: with remote_actions the setup-dotnet legs took 411 s (Linux) and 784 s (Windows) in lci (SDK downloads, 8.0.x + 9.0.x + LTS runtime install per step).
