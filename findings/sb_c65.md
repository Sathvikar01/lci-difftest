Checked on main 6a2dd183: `steps.<id>.outputs.*` still lists the `::set-output` outputs in sorted order,
not in write order, both OSes (GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/49136489778,
fixture `sb-min-ord2`). ADR 0117 says the filter gives the outputs "in the order in which the step wrote them";
GITHUB_OUTPUT entries do (`f`: `1,2` on both), command outputs do not:

```yaml
    - id: c
      run: |
        echo "::set-output name=zz::1"
        echo "::set-output name=aa::2"
    - id: x
      run: |
        echo "::set-output name=zz::1"
        echo "aa=2" >> "$GITHUB_OUTPUT"
        echo "::set-output name=mm::3"
    - run: |
        echo 'DIFF::c=${{ join(steps.c.outputs.*, ',') }}'
        echo 'DIFF::x=${{ join(steps.x.outputs.*, ',') }}'
```

GitHub `c=1,2`, `x=1,3,2` (command outputs in write order, then the file entries); lci `c=2,1`, `x=3,1,2`. Likely
cause: `internal/runner/step.go:718` `readFileCommands` adds `out.outputs` (a map) through `sortedKeys`, so
`outputOrder` gets the command outputs sorted. Not a regression: 5b2d0a9 sorted all keys (the #65 case itself).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
