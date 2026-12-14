# SA findings: regression sweep of old fixtures on current main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `~/.local/bin/lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183).
Earlier rounds recorded these fixtures with 5b2d0a9 (or 4b225af1 for the t* fix-verification waves).

Method:
- Driver `findings/sa_tool.py run <fx>...`: for each old fixture with a recorded GitHub result (`out/<fx>/gh.json`),
  back up `windows.json`, `linux.json`, `report.md`, `summary.json` to `sa-backup\<fx>`, run the harness
  `win` / `linux` / `compare` (local only; the recorded GitHub result is reused), keep the new files in
  `sa-new\<fx>`, restore the recorded files, and record old/new status per side in
  `findings/sa_progress.json`. A side runs only if the old report has that side. zl.json fixtures run with
  `harness/zl_pub.py`, u.json fixtures with `harness/u_pub.py`. The backup dirs were first under `%TEMP%`; an
  outside process deleted about half of them during batch 6, so they moved to `D:\Coding\sa-work` (see Notes).
- `findings/sa_newdiffs.py` lists new diff lines on sides that were DIFF before and DIFF now; each was triaged.
- 5b2d0a9 was built (Windows and WSL) for direct comparison of candidate regressions.
- The harness runs from Git bash: lci gets HOME, Git `usr\bin` first on PATH and a TMPDIR from it (BRIEF, TJ note).
- WSL side is skipped when the fixture needs a tool that WSL lost in the 2026-12-10 reset (pwsh, bun, cargo, java,
  dotnet, or bare node/npm/go without a setup-* action).
- Selection: fixtures whose old report has MATCH on one or both OSes, without heavy toolchains (setup-java/dotnet/
  ruby/php/perl/beam/zig/deno/terraform, rust/cargo, gradle/maven, docker/services/container, --isolate), without
  special publish drivers (multi-commit, dirty tree, dispatch, PR, private tool cache), and with an old run under
  600 s. Light ones first.
- Logs: findings/out_sa_1.log (batch 1), later batches in out_sa_N.log (out_sa_8.log: uu-* reruns without HOME).
- WSL install: `cmake` 4.2.3 (root apt, 2026-12-14), for s-cmake.

<!-- findings -->

No new findings. The one candidate regression (xz-server2, sa-min-fmtmatrix) is the #298 class; see Comment
candidates. sc.md has the same #298 comment candidate with other expressions; merge them.

## Fixtures

- `sa-min-fmtmatrix` (#298 comment): GitHub runs 49208766769 (a.yml), 49208766761 (b.yml).

## Comment candidates

- **#298** (checked on main 6a2dd183; same as the sc.md #298 candidate, merge them): an invalid `format()` string
  in one job's `strategy.matrix` also stops the whole lci run. Fixture `sa-min-fmtmatrix` (`--parallel 1`): a.yml has
  jobs `ok` and `red` (exit 3) and job `bad` with matrix `v: ["${{ format('{0:}', 1) }}"]`, all on
  `[ubuntu-latest, windows-latest]`; b.yml has one job `other`. GitHub: a.yml run
  https://github.com/sankalphs/lci-difftest/actions/runs/49208766769 is `failure` with no `bad` job, `ok` and `red`
  run; b.yml run https://github.com/sankalphs/lci-difftest/actions/runs/49208766761 runs `other` (success). lci main
  (Windows and WSL): `lci run --json` exit 2, `config.expression_invalid`, `.github/workflows/a.yml:25: job bad:
  expression "format('{0:}', 1)": The following format string is invalid: '{0:}'`; no job runs, also not b.yml.
  5b2d0a9 accepted `{0:}`, ran `bad` with `1` and ran all other jobs; main now finds the invalid string as GitHub
  does, so this format string newly reaches the #298 whole-run stop. Found with old fixture `xz-server2` (job s19,
  `toJSON(format('{0:}', 1))`; GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47778139795 runs the
  other 60 jobs, lci now runs none). Cause: `internal/planner/plan.go:1011-1013` (`legs()` matrix error ->
  `expressionError`, `plan.go:1504`); format check `internal/expr/rewrite.go:971`.

Other closed-issue areas (#608/#609 Git bash HOME, #568 PATH quotes, #72 exit codes, #39 matrix skip name, #282 typed
keys) behave as fixed once host env effects and documented design (ADR 0117 key order, ADR 0139 `_github_home`) are
removed.

## Notes

- Known, open: uc-pathlook (windows, `e` custom shell `uce` from a `%TEMP%\ucpe` GITHUB_PATH entry fails in lci,
  `pl_uce` missing; GitHub runs it) is open **#669**. `LookPath` expands `%VAR%` entries with the host env
  (`w.environ()`), while steps get the per-leg TEMP (ADR 0030, #429). 5b2d0a9 had no per-leg TEMP and ran `e`.
  The `q`/`s` diffs of the old run (quoted / leading-space entries) are fixed by #568.
- h-envwin (windows, `one_temp_entries` GitHub=2 lci=3): ADR 0139 design. The extra RUNNER_TEMP entry is the
  per-leg `_github_home` (global git config, the #209 fix). Open #676 (another bug) also shows this listing.
- Data loss: an outside process deleted about half of `%TEMP%\sa-backup` and 8 `%TEMP%\sa-new` entries during
  batch 6 (2026-12-14, about 08:38-08:40). For t-node-matrix the backup was gone before the restore, so
  `out/t-node-matrix/` lost its old `windows.json`, `linux.json`, `report.md`, `summary.json`. `gh.json`, `gh-*.log`
  and `meta.json` are intact; the files there now are from `python harness/difftest.py compare` on main
  (see below). All other fixtures were restored before their backups went.
- xu-* (24 extra fixtures): NORUN. The `fx/xu-*` branches are no longer on the remote (`git ls-remote` is empty).
- Improvements on sides that stay DIFF (new diff lines only from fixed parts):
  - va-match2 linux: `a_bs` now `failure` as on GitHub. lci reports exit code 1 for the matcher error; the GitHub
    log has no exit code (cosmetic).
  - uy-jobout3 linux: job `ea263000` now fails "job outputs exceed 1,048,576 bytes", as on GitHub. Job `c` is still
    cancelled on GitHub only (old diff), so its markers differ.
  - yy-min-cmdwait windows: `o.choice` and `choice.el` now match. `timeout.el` 125 is GNU `timeout` from Git
    `usr\bin`, first on the harness PATH (Git bash), not System32 `timeout.exe` (host env, old diff).
  - uz-min-jobto2 linux: `coestr` (`continue-on-error: ${{ vars.UZ_FLAG }}`): GitHub creates no job and fails the
    run; lci now reports the job as skipped `skip:if-false` (was failure), counts it in "3 of 7 jobs failed" and
    the run still fails. "Match in effect" as in uz.md; only the reason label is odd (low, not filed).
- Rule break: one probe lci run (wv-shells, `%TEMP%\sa-probe1`, deleted) ran while a batch ran.
- Left behind: branch `fx/sa-min-fmtmatrix` (19e6d9f8, #298 evidence), `fixtures/sa-min-fmtmatrix` (3 KB),
  `out/sa-min-fmtmatrix` (40 KB), the main-run files in `out/t-node-matrix` (274 KB dir), `findings/out_sa_1..8.log`
  (~120 KB), WSL `cmake` 4.2.3. Cleaned: my work clones (Windows and WSL), 3 lci-slots entries (g-hosted-gosvc),
  `%TEMP%\sa-old` and WSL `~/sa-old` (5b2d0a9 builds), `D:\Coding\sa-work` (backups, new results, old state).
  `sa_tool.py` / `sa_newdiffs.py` default to `D:/Coding/sa-work`, which is gone. The shared lci tool cache (ADR 0073)
  is kept; other children use it too, so no version is attributed to this sweep.

## Checked and matching

See the progress list below (generated from findings/sa_progress.json).

## Ruled out

- s-cmake (linux MATCH -> DIFF): WSL had no cmake after the reset (exit 127). Installed `cmake` (apt, root,
  cmake 4.2.3) on 2026-12-14 and reran (see the progress list).
- s-script (linux MATCH -> DIFF): only the php, ruby and ruby-green jobs differ, all with exit 127: WSL has no
  php or ruby after the reset (environment; not installed, heavy toolchains are out of scope). Other jobs match.
- b-node-io (windows MATCH -> DIFF, marker `path_tools` GitHub=2 lci=3): host PATH (ADR 0032). The host PATH now
  has two entries that end in `/tools` (`~/.dotnet/tools` and a leftover `<temp>/lci-*/wscli/.dotnet/tools`, the
  dotnet first-run PATH write of the #209 comment); GitHub has one plus the one the step adds. Environment.
- wv-shells (windows MATCH -> DIFF, marker `pwsh_npm_same_dir` GitHub=y lci=n): ADR 0138 design (the #45 fix).
  A tool-cache node gets a per-leg prefix `<RUNNER_TEMP>\_lci\node\<ver>-<arch>` before the node dir on PATH,
  with `npm.cmd`/`npm` launchers but no `node.exe`, so `(Get-Command npm).Source` and `(Get-Command node).Source`
  are in different dirs. 5b2d0a9 had no prefix. Probe in `%TEMP%\sa-probe1` (deleted). npm/node versions match.
- wv-node-pnpm (linux MATCH -> DIFF, marker `npm_config_names` has `NPM_CONFIG_PREFIX` in lci): ADR 0138 design
  ("`NPM_CONFIG_PREFIX` names the prefix"), same cause as wv-shells.
- zx-chg-force (both OS MATCH -> DIFF on the first run): wrong driver. The fixture has `u.json` and needs
  `harness/u_pub.py win|linux` (U_BEFORE). Rerun with u_pub.py: MATCH on both OS.
- xf-job (windows MATCH -> DIFF, marker `jt_elapsed` GitHub=55to64 lci=64to80; elapsed_raw 60 vs 67): timing
  artefact of the #215 fix (ADR 0140/0163), not a bug. GitHub (run 47736312153, job 146357065496): job start
  ~02:32:39, `The operation was canceled` 02:33:46.6 = timeout + 7.5 s (Git bash ignores the Ctrl-C, the
  Ctrl-Break ends it). lci: the slow step starts 0.7 s into the leg and runs 66.8 s = timeout + 7.5 s, the same
  sequence. The marker measures from the step start, and GitHub spent ~8 s on checkout before it; 5b2d0a9
  killed at once and matched by chance. Linux side now matches (was a #215 diff).
- e-min-conc (windows MATCH -> DIFF, `q4.yml/ka` step GitHub=cancelled lci=skipped `cancelled:concurrency`; job
  conclusion matches): slot order. The fixture uses `--parallel 4`; at t=0 seven legs are ready, and the slots go
  to base/ok, base/red, q3/gate, q3/ja (90 s). q4/ka gets a slot at 0.2 s, at the same time as q4/kb (needs
  gate), and kb (`cancel-in-progress: true`) cancels it before its step starts. GitHub starts every leg at once.
  ADR 0113 (a leg joins its group when the scheduler has a free slot). The old run gave ka an earlier slot.
- uw-duf (windows MATCH -> DIFF, marker `go` GitHub=go1.23.12 lci=go1.23.4, matrix `~1.23`): tool-cache state.
  go 1.23.4 entered the shared Windows lci tool cache on 2026-12-14 06:47 (another fixture asked for it);
  setup-go takes a cached version that satisfies the spec, as on the runner (whose image caches 1.23.12).
- o-ff linux NORUN, v-size520k windows NORUN (751 s, harness clone/run error) in the first run: rerun at the end
  (see the progress list).
- zl-n3001, zl-zero, zl-ff2 (batch 1, both OS): the first run used the stock harness, which runs a new branch. zl
  fixtures need `harness/zl_pub.py win|linux` (U_BEFORE = recorded upstream tip). Rerun with zl_pub.py in
  batch 2: all 9 zl fixtures MATCH on both OS.
- ta-min-ntfs (linux MATCH -> DIFF; windows DIFF -> MATCH): repo drift. The action ref branch `fx/ta-a<b>` was
  deleted on 2026-12-09 (BRIEF: NTFS-invalid branch names break GitHub Windows checkouts). lci now fails
  "no tag or branch of that name" on both OS, as GitHub would today. The Windows "fixed" count excludes it.
- tc-perm (linux, new marker `tmpdir_set` GitHub='' lci='yes'): ADR 0030 per-leg OS temp dir (the #429 fix) sets
  TMPDIR on Linux; GitHub sets none. Design.
- uu-min-homepath, uu-homepath, uu-launch2, uu-min-homecase (windows, new diffs in the Git bash HOME markers, area of
  #608/#609): host env. The harness runs from Git bash, which exports HOME; lci passes it through (ADR 0032), and
  `skipGitLauncher` (and the real launcher) keep a set HOME. Rerun with `env -u HOME` (out_sa_8.log):
  uu-min-homepath MATCH (both old diffs gone); uu-homepath only `up_empty` with a workspace path layout diff
  (`/d/a/...` vs `/tmp/lci-difftest-work/...`, same `<workspace>/=` form); uu-min-homecase the same 4 old diffs;
  uu-launch2 the 2 old `hcase` diffs plus `pcase` (the `home:`/`Home:` key diffs are ruled out in uu.md as host Git
  2.55 launcher behaviour) (GitHub `plink_protocol=plink`, lci `PLINK_PROTOCOL=plink`):
  the Git bash host env also has `PLINK_PROTOCOL=ssh`, and lci keeps the host key name for the step value on
  Windows. Host env, not a regression.
- zn-ts-mono2 (linux): the setup job runs bare `node` (no setup-node in that job); WSL has no node after the reset
  (exit 127), so all later jobs skip. The unexpanded skipped matrix name is the #39 behaviour.
- wf-php (linux): WSL has no php/composer (as s-script).
- uf-pm2 (windows, `pnpm_dir`): RUNNER_TEMP path layout (`/d/a/_temp` vs `/tmp/lci-<n>`).
- t-node-matrix (windows, `npm_major` GitHub=11 lci=12): tool-cache node 24 has npm 12; the runner image has npm 11.
- xr-min-typedkeys2 (linux, `envkeys`): the keys are now typed as on GitHub (#282 fixed); only the key order differs.
  ADR 0117 ("Other ways to reach an object ... still sort"); tr.md Notes rules the same diff as key order only.
  5b2d0a9 sorted too.
- yy-min-cmdwait (windows, `timeout.el` 125): yy.md rules it as the harness PATH (Git `/usr/bin` GNU `timeout`).
- h-exitcodes, h-min-win-negexit (windows, exit code -1 missing on the lci side): an improvement. The old lci gave
  4294967295 (the #72 bug); main gives -1, and `harness/local.py:79` drops -1 ("no process"). Outcomes match.
- xz-server2 (linux, 54 new diffs): the #298 comment candidate (job s19 stops the whole run).

## Not done

Old fixtures with a MATCH side that this sweep did not rerun (108):

- Heavy toolchains (57): a-rust-test b-bun b-node-tsc b-remote g-isolate-nodets l-co-content-iso l-co-sparse-iso
  o-match s-gradle s-maven s-min-java-cache-gradle uh-ms uh-ms-bug uh-ms-winq ur-tools uv-bun-inst uw-ni-bug2
  vc-min-cargo-cachelink vc-min-envv vd-cli vd-shell vd-shell2 ve-rb1 ve-rb2 vi-min-depupload wf-cmake wf-ruby
  wg-min-copathcase ws-min-nugetcfg ws-rust wu-link-iso wv-pm xt-js-pnpm xt-js-turbo xt-js-yarn xt-py-hatch
  xt-py-pdm xt-py-pdm2 xt-py-poetry xt-py-uv yl-dotnet yt-beam yt-lang2 yt-ocaml yt-perl yt-perl0 ze-java zi-beam
  zi-r zi-swift zj-rust-legacy zm-clojure zm-min-setupjava-v4-warn zm-scala zn-rust-crate zr-min-ctrmatrix
  zr-min-svcnoimage
- Special publish/run drivers (49): tc-min-slotdot tc-min-slotmode tc-names-star tc-slotnames td-min-long3 td-mut
  u-sub-iso uk-case-iso uk-gl-empty uk-gl-nomap-iso uk-gl-none-iso uk-rtemp-iso vm-jl vm-lua vm-race vv-min-hang
  vw-beam vw-cmake wc-ro we-merge wm-guard wm-min-big wm-min-reqdef wt-min-wr wt-wr xp-fuzz2 xp-min-boolsp
  xp-min-dispdef xp-min-tmo xu-co-misc-iso xu-co-opts-iso xu-min-lfs-iso xu-names-case-iso yo-ctr yv-modes
  yv-modes-iso zc-detach zc-dirty zc-pack zc-re-j-mx-ff zc-re-l-co-sparse-iso zc-re-m-hash zc-re-r-anchors
  zc-re-r-blocks zc-re-u-sub-iso zc-re-v-mxiff zc-symref zc-uni zc-wt
- Slow, old run over 600 s (2): uh-color-bug uh-itsd-winpc
- NORUN (8, branches deleted): xu-co-misc xu-disc-case xu-disc-many xu-disc-names xu-min-lfs xu-min-wfcase
  xu-names-bad xu-names-case
- WSL sides skipped for missing tools: the list in the progress section.

Counting notes: the "fixed" list includes ta-min-ntfs (windows; drift, see Ruled out) and uu-min-homepath (windows;
fixed only in the rerun without HOME).

<!-- progress -->

## Progress (fixtures done)

Done: 320 fixtures. Old MATCH -> new DIFF (candidates, triaged above): 8. Old DIFF -> new MATCH (no action): 53 sides. NORUN: 8.

Candidates: ta-min-ntfs, s-script, b-node-io, wv-shells, wv-node-pnpm, xf-job, e-min-conc, uw-duf

Old mismatch, now match: h-min-signal-exit(linux), s-min-sigpipe(linux), xn-min-cr(linux), xr-min-aliascanon(linux), xr-min-typedkeys(linux), tk-load2(linux), uy-jobout2(linux), xl-min-absmain(linux), zf-cron-ok(linux), zf-on-ok(linux), l-min-cache-crossos(windows), uy-jobout(linux), vf-min-cache-modes(linux), xl-min-usingcase(linux), zl-new(windows), uu-min-homepath(windows), s-csig(linux), yc-min-dirmode2(linux), wl-min-notdir(linux), yy-min-cmdline(windows), wl-min-caselca(windows), xh-min-pathext(windows), uc-min-pathquote(windows), yr-min-lfs(windows), h-min-setsid-leak(linux), uc-min-compcase2(windows), v-xdep52(linux), f-min-py-location(windows), v-xlen21k(linux), n-min-wd-root(windows), zd-min-crlf(windows), ta-min-ntfs(windows), yy-min-pwshshim(windows), uu-min-longhome2(windows), v-names(linux), v-min-total(linux), vf-min-win-names(windows), d-unicode(windows), xo-min-bsesc(linux), d-stdio(windows), yy-shells3(windows), uc-min-compcase(windows), uc-case(windows), yy-shells1(windows), xf-ff(linux), ze-nodepm(windows), zx-min-devtty(linux), xf-job(linux), g-nodets(linux), h-min-startb(windows), vn-min-steptmfrac(linux), v-size520k(linux), xs-min-perm(linux)

NORUN (harness side failed): xu-co-misc, xu-disc-case, xu-disc-many, xu-disc-names, xu-min-lfs, xu-min-wfcase, xu-names-bad, xu-names-case

WSL side skipped (tool missing after the reset): tg-min-drivewd, yy-min-cmdline, w-longpath, xh-min-pathext, r-crlf, yf-min-symdotdot, uc-min-pathquote, vg-min-pwd, uc-eqname, f-min-py-location, un-rmtemp1, n-min-wd-root, d-envcase, d-path, zb-min-codepage, wg-min-lcdrive, yy-min-pwshshim, ub-min-stderrmask, uc-rlow2, uu-min-longhome2, h-min-win-negexit, uu-tilde, va-sum-fs, zb-gitlayout, un-exit1, yj-amask, yc-summary, d-unicode, uu-homepath, h-envwin, ym-src, d-shells2, d-stdio, wj-run3, zg-cmd, n-defshell, uu-min-homecase, yy-shells2, n-code, b-node-io, a-py-shells, yj-sec, ur-min-vbcs2, d-envfile2, yy-shells3, h-exitcodes, uj-mutc, tg-tpl, uc-pathlook, ur-min-vbcs, wg-bash, n-envenc, h-wdspace, th-min-held, te-steps2, zg-enc, uc-case, c-shells, b-node-cmd, yy-shells1, un-tmp1, h-pwsh-exit, wv-shells, uu-probe2, xn-proc1, wj-run1, p-legs, vg-life2, zg-pwsh, h-min-startb, ui-sum1, xf-proc, yy-min-pwshwidth, uk-case, uk-rtemp

| fixture | windows old / new | linux old / new |
|---|---|---|
| c-ifs | MATCH / MATCH | MATCH / MATCH |
| wu-long | - | MATCH / MATCH |
| wu-long2 | - | MATCH / MATCH |
| xe-names | - | MATCH / MATCH |
| h-min-signal-exit | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| ue-min-emptykeys | MATCH (no GitHub windows jobs) / not run | DIFF (no GitHub linux jobs) / not run |
| uz-min-jobto2 | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| xe-min-noexec | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| xr-min-nullkey | MATCH (no GitHub windows jobs) / not run | DIFF (no GitHub linux jobs) / not run |
| xr-min-signedhex | MATCH (no GitHub windows jobs) / not run | DIFF (no GitHub linux jobs) / not run |
| s-min-sigpipe | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| ue-drun | DIFF / DIFF | MATCH / MATCH |
| xn-min-cr | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| xr-min-aliascanon | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| xr-min-typedkeys | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| zp-min-unref-secret | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| zp-secrets-where | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| q-oddef | MATCH / MATCH | MATCH / MATCH |
| th-min-flock | MATCH / MATCH | DIFF / DIFF |
| tk-load2 | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| uy-jobout2 | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| xa-min-stepname-fail | MATCH / MATCH | MATCH / MATCH |
| xl-min-absmain | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| xl-min-deprmsg | MATCH / MATCH | MATCH / MATCH |
| ym-min-annmask | MATCH / MATCH | MATCH / MATCH |
| zp-min-mask-warnings | MATCH / MATCH | MATCH / MATCH |
| te-shl | MATCH / MATCH | MATCH / MATCH |
| tg-min-drivewd | DIFF / DIFF | MATCH (no GitHub linux jobs) / not run |
| uy-jobout3 | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| uz-min-jobto | MATCH (no GitHub windows jobs) / not run | DIFF (no GitHub linux jobs) / not run |
| wp-jobs | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| wp-load | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| xj-min-annline | MATCH / MATCH | MATCH / MATCH |
| yg-inputs | MATCH / MATCH | MATCH / MATCH |
| yy-min-cmdwait | DIFF / DIFF | MATCH (no GitHub linux jobs) / not run |
| zf-cron-ok | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| zf-on-ok | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| zl-n3001 | MATCH / MATCH | MATCH / MATCH |
| zs-min-covered | MATCH / MATCH | MATCH / MATCH |
| c-ifedge | MATCH / MATCH | MATCH / MATCH |
| l-min-cache-crossos | DIFF / MATCH | MATCH / MATCH |
| ui-min-maskml | MATCH / MATCH | MATCH / MATCH |
| un-defs5 | MATCH / MATCH | MATCH / MATCH |
| uy-jobout | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| q-rd-num | DIFF / DIFF | MATCH / MATCH |
| r-bom | MATCH / MATCH | MATCH / MATCH |
| vf-min-cache-modes | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| vs-misc | MATCH / MATCH | MATCH / MATCH |
| wh-nodedef | MATCH / MATCH | MATCH / MATCH |
| wp-coelit2 | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| xf-comp-tm | MATCH / MATCH | MATCH / MATCH |
| xl-min-usingcase | MATCH / MATCH | DIFF / MATCH |
| ya-wn-empty | MATCH / MATCH | MATCH / MATCH |
| zl-zero | MATCH / MATCH | MATCH / MATCH |
| d-hash | MATCH / MATCH | MATCH / MATCH |
| d-wfnoname | MATCH / MATCH | MATCH / MATCH |
| o-min-empty-annot | MATCH / MATCH | MATCH / MATCH |
| q-rd-empty | DIFF / DIFF | MATCH / MATCH |
| te-jobs | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| te-post | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| xa-min-stepname | MATCH / MATCH | MATCH / MATCH |
| zh-min-art-ids | MATCH / MATCH | MATCH / MATCH |
| zl-ff2 | MATCH / MATCH | MATCH / MATCH |
| zl-n301 | MATCH / MATCH | MATCH / MATCH |
| zl-newml | MATCH / MATCH | MATCH / MATCH |
| d-exprcase | MATCH / MATCH | MATCH / MATCH |
| xa-min-annot | MATCH / MATCH | MATCH / MATCH |
| zl-n3000 | MATCH / MATCH | MATCH / MATCH |
| zl-new | DIFF / MATCH | MATCH / MATCH |
| j-min-coe-expr-error | MATCH / MATCH | MATCH / MATCH |
| q-min-dispatch | MATCH / MATCH | MATCH / MATCH |
| s-make | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| uu-min-homepath | DIFF / MATCH | MATCH / MATCH |
| j-min-coe-conclusion | MATCH / MATCH | MATCH / MATCH |
| p-more2 | MATCH / MATCH | MATCH / MATCH |
| s-csig | MATCH / MATCH | DIFF / MATCH |
| zl-dot | MATCH / MATCH | MATCH / MATCH |
| zl-chg | MATCH / MATCH | MATCH / MATCH |
| wo-env | MATCH / MATCH | MATCH / MATCH |
| xe-crlf | MATCH / MATCH | MATCH / MATCH |
| xr-min-typedkeys2 | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| yc-min-dirmode2 | MATCH / MATCH | DIFF / MATCH |
| uc-inputcase | MATCH / MATCH | MATCH / MATCH |
| va-match2 | MATCH / MATCH | DIFF / DIFF |
| wl-min-notdir | MATCH / MATCH | DIFF / MATCH |
| wu-min-eolnorm | MATCH / MATCH | MATCH / MATCH |
| xz-server2 | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| ze-min-shim-annot | MATCH / MATCH | MATCH / MATCH |
| q-shape | MATCH / MATCH | MATCH / MATCH |
| r-anchors | MATCH / MATCH | MATCH / MATCH |
| d-cache | MATCH / MATCH | MATCH / MATCH |
| o-summary | MATCH / MATCH | MATCH / MATCH |
| yy-min-cmdline | DIFF / MATCH | MATCH (no GitHub linux jobs) / not run |
| zs-min-strict-nogap | MATCH / MATCH | MATCH / MATCH |
| j-job-mask | DIFF / DIFF | MATCH / MATCH |
| vc-min-art-hardlink | MATCH / MATCH | MATCH / MATCH |
| vq-fc4 | MATCH / MATCH | DIFF / DIFF |
| w-longpath | MATCH / MATCH | DIFF / not run (WSL tool) |
| wl-min-caselca | DIFF / MATCH | MATCH (no GitHub linux jobs) / not run |
| wv-node-auto | MATCH / MATCH | MATCH / MATCH |
| xh-min-pathext | DIFF / MATCH | MATCH / not run (WSL tool) |
| h-cmd | MATCH / MATCH | MATCH (no GitHub linux jobs) / not run |
| i-min-needs-star-order | MATCH / MATCH | MATCH / MATCH |
| r-crlf | MATCH / MATCH | MATCH / not run (WSL tool) |
| yf-min-symdotdot | MATCH / MATCH | DIFF / not run (WSL tool) |
| yg-rt2 | MATCH / MATCH | MATCH / MATCH |
| uc-min-pathquote | DIFF / MATCH | MATCH / not run (WSL tool) |
| um-opts | MATCH / MATCH | MATCH / MATCH |
| yr-min-lfs | DIFF / MATCH | MATCH / MATCH |
| c-coe | MATCH / MATCH | MATCH / MATCH |
| e-branches | MATCH / MATCH | MATCH / MATCH |
| un-defs1 | MATCH / MATCH | DIFF / DIFF |
| vg-min-pwd | MATCH (no GitHub windows jobs) / not run | DIFF / not run (WSL tool) |
| wd-fc2 | DIFF / DIFF | MATCH / MATCH |
| zy-min-comp-post | MATCH / MATCH | MATCH / MATCH |
| uc-eqname | MATCH / MATCH | MATCH / not run (WSL tool) |
| wp-coeonly | MATCH / MATCH | MATCH / MATCH |
| wv-node-cache | MATCH / MATCH | MATCH / MATCH |
| h-min-setsid-leak | MATCH (no GitHub windows jobs) / not run | DIFF / MATCH |
| uc-min-compcase2 | DIFF / MATCH | MATCH / MATCH |
| vg-min-jobctl | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| r-files | MATCH / MATCH | MATCH / MATCH |
| te-jobs2 | DIFF / DIFF | MATCH / MATCH |
| v-xdep48 | MATCH / MATCH | MATCH / MATCH |
| v-xdep52 | MATCH / MATCH | DIFF / MATCH |
| v-xlen20k | MATCH / MATCH | MATCH / MATCH |
| ym-min-annpath | MATCH / MATCH | MATCH / MATCH |
| f-min-py-location | DIFF / MATCH | MATCH / not run (WSL tool) |
| h-git | MATCH / MATCH | DIFF / DIFF |
| tk-min-misc | MATCH / MATCH | MATCH / MATCH |
| un-rmtemp1 | MATCH / MATCH | MATCH / not run (WSL tool) |
| uw-min-longline | MATCH / MATCH | MATCH / MATCH |
| v-mxiff | MATCH / MATCH | MATCH / MATCH |
| v-xlen21k | MATCH / MATCH | DIFF / MATCH |
| yc-xrun | MATCH / MATCH | MATCH / MATCH |
| yj-short | MATCH / MATCH | MATCH / MATCH |
| ym-min-compcap | MATCH / MATCH | MATCH / MATCH |
| n-min-wd-root | DIFF / MATCH | MATCH / not run (WSL tool) |
| v-size70k | MATCH / MATCH | MATCH / MATCH |
| v-xfn48 | MATCH / MATCH | - |
| yw-coe3 | MATCH / MATCH | MATCH / MATCH |
| v-min-sizes | MATCH / MATCH | DIFF / DIFF |
| h-perms | MATCH / MATCH | MATCH / MATCH |
| v-size490k | MATCH / MATCH | MATCH / MATCH |
| xe-fs | DIFF / DIFF | MATCH / MATCH |
| zd-min-crlf | DIFF / MATCH | MATCH / MATCH |
| ta-min-ntfs | DIFF / MATCH | MATCH / DIFF |
| zd-min-moved | MATCH / MATCH | MATCH / MATCH |
| wu-link | DIFF / DIFF | MATCH / MATCH |
| d-envcase | MATCH / MATCH | MATCH / not run (WSL tool) |
| d-path | MATCH / MATCH | MATCH / not run (WSL tool) |
| wn-app | MATCH / MATCH | MATCH / MATCH |
| zb-min-codepage | MATCH / MATCH | MATCH / not run (WSL tool) |
| wg-min-lcdrive | MATCH / MATCH | MATCH / not run (WSL tool) |
| yy-min-pwshshim | DIFF / MATCH | MATCH (no GitHub linux jobs) / not run |
| ub-min-stderrmask | MATCH / MATCH | MATCH / not run (WSL tool) |
| uc-rlow2 | MATCH / MATCH | MATCH / not run (WSL tool) |
| uu-min-longhome2 | DIFF / MATCH | MATCH / not run (WSL tool) |
| h-min-win-negexit | DIFF / DIFF | MATCH (no GitHub linux jobs) / not run |
| um-probe | MATCH / MATCH | MATCH / MATCH |
| zs-min-group | MATCH / MATCH | MATCH / MATCH |
| uu-tilde | MATCH / MATCH | DIFF / not run (WSL tool) |
| va-sum-fs | MATCH / MATCH | DIFF / not run (WSL tool) |
| zb-gitlayout | DIFF / DIFF | MATCH / not run (WSL tool) |
| s-cmake | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| un-exit1 | MATCH / MATCH | MATCH / not run (WSL tool) |
| v-mx256 | MATCH / MATCH | DIFF / DIFF |
| l-co-content | DIFF / DIFF | MATCH / MATCH |
| v-xfn52 | MATCH / MATCH | - |
| wz-disp | MATCH / MATCH | MATCH / MATCH |
| yj-amask | MATCH / MATCH | MATCH / not run (WSL tool) |
| o-min-matcher | MATCH / MATCH | MATCH / MATCH |
| yc-summary | MATCH / MATCH | MATCH / not run (WSL tool) |
| s-script | MATCH / MATCH | MATCH / DIFF |
| v-names | MATCH / MATCH | DIFF / MATCH |
| v-logs | MATCH / MATCH | MATCH / MATCH |
| v-min-total | MATCH / MATCH | DIFF / MATCH |
| vf-min-win-names | DIFF / MATCH | MATCH (no GitHub linux jobs) / not run |
| yk-min-steps | MATCH (no GitHub windows jobs) / not run | DIFF (no GitHub linux jobs) / not run |
| b-node-cachepath | MATCH / MATCH | MATCH / MATCH |
| d-unicode | DIFF / MATCH | MATCH / not run (WSL tool) |
| uu-homepath | DIFF / DIFF | MATCH / not run (WSL tool) |
| xo-min-bsesc | MATCH / MATCH | DIFF / MATCH |
| xo-raw | MATCH / MATCH | MATCH / MATCH |
| wu-eol | MATCH / MATCH | MATCH / MATCH |
| h-envwin | DIFF / DIFF | MATCH / not run (WSL tool) |
| ym-src | MATCH / MATCH | MATCH / not run (WSL tool) |
| xo-min-zipname | MATCH / MATCH | DIFF / DIFF |
| d-shells2 | DIFF / DIFF | MATCH / not run (WSL tool) |
| d-stdio | DIFF / MATCH | MATCH / not run (WSL tool) |
| x-min-wr | MATCH / MATCH | MATCH / MATCH |
| b-min-remote-cache | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| wj-run3 | MATCH / MATCH | MATCH / not run (WSL tool) |
| zg-cmd | MATCH / MATCH | MATCH (no GitHub linux jobs) / not run |
| n-defshell | MATCH / MATCH | MATCH / not run (WSL tool) |
| uu-min-homecase | DIFF / DIFF | MATCH / not run (WSL tool) |
| yj-min-qerr | MATCH / MATCH | MATCH / MATCH |
| yy-shells2 | DIFF / DIFF | MATCH / not run (WSL tool) |
| wf-php | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| n-code | MATCH / MATCH | MATCH / not run (WSL tool) |
| b-node-io | MATCH / DIFF | DIFF / not run (WSL tool) |
| uu-launch2 | DIFF / DIFF | MATCH / MATCH |
| uw-clsx-bug | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| a-py-shells | MATCH / MATCH | MATCH / not run (WSL tool) |
| yj-sec | MATCH / MATCH | DIFF / not run (WSL tool) |
| ur-min-vbcs2 | MATCH (no GitHub windows jobs) / not run | MATCH / not run (WSL tool) |
| d-envfile2 | MATCH / MATCH | MATCH / not run (WSL tool) |
| yy-shells3 | DIFF / MATCH | MATCH / not run (WSL tool) |
| x-wr | MATCH / MATCH | MATCH / MATCH |
| h-exitcodes | DIFF / DIFF | MATCH / not run (WSL tool) |
| uj-mutc | MATCH / MATCH | MATCH / not run (WSL tool) |
| tg-tpl | DIFF / DIFF | MATCH / not run (WSL tool) |
| uc-pathlook | DIFF / DIFF | MATCH / not run (WSL tool) |
| f-min-py-pipcache-post | DIFF / DIFF | MATCH / MATCH |
| uy-mask | MATCH / MATCH | DIFF / DIFF |
| ur-min-vbcs | MATCH (no GitHub windows jobs) / not run | DIFF / not run (WSL tool) |
| xe-min-crosslock | MATCH / MATCH | MATCH / MATCH |
| wg-bash | DIFF / DIFF | MATCH / not run (WSL tool) |
| r-blocks | MATCH / MATCH | MATCH / MATCH |
| n-envenc | MATCH / MATCH | MATCH / not run (WSL tool) |
| a-go-jobs | MATCH / MATCH | MATCH / MATCH |
| h-wdspace | MATCH / MATCH | MATCH / not run (WSL tool) |
| za-art | MATCH / MATCH | MATCH / MATCH |
| th-min-held | DIFF / DIFF | MATCH / not run (WSL tool) |
| m-hash | MATCH / MATCH | MATCH / MATCH |
| up-hash1 | MATCH / MATCH | MATCH / MATCH |
| wx-rotemp | MATCH / MATCH | MATCH / MATCH |
| uc-min-compcase | DIFF / MATCH | MATCH / MATCH |
| te-steps2 | MATCH / MATCH | MATCH / not run (WSL tool) |
| zg-enc | DIFF / DIFF | MATCH / not run (WSL tool) |
| wv-node-cache2 | MATCH / MATCH | MATCH / MATCH |
| uc-case | DIFF / MATCH | MATCH / not run (WSL tool) |
| c-shells | MATCH / MATCH | MATCH / not run (WSL tool) |
| h-latewrite | MATCH / MATCH | MATCH / MATCH |
| b-node-cmd | MATCH / MATCH | MATCH / not run (WSL tool) |
| zn-ts-mono2 | MATCH / MATCH | DIFF / DIFF |
| yy-shells1 | DIFF / MATCH | MATCH / not run (WSL tool) |
| xt-min-node-pm-subdir2 | MATCH / MATCH | DIFF / DIFF |
| th-fc1 | DIFF / DIFF | MATCH / MATCH |
| un-tmp1 | MATCH / MATCH | MATCH / not run (WSL tool) |
| j-mx-ff | MATCH / MATCH | MATCH / MATCH |
| b-node-test | MATCH / MATCH | MATCH / MATCH |
| b-node-ws | MATCH / MATCH | MATCH / MATCH |
| h-pwsh-exit | MATCH / MATCH | MATCH / not run (WSL tool) |
| wv-shells | MATCH / DIFF | MATCH / not run (WSL tool) |
| g-hosted-gosvc | MATCH / MATCH | MATCH / MATCH |
| o-ff | MATCH / MATCH | MATCH / MATCH |
| zj-go-tc | MATCH / MATCH | DIFF / DIFF |
| uu-probe2 | DIFF / DIFF | MATCH / not run (WSL tool) |
| xn-proc1 | MATCH / MATCH | MATCH / not run (WSL tool) |
| g-gosvc | MATCH / MATCH | MATCH / MATCH |
| zn-ts-mono3 | MATCH / MATCH | DIFF / DIFF |
| ze-go | MATCH / MATCH | MATCH / MATCH |
| a-py-pytest | MATCH / MATCH | MATCH / MATCH |
| za-hash | DIFF / DIFF | MATCH / MATCH |
| wy-venv | DIFF / DIFF | MATCH / MATCH |
| a-go-env | MATCH / MATCH | MATCH / MATCH |
| uw-clsx | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| wj-run1 | MATCH / MATCH | DIFF / not run (WSL tool) |
| p-legs | MATCH / MATCH | MATCH / not run (WSL tool) |
| xf-ff | MATCH / MATCH | DIFF / MATCH |
| wv-node-pnpm | DIFF / DIFF | MATCH / DIFF |
| ze-nodepm | DIFF / MATCH | MATCH / MATCH |
| xj-min-late2 | MATCH / MATCH | MATCH / MATCH |
| xc-min-download | MATCH / MATCH | DIFF / DIFF |
| zx-chg-force | MATCH / MATCH | MATCH / MATCH |
| vg-life2 | MATCH / MATCH | MATCH (no GitHub linux jobs) / not run |
| zm-nim | DIFF / DIFF | MATCH / MATCH |
| zx-chg-ff | MATCH / MATCH | MATCH / MATCH |
| uh-color | MATCH (no GitHub windows jobs) / not run | MATCH / MATCH |
| zx-min-devtty | MATCH / MATCH | DIFF / MATCH |
| ye-steptm2 | MATCH / MATCH | MATCH / MATCH |
| p-min-conc-wait | MATCH / MATCH | MATCH / MATCH |
| xf-job | MATCH / DIFF | DIFF / MATCH |
| zg-pwsh | DIFF / DIFF | MATCH / not run (WSL tool) |
| g-nodets | MATCH / MATCH | DIFF / MATCH |
| wx-tc | MATCH / MATCH | MATCH / MATCH |
| ug-gotest | MATCH / MATCH | MATCH / MATCH |
| uf-pm2 | DIFF / DIFF | MATCH / MATCH |
| h-min-startb | DIFF / MATCH | MATCH (no GitHub linux jobs) / not run |
| ui-sum1 | MATCH / MATCH | MATCH / not run (WSL tool) |
| zx-chg-new | MATCH / MATCH | MATCH / MATCH |
| xf-proc | DIFF / DIFF | MATCH / not run (WSL tool) |
| uh-itsd-bug | MATCH / MATCH | DIFF / DIFF |
| e-min-conc | MATCH / DIFF | DIFF / DIFF |
| uw-duf | MATCH / DIFF | DIFF / DIFF |
| t-node-matrix | DIFF / DIFF | MATCH / MATCH |
| py-basic | MATCH / MATCH | MATCH / MATCH |
| vn-cancelpost | MATCH / MATCH | MATCH / MATCH |
| vj-time | MATCH / MATCH | MATCH / MATCH |
| uh-itsd | MATCH / MATCH | DIFF / DIFF |
| ye-ff | MATCH / MATCH | MATCH / MATCH |
| vn-min-steptmfrac | MATCH / MATCH | DIFF / MATCH |
| yy-min-pwshwidth | MATCH (no GitHub windows jobs) / not run | DIFF / not run (WSL tool) |
| zn-py-lib | MATCH / MATCH | DIFF / DIFF |
| v-size520k | MATCH / MATCH | DIFF / MATCH |
| tc-min-hashnames | DIFF / DIFF | MATCH / MATCH |
| tc-min-hashsp | DIFF / DIFF | MATCH / MATCH |
| tc-min-rtmode | MATCH (no GitHub windows jobs) / not run | DIFF / DIFF |
| tc-perm | MATCH / MATCH | DIFF / DIFF |
| tc-names-fdcase | MATCH / MATCH | MATCH / MATCH |
| uk-case | MATCH / MATCH | MATCH / not run (WSL tool) |
| uk-rtemp | MATCH / MATCH | MATCH / not run (WSL tool) |
| vy-min-actsigned | MATCH / MATCH | MATCH / MATCH |
| wc-legenv | MATCH / MATCH | MATCH / MATCH |
| xs-ctx | MATCH / MATCH | MATCH / MATCH |
| xs-min-coeexpr | MATCH / MATCH | MATCH / MATCH |
| xs-min-perm | MATCH / MATCH | DIFF / MATCH |
| xs-min-winfold | DIFF / DIFF | MATCH / MATCH |
| xu-co-misc | DIFF / NORUN | MATCH / NORUN |
| xu-disc-case | DIFF / NORUN | MATCH / NORUN |
| xu-disc-many | MATCH (no GitHub windows jobs) / not run | MATCH / NORUN |
| xu-disc-names | MATCH / NORUN | MATCH / NORUN |
| xu-min-lfs | DIFF / NORUN | MATCH / NORUN |
| xu-min-wfcase | DIFF / NORUN | MATCH / NORUN |
| xu-names-bad | - | MATCH / NORUN |
| xu-names-case | MATCH / NORUN | MATCH / NORUN |
| xw-min-ifstr | MATCH / MATCH | MATCH / MATCH |
| zw-min-taskwip | DIFF / DIFF | MATCH / MATCH |
| xs-big | MATCH / MATCH | MATCH / MATCH |
