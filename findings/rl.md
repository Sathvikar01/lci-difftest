# Findings rl: job timeout-minutes and cancellation (main)

lci builds: installed Windows abdb238b / WSL 6a2dd183, and main 138b83f2 built from source (the area changed after
6a2dd183: ADR 0163 Ctrl-Break and 2.5 s SIGTERM wait, fix/proc, fix/post, ADR 0168). Runs use 138b83f2 unless noted. Windows reruns of `rl-comp2` and `rl-min-postto` with the installed
abdb238b and a 5b2d0a9 build (local.py with `LCI=...`) show which results are regressions.

## 1. A job timeout or fail-fast cancel stops a running post step whose post-if is the default `always()`; GitHub lets that post run to its end

- OS: both (Windows and Linux). lci 0.0.0-dev+138b83f2 (main). Not a regression: the installed abdb238b (Windows run:
  `pa_sees_pb=main|post|start|int@0`) and a 5b2d0a9 build (`main|post|start`, killed at once) stop the post too.
- Minimal fixture: `rl-min-postto`
- Minimal workflow (`sig` is a local `node24` action; its post with `postmode: sleep` logs every signal it gets into
  `$RUNNER_TEMP/rl_sigs` and exits after 100 s; the post of the first `sig` step runs last and prints that file;
  `sigok` is the same action with `post-if: success()`):

```yaml
on: push
jobs:
  postalways:
    runs-on: ${{ matrix.os }}
    timeout-minutes: 1
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/sig       # post runs last, prints what the long post logged
        with: { tag: pa, st: '${{ job.status }}' }
      - uses: ./.github/actions/sig       # post runs 100 s (default post-if)
        with: { tag: pb, postmode: sleep, st: '${{ job.status }}' }
  postsuccess:                            # the same, the long post has post-if: success()
    ...
      - uses: ./.github/actions/sigok
        with: { tag: pk, postmode: sleep, st: '${{ job.status }}' }
```

- Reproduce: `python harness/difftest.py all rl-min-postto`, or clone branch `fx/rl-min-postto` of
  sankalphs/lci-difftest and run `lci run --json --no-cache`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/49253133766):
  - `postalways`, both OS: the long post starts about 5 s into the job, gets no signal at the job timeout, and runs to
    its end: `pa_sees_pb=main|post|start|end`. The post step is `success` and takes 100 s (ubuntu job 151527973647:
    09:20:43-09:22:23, job 09:20:41-09:22:27). The later posts run (`pa_post_st=cancelled`). The job is `cancelled`
    ("The job has exceeded the maximum execution time of 1m0s").
  - `postsuccess`, both OS: the post with `post-if: success()` gets the signals at the job timeout and is
    `cancelled` (`pc_sees_pk=main|post|start|int@0|term@7.5` on Linux, `...|int@0|break@7.5` on Windows). lci matches
    here.
  - So the runner evaluates the post-if of the running post again with `job.status` cancelled, as it does for the
    `if:` of a running main step (#216, closed), and stops the post only when it is false.
- Actual (lci, both hosts): the default-post-if post is stopped like any step: `pa_sees_pb=main|post|start|int@0|term@7.5`
  (Linux), `main|post|start|int@0|break@7.5` (Windows), post step `cancelled` (`cancelled:timeout`), about 70 s.
  `pb_got_int=1`, `pb_got_term`/`pb_got_break=1` (GitHub: not set).
- The same at a fail-fast cancel: `rl-ff` jobs `ffpost` (Linux) and `ffpostw` (Windows), GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/49248312784: the slow leg's long post runs to its end on GitHub
  (`fpa-slow_sees_fpb=main|post|start|end`, post `success`), lci sends the signals and cancels it
  (`cancelled:fail-fast`). Also `rl-jt` job `inpost` (run https://github.com/sankalphs/lci-difftest/actions/runs/49248292661).
- The same for the post of a node action inside a composite action (lci `runGroupPost`): `rl-comp2` job `comppost`
  (run https://github.com/sankalphs/lci-difftest/actions/runs/49254809902): GitHub `cr_sees_cp=main|post|start|end`,
  lci `main|post|start|int@0|term@7.5` (Linux) / `...|break@7.5` (Windows), post step `cancelled`.
- Impact: post steps of actions do cleanup (cache save, artifact or log upload, stopping a service, releasing a lock).
  When the job timeout or a fail-fast cancel comes while such a post runs, GitHub completes it; lci cuts it off after
  the signal grace, so cleanup that works on GitHub is cut short locally and the post is reported `cancelled`.
- Likely cause: `internal/runner/action.go:1196-1199` (`runStage`): a post that starts while the job status is not
  `cancelled` runs under `lr.legCtx`, so the job timeout and fail-fast stop it. Main steps check
  `survivesCancel` (`internal/runner/step.go:287`, the #216 fix) and keep running when their `if:` is still true with
  `job.status == 'cancelled'`; posts have no such check (their condition is `always() && (<post-if>)`, line 1161).
- Duplicate check: `gh issue list --state all --search` "post step job timeout", "post step fail-fast", "running post
  cancelled", "post timeout signal" on sankalphs/lci and Sathvikar01/lci. Related, not the same: #216 (closed: running
  `if: always()` main step; its fix did not cover posts), #336 (closed, cancel-timeout-minutes), Sathvikar01/lci#280
  (closed: a job timeout in a post was reported `failure`; it asked for `cancelled:timeout`, but GitHub does not stop
  such a post at all).
- Severity: medium (cleanup posts cut short; wrong post result), both OS.

## 2. (main only) A job timeout while an `if: always()` composite step runs lets its default-`if` inner step run on to its end; GitHub signals and cancels that inner step

- OS: both. lci 0.0.0-dev+138b83f2 (main) and the installed abdb238b (Windows run). 5b2d0a9 (Windows run) got the result right
  (`oa_oc=cancelled/cancelled`; it killed the inner step at once, #215 era): a regression of the #216 fix.
- Minimal fixture: `rl-comp2` (job `outeralways`)
- Minimal workflow (`sleeper.py` logs each signal it gets into `$RUNNER_TEMP/rl_sigs`, then exits after 75 s; the
  report step prints that file):

```yaml
# .github/actions/ca/action.yml
runs:
  using: composite
  steps:
    - shell: python          # default if:, runs across the job timeout
      run: |
        import runpy, sys, os
        sys.argv = ['sleeper', 'oa', 'deaf', '75']
        runpy.run_path(os.path.join(os.environ['GITHUB_WORKSPACE'], 'scripts', 'sleeper.py'), run_name='__main__')
    - shell: bash
      run: echo "DIFF::oa_in_default=ran"
    - id: al
      if: always()
      shell: bash
      run: echo "v=al-${{ job.status }}" >> "$GITHUB_OUTPUT"
# workflow
jobs:
  outeralways:
    runs-on: ${{ matrix.os }}
    timeout-minutes: 1
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    steps:
      - uses: actions/checkout@v4
      - run: exit 1
      - id: c
        if: always()
        uses: ./.github/actions/ca
      - if: always()
        env: { OC: '${{ steps.c.outcome }}/${{ steps.c.conclusion }}' }
        run: python scripts/report.py oa
```

- Reproduce: `python harness/difftest.py all rl-comp2`, or clone branch `fx/rl-comp2` of sankalphs/lci-difftest and
  run `lci run --json --no-cache`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/49254809902, both OS): at the job timeout
  the running inner step gets the signals (`oa_seq=start|int@0.0|term@7.5` Linux, `start|int@0.0|break@7.5` Windows)
  and ends; the inner default step is skipped, the inner `always()` step runs (`oa_x1=al-cancelled`); the composite
  step is `cancelled/cancelled` (ubuntu job 151533665924: step 09:30:08-09:31:16, 68 s). So the runner evaluates the
  `if:` of the running inner step (default `success()`) again at the cancel, not the `if:` of the outer step.
- Actual (lci, both hosts): the inner step gets no signal and runs its full 75 s (`oa_seq=start|end`); the composite
  step is `success/success` (`oa_oc`); `oa_got_int`/`oa_got_term`/`oa_got_break` not set. Job `cancelled` (matches).
- Impact: when the job timeout comes while a cleanup composite action (`if: always()`) runs, lci runs its ordinary
  inner step (build, deploy, long tests) to its end, where GitHub stops it (fail-fast not run); the composite reports `success`
  where GitHub reports `cancelled`, so `steps.<id>.outcome` checks differ.
- Likely cause: `internal/runner/step.go:169-176`: `survivesCancel` is checked only for job steps
  (`lr.frame == nil`); an inner step runs under `lr.frame.ctx`, the context of the composite step, which is
  `lr.afterCancel` when the outer `if: always()` survives the cancel. The inner step's own `if:` is not evaluated
  again at the cancel.
- Duplicate check: searched "composite job timeout", "composite inner always cancel", "composite fail-fast inner
  step", "composite cancelled inner" on sankalphs/lci and Sathvikar01/lci. Related, not the same: #216 (closed: running
  job-level `always()` step), #533 (closed: composite that starts after the timeout), #217 (closed, job.status in a
  composite), Sathvikar01/lci#624 (closed, composite step timeout and inner `always()` steps).
- Severity: medium.

## 3. A job timeout kills a running inner `if: always()` step of a default-`if` composite step; GitHub lets that inner step run to its end

- OS: both. lci 0.0.0-dev+138b83f2 (main), the installed abdb238b and 5b2d0a9 (Windows runs; not a regression).
- Minimal fixture: `rl-comp2` (job `inneralways`)
- Minimal workflow:

```yaml
# .github/actions/cb/action.yml
runs:
  using: composite
  steps:
    - shell: bash
      run: exit 1
    - if: always()           # runs across the job timeout
      shell: python
      run: |
        import runpy, sys, os
        sys.argv = ['sleeper', 'ia', 'deaf', '75']
        runpy.run_path(os.path.join(os.environ['GITHUB_WORKSPACE'], 'scripts', 'sleeper.py'), run_name='__main__')
    - shell: bash
      run: echo "DIFF::ia_in_default=ran"
    - id: al
      if: always()
      shell: bash
      run: echo "v=al-${{ job.status }}" >> "$GITHUB_OUTPUT"
# workflow
jobs:
  inneralways:
    runs-on: ${{ matrix.os }}
    timeout-minutes: 1
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    steps:
      - uses: actions/checkout@v4
      - id: c
        uses: ./.github/actions/cb      # default if:
      - if: always()
        env: { OC: '${{ steps.c.outcome }}/${{ steps.c.conclusion }}' }
        run: python scripts/report.py ia
```

- Reproduce: `python harness/difftest.py all rl-comp2`, or clone branch `fx/rl-comp2` of sankalphs/lci-difftest and
  run `lci run --json --no-cache`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/49254809902, both OS): the inner
  `always()` step gets no signal and runs its full 75 s (`ia_seq=start|end`); the composite step is `failure/failure`
  (from the inner `exit 1`; ubuntu job 151533666005: step 09:30:07-09:31:23, 76 s); the later inner `always()` step
  runs (`ia_x1=al-cancelled`); job `cancelled`.
- Actual (lci, both hosts): the inner step gets the signals at the job timeout (`ia_seq=start|int@0.0|term@7.5` /
  `...|break@7.5`) and is killed; the composite step is `cancelled/cancelled`. The `always()` step after it still runs
  (`ia_x1=al-cancelled`, matches).
- Impact: cleanup inside a composite action (`if: always()` after a failed inner step) is cut off at a job timeout
  in lci; GitHub completes it. The composite's outcome differs (`cancelled` vs `failure`).
- Likely cause: `internal/runner/step.go:169-176`: `survivesCancel` is checked only for job steps (`lr.frame == nil`);
  inner steps run under the composite step's context, so the outer step's default `if:`
  decides (`survivesCancel` false, so the frame runs under `lr.legCtx`), not the running inner step's `always()`.
- Duplicate check: searched "composite job timeout", "composite inner always cancel", "composite fail-fast inner
  step", "composite cancelled inner" on sankalphs/lci and Sathvikar01/lci. Related, not the same: #216, #533, #217
  (closed), Sathvikar01/lci#624 (closed). 5b2d0a9 killed it too (`ia_seq=start`), so this was never right.
- Severity: medium.

## Fixtures

| fixture | windows | linux | GitHub run |
| --- | --- | --- | --- |
| rl-sig | MATCH (2 `_dur` jitter) | MATCH (1 `_dur` jitter) | 49246337352 |
| rl-jt | 3 diffs (running post stopped at the job timeout, job `inpost`) | 3 diffs (running post stopped at the job timeout, job `inpost`) | 49248292661 |
| rl-ct | steps/markers differ: GitHub keeps no log of a job ended by cancel-timeout (see Notes) | same | 49248302340 |
| rl-ff (`--parallel 2`) | 3 diffs (running post stopped at fail-fast, job `ffpostw`) | 3 diffs (running post stopped at fail-fast, job `ffpost`) + `agg` os-skip noise | 49248312784 |
| rl-min-postto | 3 diffs (running post stopped at the job timeout) | 3 diffs (same) | 49253133766 |
| rl-comp2 | 16 diffs: `outeralways` (inner default step not stopped), `inneralways` (inner always() step stopped), `comppost` (running post stopped) | same 16 | 49254809902 |

## Comment candidates

- None.

## Notes

- Job timeouts use `timeout-minutes: 1`, not a fraction: GitHub casts the value to whole minutes, so a value under 1
  is no limit (#83, ADR 0035).
- Not tested: child and background processes of a step at a job timeout or fail-fast cancel (the Linux group kill is
  ADR 0163 and #741; the Windows Ctrl-C to the step groups, not the whole console, is ADR 0140); cancel by a
  concurrency group; a post that runs when cancel-timeout-minutes passes; the composite cases at a fail-fast cancel;
  the installed and 5b2d0a9 builds on Linux.
- The installed builds (Windows abdb238b, WSL 6a2dd183) do not have ADR 0163 (Ctrl-Break, 2.5 s after SIGTERM) and
  fix/proc. All runs used a build of main 138b83f2 from source (`LCI` env of harness/local.py; for WSL
  `MSYS2_ENV_CONV_EXCL=LCI WSLENV=LCI/u`).
- `rl-ct` (job `timeout-minutes: 1`, `cancel-timeout-minutes: 1`, an `if: always()` step that ignores signals):
  GitHub ends the job exactly 2:00 after its start (08:52:18-08:54:18, both OS), the `always()` step stays
  `in_progress`, later steps and posts stay `pending`, and the job log is gone (log API 404, BlobNotFound). lci ends
  the job after 130 s with that step `cancelled`, later steps and posts not run (#336 fix). Same result; the step
  status and marker diffs in the harness report come from the missing GitHub log only.
- `rl-ff` Linux `agg`: `needs.ffw.result` / `needs.ffpostw.result` are `skipped` in WSL because `--os-policy strict`
  skips the windows-latest jobs there: harness noise.
- `_dur` markers (time from step start to the next step) jitter by one 4 s bucket: not compared.

## Checked and matching

- Step timeout signals on main 138b83f2 (`rl-sig`, GitHub run 49246337352): a python step process
  that logs every signal gets `int@0, term@7.5` (Linux) and `int@0, break@7.5` (Windows: Ctrl-C, then Ctrl-Break) and
  is killed about 10 s after the first signal, on both sides. Same for a node action main. A python SIGINT handler
  with a 12 s cleanup reaches 9-11 of 12 progress lines on both sides. Linux bash `INT` trap with a 12 s cleanup:
  `int|term`, 6-8 progress lines, on both sides. Windows pwsh `finally` with a 12 s cleanup: 9-11 lines on both sides.
  Windows `cmd` (`ping -n 100`) at a step timeout: ping ends, the script goes on to its end (`cm_after_ping=ran`)
  on both sides. Outcome/conclusion `failure/success` with `continue-on-error`. Only the `_dur` buckets (time from
  step start to the next step, 4 s buckets) differ, in both directions: start jitter, not a finding.
- Job timeout (`rl-jt`, run 49248292661, both OS), each with a step that logs signals:
  - during a node action main: `int@0, term@7.5` (Linux) / `int@0, break@7.5` (Windows), step `cancelled/cancelled`,
    default later step skipped, `always()` step runs, the action's post runs with `job.status` `cancelled`;
  - during the first inner step of a composite action: the inner step gets the same signals; inner `always()` and
    `cancelled()` steps run (`job.status` cancelled, composite output from the `always()` step `al-cancelled`),
    inner default, `failure()` and `success()` steps skipped; composite `cancelled/cancelled`;
  - step `timeout-minutes: 5` in a 1-minute job: the job timeout wins: step `cancelled/cancelled`, `cancelled()`
    step runs, `failure()` and default steps skipped;
  - job `continue-on-error: true`: job `cancelled`, `needs.jcoe.result=cancelled`, a default-`if` dependent skipped;
  - an `if: always()` step (after a failed step, step `timeout-minutes: 5`) running at the job timeout gets no signal
    and runs to its end (75 s, `success/success`); an `if: failure()` step running at the job timeout gets the
    signals and is `cancelled/cancelled`, a later `failure()` step skipped;
  - Linux bash `INT` trap with a 12 s cleanup at the job timeout: `int|term`, 6-8 progress lines;
  - `needs.<id>.result` of every timed-out job: `cancelled`; job conclusions `cancelled`.
- Fail-fast (`rl-ff`, `--parallel 2`, run 49248312784): the running slow leg's python main step gets
  `int@0, term@7.5` / `int@0, break@7.5` and is `cancelled/cancelled`; `cancelled()` and `always()` steps run,
  default and `failure()` skipped; the post of an earlier action runs with `job.status` `cancelled`; the failed leg's
  post sees `failure`; `needs.ffu.result=failure`. RUNNER_TEMP is per leg on both sides.
- Posts: a post with `post-if: success()` that runs at the job timeout is signalled and `cancelled` on both sides
  (`rl-min-postto` job `postsuccess`).

## Ruled out

- Nothing ruled out beyond the Notes (cancel-timeout log loss, os-skip noise, `_dur` jitter).
