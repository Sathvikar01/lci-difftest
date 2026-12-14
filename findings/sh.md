# SH findings: fixes on main 138b83f2 for the issues closed by PR #651 (batch 8) and PR #652 (batch 9)

lci: main `lci 0.0.0-dev+138b83f2`, built from a detached worktree under `%TEMP%` (Windows `lci.exe`, WSL
`lci-linux`). Before = the installed lci (Windows `abdb238b`, WSL `6a2dd183`). The range 6a2dd183..138b83f2 holds
only the merges of PR #651 and PR #652.

Method:
- Scope: the 32 issues that PR #651 (24) and PR #652 (8) close (`closingIssuesReferences`). Extra: #45, #127 and
  #209, which PR #651 lists as "closed without code (already fixed on main)". All are by the campaign account and
  closed (`gh issue view`, each number).
- Driver `findings/sh_tool.py` (a copy of `ts_tool.py`): it runs each fixture with the main build on Windows and in
  WSL (Ubuntu-26.04), with `--parallel 1` and private `LCI_STATE_DIR` and `LCI_ACTIONS_DIR` (`%TEMP%\sh-state`,
  `/var/tmp/sh-state`). The tool cache is the shared one. Results: `out/sh-main/<fx>/`. `--base` runs the installed
  lci into `out/sh-base/<fx>/` (only where main showed a new diff). GitHub = the recorded runs (`out/<fx>/gh.json`,
  `gh-*.log`). `sh_tool.py cmp <fx>` prints gone / new / still diff rows against the old report.
- Driver changes: dispatch pseudo fixtures `<fx>--<label>` (inputs from `findings/*_cases_*.json`), and `SH_SHA` to
  run at another commit. The `ti-disp--*` cases recorded `b4c11680`, which is no longer on `fx/ti-disp` (force push).
  The branch head `93282fb9` only adds `ti-wsdef.yml` and `ti-wsreq.yml` (tree diff with `gh api .../git/trees`), so
  I ran those cases at `93282fb9`.
- Special checks: `sh_acmp.py` (GitHub check-run annotations against `result.annotations` of my runs),
  `sh_annot.py` (annotations of one run), `sh_wres.py` (jobs and failures of one run), `sh_45.sh` (#45, private
  tool cache), `sh_209.sh` (#209: the lci process gets a fake `HOME`/`USERPROFILE`; the real `~/.gitconfig` is only
  hashed, before and after), `sh_wr.py` (#127, workflow_run replays).
- Regression sweep: 38 old fixtures in the changed areas (chain 3: sb, vl, vj, uq, wy, ys, wp, vs, wc, vv, td, te,
  wd, th, tb, tk, xa, xs, wz, ta) and 16 more for #99 (vd-shell, va-min-sumread, o-ff, vq-fc3, tf-env,
  zp-min-mask-warnings, wx-inputs, va-match, ym-matchcmd, ye-steptm2, zm-min-setupjava-v4-warn, um-opts,
  ze-min-shim-annot, xl-min-deprmsg, yg-inputs2, yg-life). `sb-echo`
  was not run: its branch `fx/sb-echo` no longer exists.
- Logs: `findings/out_sh_smoke.log`, `out_sh_c1.log` .. `out_sh_c6.log`.

Result (35 issues):

| result | count | issues |
|---|---|---|
| fixed | 30 | #45, #127, #209, #620-#630, #632-#634, #636, #637, #639-#642, #644-#650 |
| partly fixed | 5 | #99, #204, #215, #631, #635 |
| not fixed | 0 | |
| regression | 0 | |

Rule: "fixed" = the issue's fixture matches GitHub on the OSes the issue names, apart from rows that are known
environment or harness rows (Ruled out). Any other remaining difference from the issue's Expected = "partly fixed",
with a comment candidate.

No new regressions. Every new diff row in the sweep is explained (see Ruled out); where main had a new row,
`--base` (6a2dd183) gives the same result or the row is a harness artifact.

## Fixtures

No new fixtures. All runs use the existing `fx/<fx>` branches. `sh_45.sh` and `sh_209.sh` make local scratch repos
(not pushed).

## Comment candidates

- **#99** (checked on main 138b83f2): I reran the fixture of each item in the body and the comments, on Windows and
  WSL, and compared GitHub check-run annotations with `result.annotations` (`findings/sh_acmp.py`; workspace paths
  and lci's own parser wording aside). Present now:
  command errors, set-output / set-env (o-min-cmd-annot); fail-fast cancel, PR #652 (o-ff: `The strategy
  configuration was canceled because "ffw.windows-latest_fail" failed` and `The operation was canceled.`);
  summary errors, PR #652 (va-min-sumread: `Failed to create step summary using 'GITHUB_STEP_SUMMARY': Access to the
  path ... is denied.`, `... Too many levels of symbolic links ...`); missing shell, PR #651 (vd-shell: `deno:
  command not found`); file-command errors (vq-fc3); timeout errors (ye-steptm2); mask warnings
  (zp-min-mask-warnings); matcher errors (ym-matchcmd, present with lci wording such as `invalid escape sequence`
  and `missing closing )`); setup-* shim errors (ze-min-shim-annot); setup-java v4 deprecation warning
  (zm-min-setupjava-v4-warn); setup-go "Both go-version and go-version-file" warning (wx-inputs); local action
  `deprecationMessage` (xl-min-deprmsg); action.yml load errors (yg-inputs2, yg-life; for `post-if: ${{ success()
  }}` lci says `A template expression is not allowed in this context`, GitHub `Unrecognized function: 'success'`).
  Still missing (at least these three):
  (1) `Environment URL 'not a url' is not a valid http(s) URL, so it will not be shown as a link in the workflow
  graph.` (warning, tf-env job `urlbad`, both OSes; GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48276163177 has it on both legs; lci has 0 annotations for
  that job).
  (2) The artifact shim warnings of um-opts (run https://github.com/sankalphs/lci-difftest/actions/runs/48235858414):
  `No files were found with the provided path: umo/nothing/**. No artifacts will be uploaded.`, `Could not find the
  following artifact IDs: 999999999`, `Could not find the following artifact IDs: ` (one ID twice) and `Retention
  days cannot be greater than the maximum allowed retention set within the repository. Using 90 instead.` lci has
  2 annotations against 8 on GitHub, on both OSes (the two errors match in meaning).
  (3) The Windows `Environment variable 'INPUT_V' exceeds the maximum supported length ... 32766` warning: not
  rerun; `git grep 32766` and `git grep "Environment URL"` in `internal/` on 138b83f2 give no match.
  Not rerun: the `pre` warnings of `xl-fuzz1` (`meta_mn_pre.yml`).
  Repro: clone `fx/tf-env` or `fx/um-opts` of sankalphs/lci-difftest, run
  `lci run --json --os-policy strict --parallel 1`, and read `annotations` in the JSON.
- **#635** (checked on main 138b83f2): the values now match GitHub: a blank value counts as no value (default, else
  null), and a blank required input is refused (`usage.flag_value` "input rs is required and has no default", GitHub
  HTTP 422). I checked the 14 `ti-disp` whitespace cases and `wsdef` / `wsreq` (Windows). One part of the Expected
  is still different: the issue says the payload has no key for a blank input ("the payload `inputs` has no `s`
  key", "no `wd` key in the payload"). lci writes the key with `null` in `toJSON(inputs)`,
  `toJSON(github.event.inputs)` and the event payload. Case `wsdef` (`ti-wsdef.yml`, `wd`
  has the default `' '`, no value given; run https://github.com/sankalphs/lci-difftest/actions/runs/48283878085):
  payload GitHub `{"case": "wsdef"}`, lci `{"case": "wsdef", "wd": null}`. Case `ws-opt`
  (`{"s": "   ", "sd": "   ", "nt": "\t", "my-in": " \n ", "case": "ws-opt"}`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48280338814): GitHub keys `UPin, b, bd, bf, case, cd, my-in,
  nd, nt, sd`; lci has the same keys plus `"c": null, "e": null, "n": null, "ntn": null, "s": null`. The same extra
  null keys come with no inputs at all (case `def`, `{"case": "def"}`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48279937447; `allin`, `allev` and `payload_inputs` all have
  them), so this is the general "optional input with no value and no default" case, not only whitespace. In the old
  report (5b2d0a9) these keys were there with `""`. PR #651 notes this choice ("a blank input key is written with
  `null` ...; the issue says GitHub omits the key"). Repro: clone `fx/ti-disp`, run `lci run --json --parallel 1
  --event workflow_dispatch --workflow ti-in.yml --inputs '{"case":"def"}'`, and read the `DIFF::allin=` line.
- **#204** (checked on main 138b83f2, low): step names (empty, failing and trailing-blank expressions, with the
  warning) and long job names (xa-min-longname) match now. Two parts of the Expected are still different:
  (1) `name: after ${{ job.status }}` after a failed step gives `after ` (trailing blank) on GitHub (run
  https://github.com/sankalphs/lci-difftest/actions/runs/47730483471) and `after` in lci, both OSes
  (xa-min-stepname). Likely cause: GitHub trims the template text, and lci trims the result of the expression
  (PR #651: "trim an evaluated job name"). Display only.
  (2) Reusable-workflow caller jobs: the Expected is "no job row for the caller". In xa-names (WSL), lci still lists
  `jobnames.yml/call`, `CN push`, `callnest` and `callnest / deep` as job rows. They now carry the evaluated name
  (`CN push`, not `CN ${{ github.event_name }}`) and the called jobs' result (`failure`), not a skipped `if-false`
  leg, so the confusing part of the Actual is gone. PR #651 does not name the caller row as a design choice.
  Repro: `python harness/difftest.py all xa-names`, then read `jobs[]` of the WSL `result.json`.
- **#631** (checked on main 138b83f2, Windows, low): `C:` and the workspace drive (`D:` on GitHub) now run. Two
  rows of the fixture still differ (tg-min-drivewd, GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48278646986): `c_is_ws` GitHub `False`, lci `True`; and step
  `s` (`<workspace drive>a`) fails in lci ("working-directory %TEMP%\sh-work\fx_tg-min-drivewd-...\a does not
  exist"), so `o` is `success,success,failure` (GitHub `success,success,success`). Cause: the fix resolves a
  drive-relative path with lci's own current directory on that drive, as the issue proposed, and lci runs in the
  workspace. So `C:` is the workspace and `C:a` is `<workspace>\a`. On GitHub the runner's current directory is
  `C:\actions-runner\cached\2.338.2\bin`, and the workspace drive resolves to its root, so `D:a` is `D:\a`,
  which exists. If the maintainers accept this (the issue's own proposal), close as is; to match GitHub, resolve
  the workspace drive to its root. Repro: `python harness/difftest.py win tg-min-drivewd`.
- **#215** (checked on main 138b83f2, low): `trap=int,` and `finally=,finally,` now match on both OSes
  (xf-min-cancel-signal, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47737391303). The step
  that ignores the signals runs 70 s in lci on Linux (`deaf_raw=70`: SIGINT, 7.5 s, SIGTERM, 2.5 s, kill, as in
  PR #651) and 75 s on GitHub (`deaf_elapsed` bin `64to72` against `72to80`). Windows matches (`64to72`, GitHub 68 s).
  The issue inferred about 7.5 s after SIGTERM on Linux; the fix uses 2.5 s. Timing only.

## Notes

- #637 / pre-existing: in wx-v7-native, setup-go v7 `go-version-file` with `go 1.22` (cases `v7_tc`, `v7_work`)
  gives the cached `1.22rc1` ("using the local go 1.22rc1 ... (lci tool cache)"); GitHub gives `1.22.12`. Base
  6a2dd183 does the same, so this is not from these PRs. Likely cause: `MatchVersion`
  (`internal/shims/version.go:288`) lets the range `1.22` match the pre-release `1.22.0-rc.1` when no 1.22.x
  release is in the tool cache. TN saw a match on 4b225af1, so it came between 4b225af1 and 6a2dd183. Not filed;
  worth a check by whoever owns setup-go.
- #356 (closed 2026-12-08, not in scope): va-match still has 6 matcher files that GitHub refuses and lci accepts
  (`a_badsev`, `a_biggroup`, `a_dupfile`, `a_emptyre`, `a_loopnomsg`, `a_noregexp`: GitHub `failure`, lci `success`;
  as in the old report). The missing GitHub texts are `Matcher 'vasev' contains unexpected default severity 'fatal'`,
  `The loop pattern must set 'message'`, `The property 'file' is set twice`, `The property 'message' is set to 1
  which is out of range`. These rows are "still" rows of the old report (5b2d0a9), not a regression.
- lci never writes GitHub's `Node.js 20 is deprecated ... forced to run on Node.js 24: actions/checkout@v4` warning
  (vq-fc3, va-match, ym-matchcmd, ye-steptm2, zm-min-setupjava-v4-warn, um-opts). The #99 text and comments do not
  name it; sb.md and tj.md tie it to #99.
- yg-life: GitHub also writes `File not found: '<action dir>/<main or post file>'` error annotations (5 on Windows,
  7 on Linux); lci writes none. This is yg.md finding 1, not a #99 item; not a regression.
- #632: th-min-flock (Linux) now matches (`outcomes`, `th_fl` rows gone). #243 (closed earlier): va-min-sumread rows
  are gone on both OSes.
- WSL `/tmp` was cleared once during the session (the copied `/tmp/sh-bin/lci` was gone); the #45 / #209 WSL runs
  were redone after a fresh copy.

## Checked and matching

- #620 tb-min-stopesc (both).
- #621 tc-min-slotdot, #623 tc-min-slotmode (Windows, second run in the same clone).
- #622 tc-min-hashnames (Windows).
- #624 tc-min-rtmode (Linux).
- #625 td-min-trail (the Windows `cancelled` against `failure` row is GitHub fail-fast, as before).
- #626 td-min-esc2. #627 td-min-long2; td-min-long3 Linux rows gone.
- #628 te-min-selfcoe (both).
- #629 tf-min-envname (`x_result=failure`; the name.yml/x row is there because GitHub has no job log).
- #630 tf-min-envurl.
- #632 th-min-held (Windows `py` step fails as on GitHub), th-min-flock (Linux).
- #633 tl-min-sparsedash (both).
- #634 tk-min-dunder (file refused; plan check also refuses step id `__y` and job id `__b`).
- #636 wz-min-runnum (Windows).
- #637 wx-v7-native: `d` and `v7_rc` give 1.22rc1, as on GitHub (see Notes for `v7_tc`).
- #639 yb-min-reqdef (ctl.yml runs, main.yml refused, `run.job_failed` "1 invalid workflow file(s)"); ta-min-rev now
  runs rev, revcommit and revshim with all markers equal to GitHub (both OSes; this also answers the TS #639
  comment candidate).
- #640 ys-rem1 (markers match). #641 ys-life2 (post order of rnest/nest/ord matches).
- #642 zi-min-toolkit-cache (both).
- #644 sd-min-nodever, sd-min-nodein. #645 sd-min-nodefile (the tag parser reads `{`). #646 sd-min-pydef,
  sd-min-pyold (default `3.x`). #647 sd-min-pytoml (outcome matches; lci text names the file). #648 sd-min-javaold,
  sd-javaold (Windows). #649 sd-min-goarch (no gap, one Unexpected input warning). #650 sb-min-rxover, sb-rx, sb-rx2
  (all diffs gone, both OSes).
- #45 `sh_45.sh`, both OSes: after `corepack enable` in workflow a, workflow b still has `pnpm_beside_node=no`,
  `yarn_beside_node=no`, and the private tool cache has no pnpm or yarn entry.
- #127 x-min-wr (`sh_wr.py`): all 14 workflow_run replays match (`PRSEMPTY=true`, `display_title`, head_commit
  fields), Windows and Linux.
- #209 `sh_209.sh`, both OSes: `before_write=[]` and `other_job_sees=[]` (as on GitHub), no `.gitconfig` in the fake
  home, and the real `~/.gitconfig` hash did not change.
- #99 parts that match: see the #99 comment candidate (14 fixtures, both OSes).
- Sweep with no new rows (only "gone" rows, or "still" rows of the old report), both OSes: sb-comp, sb-node, sb-jout, sb-anncap, sb-ws, sb-echo2,
  vl-min-rx, vj-min-pwdmask, uq-min-node, uq-min-py, uq-min-co, wy-min-pipmajor, ys-life1, ys-min-prepost,
  wp-min-comppost, vs-min-outctx, wc-legenv, wc-legs, vv-min-hang, te-steps2, te-jobs, th-fc1, tb-stop,
  tk-min-misc, xa-min-stepname-fail, xs-ctx, xa-min-longname, td-mut (old row), wd-fc2 (old rows),
  ys-min-nestpost (old rows).

## Ruled out

- uq-min-go Linux `vf (v3.0.0)` now fails ("go is not installed or not on PATH"): likely setup-go v3.0.0 now ignores
  `go-version-file`, as GitHub does (GitHub `is121=n`, `out=''`), and then needs a go on PATH; WSL has none. Base 6a2dd183 gives the same failure.
  Environment.
- tk-ids Linux `names.yml/nm2` "skipped skip:os-mismatch": both legs are now named `nm2` (as on GitHub), so the
  harness key collides and keeps the Windows leg. Harness artifact.
- xa-min-jobname-expr Linux `jx.yml/j ...` "only in lci (skipped)": lci fails job `j` at setup with "Error when
  evaluating 'name' for job 'j'" (`setup.name`), and GitHub fails that run too. The harness reads no conclusion for
  a setup failure. Not a diff.
- xa-names Windows caller rows (`skip:needs-skipped`): strict os-policy skips the called Linux jobs, as before. The
  Linux caller rows are in the #204 comment candidate.
- Exit-code rows (`GitHub=[] lci=[1, 1, ...]`) in wz-gs, va-match, ym-matchcmd: GitHub prints "Process
  completed with exit code" only for run steps; node-action and command failures have none. Harness artifact.
- ADR 0041 (setup-* passes with a `failure:version-mismatch` gap): sd-min-nodefile `{` outcome, sd-archold
  (g330arch, n200arch, n215arch; as in sd.md finding 7), wx-v7-native `v6a`/`v6d`/`v6e`, wx-inputs "Unable to
  find Go version ..." errors.
- Environment: WSL has no node, java or go on PATH (sd-* Linux node/java rows, vd-shell `node.*`), the local python
  is 3.11 / 3.14 against GitHub 3.15 (sd-min-pydef), cache service 400 rows on GitHub (sd-nodeold n240hit/n250hit,
  sd-pyold p230cache/p300hit/p311hit), tf-env environment variables and secrets (GitHub environments are not set up
  locally), tf-env Linux fail-fast row (the Windows leg is skipped by strict os-policy).
