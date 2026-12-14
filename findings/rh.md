# RH findings: limits and values that cross step and job borders

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183).
Source main is 138b83f2. All lci legs of rh-lim1, rh-min-outorder, rh-min-callout, rh-lim2, rh-callout and rh-jo110
were run again with a scratch build of 138b83f2 (Windows and WSL, `LCI=<build> harness/local.py`): every result is the
same as with 6a2dd183, so there is no 138b83f2-only difference, and the finding below also occurs on 138b83f2.

## 1. A reusable-workflow call whose `on.workflow_call.outputs` are over 1 MiB in sum fails the call and skips its dependents; GitHub keeps the call green and drops all outputs

- OS: both. Severity: medium (false red: the jobs that need the call are skipped and the run is red; GitHub is green).
- Area: the job-output limit of #137 (fix 99e2714b, "job outputs over 1,048,576 bytes fail the job") is also applied
  to the outputs of a reusable-workflow call. On GitHub the limit fails a job that runs steps (#137), but for a call
  the result stays `success`: GitHub silently drops every call output, also the small ones. There is no annotation.
- Size points measured on GitHub: one call output of 400,002 ASCII characters is kept; two outputs of 400,002
  characters (800,004 in sum, under 1 MiB raw) and one output of 800,004 characters are dropped. This fits the 2x
  count of job outputs (#615), but the exact bound for calls was not measured.
- Minimal fixture: `rh-min-callout` (both OSes; the callee jobs run on `inputs.os`).

```yaml
# .github/workflows/callee.yml
name: callee
on:
  workflow_call:
    inputs:
      os: { type: string, required: true }
    outputs:
      one: { value: "${{ jobs.a.outputs.x }}" }
      two: { value: "${{ jobs.b.outputs.y }}" }
      small: { value: tiny }
jobs:
  a:
    runs-on: ${{ inputs.os }}
    outputs: { x: "${{ steps.s.outputs.x }}" }
    steps:
      - id: s
        shell: python
        run: |
          import os
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8', newline='\n') as f:
              f.write('x=' + 'A' * 400000 + 'XZ\n')
  b:   # the same with y=B...YZ
# .github/workflows/caller.yml
name: caller
on: push
jobs:
  call_l:
    uses: ./.github/workflows/callee.yml
    with: { os: ubuntu-latest }
  cons_l:
    needs: call_l
    runs-on: ubuntu-latest
    steps:
      - shell: bash
        run: |
          echo "DIFF::res=${{ needs.call_l.result }}"
          echo "DIFF::one_end=${{ endsWith(needs.call_l.outputs.one, 'XZ') }}"
          echo "DIFF::two_end=${{ endsWith(needs.call_l.outputs.two, 'YZ') }}"
          echo "DIFF::small=${{ needs.call_l.outputs.small }}"
  # call_w / cons_w: the same with windows-latest
```

- Repro: `lci run --json --no-cache` in a clone of branch `fx/rh-min-callout` (or `python harness/difftest.py all rh-min-callout`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/49239644076): run success; jobs
  `call_l / a`, `call_l / b`, `cons_l` (and the `_w` jobs) all success; `res=success`, `one_end=false`,
  `two_end=false`, `small=` (empty) on ubuntu-latest and windows-latest.
- Actual (lci 6a2dd183 and 138b83f2, Windows and WSL): exit 1, `1 of 8 jobs failed`; `caller.yml/call_l` (WSL) and `caller.yml/call_w`
  (Windows) fail with `job outputs exceed 1,048,576 bytes`; `cons_l` / `cons_w` are skipped (`skip:needs-failed`).
- More evidence (fixture `rh-callout`, ubuntu only, GitHub runs
  https://github.com/sankalphs/lci-difftest/actions/runs/49238601986 (callsplit: `one` + `two`),
  https://github.com/sankalphs/lci-difftest/actions/runs/49238601953 (callboth: one output that joins both values,
  800,004 characters), https://github.com/sankalphs/lci-difftest/actions/runs/49238601956 (callone: one output of
  400,002 characters, control)): with `if: always()` on the consumer, GitHub gives `res=success` and empty outputs for
  callsplit and callboth, and `one_end=true`, `small=tiny` for callone. lci (WSL) gives `res=failure` for callsplit
  and callboth (`job outputs exceed 1,048,576 bytes`) and matches callone.
- Likely cause: `internal/runner/leg.go:505` (`jobOutputs`): the `maxJobOutputs` check runs for every leg, also for
  the caller leg of a call (`lr.j.Call != nil`, whose `lr.j.Outputs` are the `on.workflow_call.outputs`). For a call,
  GitHub empties the outputs and keeps the result.
- Not a pure regression: 5b2d0a9 has no job-output limit (`git show 5b2d0a9:internal/runner/leg.go` has no
  `maxJobOutputs`), so there the call passed and the dependents ran, but they got the whole values (GitHub: empty).
  The false red (failed call, skipped dependents) is new on main, from 99e2714b (#137 fix).
- Duplicate check: "workflow_call outputs size", "call outputs 1,048,576", "reusable outputs exceed", "job outputs
  exceed", "call output dropped" on sankalphs/lci and Sathvikar01/lci: no match (#137, #615 are the job-output limit of
  a job with steps; #36 is a failed call).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| rh-lim1 | MATCH except toJSON(steps.s.outputs) key order (ADR 0117, ruled out); dup.yml refused on both | same |
| rh-jo50 | not run (ubuntu only, skip:os-mismatch) | MATCH (60 legs x 510,000 chars) |
| rh-jo110 | not run (ubuntu only) | MATCH (110 legs; the harness read 100 GitHub jobs, the other 14 compared by hand) |
| rh-min-outorder | toJSON key order only (ADR 0117, ruled out) | same |
| rh-callout | not run (ubuntu only) | callsplit, callboth: call outputs over 1 MiB (finding above); callone MATCH |
| rh-min-callout | call outputs over 1 MiB (finding above) | same |
| rh-lim2 | MATCH | MATCH |

## Comment candidates

- **#137** (checked on main 6a2dd183, also in the 138b83f2 source): the job-output limit that fixed #137 also fails a
  reusable-workflow call whose `on.workflow_call.outputs` are over 1 MiB in sum (GitHub counts two bytes per UTF-8
  byte there too). GitHub does not fail the call: `needs.<call>.result` is `success` and every call output is empty,
  also a small literal one (`small: tiny`), with no annotation
  (https://github.com/sankalphs/lci-difftest/actions/runs/49239644076, both OSes). lci fails the call job with
  `job outputs exceed 1,048,576 bytes` and skips the jobs that need it. (Use this comment only if the call-output
  finding is merged into #137.)

## Notes

- GitHub (runner source, actions/runner main, shallow clone in the scratch dir, deleted after): job outputs are
  checked with `HostContext.SecretMasker.MaskSecrets(value) != value` (JobExtension.cs:821), so every encoded form
  and the stop-commands token (> 6 chars, ActionCommandManager.cs:118) drop an output. lci matches all of them.
- The 50 MB per run limit of job outputs from the GitHub docs was not seen: 110 legs of 510,000 ASCII characters
  each (56 MB raw, about 112 MB in the 2x count) passed on GitHub, and every later job ran and read the outputs. lci
  has no such limit either (match). This shows only one shape: all 110 legs are legs of one matrix job and write the
  same output name `o`; many distinct jobs or output names were not tested.
- Memory: free commit memory was over 20 GB before each run. No run was slow (lci under 13 s each).

## Checked and matching

| case | fixture / job | result |
|---|---|---|
| step output of exactly 1 MiB and 1 MiB + 1 byte, 20 outputs of 52,429 chars in one step, read with endsWith/startsWith | rh-lim1 `sout` | all `true`, both OSes |
| output names in other case: `steps.s.outputs.foo/Foo/FOO`, `steps.S3`, `['MIXED']`; `Foo=upper` then `foo=lower` | rh-lim1 `sout`, rh-min-outorder | value `lower` everywhere; key keeps the first spelling `Foo` in toJSON on both |
| job output names in other case (`Out`, `needs.p.outputs.out`, `needs.P.outputs.OUT`), `needs: P` for job `p` | rh-lim1 case.yml, needscase.yml | match |
| two job outputs `A:` and `a:` | rh-lim1 dup.yml | refused on both: GitHub run failed with no jobs ("This run likely failed because of a workflow file issue"; the exact reason was not read, the API gave no annotation), lci `config.workflow_invalid` `dup.yml:12: 'a' is already defined` |
| job outputs that hold an `::add-mask::` value: plain, base64, JSON escape, `''` escape, URI escape, multi-line mask 2nd line, padded mask, mask added in a later step, stop token of 10 chars; kept: other case, 6-char stop token | rh-lim1 `mask`/`maskc` | match, both OSes |
| NUL in GITHUB_OUTPUT / GITHUB_ENV value (context whole, process env cut at NUL), invalid UTF-8 (U+FFFD, maximal subpart) | rh-lim1 `nul` | match (#122, #123 still fixed) |
| step name of 1500 chars; 100,000 log lines; `::set-output` after them; last line without newline | rh-lim1 `logs` | match: step name 1500 chars in GitHub and lci results; `after=yes`; GitHub logs (both OSes) and lci step logs (Windows, WSL) hold the 100,000 number lines and a last line `last-no-newline` (counted by hand) |
| 1000 GITHUB_PATH entries (Linux): lookup, count, order | rh-lim1 `path` | `who=1000 n=1000 first=d1000 lastp=d1` |
| GITHUB_ENV value at the Linux exec limit: 131,067 runs, 131,068 fails bash and python steps (E2BIG), step `env:` override runs; Windows runs both | rh-lim2 | match |
| job outputs of 56 MB in one run | rh-jo50, rh-jo110 | match (no limit) |

## Not tested

- A literal `run:` script over 64 KB and over 1 MB (YK covered 40 KB scripts; a 1 MB literal needs a workflow file over
  500 KB, which GitHub refuses, #134).
- 1000 GITHUB_PATH entries on Windows (the PATH length of the GitHub image and the host differ; YU covered 500).
- Expression text over 21,000 characters and a workflow file over 512 KB (#134, closed; not rechecked here).
- More than 1000 steps (#347).

## Ruled out

- `toJSON(steps.<id>.outputs)` (and through a job output) lists the keys sorted in lci; GitHub keeps the order in
  which the step wrote them (`{"zz":"1","aa":"2","Mm":"3"}`, https://github.com/sankalphs/lci-difftest/actions/runs/49238591047).
  ADR 0117 orders only the `X.*` filters (`steps.<id>.outputs.*` matched); the BRIEF lists toJSON key order as
  ADR 0117 design. Not filed.
- Covered by earlier waves (not rerun): expression length 21000 / workflow file 500 KB / template size (#134),
  1000+ steps (#347), log lines over 64 KiB (#409, #410), 1 MiB step summary (hangs GitHub), env values of 30k-140k
  (UY, YU), 40 KB scripts (YK), output values between 1,000,000 and 2,000,000 chars in `run:` (ADR 0135 bound).
