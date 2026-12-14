# SA findings: regression sweep of old fixtures on current main

lci: Windows `lci 0.0.0-dev+abdb238b`, WSL `~/.local/bin/lci 0.0.0-dev+6a2dd183` (same tree, main 6a2dd183).
Earlier rounds recorded these fixtures with 5b2d0a9 (or 4b225af1 for the t* fix-verification waves).

Method:
- Driver `findings/sa_tool.py run <fx>...`: for each old fixture with a recorded GitHub result (`out/<fx>/gh.json`),
  back up `windows.json`, `linux.json`, `report.md`, `summary.json` to `%TEMP%\sa-backup\<fx>`, run the harness
  `win` / `linux` / `compare` (local only; the recorded GitHub result is reused), keep the new files in
  `%TEMP%\sa-new\<fx>`, restore the recorded files, and record old/new status per side in
  `findings/sa_progress.json`. A side runs only if the old report has that side.
- WSL side is skipped when the fixture needs a tool that WSL lost in the 2026-12-10 reset (pwsh, bun, cargo, java,
  dotnet, or bare node/npm/go without a setup-* action).
- Selection: fixtures whose old report has MATCH on one or both OSes, without heavy toolchains (setup-java/dotnet/
  ruby/php/perl/beam/zig/deno/terraform, rust/cargo, gradle/maven, docker/services/container, --isolate), without
  special publish drivers (multi-commit, dirty tree, dispatch, PR, private tool cache), and with an old run under
  600 s. Light ones first.
- Logs: findings/out_sa_1.log (batch 1), later batches in out_sa_N.log.

<!-- findings -->

## Fixtures

(minimal fixtures for confirmed findings are listed here)

## Comment candidates

## Notes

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

<!-- progress -->

## Progress (fixtures done)

Done: 228 fixtures. Old MATCH -> new DIFF (candidates, triaged above): 3. Old DIFF -> new MATCH (no action): 41 sides. NORUN: 0.

Candidates: ta-min-ntfs, s-script, b-node-io

Old mismatch, now match: h-min-signal-exit(linux), s-min-sigpipe(linux), xn-min-cr(linux), xr-min-aliascanon(linux), xr-min-typedkeys(linux), tk-load2(linux), uy-jobout2(linux), xl-min-absmain(linux), zf-cron-ok(linux), zf-on-ok(linux), l-min-cache-crossos(windows), uy-jobout(linux), vf-min-cache-modes(linux), xl-min-usingcase(linux), zl-new(windows), s-csig(linux), yc-min-dirmode2(linux), wl-min-notdir(linux), yy-min-cmdline(windows), wl-min-caselca(windows), xh-min-pathext(windows), uc-min-pathquote(windows), yr-min-lfs(windows), h-min-setsid-leak(linux), uc-min-compcase2(windows), v-xdep52(linux), f-min-py-location(windows), v-xlen21k(linux), n-min-wd-root(windows), zd-min-crlf(windows), ta-min-ntfs(windows), yy-min-pwshshim(windows), uu-min-longhome2(windows), v-names(linux), v-min-total(linux), vf-min-win-names(windows), d-unicode(windows), xo-min-bsesc(linux), d-stdio(windows), yy-shells3(windows), uc-min-compcase(windows)

NORUN (harness side failed): none

WSL side skipped (tool missing after the reset): tg-min-drivewd, yy-min-cmdline, w-longpath, xh-min-pathext, r-crlf, yf-min-symdotdot, uc-min-pathquote, vg-min-pwd, uc-eqname, f-min-py-location, un-rmtemp1, n-min-wd-root, d-envcase, d-path, zb-min-codepage, wg-min-lcdrive, yy-min-pwshshim, ub-min-stderrmask, uc-rlow2, uu-min-longhome2, h-min-win-negexit, uu-tilde, va-sum-fs, zb-gitlayout, un-exit1, yj-amask, yc-summary, d-unicode, uu-homepath, h-envwin, ym-src, d-shells2, d-stdio, wj-run3, zg-cmd, n-defshell, uu-min-homecase, yy-shells2, n-code, b-node-io, a-py-shells, yj-sec, ur-min-vbcs2, d-envfile2, yy-shells3, h-exitcodes, uj-mutc, tg-tpl, uc-pathlook, ur-min-vbcs, wg-bash, n-envenc, h-wdspace, th-min-held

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
| uu-min-homepath | DIFF / DIFF | MATCH / MATCH |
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
