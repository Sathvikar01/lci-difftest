# RV findings: actions/setup-java (shim) and actions/setup-dotnet (remote action)

lci: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree as main 6a2dd183). Main 138b83f2 changes
only `internal/shims/maven.go` by 3 lines (toolchains.xml from v3.6.0, #648) for these areas. Findings 1-4 and the
#363 comment were also checked on Windows with a 138b83f2 build: same markers. Finding 5 was not rerun there:
`internal/runner/matcher.go` is the same in 6a2dd183 and 138b83f2.
setup-java tags on GitHub: `@v6` = v6.3.0 (2026-11-14), `@v5` = v5.7.0, `@v4` = v4.x.
All fixtures put the Maven files in `settings-path: ${{ runner.temp }}/...` on both sides (never `~/.m2`).

## 1. setup-java v5.5.0+ shim merges toolchains.xml as v4 did: new toolchain last, same id twice, and `overwrite-settings: false` skips the update

- OS: both. Tags: `@v5` (v5.5.0 and later), `@v6`.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49284290177, both OSes): setup-java v5.5.0+
  reads the existing `toolchains.xml`, puts the new `<toolchain>` FIRST, and drops a later `jdk` toolchain with the
  same `<id>` (`generateMergedToolchainDefinition`, `findIndex` filter). From v5.6.0 the toolchains file is always
  updated; `overwrite-settings` gates only `settings.xml` (`writeToolchainsFileToDisk`: "Unlike settings.xml, it is
  therefore not gated behind the `overwrite-settings` input").
  - two calls `mvn-toolchain-id: first`, then `second`, same `settings-path`: ids in file order `second/first`.
  - two equal calls (`temurin`, `25`): 1 toolchain `temurin_25`.
  - call `mvn-toolchain-id: one`, then `mvn-toolchain-id: two` + `overwrite-settings: 'false'`: 2 toolchains
    `two/one` (settings.xml kept).
  - one call with `java-version: "25\n25.0"`: `temurin_25.0/temurin_25` (each install is put first).
- Actual (lci, both OSes): `first/second`; 2 toolchains `temurin_25/temurin_25`; 1 toolchain `one` (the second JDK
  is not registered); `temurin_25/temurin_25.0`. The `@v4` control (`first`, then `second`) matches: v4 appends
  (`.ele(...)`) and gates both files with `overwrite-settings`.
- Effect: maven-toolchains-plugin uses the first toolchain that matches the requirement. With two JDKs of one
  version or vendor, Maven selects another JDK locally than on GitHub. With `overwrite-settings: false` on a later
  call (a common pattern to keep a custom settings.xml), the later JDK has no toolchain locally, so a build that
  requires it fails only in lci.
- Minimal fixture: `rv-min-tcmerge`
  ```yaml
  - uses: actions/setup-java@v6
    with: {distribution: temurin, java-version: '25', settings-path: '${{ runner.temp }}/order', mvn-toolchain-id: first}
  - uses: actions/setup-java@v6
    with: {distribution: temurin, java-version: '25', settings-path: '${{ runner.temp }}/order', mvn-toolchain-id: second}
  - run: python3 tools/mx.py order "$RUNNER_TEMP/order"   # prints toolchain ids in file order
  ```
- Repro: `python harness/difftest.py all rv-min-tcmerge`.
- Likely cause: `internal/shims/maven.go:191` `toolchainsXML` inserts the entry before the root end tag and never
  dedupes by id; `maven.go:106` passes `overwrite` to `mavenWrite` for toolchains.xml on every tag.
- Duplicates: #114 (closed: no files at all) is the origin; no issue about the merge order. Severity: medium.

## 2. setup-java v5.5.0+/v6 shim writes the v5.4 settings.xml: `server-*-env-var`, `mvn-server-credentials`, `mvn-mirrors` ignored, gpg server, no interactiveMode

- OS: both. Tags: `@v5` (v5.5.0+) for `interactiveMode`; `@v6` for the rest.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49284300484, both OSes), settings.xml:
  - every v5.5.0+ file has `<interactiveMode>false</interactiveMode>` (v5 and v6 calls).
  - `@v6` `server-id: s1`, `server-username-env-var: MY_USER`, `server-password-env-var: MY_PASS`: server
    `s1` with `${env.MY_USER}` / `${env.MY_PASS}`.
  - `@v6` `mvn-server-credentials: "a1:U1:P1\nb1:U2:P2"`, `mvn-mirrors: mir1:https://repo.example.invalid/m2:central`:
    servers `a1` (`${env.U1}`/`${env.P1}`) and `b1` (`${env.U2}`/`${env.P2}`), mirror `mir1`.
  - `@v6` `gpg-passphrase-env-var: MY_GPG` (or the deprecated `gpg-passphrase: OLD_G`): no `gpg.passphrase` server;
    a profile with `<gpg.passphraseEnvName>MY_GPG</gpg.passphraseEnvName>` (v6.0.0 changed this: "Writing
    `gpg.passphrase` to settings.xml is deprecated and fails when the plugin's `bestPractices` mode is enabled").
- Actual (lci, both OSes): no `interactiveMode` element in any file; server `s1` with `${env.GITHUB_ACTOR}` /
  `${env.GITHUB_TOKEN}`; one server `github` with the default names and no mirror; `gpg-passphrase-env-var` gives
  nothing, and `gpg-passphrase: OLD_G` gives a `gpg.passphrase` server `${env.OLD_G}`. No note about the ignored
  inputs (`mavenInputs` does not list them).
- Effect: a deploy step reads credentials from other variables locally (auth fails in lci, or passes with the
  wrong account), Maven ignores the configured mirror, and maven-gpg-plugin gets no passphrase variable name.
- Minimal fixture: `rv-min-settings`
  ```yaml
  - uses: actions/setup-java@v6
    with: {distribution: temurin, java-version: '25', settings-path: '${{ runner.temp }}/envvar', server-id: s1,
           server-username-env-var: MY_USER, server-password-env-var: MY_PASS, gpg-passphrase-env-var: MY_GPG}
  - run: python3 tools/mx.py envvar "$RUNNER_TEMP/envvar"   # server ids/env names, gpg, mirrors, interactiveMode
  ```
- Repro: `python harness/difftest.py all rv-min-settings`.
- Likely cause: `internal/shims/maven.go:169` `settingsXML` (v5.4 layout) and `maven.go:15` `mavenInputs`; the v6
  inputs (`server-username-env-var`, `server-password-env-var`, `gpg-passphrase-env-var`, `mvn-server-credentials`,
  `mvn-server-repository-origins`, `mvn-repositories`, `mvn-plugin-repositories`, `mvn-mirrors`,
  `mvn-repositories-include-central`, `mvn-repositories-prioritize-central`) are not read.
- Duplicates: #114 (closed). Severity: medium.

## 3. setup-java v6 shim: an invalid `mvn-server-credentials` or `mvn-mirrors` entry, or a `mvn-toolchain-id` count mismatch, passes; GitHub fails the step

- OS: both. Tag: `@v6` (v6.3.0; the toolchain-id count check is new in v6.3.0, `@v5` passes on both sides).
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49284309816, both OSes), each step fails:
  - `mvn-toolchain-id: "x\ny"` with one `java-version`:
    `The number of Maven toolchain IDs (2) must match the number of Java versions (1)`
  - `mvn-server-credentials: bad-entry`:
    `Invalid mvn-server-credentials entry at line 1. Expected format: server-id:USERNAME_ENV:PASSWORD_ENV`
  - `mvn-mirrors: bad`: `Invalid mvn-mirrors entry at line 1. Expected format: mirror-id:mirror-url:mirror-of`
- Actual (lci, both OSes): all three steps pass with no note (false green). lci drops the toolchain ids silently.
  The same fixture has the invalid booleans `verify-signature`/`problem-matcher` (see the #443 comment candidate).
- Minimal fixture: `rv-min-badin`
  ```yaml
  - id: ids
    continue-on-error: true
    uses: actions/setup-java@v6
    with:
      distribution: temurin
      java-version: '25'
      settings-path: '${{ runner.temp }}/b'
      mvn-toolchain-id: |
        x
        y
  - run: echo "DIFF::ids=${{ steps.ids.outcome }}"   # GitHub failure, lci success
  ```
- Repro: `python harness/difftest.py all rv-min-badin`.
- Likely cause: `internal/shims/maven.go:84-86` sets `ids = nil` on a count mismatch; `mavenInputs`
  (`maven.go:15`) does not read `mvn-server-credentials` or `mvn-mirrors`, so their format is never checked.
- Duplicates: none found. Severity: medium (false green).

## 4. setup-java `distribution: jdkfile` passes with the host JDK when `jdk-file`/`jdkFile` is missing, not a file, or not given; GitHub fails

- OS: both. Tags: `@v5`, `@v6`.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49284318574, both OSes):
  - no `jdk-file`: `'jdkFile' is not specified`; no `distribution`/`path` outputs.
  - `jdk-file: nosuch-jdk.tar.gz`: `ENOENT: no such file or directory, stat '<workspace>/nosuch-jdk.tar.gz'`.
  - `@v5` `jdkFile: src` (a directory): `JDK file was not found in path '<workspace>/src'`.
- Actual (lci, both OSes): all three pass with the host java (`##[notice]distribution is not checked; the local
  java is used`), `distribution` output `jdkfile`, `path` set, `JAVA_HOME` exported (false green).
- Minimal fixture: `rv-min-jdkfile`
  ```yaml
  - id: none
    continue-on-error: true
    uses: actions/setup-java@v6
    with: {distribution: jdkfile, java-version: '25', settings-path: '${{ runner.temp }}/j'}
  - run: echo "DIFF::none=${{ steps.none.outcome }}"   # GitHub failure, lci success
  ```
- Repro: `python harness/difftest.py all rv-min-jdkfile`.
- Likely cause: `internal/shims/setup.go:2292` checks only `jdkfile` + `latest`; the `jdk-file`/`jdkFile` input is
  never read (setup-java `LocalDistribution.setupJava` throws before it looks at the tool cache only when the
  version is not cached, so on a fresh GitHub runner every case above fails).
- Duplicates: none found (`jdkfile`). Severity: medium (false green; with a real `jdk-file` lci also tests the host
  JDK, not the given archive, with only the distribution note).

## 5. (main only) (low) setup-java v6 shim always adds the java/javac problem matchers; setup-java v6.3.0 adds them only with `problem-matcher: true`

- OS: both. Tags: `@v6` (v6.3.0 default `false`), and `problem-matcher: false` on v6.0.0-v6.2.x.
- GitHub (run https://github.com/sankalphs/lci-difftest/actions/runs/49284329801, both OSes): after `@v6` with no
  `problem-matcher` (log shows `problem-matcher: false`), and after `@v6.0.0` with `problem-matcher: 'false'`,
  a failing `javac src/Broken.java` gives no annotation. With `@v6` `problem-matcher: 'true'` it gives
  `incompatible types: int cannot be converted to String` (src/Broken.java:3) on both sides.
- Actual (lci, both OSes): the `javac` annotation in all three jobs (lci log: `Added matchers: 'java', 'javac',
  'maven-javac'`).
- Minimal fixture: `rv-min-javamatcher` (the difference is in the annotations, not in markers).
- Likely cause: `internal/runner/matcher.go:653` `shimMatchers` ignores the `problem-matcher` input.
- Regression: 5b2d0a9 had no problem-matcher support (`internal/runner/matcher.go` does not exist there), so the
  default `@v6` case gave no annotation, as on GitHub v6.3.0. The `problem-matcher: true` case then had no
  annotation (#96).
- Duplicates: #96 (closed, matchers missing); no issue about matchers added where GitHub adds none. Severity: low
  (annotations only).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| rv-java1 (broad setup-java) | 37 marker diffs (findings 1-4, #363 comment) | 37 marker diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/49282465813 |
| rv-dotnet1 (setup-dotnet cache, broken lock file) | save: setup-dotnet failed (leg temp dir gone, see Notes); nolock outcomes match | MATCH apart from lci exit codes [1, 1] of continue-on-error action steps | https://github.com/sankalphs/lci-difftest/actions/runs/49283224020 |
| rv-min-tcmerge | finding 1 | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/49284290177 |
| rv-min-settings | finding 2 | finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/49284300484 |
| rv-min-badin | finding 3, #443 comment | finding 3, #443 comment | https://github.com/sankalphs/lci-difftest/actions/runs/49284309816 |
| rv-min-jdkfile | finding 4 | finding 4 | https://github.com/sankalphs/lci-difftest/actions/runs/49284318574 |
| rv-min-javamatcher | MATCH (markers); finding 5 (annotations) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49284329801 |
| rv-min-javaarch | #363 comment | #363 comment | https://github.com/sankalphs/lci-difftest/actions/runs/49284340001 |
| rv-dotnet2 (setup-dotnet cache save/restore across jobs) | restore: cache miss (#642, fixed on 138b83f2) | same | https://github.com/sankalphs/lci-difftest/actions/runs/49285839778 |

## Comment candidates

- **#443** (checked on main 6a2dd183): two more setup-java@v6 boolean inputs pass with an invalid value in lci.
  `verify-signature: maybe` fails on GitHub with `Invalid value 'maybe' for boolean input 'verify-signature'.
  Expected 'true' or 'false'.`; `problem-matcher: maybe` also fails the step on GitHub (`getBooleanInput` in
  `configureProblemMatcher`). Both pass in lci with no note (false green), on Windows and Linux, also with a
  138b83f2 build. Run https://github.com/sankalphs/lci-difftest/actions/runs/49284309816 (fixture `rv-min-badin`,
  steps `sig` and `pm`). Likely cause: the boolean check loop at `internal/shims/setup.go:784` lists only
  `cache-jdk`/`check-latest`/`force-download`.

- **#363** (checked on main 6a2dd183): setup-java has the same false green. `@v6` `architecture: x86_64` passes in
  lci with no warning (`NormArch` makes it `x64`); setup-java v6 keeps `x86_64` and fails: `Distribution 'temurin'
  does not support operating system 'linux' with architecture 'x86_64' for Java version '25'` (also on Windows).
  `@v5` `architecture: X64` fails on GitHub Linux (`No matching version found for SemVer '25'`, the tool cache
  path is case-sensitive and the download asks for `X64`) and passes in lci; it passes on GitHub Windows. Also,
  `@v5` `architecture: amd64` exports `JAVA_HOME_25_AMD64` on GitHub (v5 upper-cases the raw input; v6 normalises
  it to `x64`), and lci exports `JAVA_HOME_25_X64`; `aarch64` exports `JAVA_HOME_25_AARCH64` on GitHub and
  `JAVA_HOME_25_ARM64` in lci (lci also warns: architecture mismatch). Run
  https://github.com/sankalphs/lci-difftest/actions/runs/49284340001 (fixture `rv-min-javaarch`), and the `arch`
  job of https://github.com/sankalphs/lci-difftest/actions/runs/49282465813. ADR 0041 lists the alias rule for
  setup-python/node/go only. Likely cause: `javaEnv` (`internal/shims/setup.go:2640`) and the alias check at
  `setup.go:803` (no java entry).

## Notes

- WSL had no JDK after the 2026-12-10 reset, and lci downloads no JDK (`toolcache.Managed` is go/node/python; BRIEF
  says java, which is not so). RV installed `openjdk-25-jdk-headless` (apt, as root, about 340 MB; `java -version`
  25.0.5.1) for the Linux legs. It stays installed.
- Every fixture moves tool homes under `RUNNER_TEMP` in a first step (`DOTNET_CLI_HOME`, `NUGET_PACKAGES`,
  `MAVEN_OPTS=-Dmaven.repo.local=...`, `GRADLE_USER_HOME`; dotnet also `DOTNET_INSTALL_DIR`,
  `NUGET_HTTP_CACHE_PATH`, `NUGET_PLUGINS_CACHE_PATH`, `DOTNET_ADD_GLOBAL_TOOLS_TO_PATH=false`), on both sides,
  because the `runner` context is not available in job `env:`.
- Annotation-only diffs not filed (#99 covers shim warnings): v6 deprecation warnings for `server-username`,
  `server-password`, `gpg-passphrase`, `jdkFile` (`The 'X' input is deprecated ...`) and the runner's
  `Input 'jdkFile' has been deprecated with message: ...` are missing in lci.
- rv-dotnet1 had my own bug: a hand-written `packages.lock.json` with the content hash of the signed nupkg; GitHub
  and WSL lci both fail `NU1403`. rv-dotnet2 replaces it.
- rv-dotnet2 on 6a2dd183 (both OSes): setup-dotnet@v5 `cache: true` with `NUGET_PACKAGES=$RUNNER_TEMP/nupkg` saves
  the key `dotnet-cache-<OS>-<hash>` in `save`, but `restore` misses it ("Cache not found for version ..."; another
  version because each leg had a new RUNNER_TEMP), so `cache-hit` is `false` (GitHub `true`) and an offline
  `dotnet restore` fails. This is #642 (closed). The fix (a567e558, ADR 0162, stable RUNNER_TEMP slots) is on
  138b83f2 only, not in 6a2dd183. With the 138b83f2 build on Windows: `restore_hit=true`, packages present, as on
  GitHub. Not reported.
- rv-dotnet1 Windows: setup-dotnet failed once while it downloaded SDK 8.0.428 ("Could not find a part of the path
  '%TEMP%\lci-tmp-...'"; the leg's OS temp dir was gone). It did not occur again in 3 later Windows runs of
  rv-dotnet2 (2 with 6a2dd183, 1 with 138b83f2; marker `save_tmp_ok=yes`). Probably a cleanup by another process
  on this shared host. Not reported.
- The harness lists `failing exit codes GitHub=[] lci=[1, 1]` for `nolock`: two `continue-on-error` setup-dotnet
  steps fail on both sides; GitHub prints no exit code line for a failed JavaScript action. Outcomes match.
- Home check: snapshots of `~/.dotnet`, `~/.nuget`, `~/.m2`, `~/.gradle`, `~/.templateengine`, `~/.java`,
  `%APPDATA%\NuGet`, `%LOCALAPPDATA%\NuGet` (6147 entries) before and after all runs are equal; the HKCU `Path` is
  unchanged.
- WSL home: the rv-dotnet1 Linux leg made `~/.dotnet/corefx/cryptography/crls` (the .NET X509 CRL cache, under
  `HOME`, not `DOTNET_CLI_HOME`) and `~/.local/share/NuGet/Migrations/1` (empty), although every `DOTNET_*`/`NUGET_*`
  home was under `RUNNER_TEMP`. Both were deleted. Expected with HOME = the real home (ADR 0087); a GitHub runner
  writes the same files in its own home.
- Windows: each rv-dotnet2 leg left its leg OS temp dir (`%TEMP%\lci-tmp-<n>`, 1-4 MB, only `VBCSCompiler\`). The
  Roslyn compiler server that `dotnet run` starts outlives the step and keeps the dir in use when the leg removes
  it. Three such dirs were deleted. Not a GitHub difference (a hosted runner is discarded).

## Checked and matching

- rv-java1 `build` (both OSes): setup-java@v6 `temurin` `25`: `distribution` output `Temurin-Hotspot`, `version`
  major 25, `java -version` major 25, javac + java hello (sum 55, feature 25), planted compile error fails the
  job on all sides.
- rv-java1 `maven` m1/m5 server id/`m6` deprecated `server-username`/`server-password` values, `m8`
  `mvn-toolchain-vendor: acme` + `25.0` (id `acme_25.0`, version `25.0`), toolchain `version`/`vendor` values of
  single calls.
- `@v4` toolchains.xml append order (`first/second`) and settings.xml without `interactiveMode`.
- `@v5` `mvn-toolchain-id` count mismatch passes on both sides; `@v6` `architecture: amd64` (outcome and
  `JAVA_HOME_25_X64`); `@v5` `architecture: X64` on Windows passes on both sides.
- setup-dotnet@v5 `cache: true` with no root lock file (`Dependencies lock file is not found in ...`) and with a
  missing `cache-dependency-path` (`Some specified paths were not resolved ...`) fail on both sides (rv-dotnet1
  `nolock`), so the remote action sees a cache service in lci now (#161 fixed).
- rv-dotnet2 `save` (both OSes): setup-dotnet@v5 `8.0.x` with `cache-dependency-path: app/app.csproj`:
  `cache-hit` `false`, `dotnet-version` major 8, `dotnet run` (Newtonsoft.Json 13.0.3, sum 3), packages under
  `NUGET_PACKAGES` after the run, post step saves the cache; `restore` `dotnet-version: '8'` major 8; the planted
  wrong-value check fails on all sides.

## Ruled out

- setup-java `architecture: 'x 64'` (v6: `Unsupported architecture value`) and `aarch64` on Windows (no Temurin 25
  build): lci passes with an architecture-mismatch warning and gap: ADR 0041 design (mismatch passes unless
  `--strict`).
- `java-package: bogus`: already a comment on #55.
