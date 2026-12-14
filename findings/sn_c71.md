Checked on main 6a2dd183: (also in the area of #34) a called job under a caller matrix now gets `job-index` 0, `job-total` 1,
`fail-fast` true as on GitHub, but `strategy.max-parallel` is `0`; GitHub gives `1`. A call without a caller matrix
gives `1` on both sides. Fixture `sn-min-callmp2` (caller `cm` with `matrix: {os: [ubuntu-latest,
windows-latest]}` calls `mp-callee.yml`, whose job `plain` has no strategy and prints
`toJSON(strategy['max-parallel'])/job-total/job-index/fail-fast`): GitHub `1/1/0/true`
(https://github.com/sankalphs/lci-difftest/actions/runs/49202674357/job/151363639578 and
/job/151363639489), lci `0/1/0/true` on Windows and WSL; call `cp` without a matrix `1/1/0/true` on both. Also in
`sn-ctx` (`cl.strategy.max-parallel`, run 49201251914). Cause: `internal/planner/plan.go:686` (6a2dd183)
`out.Strategy = {... "max-parallel": float64(0) ...}`; GitHub's one-job strategy has `max-parallel` 1 (#34 rule).

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
