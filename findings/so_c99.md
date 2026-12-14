Checked on main 6a2dd183: A local composite action whose steps call a repository action with
`runs.pre`: GitHub warns ``` `pre` execution is not supported for local action from './.github/actions/comp' ```
(warning annotation) at the start of the composite step and again at its post, once per composite step (4
annotations for 2 steps). lci gives no annotation; it only logs `##[notice]runs.pre of an action that a local
action calls is not run: GitHub does not prepare it (ADR 0114)`. Fixture `so-js2` job `comp` (same run), compared
with `python findings/o_annot_cmp.py so-js2`. Likely cause: `preNotRun` (`internal/runner/action.go`) warns only
when the node action itself is local (`./`); the runner warns for the local composite that holds it.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
