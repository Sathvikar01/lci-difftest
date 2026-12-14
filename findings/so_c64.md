Checked on main 6a2dd183: The fix gives a node action inside a local composite the composite's
`GITHUB_ACTION_PATH` in its main script, but not in its post script. A repository node action
(`sankalphs/lci-difftest/probe@fx/so-act`, with `runs.post`) called by the local composite
`./.github/actions/comp`: GitHub's post sees `GITHUB_ACTION_PATH` = `<workspace>/./.github/actions/comp`
(marker `cr1_post_gap=ws:.github/actions/comp`), lci's post has it unset (`<unset>`), both OSes. Main matches
(`cr1_main_gap`). Fixture `so-js2` job `comp`, run https://github.com/sankalphs/lci-difftest/actions/runs/49202974739
(jobs ubuntu 151364592752, windows 151364592349). Likely cause: the post runs with `lr.frame == nil`, and
`runNode` (`internal/runner/action.go:757`) sets `GITHUB_ACTION_PATH` only from `lr.frame`; the `post` keeps
`outer` frames that could give the path. Same code at checkout HEAD 138b83f2 (`action.go:825-826`).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
