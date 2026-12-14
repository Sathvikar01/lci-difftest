# rj-min-nogit

Commit this folder as a repository. Then run lci with git removed from PATH (lci by absolute path):

- Windows (Git Bash): `PATH=/c/Windows/System32 "$LCI" plan --json`, `... run --parallel 1 --json`, `... status --local --json`
- Linux: `env PATH=/nonexistent "$LCI" plan --json` (bash is gone too, so `run` fails its step)

Expected: `env.tool_missing` (exit 3). Actual: plan/run exit 0 with `sha: ""`; status gives `guard.no_result`
"not a git repository with a commit", hint `git init and commit`.
