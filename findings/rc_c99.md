Checked on main 6a2dd183: GitHub's runner now adds a warning annotation for every action that declares
Node 12, 16 or 20: "Node.js 20 is deprecated. The following actions target Node.js 20 but are being forced to run
on Node.js 24: ./.github/actions/n12, ./.github/actions/n16, ./.github/actions/n20, actions/checkout@v4. For
more information see: https://github.blog/changelog/2025-09-19-deprecation-of-node-20-on-github-actions-runners/"
(one annotation per job, both OSes; run https://github.com/sankalphs/lci-difftest/actions/runs/49231580439,
fixture `rc-node`). lci runs these actions on Node 24 as GitHub does (process.versions.node major 24 for node12,
node16, node20, and node20 with `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION: true`) but makes no annotation
(`lci run --json --no-cache`: no warning for the job). The source has no "forced to run on Node.js 24" text.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
