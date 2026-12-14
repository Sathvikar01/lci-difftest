Checked on main 138b83f2: I reran the fixture of each item in the body and the comments, on Windows and
WSL, and compared GitHub check-run annotations with `result.annotations` (`findings/sh_acmp.py` of sankalphs/lci-difftest; workspace paths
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

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
