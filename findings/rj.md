# rj: lci agent-facing contract on main (help --json, schema, agents.md, ADRs)

Builds: Windows `lci` abdb238b, WSL `~/.local/bin/lci` 6a2dd183 (same tree, main 6a2dd183); also lci 138b83f2
built from source (current main; in `internal/cli` only `cmd_plan.go` changed since 6a2dd183).
Oracle: `lci schema`, `lci help --json`, docs/agents.md, docs/cli-contract.md, ADR 0003/0015/0016/0017/0018/0036/0054/0056.

## 1. With git missing from PATH, `lci run`/`plan` pass as a non-git folder (exit 0, sha ""), and `status` says "not a git repository with a commit", hint `git init and commit`

- OS: both. Windows abdb238b and 138b83f2: all as below. WSL 6a2dd183 (PATH without git and bash): `plan` exit 0 sha "",
  `status --local` exit 4 `guard.no_result` "git init and commit"; `run` fails only because bash is gone too
  (`env.tool_missing` in failures, correct), still with `result.sha` "". Severity: low-medium (false green run,
  misleading hint).
- Minimal fixture: `rj-min-nogit` (any committed repository with one passing workflow).
- Commands (in a committed git repository; `lci` by absolute path):

```
PATH=C:\Windows\System32  lci doctor --json          # exit 3 env.doctor_failed, details.failed ["git"]  (correct)
PATH=C:\Windows\System32  lci plan --json            # exit 0, result.git.sha "", branch ""
PATH=C:\Windows\System32  lci run --parallel 1 --json  # exit 0, ok true, result.sha "", job success
PATH=C:\Windows\System32  lci status --local --json  # exit 4
```

- Actual (`status --local`):

```
{"schema":"lci/v1","command":"status","ok":false,"error":{"code":"guard.no_result",
 "message":"%TEMP%\\rj-scratch\\c\\doctor is not a git repository with a commit",
 "hint":"git init and commit, then run: lci run --json"}}
```

  By source, `post` reads the run through the same `readLocal` and gets the same refusal (not run here). The run is green with no commit: an agent
  sees `ok: true` for a tree that was never tied to a commit, and the guard tells it to `git init` an existing
  repository.
- Expected: `doctor` marks git `required` (help: `env.tool_missing` "A required tool is not installed or not
  found", hint `lci doctor --json`, exit 3). `plan`, `run`, `status`, `post` list exit 3 in
  `help --json`. A repository whose `.git` exists but whose git program cannot start is an environment error,
  not "not a git repository".
- Likely cause: `internal/cli/github.go:97-104` `readLocal` turns every `git.Head` error (also
  `exec: "git": executable file not found`) into `guard.no_result` "not a git repository with a commit";
  `git.Info` in the plan path treats the same failure as "no repository" (plan/run of a folder outside git,
  which is design for a real non-git folder).
- Duplicates: none open (searched "git not on PATH", "git missing", "not a git repository with a commit").
  Related: #382 (closed): the same green run with an empty sha, for a repository that git refuses (dubious
  ownership). Its fix (`env.git_refused`) covers only that git error; a git that does not start still falls
  into the non-git path.

## 2. (low) Hints put a user value into a command unquoted (`--event-file` path, `--tag` name) and quote job keys for a POSIX shell only, so the hint fails in PowerShell and cmd

- OS: both (quoting of the logs hint: Windows; `--event-file`/`--tag` hints also on 138b83f2). Severity: low.
- Minimal fixture: `rj-min-hintquote` (a workflow file `a b&c'd(e)$f ü.yml` with a failing matrix job).
- Expected: ADR 0054 / cli-contract.md: every hint "names a concrete next command with real flags";
  docs/agents.md: failures[].hint is "the command that prints the whole log". `hostedArg`
  (`internal/cli/run_parity.go:63-90`, Sathvikar01/lci#878) already quotes the `gh workflow run <file>` hint for PowerShell on
  Windows and for sh elsewhere.
- Actual:

| Command | `error.hint` / `failures[].hint` | Result of running the hint |
|---|---|---|
| `lci plan --event-file "pay dir/x y.json" --json` (payload without an event name) | `lci plan --event-file pay dir/x y.json --event <name> --json` | bash (with `<name>`=push): `usage.unexpected_argument`, arguments `["dir/x","y.json"]` |
| `lci plan --tag 'a;b' --json` (no such tag) | `git tag a;b (on the commit to test)` | bash runs `git tag a` (creates the wrong tag), then `b` |
| `lci plan --tag 'x&y' --json` | `git tag x&y (on the commit to test)` | bash: `git tag x` in the background, then `y` |
| `lci run --json`, failing job in `a b&c'd(e)$f ü.yml` (Windows) | `lci logs 'a b&c'\''d(e)$f ü.yml/fail' --leg 0 --step 1 --run <id>` | Git Bash: ok. PowerShell: `ParserError: The string is missing the terminator: '.`; cmd: exit 1, no output (cmd has no single quotes, so also `lci logs 'my wf.yml/x'` fails there) |

- Likely cause: `internal/cli/replay.go:108` (`--event-file` value concatenated), `replay.go:270` and `:280`
  (`git tag <name>`, `git checkout <name>`), `internal/cli/cmd_push.go:268` (`lci run --tag <tag>`) build hints
  without quoting; `internal/runner/failures.go:267` `ShellArg` quotes with POSIX `'\''` on every OS
  (used by `logsHint`, `cmd_logs.go:145`, `record.go:196`), while `hostedArg` quotes per OS.
- Duplicates: Sathvikar01/lci#438 (fixed: the logs hint quotes a key with a space, POSIX form); Sathvikar01/lci#878
  (`hostedArg`); #307 (closed, other hint texts). None for the `--event-file`/`--tag` values or PowerShell.

## 3. The failure hint, documented as "the command that prints the whole log", prints only the last 100 lines (`lci logs` defaults to `--tail 100`)

- OS: both (WSL 6a2dd183, Windows 138b83f2). Severity: low (`help` and the text output document `--tail 100`; an agent that follows the hint misses
  the start of a long log, where a compile error or the first failure usually is).
- Minimal fixture: `rj-min-logtail` (one job: `run: seq 1 100; exit 1`).
- Commands:

```
lci run --parallel 1 --json        # exit 1; failures[0].hint = "lci logs t.yml/many --step 1 --run <id>"
lci logs t.yml/many --step 1 --run <id> --json   # the hint + --json
```

- Actual: `result.lines` has 100 entries, `total_lines` 101, `truncated` true (the 100 `seq` lines plus the
  `##[error]` line; the first line `1` is missing). Text mode prints `... 100 of 101 lines (--tail 0 prints all)`
  first. The hint has no `--tail 0`.
- Expected: docs/agents.md loop step 2: "`hint` the command that prints the whole log (`lci logs <job> --leg <n>
  --step <n>`)"; ADR 0036: "Each step failure has a `hint`: the `logs` command that prints its whole log";
  ADR 0038: "runs the hint of a failure when it needs the whole log"; `failures.go:249` comment "logsHint is the
  logs command that prints a whole step log". Either the hint adds `--tail 0`, or the docs say "the last 100 lines".
- Cause: `internal/runner/failures.go:249` `logsHint` builds `lci logs <key> [--leg n] --step n --run id`;
  `internal/cli/cmd_logs.go:119` `tail` default 100.
- Duplicates: none (searched "whole log", "--tail 0", "last 100").

## 4. `lci watch`: a run that cannot start gives a `watch.run` error with an empty hint and a final `run.job_failed` (`run_id ""`) whose `trace` hint shows the last passing run

- OS: both (Windows abdb238b and 138b83f2: broken workflow; WSL 6a2dd183: `env.git_refused`). Severity: low-medium.
- Minimal fixture: `rj-min-watchbreak` (one passing job; the test breaks the YAML after run 1).
- Commands (Windows):

```
lci watch --max-runs 2 --parallel 1 --poll --json
# after the watch.run event of run 1, write "on: push\njobs:\n  x: [\n" to .github/workflows/ci.yml
lci trace --status failure --json     # the hint of the final envelope
```

- Actual:

```
{"event":"watch.run","run":1,"run_id":"20261214T081637Z-9b2a","ok":true,...}
{"event":"watch.change",...}
{"event":"watch.run","run":2,"run_id":"","ok":false,...,"error":{"code":"config.workflow_invalid",
 "message":".github/workflows/ci.yml:3: did not find expected node content","hint":""}}
{"command":"watch","ok":false,...,"error":{"code":"run.job_failed","message":"the last run of watch failed",
 "hint":"lci trace --status failure --json","details":{"run_id":""}}}            # exit 1
```

  The hint prints the trace of run 1: `ok: true`, no failed step. On WSL, a repository that git refuses
  (root-owned, `lci watch --max-runs 1 --json`) gives the same final envelope; there the `watch.run` error
  has a hint, because `env.git_refused` sets its own.
- Expected:
  - ADR 0054 / cli-contract.md: every error has a hint that names the next command. The `watch.run` error must
    have the registry hint of its code (`config.workflow_invalid`: "fix the file at error.details.file line
    error.details.line, then run: lci plan --json"). Cause: `internal/cli/cmd_watch.go:413` copies `e.Hint`, not
    `e.HintText()` (`internal/errs/errs.go:391`, the registry fallback); the `default:` branch (line 416) has no
    hint either.
  - help `run.job_failed`: "One or more jobs failed". No job ran in the last run (`jobs: 0`). The help text of
    `watch` says "exit 1 when the last run failed", so exit 1 can stay, but the final error should carry the
    code and hint of `result.last.error` (or a hint for that error), not a `trace` hint for a run that does not
    exist. Cause: `cmd_watch.go:376-378` always uses `RunJobFailed` with the `trace` hint.
- Duplicates: Sathvikar01/lci#607 (closed: an invalid option gave `run.job_failed` with an empty run id and a
  trace hint). Its fix checks options before the first run; a run that fails to start later (workflow edited
  during watch, git refused) still gets the old envelope. No issue for the empty `watch.run` hint.

## 5. (low) `lci init` reports a file it cannot write (read-only `AGENTS.md`, a folder without write access) as `internal.error`, exit 10, "open an issue"

- OS: both (Windows abdb238b and 138b83f2: read-only `AGENTS.md`; WSL 6a2dd183: root-owned repository). Severity: low.
- Minimal fixture: `rj-min-initro` (a committed repository with an `AGENTS.md`).
- Commands (Windows): `attrib +R AGENTS.md`, then `lci init --json`.
- Actual (exit 10):

```
{"error":{"code":"internal.error","message":"rename %TEMP%\\rj-scratch\\m\\init_ro\\.AGENTS.md.tmp-2028761055
 %TEMP%\\rj-scratch\\m\\init_ro\\AGENTS.md: Access is denied.",
 "hint":"open an issue at https://github.com/sankalphs/lci/issues with the output of: lci version --json"}}
```

  WSL (repository folder owned by root): `open /tmp/rj-ref/.AGENTS.md.tmp-4241776327: permission denied`, same
  code and hint.
- Expected: help `internal.error` is "An unexpected error (a bug)"; agents.md exit 10 "Internal error (a bug in
  lci)". A file that the user made read-only is not a bug in lci. `init --triggers --write` already gives a
  fitting hint for the same kind of error ("make <dir> and its files writable, then run: lci init --triggers
  --write --json", `internal/cli/cmd_init.go:357-359`, Sathvikar01/lci#539); the guide path
  (`cmd_init.go:327-329`, `initcmd.WriteGuide`) wraps the error with no hint.
- Duplicates: Sathvikar01/lci#531 (closed: WriteGuide atomicity and dangling symlinks, not the error code).

## Fixtures

(local scratch repositories only; the oracle is lci's own contract, no GitHub runs)

| Fixture | Content | Used by |
|---|---|---|
| `rj-min-nogit` | one passing job; run with git removed from PATH | 1 |
| `rj-min-hintquote` | workflow file `a b&c'd(e)$f ü.yml`, matrix job that fails | 2 |
| `rj-min-logtail` | one job that prints 100 lines and fails | 3 |
| `rj-min-watchbreak` | one passing job; the YAML is broken after watch run 1 | 4 |
| `rj-min-initro` | a committed repository with a read-only `AGENTS.md` | 5 |

## Comment candidates

- **#307** (checked on main 6a2dd183 and 138b83f2): the `--rerun` hint is fixed, but two more flags reuse the
  `lci logs --run` lookup and get its hint: `lci trace --run nope --json` and `lci plan --workflow-run nope --json`
  (also `run --workflow-run nope`) give `usage.unknown_run` with hint `lci logs <job> --json (without --run: the
  last run), or pass an id from error.details.known`; the fitting commands are `lci trace --json` and
  `lci plan --workflow-run <id from error.details.known> --json`. Same on Windows and WSL.
- **#382** (checked on main 6a2dd183, WSL; repository folder created and committed by root, used by a normal user
  with no `safe.directory` entry): `plan`, `run`, `status`, `post` now exit 3 with `env.git_refused` and the
  `safe.directory` hint (fixed). Other commands still treat the repository as a non-git folder:
  - `lci hook install --json` and `hook uninstall --json`: exit 2 `usage.invalid_cwd` "/tmp/rj-ref is not in a git
    repository", hint `lci hook install --cwd <repository>` (`internal/hook/hook.go:61`; any `rev-parse` error).
  - `lci logs ok --json`, `lci trace --json`: exit 2 `usage.no_run` "no run is stored in
    ~/.cache/lci/repos/6e3a8e377afd91d5", hint `lci run --json` (the state dir falls back to the per-user cache of
    a non-git folder).
  - `lci cache info --json`, `cache clean --json`: exit 0 on that fallback dir, not on `<git-common-dir>/lci`.
  - `lci watch --max-runs 1 --json`: exit 1 `run.job_failed`, `run_id ""` (the `watch.run` event has
    `env.git_refused`).
  Expected: `env.git_refused` (exit 3) as for `plan`/`run`, or for commands whose `exit_codes` lack 3 (`hook`
  [0,2,10], `logs`/`trace` [0,2,10,130], `watch` [0,1,2,10,130]) at least a message that does not say "not in a
  git repository" and the `safe.directory` hint.

## Notes

- `tail` keeps the text after the last `\r` of a line (progress-bar rule, Sathvikar01/lci#53): `printf 'p1\rp2\rp3-final\n'`
  gives tail `["p3-final"]` while the log has three lines. Design, not filed.
- A line longer than 64 KiB is one log line but two `tail` entries (the 64 KiB flush, `output.go:632`). Minor, not filed.
- A failed run that used `--job` lists every not-selected job in `result.jobs` (`skip:not-selected`), so a one-job
  failure in a 20-job workflow is ~4.2 KB: above 4096 bytes, printed whole (documented exception in agents.md).
- Fixtures `rj-min-logtail` and `rj-min-hintquote` were run as written on Windows 138b83f2 (hint: 100 of 101 lines;
  logs hint: Git Bash ok, Windows PowerShell 5.1 `ParserError`). The other fixtures match the probe repositories
  (probes used the host `runs-on`).
- Error codes not reached: `env.download_failed`, `env.gh_not_logged_in`, `gh.api_failed`, `gh.not_found`,
  `gh.post_failed`, `gh.ruleset_mismatch`, `guard.not_pushed`, `remote.push_failed` (network, a logged-out `gh`,
  or a real post/push needed; `lci push`/`post` with a GitHub remote are out of scope), `internal.*` other than
  `internal.error`, and `env.bash_override_missing` as a top-level error (seen only as `failures[].code`).
- Colour/tty rules were tested with a pty on WSL only; on Windows only non-tty (pipe) output was checked.
- Side effect of this audit: a bare `lci cache clean --json` in the root-owned WSL repository (the #382 candidate)
  also cleaned the global WSL tool cache `~/.cache/lci/toolcache` (31 entries, ~4.95 GB). This is documented
  (`clean` with no area picks tools, legs, actions, npm); other runs download the tools again.
- `tail` leaves out the runner's own `##[error]Process completed with exit code N.` line (it is an annotation);
  a step with no output has `tail: []`, also in `result.json`. Looks like design.
- Small hint and flag points, not filed: `run --event workflow_dispatch` with a missing required input gives the
  hint `give it: --inputs '{"name": "<value>"}'` (no command, ADR 0054 wants one); the `post` failure hint
  `lci post --state failure` has no `--json`; `--rerun ""` makes a rerun (`run_attempt` 2) like `--rerun last`;
  `--secret ""` is accepted; `--isolate=false --hosted` runs isolated; `lci doctor` exits 0 when `LCI_BASH`
  points to a file that is not bash (the bash check is `ok: false`, `required: false`), while `run` then fails
  every bash step with `env.bash_override_missing` (Windows and WSL).

## Checked and correct

- XX contract sweep (`xx_check.py`, ~190 cases, with `--parallel 1` added) on Windows main: every envelope validates
  against `lci schema` / `lci schema events`; no stdout noise, BOM, CR or ANSI; stderr empty in `--json` mode; error codes
  registered; exit codes match the registry and the command's `exit_codes`. #301 (bare repo), #302 (failures[].code of
  env.bash_override_missing), #303 (replay exit codes and gh.no_repo hint), #305 (--json=maybe), #307 (hints) are fixed.
- `lci schema <command>` for all 19 commands and `events` is a valid Draft 2020-12 schema (check_schema).
- Flags: every flag of `help --json` parses, 60 unlisted names are refused (xx_flags.py on 138b83f2).
- Colour (ADR 0016) with a real pty (WSL `script`): colour only on a tty in text mode; off with `--no-color`,
  `NO_COLOR=1`, `TERM=dumb`, `CI=true`, `AI_AGENT=1`; on with `NO_COLOR=` (empty), `CI=0`, `CI=FALSE`, `AI_AGENT=no`;
  `--json`, `--events`, `--json` errors have no ANSI on a tty; a pipe has none.
- `tail` vs the log: no final newline, CRLF, 100 lines (last 30), 100 KB lines (cut to 200 bytes + `…`),
  invalid UTF-8 (U+FFFD in tail and log), multi-byte cut on a rune boundary, ANSI, NUL, BOM (dropped), U+2028,
  tabs, blank lines, masked secret (`***`) all match the log end; stdout is valid UTF-8; the hint runs in bash
  (Git Bash and WSL) and prints the log of the failed step (whole only up to 100 lines, see finding 3 above).
- Exit codes: only skipped job 0; continue-on-error job/step 0 (no failure listed, leg `failure:continue-on-error`);
  gap 0 (parity incomplete); unsupported container job 0 (warning + gap); fail-fast cancelled leg 1
  (`cancelled:fail-fast`); failed need 1 (`skip:needs-failed`).
- plan vs run: same job keys; matrix legs equal; a run-time matrix is `matrix_at_run_time: true` with no legs in
  the plan; `if: false` and container jobs agree.
- Flag combinations: `--tag`+`--pr`, `--failed`+`--job`, `--inputs` without dispatch, `--pr`+`--event push`,
  duplicate value flags, `1e3` ints, negative `--leg/--tail/--step`, empty `--job/--workflow/--status/--mode`:
  all `usage.flag_value` JSON envelopes with exit 2.
- Error codes reached and correct (exit, schema, hint): `usage.ambiguous_workflow`, `guard.partial_run`,
  `guard.sha_mismatch`, `usage.no_merge_commit` (event file, local remote), `env.doctor_failed`,
  `env.shell_start_failed` (failures[].code and fix set). WSL also: `env.tool_missing` (gh missing,
  `plan --pr 7`, `status`), `run.interrupted` (SIGINT during a step: exit 130, schema valid, no stderr, leg
  `cancelled:interrupted`; `status`, `logs`, `trace` work after it), `env.git_refused` (plan, run, status, post).
- Windows 138b83f2 (built from source): the XX sweep (198 cases), the tail, exits and events groups give the same
  exit codes, error codes and results as abdb238b; no regression found, so no "(main only)" title.
- WSL: the XX sweep, the flags group, the tail, names, plan/run and exit groups give the same results as Windows.
- `--events` (Windows and WSL): every event line validates against `lci schema events`; each step has one start
  and one finish; annotations come before their `step.finish`; the `job.finish` set equals `result.jobs`; one
  `run.finish` that agrees with the summary, `ok` and `run_id`. Cases: 6 failing jobs + 1 passing, a reusable
  workflow with a matrix, the plan/run fixture.
- Failure budget with 6 failing jobs: 5 listed, `failures_omitted` 1, tails on the first 3 only, 4018 bytes;
  annotations dropped first (`annotations_omitted` 12), as agents.md says. `logs --tail 1` gives the last line,
  `total_lines` 3, `truncated` true.
- Reusable workflow with a failing matrix leg: the inner failure hint `lci logs ci.yml/call/inner --leg 1 --step 1
  --run <id>` works; the caller failure has `step` 0, `code` `call.failed`; `run --failed` reruns the failed leg
  only (`success:cached` for the other), `full: false`.
- `watch` with a broken workflow or an unknown `--job` at the start: exit 2 with the right code (Sathvikar01/lci#607 fix).

## Ruled out

- `run --job --json`, `plan --cwd --json`, `init --remote --json` print text: documented (cli-contract.md:75,
  "A flag that accepts the word keeps it as its value: `--cwd --json` is a directory").
- `timeout-minutes: 0.05` (job and step) does not stop `sleep 30`: GitHub truncates to whole minutes (#83).
- Windows `run: exit 3` (pwsh) reports exit code 1: pwsh `-command ". 'x.ps1'"` itself returns 1.
