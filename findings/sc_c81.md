Checked on main 6a2dd183: `fromJSON` in SERVER rules is strict JSON on GitHub; lci uses the lenient runner
reader there too. GitHub job errors: matrix `fromJSON('NaN')` "Unexpected symbol: 'NaN'"
(https://github.com/sankalphs/lci-difftest/actions/runs/49136269593), job name `fromJSON('0x10')` "Invalid number
syntax: '0x10'" (https://github.com/sankalphs/lci-difftest/actions/runs/49136269638), matrix
`fromJSON('undefined')` (https://github.com/sankalphs/lci-difftest/actions/runs/49136269547). Job
`if: fromJSON('Infinity') > 0`: GitHub skips the job (https://github.com/sankalphs/lci-difftest/actions/runs/49136269607).
lci runs all four jobs green (`n-16`, matrix leg `NaN`). sc-expr2 s-fn adds `1e400`, `-1e400`, `Infinity`,
`-Infinity`, `1_0` and `"\x41"` (https://github.com/sankalphs/lci-difftest/actions/runs/49135505126). In a step,
`fromJSON('NaN')` is `NaN` on both (https://github.com/sankalphs/lci-difftest/actions/runs/49136269541).
5b2d0a9 refused these with `config.expression_invalid` (whole run). ADR 0024 describes the lenient reader
(#81) and says nothing about server rules. Fixture `sc-min-srvjson`.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
