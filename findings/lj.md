# lj: Java / JVM (setup-java shim)

lci version (both hosts): `lci 0.1.1-1907-g138b83f2`. Windows host: Temurin 21 (scoop), mvn (scoop). WSL Ubuntu 24.04: openjdk-21 (apt), mvn 3.8.7.
GitHub runs are on the fork Sathvikar01/lci-difftest.

## Finding 1 (low): setup-java does not put JAVA_HOME/bin first on PATH (Linux)

OS: linux (Windows leg matches only because the harness already has the JDK bin on PATH).

Minimal workflow (fixture `lj-min-javapath`):

```yaml
on: push
jobs:
  p:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/setup-java@v4
        with: {distribution: temurin, java-version: '21'}
      - shell: bash
        run: |
          echo "DIFF::first_is_javahome=$([ "$(echo "$PATH" | cut -d: -f1)" = "$JAVA_HOME/bin" ] && echo y || echo n)"
          echo "DIFF::javahome_in_path=$(echo "$PATH" | tr ':' '\n' | grep -cxF "$JAVA_HOME/bin")"
```

Reproduce: `python harness/difftest.py all lj-min-javapath` (DIFFTEST_DISTRO=Ubuntu).

Expected (GitHub, https://github.com/Sathvikar01/lci-difftest/actions/runs/49303642949): `first_is_javahome=y`, `javahome_in_path=1`
(setup-java prepends `$JAVA_HOME/bin` to PATH through `core.addPath`).
Actual (lci, WSL): `first_is_javahome=n`, `javahome_in_path=0`. lci exports JAVA_HOME and JAVA_HOME_21_X64 only; PATH is not changed.
Effect: any other `java`/`javac`/`jar` earlier on PATH (a host JDK at /usr/bin, a tool dir from GITHUB_PATH of an earlier step) wins over the JDK that JAVA_HOME names; tools that only live in JAVA_HOME/bin (not linked into /usr/bin) are not found.
Also seen in the 4-step `lj-envs` fixture (run 49302395162): `first_path_is_java_bin` GitHub y, lci n; `java_resolves_in_home` 1 vs 0.

Likely cause: `javaEnv` in `internal/shims/setup.go:2640` sets only `res.Env`; it never adds `home/bin` to the result path list.

Duplicate check: `gh issue list --state all --search "setup-java PATH"`, "JAVA_HOME bin PATH" on both repos: no match. Close: sankalphs/lci#196 (JAVA_HOME not set, closed), #400 (path output), #610 (same class for node).

## Finding 2: setup-java probes the first `java` on the step PATH; a `java` from GITHUB_PATH fails the step (Linux)

OS: linux. Comment candidate on sankalphs/lci#610 (same lookup problem, node action there, java here).

Minimal workflow (fixture `lj-min-javafake`):

```yaml
on: push
jobs:
  p:
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: |
          mkdir -p "$RUNNER_TEMP/fake"
          printf '#!/bin/sh\necho FAKE-JAVA\n' > "$RUNNER_TEMP/fake/java"; chmod +x "$RUNNER_TEMP/fake/java"
          echo "$RUNNER_TEMP/fake" >> "$GITHUB_PATH"
      - uses: actions/setup-java@v4
        with: {distribution: temurin, java-version: '21'}
      - shell: bash
        run: |
          echo "DIFF::java_out=$(java -version 2>&1 | head -1 | cut -c1-12)"
          echo "DIFF::first_is_javahome=$([ "$(echo "$PATH" | cut -d: -f1)" = "$JAVA_HOME/bin" ] && echo y || echo n)"
```

Expected (GitHub, https://github.com/Sathvikar01/lci-difftest/actions/runs/49303662011): all steps pass; setup-java installs its own JDK and prepends it, `java_out=openjdk vers`, `first_is_javahome=y`.
Actual (lci, WSL): the setup-java step fails (no outputs, later steps skipped). The shim runs the first `java` it finds on the step PATH (`javaProps`, `internal/shims/setup.go:2734`, via `c.Host.LookPath`) and cannot read JDK properties from it.
Root cause is the same as Finding 1: GitHub puts its own JDK first on PATH; lci trusts whatever PATH holds.
Duplicate check: #610 (node action looks up `node` on step PATH): same lookup rule, different action. Worth a comment, or fix both.

## Fixture table

| fixture | windows | linux |
|---|---|---|
| lj-exit | MATCH | MATCH |
| lj-mvn | 1 diff: `failing` job marker `report` (see Ruled out: pwsh dot splitting) | MATCH |
| lj-jar (v2, same-OS artifacts) | MATCH | MATCH |
| lj-envs | diffs: `a_path_eq_home` (#771), `arch` sparc passes (ADR 0041), `vendor_spec` 17 vs 21 (#771), planted `jdk+fx` passes (#55 family) | same, plus `before_home_set`, `first_path_is_java_bin`, `java_resolves_in_home` (Finding 1) |
| lj-ver | diffs f6/f8/f16/f17 (#771 version not on host), f12 `jdk-21` and f15 `21,0` pass in lci but fail on GitHub (#55 family), planted `twenty-one` passes (#55) | same |
| lj-missing | java 17 / 8 pass with host 21, JAVA_HOME_17_X64 unset (#771) | same |
| lj-args | MATCH | MATCH |
| lj-min-javapath | no GitHub job (ubuntu only) | Finding 1 |
| lj-min-javafake | no GitHub job (ubuntu only) | Finding 2 |

Fixtures run: 9 (7 full, 2 minimal). Full matches (both hosts): lj-exit, lj-jar, lj-args.
First lj-jar run (cross-OS artifact matrix) was a fixture mistake: the other-OS build leg is skipped by `--os-policy` (ADR 0008), so the download failed; fixed to same-OS artifacts.

## Ruled out

- Exit codes through bash/sh/pwsh/cmd/python shells with `System.exit(n)` (0,1,2,42,127,130,255,256,257), single-file `java X.java`, uncaught exception rc/stderr, missing class, javac error output and rc, `JAVA_TOOL_OPTIONS` "Picked up" note, `java.*` properties (encodings, separators): all match (lj-exit).
- Maven: surefire failure, compile error, `-q`, `-fae`, `-Dmaven.test.failure.ignore`, `-DskipTests`, `-Dtest=Nope` (+failIfNoSpecifiedTests), failing enforcer, unknown goal/profile: all exit codes and surefire report counts match on both OS (lj-mvn).
- lj-mvn Windows `failing` job `report` marker: on GitHub `mvn -Dlj.fail=1 test` in pwsh 7 fails with `Unknown lifecycle phase ".fail=1"` (PowerShell splits the argument at the dot); the host pwsh 7.7 does not. PowerShell version difference, environment.
- `cache: maven` miss then hit in a second job (unique dependency file), jar manifest/Main-Class, upload/download-artifact of jars with two globs (least common ancestor layout), `java -jar` args incl. empty and quote, exit 3: all match (lj-jar).
- Argument passing to java from bash, pwsh, cmd, python, argfile `@file`, JDK_JAVA_OPTIONS notes, wildcard args, `.mvn/maven.config`, `.mvn/jvm.config`, MAVEN_ARGS: all match (lj-args).
- Multiple setup-java steps (temurin, zulu 21.0.x, corretto number `21`, microsoft with `.java-version`), `architecture: x64`, `java-package: jre`, `check-latest`: outputs path/version set, JAVA_HOME_21_X64 set, unexpected input and uppercase `Temurin` match.
- `java-version` not on the host (17, 8, 22.x, `>=21`, `x`, 21.0.99) and JAVA_HOME_17_X64: sankalphs/lci#771 (known).
- Unreadable versions `jdk-21`, `21,0`, `twenty-one` pass in lci: #55 (comment candidate only; not re-reported).
- `architecture: sparc` (v4) and `java-package: jdk+fx` with temurin pass in lci, fail on GitHub: mismatch rules are ADR 0041 design; bogus package is covered by the comment on #55.
- Linux `JAVA_HOME` unset before setup-java on lci (GitHub image presets 17): environment.
