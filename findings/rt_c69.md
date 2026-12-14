Checked on main 6a2dd183: The submodule part of the 2026-12-08 comment still differs (`updateSubmodules` on
main 138b83f2 has no such step either). After an `--isolate` checkout with `submodules: true` or `recursive`,
actions/checkout runs `git submodule foreach [--recursive] git config --local gc.auto 0`, so each submodule clone (also
a nested one with `recursive`) has `gc.auto`; lci's submodule clones have no `gc.auto` (`updateSubmodules`,
`fresh.go:925`, runs sync, update and the insteadOf `foreach` only). The other submodule config keys match
(`url.https://github.com/.insteadof`, `submodule.inner.*`, `core.worktree`, `branch.main.*`). Fixture `rt-co2-iso`
(jobs sub, sub1, sub3, sub0, subsp, subf, subpath, subtwice, subclean, subrev), run
https://github.com/sankalphs/lci-difftest/actions/runs/49275646853 (sub: 151604988430 ubuntu, 151604988657 windows;
markers `a.lib.cfg`, `a.lib_inner.cfg`, `a.shal.cfg`), both OSes.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
