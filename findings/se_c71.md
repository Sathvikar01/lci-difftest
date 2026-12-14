Checked on main 6a2dd183: The strategy part is fixed (a called job under a caller matrix now has
`strategy.job-index` 0, `job-total` 1), but `matrix` is still `{}` there; GitHub gives `null`. Fixture `se-callc`
(`callc-u.yml` job `cm`, caller matrix from `fromJSON(needs.prep.outputs.list)`, callee `statf.yml` job `s3` prints
`toJSON(matrix)`): GitHub `ran:p:0:0:1:null`
(https://github.com/sankalphs/lci-difftest/actions/runs/49134678017/job/151145611537), lci `ran:p:0:0:1:{}` on Windows and Linux. A static caller matrix (`matrix: {n: [1, 2]}`) gives `{}` too
(local check on Windows main: `mx1={}|false|1`, while a call without a matrix gives `null|true|1`). Cause: the called
job gets an empty matrix map, not nil, for a matrix call.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
