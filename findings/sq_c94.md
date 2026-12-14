Checked on main 6a2dd183: In a job of a REMOTE called workflow (`uses: owner/repo/.github/workflows/x.yml@ref`),
`job.workflow_ref`, `job.workflow_sha`, `job.workflow_repository` and `job.workflow_file_path` are all `''` in lci (both
OS). `internal/runner/env.go` `jobWorkflow` returns them empty on purpose: "A workflow of another repository (ADR 0093)
leaves the keys empty: no GitHub run shows them." GitHub run 49206173701 (fixture `sq-calls2`, callee
`sankalphs/lci-difftest/.github/workflows/sq-callee.yml`, commit 8fe3fd15) shows them:
- `@fx/sq-wflib`: `job.workflow_ref` = `sankalphs/lci-difftest/.github/workflows/sq-callee.yml@refs/heads/fx/sq-wflib`,
  `workflow_sha` = `8fe3fd15...`, `workflow_repository` = `sankalphs/lci-difftest`, `workflow_file_path` =
  `.github/workflows/sq-callee.yml`.
- `@fxtag-sq-wlw` (lightweight tag): `...@refs/tags/fxtag-sq-wlw`, sha = the commit.
- `@fxtag-sq-wann` (annotated tag): `...@refs/tags/fxtag-sq-wann`, and `workflow_sha` = `55c1d198...`, the TAG OBJECT
  (`git ls-remote`: `55c1d198 refs/tags/fxtag-sq-wann`, `8fe3fd15 refs/tags/fxtag-sq-wann^{}`), not the commit.
- `@8fe3fd15...` (full SHA): `...@8fe3fd15...`, sha = the commit.
- A nested `./.github/workflows/sq-leaf.yml` call inside the remote callee: `workflow_file_path` =
  `.github/workflows/sq-leaf.yml`, `workflow_repository` = `sankalphs/lci-difftest`, `workflow_sha` as above; its
  `workflow_ref` names the leaf file, but the ref part is not stable on GitHub (`@<sha>` in run 49205717914,
  `@refs/tags/fxtag-sq-wlw` for a call made `@fx/sq-wflib` in run 49206173701), so only the other three keys are
  reliable there.
- Owner/repo in other case (`Sankalphs/LCI-Difftest/.github/workflows/sq-callee.yml@fx/sq-wflib`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/49206576501, fixture `sq-wf-ownercase`): GitHub keeps the
  written case: `job.workflow_ref` = `Sankalphs/LCI-Difftest/.github/workflows/sq-callee.yml@refs/heads/fx/sq-wflib`,
  `job.workflow_repository` = `Sankalphs/LCI-Difftest`.
`github.workflow_ref`, `github.workflow_sha`, `GITHUB_WORKFLOW_REF` in the callee name the caller and match.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
