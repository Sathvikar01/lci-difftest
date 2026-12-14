Checked on main 6a2dd183: `github.event_path` is still the event file path in a workflow `env:` and a
job `env:`; GitHub gives `null` there (as for `github.env`/`path`/`output`/`state`/`step_summary`, which now match:
`null` on both). New detail: on GitHub the first step's `env:` also has `null`, and from the second step on a
step `env:` has the path. Fixture `sn-min-evpath` (`WEP|JEP|SEP|run:` = `toJSON(github.event_path != null)` in
workflow env, job env, step env, run): GitHub step 1 `false|false|false|true`, step 2 `false|false|true|true`
(https://github.com/sankalphs/lci-difftest/actions/runs/49202108504/job/151361855849, ubuntu; windows job
151361855553 the same); lci `true|true|true|true` for both steps on Windows and WSL. Cause:
`internal/runner/leg.go:422` (6a2dd183) sets `c.Github.EventPath` before `r.jobEnv(lr)` evaluates the job env.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
