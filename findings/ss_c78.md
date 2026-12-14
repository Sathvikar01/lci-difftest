Checked on main 6a2dd183, and 138b83f2 by `lci plan --json`: matrix include/exclude still differ when a
string meets a boolean. GitHub converts both to numbers (as `==`): `'1'` matches `true`, `''` and `'0'` match
`false`, and the boolean `true` matches the string axis value `'1'`, `false` matches `'0'`/`''`. lci matches a
string and a boolean only as the text `true`/`false` (`expr.MatrixEqual`), so these forms add new legs instead.
GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49213197444 (fixture `ss-min-mxbool2`, axis
`v: [true, false]`, include `{v: '1', tag: str-1}`, `{v: '0', tag: str-0}`): `str-1` is merged into both `true`
legs (jobs 151397485145, 151397485604) and `str-0` into both `false` legs (151397485616, 151397485587); lci adds the
new legs `inc  "1" str-1` and `inc  "0" str-0` (6 legs, GitHub 5). Fixture `ss-mx` (run 49206985445): axis
`[false]` merges `'0'`, `''` on GitHub; axis `['']` merges `false`; axis `['1']` merges `true`; axis `['0']` merges
`false`; lci merges none of them. Also, the table row "`'true'` matches `true`" in this issue came from
`j-mx-exclude` job `typed`, where `true` was removed by the `'1'` entry; `'true'` matches no boolean on GitHub (the
main-only part is reported separately).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
