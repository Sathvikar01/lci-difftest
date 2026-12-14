Checked on main 6a2dd183: `job.*` lists its values sorted by key in lci; GitHub uses the runner order.
`toJSON(toJSON(job.*))` in a job without services/container: GitHub `[check_run_id, workflow_ref, workflow_sha,
workflow_repository, workflow_file_path, status]`, lci `[check_run_id, status, workflow_file_path, workflow_ref,
workflow_repository, workflow_sha]` (old fixture xz-sites2 `sites.yml` job `nd` marker `N037`, copy
`su-r-xz-sites2`, https://github.com/sankalphs/lci-difftest/actions/runs/49210491186 and the other runs of that
push). ADR 0117 lists the order of `env.*`, `matrix.*`, `inputs.*`, `steps.*`, `needs.*` only.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
