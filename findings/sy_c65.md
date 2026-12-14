Checked on main 6a2dd183: (also on a main 138b83f2 build) `inputs.*` of a **workflow_dispatch** run still lists the
values sorted by input name; GitHub uses the declaration order. Workflow inputs declared `case, s, b, bq, n, nq, c, e, r`:
`join(inputs.*, ',')` on GitHub `def,dflt,true,false,1.5,1.50,green,rdef`
(https://github.com/sankalphs/lci-difftest/actions/runs/49223219800, fixture `sy-disp`, `gh workflow run d.yml
--ref fx/sy-disp -f case=def`), lci (`lci run --json --no-cache --event workflow_dispatch --workflow d.yml --inputs
'{"case":"def"}'`) `true,false,green,def,,1.5,1.50,rdef,dflt` (b, bq, c, case, e, n, nq, r, s). ADR 0117 gives
declaration order for composite action `inputs.*` only. `toJSON(inputs)` / `toJSON(github.event.inputs)` key order
differs in the same way.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
