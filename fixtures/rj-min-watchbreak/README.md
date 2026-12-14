# rj-min-watchbreak

1. Start `lci watch --max-runs 2 --parallel 1 --poll --json`.
2. After the `watch.run` event of run 1 (`ok: true`), write invalid YAML to `.github/workflows/ci.yml`,
   for example `on: push` / `jobs:` / `  x: [`.
3. Read the last two lines:
   - `watch.run` run 2: `error.code` `config.workflow_invalid`, `error.hint` `""`.
   - Envelope: exit 1, `error.code` `run.job_failed`, `details.run_id` `""`, hint `lci trace --status failure --json`
     (which shows run 1, `ok: true`).
