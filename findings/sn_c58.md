Checked on main 6a2dd183: `GITHUB_RETENTION_DAYS` is still unset in every step (run, composite, local
node action main and post, called workflow), while `${{ github.retention_days }}` is now `"90"` as on GitHub. So a
step `env: GITHUB_RETENTION_DAYS: '5'` wins in lci (`5`; GitHub keeps `90`), and a `set -u` script that reads
`$GITHUB_RETENTION_DAYS` fails in lci (`unbound variable`, job red) and passes on GitHub. Fixture
`sn-min-rtvars`: markers `rd_env` `90` vs `unset`, `rd_user` `90` vs `5`, `rd_setu` `90` vs step failure
(https://github.com/sankalphs/lci-difftest/actions/runs/49202101151/job/151361831201 and /job/151361831420),
Windows and WSL. Cause: `runnerVars` (`internal/runner/env.go:335`) has no `GITHUB_RETENTION_DAYS`; the value is only
a literal in `internal/runner/runner.go:664`. (`GITHUB_ACTION_REPOSITORY`/`GITHUB_ACTION_REF`, listed in the same
#58 comments, are now set and empty as on GitHub.)

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
