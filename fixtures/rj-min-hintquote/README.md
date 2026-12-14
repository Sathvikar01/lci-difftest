# rj-min-hintquote

1. `lci run --parallel 1 --json` (Windows). Copy `result.failures[0].hint`.
2. Run the hint in Git Bash (works), in PowerShell (`ParserError: The string is missing the terminator: '.`)
   and in cmd (exit 1).

Other hints with unquoted values (any repository):

- `lci plan --event-file "pay dir/x y.json" --json` with a payload that has no event name.
- `lci plan --tag 'a;b' --json` and `lci plan --tag 'x&y' --json` (no such tag).
