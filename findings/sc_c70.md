Checked on main 6a2dd183: A plain YAML string into a `number` input still passes. GitHub startup
failure: callee `default: '5'` ("Error from called workflow ... (Line: 7, Col: 18): Unexpected value '5'",
https://github.com/sankalphs/lci-difftest/actions/runs/49136808170), caller `with: {n: '5'}`
(https://github.com/sankalphs/lci-difftest/actions/runs/49136808162) and `with: {n: 1_0}` ("Unexpected value
'1_0'", https://github.com/sankalphs/lci-difftest/actions/runs/49136808153). lci runs the call green with
`inputs.n` = 5 and 10 (exit 0). ADR 0078 says "a `with:` text with no expression is converted to the input type";
GitHub converts only a YAML number. 5b2d0a9 also accepts. Fixture `sc-min-callin` c1-c3.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
