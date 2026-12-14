# lr (Rust) findings

lci 0.1.1-1907-g138b83f2 (Windows and WSL Ubuntu 24.04). GitHub runs are on Sathvikar01/lci-difftest.

## Findings

No new lci bug found. Every mismatch was a host artifact, a nondeterministic fixture line, or already known (#772).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| lr-exit (cargo test exit 101, process::exit, panic, abort, CRLF, pwsh/bash/cmd shells, --nocapture) | MATCH (1st run: t2line order diff, flake; 2nd run MATCH) | MATCH (2nd run: t2line order diff, flake) | https://github.com/Sathvikar01/lci-difftest/actions/runs/49307454814 |
| lr-buildrs (build.rs cargo:warning/rustc-env/rustc-cfg, RUSTFLAGS -D warnings, clippy, fmt --check, bad feature) | MATCH | 1st run diffs (fmt step failed in lci only), 2nd run MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49305700990 |
| lr-tomlenv (rust-toolchain.toml with components, job-level RUSTFLAGS/CARGO_*) | MATCH | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49304534617 |
| lr-ws (2-crate workspace, --no-fail-fast, --ignored, pwsh and bash) | MATCH | 1st run diffs (cargo exit 1 in a green job), 2nd run MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49305682443 |
| lr-srt (setup-rust-toolchain@v1, remote_actions, default RUSTFLAGS, matcher) | MATCH | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49305648685 |
| lr-gap (dtolnay/rust-toolchain@stable, default mode) | diffs = #772 (step skipped, outputs empty) | same | https://github.com/Sathvikar01/lci-difftest/actions/runs/49305663246 |
| lr-artbin (cargo install --root + GITHUB_PATH, RUST_BACKTRACE panic, binary artifact roundtrip, exec bit) | MATCH | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49307377668 |
| lr-matcher (custom 2-line rustc problem matcher, ::remove-matcher, cargo clippy via pwsh) | MATCH | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49307418579 |
| lr-min-pwsh-matcher (matcher on pwsh native stderr) | MATCH after env fix | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49308395206 (NO_COLOR set), 49309503277 batch rerun |
| lr-min-pwsh-stderrcmd (workflow commands on pwsh native stderr 2>&1) | MATCH after env fix | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49308927288 (NO_COLOR set), https://github.com/Sathvikar01/lci-difftest/actions/runs/49309503277 |

## Ruled out

- pwsh native stderr (`cmd 2>&1`): GitHub (Linux and Windows pwsh 7) wraps each line in ESC[31;1m...ESC[0m, so problem matchers and `::cmd::` lines on that stream do NOT fire. lci Windows run 1 did fire them (annotations, set-output). Cause: my Git Bash had NO_COLOR=1 (pwsh then prints plain text) and lci passes the host env to steps. With `env -u NO_COLOR -u FORCE_COLOR` the Windows leg matches GitHub (run 49309503277). Host artifact, not an lci bug. Caveat: lci passes NO_COLOR/FORCE_COLOR from the host; a runner has neither.
- lr-exit `t2line` marker (pwsh `cargo test -- --nocapture 2>&1 | Select-String`): order of the stdout line and the stderr panic line varies per run on GitHub too (both orders seen). Nondeterministic.
- lr-ws and lr-buildrs Linux legs failed in run 1 only (cargo/fmt exit 1 with no log, passes alone and in run 2 both with clean target). Run 1 ran 4 fixtures at once and lr-tomlenv's rust-toolchain.toml made rustup sync components (99 s) in the same ~/.cargo. Likely rustup lock/sync race on the host; not reproducible, not reported.
- lr-gap default mode: dtolnay/rust-toolchain step skipped (`skip:unknown-action`), outputs empty, `steps.tc.outcome` skipped vs success on GitHub: #772.
- lr-srt: GitHub rewrites matched rustc `-->` lines in the log as `##[error] --> ...`; lci keeps the raw line but records the same annotations (file, line, col, message). Cosmetic, covered by the #96 design.
- lr-srt toolchain install: lci sets `override toolchain for <dir>` (rustup state): #209.
- lr-matcher: GitHub deduplicates identical matcher annotations between steps (clippy repeat of build warnings); lci annotations list order differs and lists repeats. Not compared further (annotation set per step equals; GitHub API caps/dedups).
- Windows legs now link with MSVC: cargo build/test/clippy/fmt, build.rs, exit codes (7, 101), `abort` (127 via bash on GitHub), CRLF output all MATCH. Git Bash `link` shadowing not seen.
- rustup stable is preinstalled on both sides; rust-toolchain.toml with channel stable + components matches.
