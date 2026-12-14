# rj-min-logtail

1. `lci run --parallel 1 --json`: exit 1, `failures[0].hint` is `lci logs t.yml/many --step 1 --run <id>`.
2. Run the hint with `--json`: `result.lines` has 100 entries, `total_lines` 101, `truncated` true.
   Line `1` is missing. docs/agents.md says the hint "prints the whole log".
