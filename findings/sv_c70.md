Checked on main 6a2dd183: More literal `with:` values and callee `default:` values pass in lci; GitHub
refuses the workflow before the run (startup_failure, "Unexpected value '<v>'"). lci runs the call green (exit 0)
on Windows and WSL. GitHub takes only a YAML number for a `number` input (also `0x10`, `0o17`, `007`, `.5`, `+1`,
`1E3`, `0x1p4`) and only a YAML boolean for a `boolean` input (`true`, `True`, `TRUE`, `false`, `False`).
lci checks the text: `strconv.ParseFloat` accepts `Inf`, `NaN`, `infinity`, `-Inf`, and `strings.EqualFold` accepts
any letter case. A quoted string never fits, also when it looks like the type.

| where | value | type | GitHub | lci (`toJSON(inputs.v)`) |
|---|---|---|---|---|
| `with:` | `Inf` / `NaN` / `infinity` / `-Inf` | number | startup_failure [49212190011](https://github.com/sankalphs/lci-difftest/actions/runs/49212190011) / [49212189751](https://github.com/sankalphs/lci-difftest/actions/runs/49212189751) / [49212189570](https://github.com/sankalphs/lci-difftest/actions/runs/49212189570) / [49212189593](https://github.com/sankalphs/lci-difftest/actions/runs/49212189593) | runs: `Infinity` / `NaN` / `Infinity` / `-Infinity` |
| `with:` | `' 5'` (quoted) | number | startup_failure [49212189597](https://github.com/sankalphs/lci-difftest/actions/runs/49212189597) | runs: `5` |
| `with:` | `tRue` / `fAlse` | boolean | startup_failure [49212190097](https://github.com/sankalphs/lci-difftest/actions/runs/49212190097) / [49212189866](https://github.com/sankalphs/lci-difftest/actions/runs/49212189866) | runs: `true` / `false` |
| `with:` | `'true'` / `'TRUE'` / `'false '` (quoted) | boolean | startup_failure [49212189815](https://github.com/sankalphs/lci-difftest/actions/runs/49212189815) / [49212189934](https://github.com/sankalphs/lci-difftest/actions/runs/49212189934) / [49212189976](https://github.com/sankalphs/lci-difftest/actions/runs/49212189976) | runs: `true` / `true` / `false` |
| `default:` | `Inf` / `NaN` | number | startup_failure "Error from called workflow ... (Line: 7, Col: 18): Unexpected value 'Inf'" [49213303625](https://github.com/sankalphs/lci-difftest/actions/runs/49213303625) / [49213303239](https://github.com/sankalphs/lci-difftest/actions/runs/49213303239) | runs: `Infinity` / `NaN` |
| `default:` | `' 5'` (quoted) | number | startup_failure [49213303419](https://github.com/sankalphs/lci-difftest/actions/runs/49213303419) | runs: `null` |
| `default:` | `${{ '5' }}` | number | startup_failure [49213303348](https://github.com/sankalphs/lci-difftest/actions/runs/49213303348) | runs: `5` |
| `default:` | `1_000` | number | startup_failure [49213303273](https://github.com/sankalphs/lci-difftest/actions/runs/49213303273) | runs: `1000` |
| `default:` | `tRue` / `'true'` / `${{ 'true' }}` / `fAlse` | boolean | startup_failure [49213303313](https://github.com/sankalphs/lci-difftest/actions/runs/49213303313) / [49213303309](https://github.com/sankalphs/lci-difftest/actions/runs/49213303309) / [49213303265](https://github.com/sankalphs/lci-difftest/actions/runs/49213303265) / [49213303295](https://github.com/sankalphs/lci-difftest/actions/runs/49213303295) | runs: `true` / `true` / `true` / `false` |
| `with:` | `.inf` / `-.inf` / `.nan` / `1e400` | number | the run starts, but no called job starts a step; after 45 min each job fails "The hosted runner lost communication with the server", run `failure` ([49212189648](https://github.com/sankalphs/lci-difftest/actions/runs/49212189648) / [49212189610](https://github.com/sankalphs/lci-difftest/actions/runs/49212189610) / [49212189674](https://github.com/sankalphs/lci-difftest/actions/runs/49212189674) / [49212189873](https://github.com/sankalphs/lci-difftest/actions/runs/49212189873)) | runs green: `Infinity` / `-Infinity` / `NaN` / `Infinity` |

The last row is a GitHub platform fault (a non-finite number in the job message), not a load check. It is still a
false green: GitHub cannot run such a call. Low priority.

Matching (both accept, same value): `with:` `0x1p4` (16), `0o17` (15), `0x10` (16), `007` (7), `+1`, `.5`, `1E3`,
`5.`, `1.5e+3`, `010` (10), `0o10` (8), `True`/`TRUE`/`False`; `default:` `${{ 5 }}`, `0x10`, `0o17`,
`${{ true }}`, `True`. Both refuse: `with:` `yes`, `Yes`, `on`, `ON`, `off`, `y`, `1`, `''`, `~`, `'0x10'`,
`1:30`, `true` into number, `0b11` (a YAML error on both sides).
Shape (one caller file per value; fixtures `sv-lit`, `sv-dflt`; lci needs one repo per refused file on 6a2dd183,
see #639):

```yaml
# caller
jobs:
  call:
    uses: ./.github/workflows/c-boolean.yml
    with:
      v: tRue          # or 'true', Inf (number), ...
# callee
on:
  workflow_call:
    inputs:
      v: {type: boolean}     # default: tRue gives the same result
```

Commands: `git clone -b fx/sv-lit https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json`
(exit 0; GitHub fails the files b00 b01 b04 b05 b07 n00-n03 n05 n06 n12); the same with `fx/sv-dflt` (GitHub fails
d00 d01 d02 d04 d05 d08 d09 d10 d12). Likely cause: `internal/workflow/call.go:688` `literalFits` (text test; also
used for `default:` in `internal/workflow/load.go:2331`). 5b2d0a9 has the same `literalFits` (not a regression).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
