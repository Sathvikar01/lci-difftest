# Brief for difftest children

Goal: find NEW lci bugs by differential testing. Build small fixture codebases with planted
bugs, run each on real GitHub Actions and with lci (Windows host + WSL Ubuntu), and report
every behavior where lci differs from GitHub. You do NOT fix lci and you do NOT file issues:
the orchestrator dedupes and files. You write findings.

## Setup (already done, do not redo)
- Harness: `D:\Coding\lci-difftest\harness\difftest.py` (read its docstring). Run from
  `D:\Coding\lci-difftest`: `python harness/difftest.py all <fixture> [<fixture>...]`.
  It pushes `fixtures/<name>` to branch `fx/<name>` of the PUBLIC repo sankalphs/lci-difftest,
  runs lci on Windows (`lci` on PATH) and in WSL (`Ubuntu-26.04`, `~/.local/bin/lci`, clean PATH),
  waits for GitHub, and writes `out/<name>/report.md` (+ gh.json, windows.json, linux.json, gh-*.log).
- Run `all` with several fixtures at once, in the background (run_in_background), it takes 3-15 min.
- Local runs check out the branch `fx/<name>` (not a detached HEAD) as an UNPUSHED branch (no upstream, no
  origin/fx/<name>), as before a real `lci push`. The repo default branch is `main` (harness only).
- WSL was RESET on 2026-12-10 (fresh Ubuntu-26.04). It now has only: python3 (= python, venv), git, gcc/make
  (build-essential), unzip, zip, jq, curl, uv (~/.local/bin; lci needs it for setup-python). No cargo, Java, dotnet, pwsh, bun, node, go. lci downloads
  node/go/python for setup-* (ADR 0073). It does NOT download Java (setup-java uses the host JDK on PATH
  only, sankalphs/lci#771): install a JDK on both hosts before a Java fixture, else the leg fails with
  env.tool_missing. That is an lci gap, not an environment gap to rule out. Rust (dtolnay/rust-toolchain)
  and setup-dotnet have no shim (#772): they run only with remote_actions: true; else they are gaps. Other tools: install user-local (~/.local, ~/.cargo) only if
  your area needs them, or apt as root (`wsl -d Ubuntu-26.04 -u root apt-get install -y <pkg>`); note what you added. Windows has python, go, node, java, dotnet, bun, cargo (msvc,
  added to PATH by the harness).
- Second host (laptop, 2026-12-14): checkout `C:\Users\arsat\lci-difftest`, lci source `C:\Users\arsat\lci`,
  WSL distro `Ubuntu` (24.04): set `DIFFTEST_DISTRO=Ubuntu`. WSL has python3, uv, git, gcc, jq, zip, node, cargo,
  openjdk-21, maven 3.8, dotnet-sdk-8.0, ruby 3.2 (apt). Windows has python, go, node, Temurin JDK 21 (scoop),
  maven, dotnet SDK 10, cargo (msvc; VS Build Tools + Windows SDK), no ruby. Git Bash's /usr/bin/link.exe can
  shadow the MSVC linker.
  Harness env: DIFFTEST_REPO=Sathvikar01/lci-difftest (Sathvikar01 cannot push to sankalphs). WSL changes by LB: apt bundler;
  /opt/hostedtoolcache is world-writable with Ruby/ owned by the user (setup-ruby with remote_actions).
- lci source: `D:\Coding\lci` (read only; do not switch branches there). ADR index: `docs/DECISIONS.md`.

## Fixture rules
- Directory `fixtures/<prefix>-<name>/` with `.github/workflows/*.yml` and a small real codebase.
  Use only your prefix (given in your task). Never edit the harness or other children's fixtures.
- Plant bugs on purpose: failing tests, compile errors, lint errors, panics, wrong exit codes, etc.
  Also keep a passing job, so a fixture shows both green and red.
- Matrix `os: [ubuntu-latest, windows-latest]` so both sides compare. Workflows on `push`.
- Print values to compare as a log line that is exactly `DIFF::<key>=<value>` (bash: `echo "DIFF::k=$v"`,
  pwsh: `Write-Output "DIFF::k=$v"`). Only print values that should be equal on GitHub and lci
  (not paths, run ids, timestamps). Per-fixture ignores: `difftest.json` `{"ignore_markers": [...]}`.
- Keep each fixture fast (< 3 min on GitHub). No secrets. No marketplace actions except common
  ones (checkout, setup-*, cache, upload/download-artifact, dtolnay/rust-toolchain, etc.).

## Triage each mismatch
1. Read `out/<name>/report.md`, the GitHub log (`gh-<jobid>.log`) and the lci step log.
2. Rule out: environment gaps (tool missing or a different preinstalled version), and documented
   design: ADRs in `D:\Coding\lci\docs\DECISIONS.md` (e.g. 0002 no Docker, 0040 checkout fetches
   nothing, 0042 cache, 0076 setup-python venv, 0008 os-policy). Known non-bugs: in_venv marker.
3. Reduce it to a minimal workflow in a new fixture `<prefix>-min-<topic>` and confirm it with the harness
   (GitHub and lci). A finding needs a GitHub run URL as evidence.
4. Check duplicates: `gh issue list -R sankalphs/lci --state all --search "<words>"` and the same with
   `-R Sathvikar01/lci`. Note any close match.
5. Look at the lci source to name the likely file/function (short).

## Output
Append findings to `D:\Coding\lci-difftest\findings\<prefix>.md`, one section per finding:
title (short, like an issue title), OS (windows/linux/both), lci version (`lci version`), minimal
workflow (yaml), steps to reproduce (commands), expected (GitHub, with run URL), actual (lci output),
likely cause (file:line), duplicate check result. Also add a table of every fixture you ran:
fixture | windows MATCH/diffs | linux MATCH/diffs.
Final message: the number of fixtures run, matches, and the finding titles. Short.

## Limits
- No git push to D:\Coding\lci or to sankalphs/lci. No issues, no PRs. The harness push to the
  lci-difftest repo is the only push.
- Do not run `go test` on the lci repo. Keep at most ONE harness `all` command running at once
  (put several fixtures in it). Wave 1 ran out of memory and restarted the WSL VM. It happened again on 2026-12-07 (JVM fixtures from 2 children at once): run JVM, Julia or other heavy toolchains one fixture at a time, and rerun WSL legs that ran during a VM restart.
- Do not leave `corepack enable` or `npm install -g` in fixtures: they write into lci's shared tool cache
  (filed as #45) and change later results for everybody.

## Environment notes (after wave 1)
- (Before the 2026-12-10 WSL reset, WSL also had pwsh 7.7 and bun; gone now.) Windows has no MSVC linker: Rust Windows legs
  cannot build (not an lci bug). The Windows `dotnet` has no SDK.
- lci builds (2026-12-13 restart): Windows `lci` = abdb238b, WSL `~/.local/bin/lci` = 6a2dd183 (same tree, current
  main; ~790 commits after 5b2d0a9, most of them fixes of the issues below). Earlier rounds used 5b2d0a9.
- PR #139 changed (good places to hunt): Windows downloads run System32 curl.exe (internal/fetch; redirect/header/proxy
  rules in Go); internal/sha256 + internal/osrand replace crypto/* (hashFiles, cache keys, ids); act's model,
  exprparser and schema copied into internal/act (go-git, logrus gone); Git for Windows bash starts WITHOUT its
  launcher (internal/executor/gitbash_windows.go; LCI_GIT_BASH_LAUNCHER=1 restores it); setup-python fast venv pip
  launchers written in Go on Windows; shared checkout reads HEAD from ref files (git.HeadSHA), ignored files read in
  the background; --isolate legs use fastFetch instead of git fetch --depth=1, slot scrub without reset --hard.

## Already filed on sankalphs/lci (do not report again)
#32 add-mask encoded forms; #33 github.action for local/composite actions; #34 strategy.max-parallel default;
#35 job defaults.run merge; #36 failed reusable call outputs; #37 called job name under caller matrix;
#38 object/array matrix values in job names; #39 skipped matrix job expanded per leg;
#40 setup-go@v5 go-version-file toolchain line; #41 setup-uv cache-hit/UV_CACHE_DIR;
#42 setup-java distribution output; #43 setup-java@v4 version files; #44 empty .lci-fetched marker;
#45 corepack/npm -g leak into the tool cache; #46 ! in branches-ignore/paths-ignore; #47 branches with only ! patterns;
#48 on: create not run; #49 one invalid workflow file stops the whole run; #50 newer-major rules on older
majors (node devEngines v4/v5, python plain files v5, uv python-version output v5/v6); #51 package.json non-object;
#52 Windows pythonLocation\python.exe; #53 go.mod without go line; #54 two setup-python share one venv;
#55 unreadable version passes; #56 setup-java version without build; #57 pip cache post-step failure;
#58 GITHUB_HEAD_REF/BASE_REF unset on push; #59 github.env/path in step env:; #60 negative zero (fromJSON, YAML);
#61 stdin is NUL (isatty true on Windows); #62 node20 forced to node24; #63 action_path ./ cleaned;
#64 node action in composite: no GITHUB_ACTION_PATH; #65 X.* order (needs.* random, others sorted);
#66 call skipped by if: still expands its jobs; #67 checkout ref output for a SHA ref; #68 --hosted no ImageOS;
#69 fresh checkout git config (core.autocrlf/eol on Linux legs, no gc.auto=0); #70 literal string into
number/boolean call input passes; #71 called job under caller matrix gets caller strategy/matrix {};
#72 exit codes (signal -1, Windows unsigned); #73 setsid orphan outlives run; #74 Windows start /b lives on;
#75 --pr on the head branch: checkout fails (HEAD != merge); #76 --pr event.before/after empty;
#77 PR replay checkout ref: head_ref keeps merge tree; #78 matrix include/exclude exact match (GitHub loose);
#79 exclude-all skips job (GitHub runs once); #80 job names: fromJSON include key order, empty/null ", ";
#81 fromJSON strict vs Newtonsoft (NaN, comments, ...); #82 number literals (.5, 1e+3, 007, 0o17, +1, -0x10);
#83 fractional job timeout-minutes; #84 non-boolean job continue-on-error per leg;
#85 upload-artifact same name from another job fails; #86 cache key case-insensitive (GitHub sensitive);
#87 cache enableCrossOsArchive ignored on Windows; #88 shell name case (PWSH/CMD/Bash);
#89 empty working-directory expression uses the default; #90 Windows rooted working-directory \ or /;
#91 custom `bash -c ". {0}"` forward-slash path on Windows; #92 index wildcard [*] invalid;
#93 toJSON U+0085 raw; #94 job.workflow_* / check_run_id missing, job.container {} , github.repositoryUrl etc.;
#95 matrix {} (not null) in a job without a matrix; #96 problem matchers ignored; #97 refused stop-commands token;
#98 empty-message annotations; #99 runner-made annotations missing (deprecations, set-env, summary limit, fail-fast).
#100 failed job output keeps other outputs; #101 concurrency group case (job groups, one run);
#102 job timeout-minutes: 0 fails; #103 second YAML document rejected; #104 if: ~/'' rejected,
timeout-minutes .inf rejected / ~ accepted; #105 expressions in shell/needs/env+with+matrix keys/step id;
#106 continue-on-error yes/on accepted; #107 YAML tags; #108 run: "" skipped as invalid;
#109 dispatch number inputs typed/refused; #110 dispatch empty/missing inputs, event.inputs {} vs null;
#111 dispatch boolean True/FALSE, string default yes/off; #112 repository_dispatch types: ~ rejected;
#113 repository_dispatch cannot run (enhancement); #114 setup-java no settings.xml/toolchains.xml;
#115 Linux SIGPIPE not ignored in steps; #116 setup-python allow-prereleases (free-threaded t dropped, uv
~X.Y.0-0 / X.Y-dev not downloaded); #117 setup-go@v5 go-version output with go.mod toolchain switch; #118 push timestamp = author date;
#119 push commits list (new branch only HEAD, distinct, forced); #120 --isolate depth 0 lacks origin/* branches;
#121 --isolate fetch-tags v4/v5 gets all tags; #122 env-file decoding (UTF-16 no BOM, U+FEFF, invalid UTF-8);
#123 NUL in output/env value breaks step start; #124 GITHUB_PATH prepend duplicate;
#125 workflow_run workflows: run-name / case; #126 workflow_run chain head_branch; #127 workflow_run event fields;
#128 case() refused at load; #129 validation gaps (cancel-in-progress, models: write, environment deployment/name,
snapshot.version, secrets: Inherit); #130 GITHUB_ACTION unset for local node action without id;
#131 secrets: inherit skips required-secret check; #132 no debug mode (enhancement);
#133 nested format()/toJSON() exponential time; #134 GitHub size limits (expression length/depth, 500 KB file, run size);
#135 matrix > 256 stops the whole run; #136 reusable depth off by one; #137 job outputs > 1 MiB pass;
#138 artifact name of 256 chars fails; #141 setup-go pre-release forms (1.21.0-rc.2 / 1.22rc1);
#142 setup-node rc versions + mirror without node-versions manifest; #143 Git bash no-launcher MINGW64 on a
ucrt64+mingw64 root; #144 Windows steps inherit host console code page (437, GitHub 65001);
#145 --isolate slot keeps git state (assume-unchanged, index v4, bisect, rr-cache, worktrees); #146 --isolate
checkout ref: <branch> only as origin/<branch> fails; #147 --isolate checkout filter: ignored.
Isolate helpers: harness/zc_pub.py, zc_local.py.
#148 remote action copy: CRLF on Windows + .lci-fetched marker; #149 uses @refs/tags/ @refs/heads/ tags/ heads/ skipped;
#150 unresolvable action ref under if: false: no gap (GitHub fails Set up job); #62 now also covers node12/node16.
Correction: remote actions are fetched with git (internal/remote), NOT curl.exe; only tool downloads use internal/fetch.
Tool cache: ZD added node 12.22.12 on both hosts.
#151 setup-node cache lockfile by stat (case on Windows, directory); #152 setup-python cache: poetry without poetry passes;
#153 upload-artifact/merge no shim (enhancement); #154 upload-artifact invalid inputs upload nothing / negative retention;
#155 . and .. path segments accepted (artifact, cache); #156 cache/restore cache-primary-key empty on failure.
#157 schedule/cron validation; #158 on: refuses files GitHub accepts (event case, types, keys, input decls);
#159 push: [main]/push: main accepted, branches: [] matches nothing; #160 schedule event cannot run (enhancement).
#161 remote JS actions get no toolkit cache service (setup-deno cache lost between jobs, rust-cache skips body; enhancement).
#162 empty values pass (concurrency, shell, id, uses, container {}, include [{}]); #163 empty runs-on under if: false / group ""; #164 max-parallel 0/-1/1.5 refused; #165 unknown shell refused at load; #166 services image shorthand refused; #167 (low) wrong key/line in step type errors. Comment on #102 (timeout-minutes -1).
#168 paths on forced push (merge base); #169 root file HEAD empties head_commit; #170 new branch at known commit runs paths workflows; #171 invalid paths patterns not refused, \a matches a; #172 (low) new branch two lines diff base by date.
Comments: #99 (setup-java v4 deprecation warning not made by shim), #44 (real VM crash left 0-byte cache entry).
#173 call secrets mapping secrets.X empty; #174 masks not trimmed; #175 call-passed secrets not masked; #176 (low) unread-secret job output dropped. Comment on #99 (skip-output and empty add-mask warnings).
#177 --event-file real PR payload (opened null merge sha, synchronize old merge). Comment on #171 (branches patterns too). pull_request_target cannot run (not filed; GitHub blocks it by default since 2026-12-02).
#178 skip:needs-unsupported no gap (green push); #179 container/services/docker on windows-latest acceptable gap; #180 (low) matrix image unsupported. Comment on #162 (service without image). WSL: never run git init in $HOME; quote variables for the right shell.
#181 setup-uv@v5 python-version no .venv activation. Comment on #57 (setup-uv v6 post-step cache path). Do not re-publish a fixture branch with an orphan force-push (GitHub started no run): rename the fixture instead.
#182 call with: re-evaluated on called scope (+github.job); #183 run-time with: wrong type runs; #184 string input keeps non-string type.
#185 --event-file pull_request_review payload taken as pull_request; #186 (enh) release/create/delete/issues/issue_comment/label/milestone/pull_request_review events refused.
#187 leg cache key lacks push range; #188 leg cache toJSON(github) run_attempt not keyed.
#189 strict os-mismatch skip no gap (green push), + covered legs design q; #190 runs-on group nosuchgroup runs as full match.
#191 task_cache commit reads (toJSON(github), checkout commit); #192 action dir mutation persists; #193 (low) leg cache line endings. Comment on #187 (local tag). Do not harness-run fixtures/zw-cache (toJSON(secrets) => action_required); zw-astate mutates the action cache copy.
#194 shared github.run_id across workflows (false red); #195 wf+job same group deadlock; #196 called workflow concurrency ignored; #197 (low) --parallel 1 no note.
#198 pre hook not run under plan-time if; #199 post order (registration); #200 (low) composite inner posts as separate steps.
#201 artifacts shared across workflows of one run.
#202 default step name raw ${{ }}; #203 annotation caps; #204 (low) name edge cases. Comment on #49 (job name expr fails stops run).
#205 called job permissions over caller grant runs green; #206 remote call refused by GitHub only a gap (ok true); #207 (low) toJSON unknown github/job key "" vs null.
XC regression sweep (88 old fixtures on 5b2d0a9): no regressions, no fixed issues. Repo now has ~19 tags: fixtures that read tags differ from old GitHub runs.
#208 Linux /dev/tty SIGTTIN hang; #209 (enh) steps write global ~/.gitconfig. Note: diff.relative=true was in global git config on both hosts 2026-12-07 01:13-02:15 UTC. WSL has no jq: actions that apt-get via sudo hang (#208); avoid them.
#210 (enh) WSL /mnt repo no exec-bit warning; #211 (low) Windows+WSL lci on one repo do not share concurrency locks.
#212 compare operators right-assoc; #213 hashFiles text in operand skips rewrites; #214 (low) paren filter index, runtime parse refused. Comments #65, #82. #215 cancel kills at once (no SIGINT); #216 always() step cancelled by job timeout; #217 (low) composite job.status after timeout. Comment #36.
#218 push refspec plans current branch; #219 skip_jobs not a gap; #220 change+restore during push undetected; #221 skip-worktree deleted file clean; #222 refspec src moves during run; #223 (low) ignored .lci.yml accept_skips; #224 (design) --event status text; #225 (low) shallow clone isolated legs fail. Push-gate (XG) is covered.
#226 matrix include/exclude pattern match (objects, arrays); #227 array expression spliced into matrix sequence; #228 Include/Exclude case are plain keys; #229 (low) fromJSON matrix case-dup keys first wins. Comments #162 (exclude [{}]), #80 (include-leg name order), #204 (literal name suffix), #78 (false vs 0). Matrix fuzz (XI) is covered; findings/xi_tool.py runs ubuntu-only fixtures on the Windows host with --os-policy all.
#230 whole env: expression sets nothing; #231 Windows PATHEXT in env breaks shell lookup; #232 defaults.run env.X evaluated per step; #233 (low) composite outputs see inner GITHUB_ENV. Comment #58 (unset runner vars user-settable). Env/PATH fuzz (XH) is covered.
#234 stop-commands carries into next steps; #235 job output object/array passes; #236 lone CR not a line end; #237 late child output 2 s vs 5 s; #238 (low) prop key==value; #239 (low) unicode case fold; #240 (low) adjacent masks; #241 (low) bogus ::echo::; #242 (low, design) 1 MiB command; #243 (low) summary dir; #244 (low) annotation int32 line. Comment #97 (all command-name stop tokens). Workflow/file-command fuzz (XJ) is covered.
#245 status functions stop at a reusable-workflow call; #246 --parallel: job with all needs skipped starts before ancestors finish. Comment #36 (empty call output dropped). Job-graph fuzz (XK) is covered. Note: fixture folder xk-win2 is published on branch fx/xk-win.
#247 empty with:/inputs: key passes; #248 (low) inputs keys lower-cased; #249 (low) composite output without value is ""; #250 (low) absolute runs.main; #251 (low) runs.using case. Comment #99 (deprecationMessage, pre warnings). Local-action fuzz (XL) is covered.
#252 Linux CRLF stripped from run scripts; #253 Windows cmd ignores PATH; #254 (design) Windows bash/sh ignore PATH. Comments #91 ($0 slashes), #165 ({0,60} refused at load). Shell/script fuzz (XN) is covered; one-file-per-case fixtures run with findings/xk_tool.py.
#255 filter **/ needs / boundary; #256 null filter refused; #257 \d \w regex escapes in filters; #258 (low) number pattern canonicalized; #259 (low) >1000 commits runs all path-filtered workflows. Comments #159 (empty lists), #171 (more refused patterns), #47 #46 (only-! paths/tags, tags-ignore), #158 (push types). on: filter fuzz (XM) is covered.
#260 dispatch defaults/choice options YAML 1.1 vs 1.2; #261 (low) called workflow inputs include dispatch inputs. Comments #182 (with: renamed input lost), #109 (timeout/number call false greens), #111 (quoted typed defaults). Dispatch-input fuzz (XP) is covered: dispatch a fixture with gh workflow run <file> --ref fx/<fixture> when the file also has a push trigger.
#262 artifact empty inputs treated as absent; #263 upload trailing /; #264 upload unmatched [; #265 Linux upload backslash escape; #266 cache paths same three; #267 (low) artifact names (Windows control chars, case collide, "."); #268 (low) Windows NTFS char fails upload; #269 (low) download pattern POSIX class with -; #270 (low) download !(...) extglob. Artifact fuzz (XO) is covered.
#271 --tag payload base_ref/compare/commits; #272 (enh) github.token empty, missing_secrets silent. Third-party actions (XQ) are covered; tag pushes via findings/xq_tag.py. Host has no Visual Studio (msvc-dev-cmd, setup-msbuild cannot run). Docker Desktop is installed but not running.
#273 hashFiles unreadable dir passes; #274 hashFiles link in literal path; #275 Windows --follow-symbolic-links junction; #276 hashFiles bad pattern [!] [^]; #277 (low) ~; #278 (low) **/ root files; #279 (low) UTF-16 ?; #280 (low) pattern text, disguised dots. Comment #239 (Windows fold). hashFiles fuzz (XS) is covered; fixtures/xs-fuzz1 differs from its published branch, use xs-fuzz2.
#281 null mapping key dropped (false green); #282 typed mapping keys + action input collision; #283 alias keeps source text; #284 (low) signed/upper hex/octal; #285 (low) cp1252 file refused; #286 (low) << key refused. Comments #107 #123 #60 #134 #204 #248. YAML syntax fuzz (XR) is covered.
#287 Windows --isolate smudges LFS with lfs: false; #288 Linux symlinked workflow file runs; #289 (low) Windows .github/Workflows case. Comment #69 (core.symlinks). Repo layout/checkout (XU) is covered. Without --isolate a second checkout does not clean the user tree: design (ADR 0040), not a finding. The host Git has no core.longpaths.
#290 setup-node yarn/pnpm probe in root not cache-dependency-path dir. Comment #152 (cache: pip no probe). Package managers (XT) are covered. WSL node 24 times out on some hosts in its 250 ms connect attempt (raise it with NODE_OPTIONS, see fixtures/xt-py-pdm2). taiki-e/install-action runs sudo on Linux (hangs, #208).
#291 concurrency group null/object/400+ chars; #292 run-name never evaluated; #293 literal expressions not type-checked at load; #294 newer permission scope literal refused; #295 concurrency.queue refused; #296 (low) environment name > 255. Comment #162 (required non-empty fields, root cause act schema.go). Job-key schema validation (XV) is covered. Environment-name cases create GitHub environments in this repo: delete them after (gh api -X DELETE repos/sankalphs/lci-difftest/environments/<urlencoded>). Do not regenerate fixtures/xv-perm on Windows (case-only file names).
#297 composite continue-on-error steps.* reads job steps; #298 plan-time if: error stops whole run; #299 node post with:/env: stale job.status, composite not re-evaluated; #300 (low) composite if: error does not stop composite. Step status (XW) is covered; rerun xw-fuzz1/2 from their fx/ branches (local folders were regenerated).
#301 bare repo internal.error; #302 shell-missing failures[].code empty; #303 --pr/--workflow-run exit codes undocumented; #304 (low) --json 4096-byte budget; #305 (low) --json parse error as text; #306 (low) gaps type; #307 (low) hints. CLI contract (XX) is covered. Warning: `wsl -- bash -lc '...'` re-parses the command; variables are lost and the cwd is the Windows repo: put WSL commands in a script file (XX once committed into D:Codingci this way). Scratch repos must be outside any git work tree.
#308 stdout/stderr share one pipe (partial line joins a command; add-mask leak); #309 BOM at start of step stdout/stderr kept raw; #310 (low) invalid UTF-8 in stdout commands not replaced with U+FFFD (comment on #122). Locale/encoding/output capture (XY) is covered; host TZ/culture/TERM pass-through is ADR 0032 design.
#311 steps/needs object filters not flattened; #312 fromJSON depth > 64 accepted; #313 (low) fromJSON duplicate/case-variant keys; #314 (low) fromJSON big ints rounded not truncated; #315 server-side expression rules (toJSON escapes <> in job if/name/matrix). Comments on #81, #65, #229. Expression builtin functions (XZ) are covered; push payload github.event.repository is partial in lci (design).
#316 (low) github.workflow name not trimmed / canonicalized. YA F1 (filters keep entries without the property) = comment on #311; YA comment on #207 (unknown struct fields give "" not null). YA stopped early (API error): runner.* / default env var coverage may be incomplete.
#317 required input with default can be omitted (GitHub startup_failure); #318 malformed local reusable uses: is a gap, not an error. Comments on #182 (github.job in callee default/output), #311 (jobs.* in workflow_call output). Reusable workflows (YB) are covered.
#319 id-token: write gives no OIDC vars and no gap. Comments on #94 (github.output/state/step_summary empty in run:), #58 (GITHUB_ACTION_REPOSITORY/REF unset in local actions). Context fields and default env (YA+YD) are covered; ref_protected: true not tested.
#320 shims ignore the action ref (deprecated/unknown refs green); #321 cache post not registered after a failed main step under continue-on-error; #322 cache post reuses main path:; #323 cache/save empty key/path fails (GitHub warns); #324 (low) cache path # comments and !! negation; #325 (low) restore loses dir modes (Linux); #326 (low) key byte limit; #327 (low) ~ with job HOME; #328 restore fails when a file is in place of a dir. Cache and step summary (YC) are covered; setup-* cache-hit false is ADR 0041/0086 design.
#329 (Linux) working-directory lnk/.. cleaned as text; #330 relative GITHUB_PATH entry used for the shell lookup; #331 relative custom shell path runs (GitHub fails); #332 (low) working-directory blanks not trimmed. Comments on #165 (matrix shell at load), #162 (empty matrix shell/working-directory). Defaults/working-directory/paths (YF) are covered.
#334 node action runs.main/post not a file runs (module resolution); #335 (low) colliding INPUT_ names use map order. Comments on #248, #161, #99. Node action metadata/runtime (YG) is covered. Note: #333 is a PR by Sathvikar01 (hashFiles fixes).
#336 job cancel-timeout-minutes ignored (always() cleanup runs unbounded). Comment on #99 (timeout annotations). Timeouts/fail-fast/concurrency in one run (YE) are covered. Host note: global git http.postBuffer is 1 GB; with low memory set http.postBuffer=1048576 for clones.
#337 checkout ref: short SHA / HEAD / @ pass (ADR 0040 item 4); #338 (Windows) ref case-insensitive; #339 checkout token: empty passes; #340 (low) github-server-url ignored; #341 (low) --isolate fetch-depth ParseFloat. Comments on #121, #67. Checkout options/git state (YH) are covered; yh-co2 tagref and the #121 case need the deleted tags (rename the fixture to rerun). Windows harness clones: GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576.
#342 (low) --isolate merged PR replay detaches HEAD; #343 (low) closed unmerged PR replay fetches only refs/pull/N/merge; #344 (question) --pr on merged/closed PR replays synchronize. Comment on #177 (closed payloads fine). PR events (YI) are covered via real PRs between fx/yi-* branches; workflow_run/repository_dispatch/schedule need workflow files on main (not done).
#345 secret with " or \ leaks in %q error text; #346 (Windows) non-ASCII secret leaks via OEM code page (root #144). Comments on #144, #32. Secrets/masking (YJ) are covered.
#347 (low) 1000+ unnamed run steps accepted; #348 YAML node limit 50k not enforced; #349 local composite depth > 10 fails (GitHub 80+ ok); #350 (low) step timeout-minutes > 71582 runs. Platform limits (YK) are covered; a 1 MiB step summary hangs the GitHub job (do not retest).
#351 setup-bun shim fails on bad bun-version-file (GitHub warns); #352 setup-bun shim accepts rejected version specs; #353 (low) no-cache not a YAML boolean; #354 (low) bun-download-url empty, registry-url ignored. Comments on #208 (setup-php sudo), #96 (setup-dotnet csc matcher). Languages (YL): .NET/bun covered; setup-ruby/setup-php need a hosted image or sudo (not lci bugs). Host env passes into steps (ADR 0032): CLAUDECODE=1 from the agent session changes bun test output on Windows legs.
#356 invalid add-matcher file passes; #357 (low) annotation file path cleaned; #358 mask applied before annotation properties parse; #359 (low) composite annotation cap per level; #360 (low, Windows) ACTIONS_ALLOW_UNSECURE_COMMANDS key case. Comments on #96, #99. Annotations/matchers (YM) are covered. #355 is a Sathvikar01 PR. Do not set ACTIONS_STEP_DEBUG on the shared repo.
#361 setup-python/go empty booleans; #362 (low) setup-uv activate-environment boolean; #363 architecture aliases amd64/x86_64; #364 (low) BOM in pyproject/package.json stripped; #365 setup-python .tool-versions; #366 setup-python ~=; #367 setup-go version files loose; #368 (low) setup-node version files; #369 (Windows) black shim runs python3 Store stub; #370 (low) black src ''; #371 (low) black output-file ignored. Comments on #55 (incl. java-package/use_pyproject notes), #50. setup-* shim inputs (YN) are covered.
#372 unset vars.X reads "" with no report (green); #373 runs-on labels GitHub never serves run as a match. Comment on #190. runs-on/containers/vars/environments (YO) are covered. To rerun yo-vars/yo-min-vars on GitHub, set repo var YO_FLAG (and YO_NAME, YO_SHARED, env yo-env with YO_EV) first, then delete them.
#374 git-ignored workflows/callees/local actions run from disk and reuse cached passes (green guard). Leg cache invalidation (YP) is covered: flags, config, refs, commits, dirty tree all invalidate; host env/PATH/time/ignored files are documented limits.
#375 uses: owner/repo.git runs green; #376 remote ref with @ runs green (GitHub refuses file); #377 remote actions from git checkout, not archive (export-ignore/subst, LFS); #378 (low) uses: forms GitHub runs are gaps; #379 deleted action repo runs from saved ref (offline). Comments on #150, #63, #318. Remote action resolution (YR) is covered; tag yr-pkg@1.0 and fx/yr-lib* branches stay for repro.
#380 run from a symlink/junction path: hashFiles '' and Windows cache miss; #381 (low) Linux node action path with a double quote; #382 repo git refuses (dubious ownership/UNC) runs green as non-git. Comment on #274. Odd host paths (YQ) are covered; yq_cases_*.json need fresh clones in %TEMP%yq to rerun.
#385 (low) deep nested composite posts use innermost scope for post-if/with; #386 remote composite: repo node action pre runs but post skipped when main skipped; #387 (low) nested composite post order; #388 (low) remote composite GITHUB_ACTION_REPOSITORY/REF unset (GitHub ''). Comments on #162, #199, #233. Action pre/post lifecycle (YS) is covered; keep fx/ys-* branches (remote action refs).
YT: Perl (setup-perl, prove), Elixir (setup-beam), OCaml (apt), yt-lang2: no new bugs; comments on #161, #96. Not tested: Haskell (download > 2 GB), setup-beam on Windows, cpanm on Windows (no make). WSL keeps apt ocaml + ocaml-dune for fx/yt-ocaml.
#389 --isolate: uncommitted submodule (gitlink) change not applied; #390 --isolate: uncommitted .gitattributes change applied only to changed files. Checkout inputs and file modes (YV) are covered; keep fx/yv-sublib1, fx/yv-sublib2 (submodule targets). Dirty-tree repro: python findings/yv_pub.py all <fixture>.
#391 job continue-on-error null/'' runs as false (GitHub fails the job); #392 run-time job if: error fails the job (GitHub skips); #393 job if: !success() decided false at plan time. Needs graph and status functions (YX) are covered (Windows only; WSL legs not run: python findings/yx_tool.py wsl <fx>). Do not put --os-policy in difftest.json lci_args (refused twice).
#404 composite action.yml if: with unknown value runs (GitHub cannot load); #405 composite step if: whitespace around ${{ }} trimmed (GitHub: string, step runs); #406 literal -0 becomes 0. Comments on #104, #293. Expression functions and coercion (YW) are covered; case() not compared (5b2d0a9 refuses it, fixed later in aeef119b).
#408 (low) Windows: step program path not quoted in the command line. pwsh.cmd shim on PATH ignored: comment on #254. cmd non-ASCII file names: comment on #144. #391-#393 confirmed on Linux (comments). Step shells (YY) are covered; not tested: chcp/non-ASCII stdout, workflow-level defaults.run.shell.
#409 legacy ##[command] in a line over 64 KiB lost when cut at the 64 KiB flush; #410 (low) :: command after 64 KiB of leading whitespace lost. Comments on #134 (5 MiB output in expressions), #309 (FF FE stdout). Output volume and limits (YU) are covered; not tested: step summary over 1 MiB, annotation counts (#203). file_issues.py now rewrites 'Sathvikar01 #N' to Sathvikar01/lci#N.
#412 matrix reusable call: with: reading strategy.job-index/job-total decided at plan time, called job if: skips every leg. Comments on #34, #66. Reusable workflows (WA) are covered; keep fx/wa-lib (remote callee). Harness pairs jobs by name: compare #37-renamed jobs by hand.
#413 job if:/continue-on-error/runs-on/name/matrix and step name: see github.job and github.workspace (GitHub: null); #414 (low) job outputs: lose the last step's github.action/env/path. Comments on #34 (max-parallel 1 without matrix), #59 (github.event_path in env:). Contexts and env precedence (YZ) are covered.
#416 --rerun/--failed drop dispatch inputs; #417 --failed reruns all matrix legs; #418 --failed skips failed continue-on-error job; #419 --failed skips dependents of failed jobs; #420 (low) --job/--failed fails on another workflow's required input; #421 (low) --tag of a moved tag: before zeros, created true; #422 (enh) dispatch on a tag not replayable; #423 --rerun new run_id. Not filed: --failed reruns passed needs (ADR 0097). Event replay (WB) is covered; do not re-publish fx/wb-tag (hand commits); push new wb-* tags to repeat #421/#422.
#427 runner.workspace never emptied (--isolate/--hosted next run, or OS temp for fresh leg); #428 Linux --isolate: read-only dir breaks slot checkout; #429 (low, design) shared OS temp dir, no per-leg TMPDIR. Comment on #45 (any file in RUNNER_TOOL_CACHE persists). State leaks (WC) are covered; HOME is the real home (ADR 0087): never write there. Cross-run Linux checks need one WSL session (/tmp is tmpfs).
#430 empty ::add-path:: passes, adds empty PATH entry (GitHub fails); #431 (low) GITHUB_PATH duplicates by culture equality; #432 (low) blockedEnv EqualFold (NODE_OPTION + long s). Comment on #243 (GITHUB_PATH replaced by a dir). Workflow/file commands (WD) are covered; DIFF:: keys cannot hold : , or CR.
#433 skip markers ([skip ci] etc.) ignored; #434 push payload commits up to 2048 (GitHub last 20); #435 force push to unrelated history runs path-filtered workflows (GitHub none). Not filed: root-commit new branch paths = unknown (ADR 0077). Comment on #168 (amend, rewind). Push triggers (WE) are covered; a 'GitHub started no run' result needs a control push.
#436 (low) cache version cleans runner.temp path forms; #437 --isolate cache with github.workspace path never hits in later job; #438 (low) Windows rooted version file without drive read from workspace; #439 (low) Windows --isolate checkout path: case passes; #440 (low) setup-node node-version-file not joined to workspace; #441 (low) lower-case drive cwd gives lower-case workspace. Windows path forms (WG) are covered; not tested: 8.3 RUNNER_TEMP, setup-java/dotnet rooted version files.
#442 (low) setup-java no -ntp in MAVEN_ARGS; #443 setup-java v6 invalid boolean passes; #444 setup-java cache-primary-key empty; #445 (low) setup-java failed dep-file check drops outputs and env (WF)
#446 (low) --secret NAME stays in every step env (WH; masking, encoded job outputs (#32), reusable masks all checked)
#448 uses: .\path backslash prefix runs as local action (GitHub refuses); #449 (low) Linux: backslash inside ./ uses path read as slash (WI; @actions/core surface matches)
#450 (low) isolate persist-credentials non-false keeps header; #451 isolate shallow clone reads all local objects (alternates); #452 sparse-checkout-cone-mode non-false gives cone; #453 (low) non-cone after cone replaces sparse file; #454 (low) worktreeConfig left set (WK)
#455 (low) matrix defaults.run.shell with leading blank runs (GitHub fails); #456 (low) Linux GITHUB_STEP_SUMMARY as FIFO hangs past timeout (WJ; shell templates, exit codes, working-directory match)
#457 required dispatch input with default '' can be omitted (GitHub 422); inputs too large (65535) -> comment on #134 (WM; payload types, expressions, odd values match)
#458 artifact shims apply newest v4 minor rules to every v4.x.y tag; #459 (low) Windows upload root case-folded; #460 (low) Linux path line below a file ENOTDIR; #461 (low) download path ~name (WL; SHA ref = newest major is ADR 0042, not filed; !! -> comment #324)
#462 (low) GITHUB_STATE empty name (=x) fails the step (WN; NUL in PATH/STATE = #123 and bad UTF-8 in PATH = #122, both fixed on main; heredocs, CRLF, BOM match)
#463 job if: success('x')/failure('x') ignore job-name args (WO; 72 context-availability load cases match; with: key evaluating to '' -> comment #105)
#466 composite continue-on-error does not cover inner node post (false red) (WP; 46 step if: forms, job graphs, needs.*.result match; ${{ 'true' }} c-o-e -> comment #106)
#467 nested comparison operand skips GitHub compare rules; #468 (low) Unicode 16/17 case pairs match; #469 (low) filters break object identity in contains(); #470 (low) commit message cut at U+001E (WQ; 301 string/compare cases in wq-cmp2 mostly match)
#471 --pr right after a push tests the previous merge commit (WR; PR context values, changed-files shared mode, conflict refusal match; isolate no origin/<base> -> comment #120)
#472 on.workflow_run: ~ / workflows: [] pass; #473 repository_dispatch.types scalar refused; #474 workflow_run replay of --tag run: head_branch is branch not tag (WT; release/issues/create/delete/dispatch/schedule unsupported in lci; unsupported-job upstream = skipped is ADR 0112)
(WS: setup-dotnet v4/v5 version forms, global.json, dtolnay rust-toolchain, cargo all match; comments on #427 nuget.config in runner.workspace and #209 rustup default)
#475 isolate: committed CRLF under eol=lf copied as uncommitted change, LF; #476 reused slot keeps line endings after .gitattributes-only commit; #477 (low) Windows isolate long path fails in slot (WU; eol/text/binary/UTF-16, symlinks, modes, NFC/NFD match; Windows isolate autocrlf -> comment #69)
#478 STOPCOMMAND_TOKENS flag values (1, $true); #479 same-step set-env of unsecure flags; #480 empty stop token stops commands; #481 (low) stop token = command name unregisters it (WW; comments #360 key case, #244 unicode blank line=)
#482 setup-go go-prefixed versions pass; #483 (low) go.mod go/toolchain lines read loosely; #484 go-download-base-url ignored, cached go used (WX; setup-go@v7 outputs = ADR 0116 not done, not filed; comment #99)
#485 setup-node cache: error texts differ (lower case, no final ., generic text for .., pnpm output appended); low
#486-#489 setup-python != / comma / latest specs pass; pip-version/pip-install on majors without them; setup-uv .tool-versions python and uv-as-dependency version-file; comments #445 #320
VA step summaries/problem matchers: no new bugs; comments #243 (unreadable summary file), #356 (more bad matcher files, remove-matcher), #99 (summary/remove-matcher annotations)
#490-#491 skipped run step without id does not take a __run name; action names differing only in case get separate counters; comment #65 (event file inputs sorted)
VB .NET setup-dotnet: no new bugs; comment #209 (dotnet first-run adds RUNNER_TEMP tools dir to persistent HKCU PATH)
#492-#494 actions/cache restore writes through hard links; cache save drops hard links; failed step in composite loses exit code
#499 setup-deno deno-binary-name with a warm shared tool cache never installs the renamed binary (false red; ADR 0030/0073, see #45); comment #99 (custom shell not found: no annotation)
VE Ruby setup-ruby: no new bugs (Windows 11 Home unsupported by setup-ruby); comments #45 (gems stay in shared Ruby prefix), #209 (~/.gemrc written)
#500 Linux: lci sets PWD for python/pwsh/custom shells (GitHub does not); comment #73 (set -m job-control bg process outlives run)
#501-#505 cache restore: empty dir where entry has file fails; umask ignored (Linux); mtimes rounded to 1 s; Windows junction left out of save; trailing dot/space names fail cache save and upload-artifact. vf2 (restore error fails step) is ADR 0102: not filed
#506 called workflow declaring secret GITHUB_TOKEN runs (GitHub refuses); comments #235 #100 #36 (workflow_call outputs: object, one failing, all jobs skipped)
#507-#513 action.yml: quoted/odd required and mapping description fail; Default: in other case ignored; literal expression in runs.main; post reads metadata from main time; type fixed at plan time; pwd=/password= masking; YAML tags in action.yml accepted; comment #500 (node actions get PWD)
#515 GitHub masks credential patterns without a secret (URL user:pass@, ghp_/npm_ tokens, JWT, Bearer) and drops such job outputs; comment #512. Encoder diffs on 5b2d0a9 = #32 (fixed on main)
#516-#519 CR-only line ends keep typed scalar source text; if: -.inf refused; anchors in action.yml accepted; matrix numbers >15 digits not rounded in steps; comments #507 #508 #204
#520 remote JS actions get no artifact service (@actions/artifact upload fails, run ok); comments #161 (setup-gradle cache inputs unread) #209 (~/.m2/toolchains.xml)
#522-#523 expression rewrite order: comparison inside an index / .* receiver uses act rules; nested index evaluated by plain act first; comment #81 (fromJSON trailing comma)
#524-#525 concurrency group '' from expression runs green; workflow-level groups differing in case cancel each other; comment #129 (run-time non-boolean cancel-in-progress)
#526-#529 expr rewrites: operandKind typed by plain act; unevaluated format() disables index rewrites; job/steps falsy before structTruthy; (steps).st not truthy; comments #522 #523
#530-#533 githubWhole copy breaks github['event'] == github.event; job.* not flattened outside composite; stepsCancelled misses computed/filter reads; composite after job timeout skips inner steps
VQ file-command parsers (GITHUB_OUTPUT/ENV/PATH/STATE): no new bugs; comment #99 (file-command error annotations)
#534-#535 setup action overwrites lci's node tool-cache entry (later runs refuse it); parallel legs delete each other's cold tool-cache install. Comments #499, #45. VM Zig/Julia/Lua tool cache. WARNING: vm-nodefork2/vm-noderun/vm-race change the shared tool cache: run only via findings/vm_tool.py (private cache).
#536-#537 composite outputs.*.value sees own github.action_path; step if:/env: read the step's own action_repository/action_ref (GitHub: previous step). Comments #404, #64. VS composite actions deep.
VT default shells + runner env: no new bugs; comment #254 (bash -eo pipefail argv, both OS).
VU github-script + @actions/core/github/glob toolkit (posts, state, masks, context): no new bugs.
#538-#541 --isolate checkout: git@ submodule over SSH (GitHub rewrites to HTTPS); job timeout does not kill checkout git children (hook/ssh); stale index.lock/shallow.lock fail second checkout; clean:false unmerged index fails. Comments #69, #454, #147. VV checkout deep. vv-subssh hangs its WSL leg (kill ssh); reopen PR 37 before rerunning vv-misc.
VW terraform/opentofu/cmake/ninja/dart/beam setup actions (private LCI_TOOL_CACHE via findings/vw_tool.py): no new bugs; comments #499 (setup-opentofu cache:true renames tofu in the kept tool-cache entry), #161 (get-cmake cache service warnings). No VS on host: msvc-dev-cmd untested.
#543-#544 pull_request types: []/~ skipped (GitHub: default types); push paths diff against a differently named upstream (checkout -b feat origin/main). Comment #172. VX event filters (#542 is a Sathvikar01 PR).
#546-#554 YAML: matrix-anchored mapping alias keeps source text; anchor + comment keeps text; LS/PS/NEL shifts line count; blanks around id:/needs: refused; invalid later document refused; << keys outside env/matrix refused; non-UTF-8 action.yml fails; (main 19bae3c2 only) non-UTF-8 callee runs, action.yml -0x10/-0.0. Comments #167, #378. VY YAML parsing. Do not regenerate vy-fuzz1.
#555-#561 npm ci reuse/snapshots (ADR 0071/0100): dep install-script inputs not in key (shared + --isolate snapshot); --isolate restores only root node_modules; workspace npm ci shares root key; git-ignored package.json, .npmrc ${VAR} value, shell not in key. VZ. Harness passes --no-cache (reuse off): use findings/vz_tool.py. Keep branch fx/vz-hookdep (tarball dep).
#562-#566 duplicate-legs ignores setup-python pip-install/pip-version (venv off); task_cache keys ./x.sh at step cwd after cd; task_cache misses cmd %V:~0,3% / pwsh env: drive reads; fast venv .pth not run (distutils on 3.11); nested venv --system-site-packages sees host packages. Comments #487, #45. UA (drivers findings/ua_tool.py, ua_local.py; harness --no-cache turns reuse off). Note: Windows setup-python '3.14' got uv 3.14.0rc2 then fell back to 3.11.9 (untriaged).
#567-#569 (Windows) composite caller step env: case-variant name wins (GitHub keeps older); (Windows) quoted/blank-led GITHUB_PATH entry used for shell lookup; literal expression env key duplicating another key runs (GitHub refuses). UC env var names/PATH. Note: 5b2d0a9 steps get host TEMP (no per-leg TEMP).
#570 (main d3dfd14b only) ::add-mask:: on stderr applies after next stdout line: secret leaks (regression of #308 fix). Comments #59, #486 (still differ on main). UB main regression sweep: 72 fixtures for ~80 closed issues, all else fixed; drivers findings/ub_*.py.
#571-#572 failed git ls-remote silently runs saved old commit of a moved action ref (false green); concurrent runs share actions cache: action writing its own dir gets deleted/re-downloaded mid-step. Comment #150. UD remote action cache (drivers findings/ud_*.py). Host: global http.postBuffer=1000 MB makes parallel ls-remote OOM when memory is low. Windows setup-python 3.14 -> rc2 is host uv 0.8.13 (not lci).
#573-#576 whole strategy: ${{ fromJSON(...) }} refused at load; failed run-time fail-fast/max-parallel: legs reported skip:if-false; reusable call job with run-time matrix from needs fails (needs empty); empty matrix key "" runs. Comments #79 #164 #80 #373 #190 #78. UE run-time matrix/runs-on (Windows reruns with --os-policy host via findings/ue_tool.py).
#578 setup-go shim passes when GOPATH/bin cannot be created or `go env GOPATH` fails (UG, fixture ug-min-gopathbin); comments on #272, #209, #117.
#579 multi-line ::add-mask:: value collapses line breaks in the stored step summary (UI, fixture ui-min-maskml); comment on #122.
#580-#583 setup-node: empty version file, non-object package.json fields, devEngines null/number, cache failure drops PATH/outputs (UF, fixtures uf-min-*); comments on #161, #368, #51, #55. UJ (github-script context): no new bugs.
#584 shared-workspace checkout submodules: true passes with an orphan gitlink or a malformed .gitmodules (UK, fixtures uk-gl-*, published with findings/yv_pub.py).
#585-#587 action.yml empty/null values (false green), composite shell ""/branding "" (false red), runs.main trailing separator (UL, fixtures ul-min-*); comments on #507, #104.
#588-#589 artifact shims use newest-v4 inputs/outputs for older v4 tags (UM, fixtures um-min-dlv4, um-min-upout); comment on #99.
#590-#591 composite shell with leading blank runs; job defaults.run.shell at plan time has no github.job (UN, fixtures un-min-compshell, un-defs4); comments on #586, #162. UN finding 1 (composite run step without shell: runs earlier inner steps) not filed: ADR 0043 run-time classification.
#592-#594 expressions: number literals refused at load (main), github['Event_Name'] null (main regression of #530), server-rule hex/-0.0 wrap to Int32 (UP, fixtures up-min-*); comment on #530.
#595 main regression: npm-ci reuse never applies after setup-node (7344c279, ADR 0138) (UO main 4e2d132b sweep, findings/uo.md); status comments on #546-#576 (fixed on main: #572, #548; partly: #547, #569, #576).
UR (non-shimmed setup-dotnet / setup-rust-toolchain): no new bugs; comment on #209 (rustup override set on the user clone). setup-ruby not run (Windows Home unsupported; WSL writes ~/.gemrc).
#596-#603 shims use newest-tag inputs/outputs for older pinned tags (actionMajor only): checkout, setup-python, setup-go v3, setup-java, setup-uv, setup-bun v1, psf/black, setup-node (UQ, fixtures uq-min-*); comments on #50, #142, #121.
UH (real-world OSS workflows: 4 projects, fixtures uh-*, upstream LICENSE kept): no new bugs; comments on #200, #494, #429.
#604-#607 YAML: UTF-16 workflow keeps source text / if: 'false' runs, 1_0 underscores pass, hex floats, UTF-32 refused (US, fixtures us-min-*; us-min-utf16/utf32 without b are broken); comments on #167, #293, #106. Block-scalar if: literal = ADR 0088 limit, not filed.
UT (reuse layers on main 4e2d132b, findings/ut.md, driver ut_tool.py): no new bugs; comment on #595 (duplicate-legs also lost after setup-node).
#608-#609 Windows Git Bash without launcher: long HOME loses HOME\bin, empty HOMEPATH/USERPROFILE treated as unset (UU, fixtures uu-min-longhome2, uu-min-homepath).
#610 toolchains: local finds the node action runtime on the step PATH (GITHUB_PATH fake node, step env PATH) (UX, fixture ux-min-nodepath); comments on #500, #130, #64, #161. Note: ADR text "#N" refers to Sathvikar01/lci numbers.
#611 (UZ: .lci.yml vars names keep case; case-duplicate names pick a random value). UZ #175 comment skipped: fixed after 5b2d0a9 (c0b301c3).
#612-#614 (TA: uses: revision refs ~1/^/HEAD; action.yml dir beside action.yaml; NTFS chars in ref on Windows). TA #378/#206 comments skipped (closed after 5b2d0a9; #206 fixed on main). Branches fx/ta-* left as action library.
#615 (UY, main only from source: #137 job-output limit counts UTF-16 of values; GitHub 2 x UTF-8 of names+values). UY: comment on #99 (INPUT_ > 32766 warning on Windows); no other new bugs in size/count limits.
#616-#618 (UV: setup-bun multi-line bun-version; black output workflow commands not run; black no PYTHONIOENCODING on Windows). UV: comment on #354; #55/#320 skipped (ADR 0082). Unconfirmed: black summary.
#620 (TB: ::stop-commands:: token not unescaped / not masked). TB: problem matchers not tested (5b2d0a9 has no engine, #96; #356). fx/tb-pre must stay (self-ref action).
#621-#624 (TC: Windows --isolate slot keeps trailing dot/space names; hashFiles over dot/space/nul names; slot keeps read-only + case rename; Linux RUNNER_TEMP 0700). fx/tc-* with Windows-invalid names were published with xu_pub.py (cacheinfo).
#625-#627 (TD: payload commit message trailing whitespace not trimmed; event file \u003c escapes + LF on Windows; message not cut at 65535 bytes). fixtures/td-pay1 uses toJSON(github.event) (rule break; do not rerun it on GitHub).
#628 (TE: step continue-on-error from its own steps.<id>.outputs not seen). TE: status functions/outcome/conclusion/needs.result otherwise match.
#629-#630 (TF: environment name expression error runs green; environment.url expression error passes). TF: comment on #99 (invalid url warning). Env-level vars/secrets not applied is documented (Sathvikar01/lci#72).
#631 (TG: Windows drive-relative working-directory C:/D:a joined to workspace). TG: shell/working-directory matrix otherwise covered (XN, YY, YF, VT, WJ, ZK/XV) or matching. Git Bash converts LCI_STATE_DIR=/tmp/... for wsl: set MSYS2_ENV_CONV_EXCL.
UW (real-world round 2 JS/TS + Go: 4 upstream projects + plants): no new bugs; #272 comment skipped (fixed after 5b2d0a9). Branches fx/ta-a"b, fx/ta-a<b>, fx/ta-a|b (all at 412de8d6d4567dc7bf66a27127376bf28d66be50, #614 repro) DELETED 2026-12-09: a ref with NTFS-invalid chars breaks GitHub Windows checkouts that fetch all refs. Never push such branch names again; recreate only for a short #614 repro and delete at once.
#632 (TH: file command file held by another process at step end is applied in lci; GitHub fails). TH: heredoc/delimiter edges match; findings/th.md has a coverage map of file-command tests by wave.
TJ (local JS actions + real @actions/core): no new bugs. Note: harness started from Git Bash upper-cases Windows env names (Path->PATH) and sets HOME; not lci.
#633 (TL: --isolate sparse-checkout lines starting with - go after --). TL: invalid filter: nope:1 still passes on main by source reading (#147, closed after build) -> check in fix verification of #147. WSL has no git-lfs.
#634 (TK: job/step id starting with __ runs; GitHub refuses). TK: comment on #204 (expression job names: empty -> id, leading blanks trimmed).
#635 (TI: whitespace-only dispatch input is a value in lci). TI: tag filters/contexts match; a dispatch-only workflow on a non-default branch gets 404 -> add a push trigger and gate jobs on workflow_dispatch.
TM (fix verification #404-#480 on main 4b225af1): 66 fixed, #468 partly (Windows Unicode case = ADR 0024), #471 not checked (needs PR pushes), 0 regressions. Comments posted on #271 (moved --tag commits []) and #37 (skipped called job leg name).
#636-#637 (TN, main-only regressions on 4b225af1: Windows case-variant uses: copy fails (from #192 fix eca4d1a2); setup-go v7 1.22rc1 no match (from #141 fix 54443827)). TN: 67/72 fixed; comments on #536, #549 (partly), #595 (more evidence); #557 unverifiable while #595 open.
#639-#640 (TO, main-only regressions on 4b225af1: a call refused at plan time stops the whole run (from #317/#318 fixes); post of pre: node action in 2+ deep remote composite gets outer with: (from #385/#386 fixes)). TO: 97/107 fixed; comments on #317 #318 #385 #386 #320 #329 #343 #358 #341 #147 #121 #50.
#641 (TR, fix verification #233-#299 on main 4b225af1: 63 fixed, partly #237/#239/#243/#244 (comments posted); regression #641 post order in nested remote composite, from e4b2475f (#199 fix), ys-life2 job rnest).
TQ (fix verification #166-#232 on main 4b225af1: 60 fixed, partly #196 (comment posted), 0 regressions; not checked #188/#218/#222 (rules); note: setup-uv@v6 post step fails on GitHub without uv cache, lci runs no post (same on 5b2d0a9), not filed).
TS (fix verification #578-#618 on main be10d2c9: 39 fixed, partly #612 (effect tracked in #639, comment posted there), #614 not runnable (branches deleted); 0 new regressions; notes not filed: ${{ -Infinity }} refused by lci, head_commit.author gets an empty username).
#642 (TP, fix verification #32-#165 on main 4b225af1: 115 fixed, 3 fixed as reported gap (#50/#77/#141), partly #36/#55/#59/#70/#71/#89/#104/#121/#129 (comments posted); regression #642 toolkit cache version differs per-job RUNNER_TEMP, from 045e0a76 (#161 fix), zi-min-toolkit-cache; #143 not checked (writes %ProgramFiles%\Git); notes not filed: snapshot: on ubuntu-latest, toJSON(inputs) key order). CAMPAIGN STOPPED 2026-12-09 by the user.
#88 now also covers pwsh.exe/cmd.exe/path custom shells (fix-ups); #99 now also covers shim errors/warnings without annotations; #57 also covers pipenv/dotnet/java post-step cache checks.
#771 setup-java has no JDK download (enh), #772 no shims for rust-toolchain / setup-dotnet (enh), #777 setup-java does not put JAVA_HOME/bin on PATH and a java from GITHUB_PATH fails the step (LJ, fixtures lj-min-javapath, lj-min-javafake). Language batch on the laptop host (2026-12-14, lci 138b83f2, runs on fork Sathvikar01/lci-difftest): LJ Java 9 fixtures, LR Rust 10 (Windows legs with MSVC now covered), LN .NET 7, LB Ruby 6 (Linux only): no other new bugs. Not tested: Gradle (no local gradle), Ruby on Windows, setup-ruby with --hosted.
Notes: GitHub's default .NET SDK is 11; pwsh `2>&1` order is random on GitHub too; unset NO_COLOR/FORCE_COLOR before the harness (they reach the steps and change pwsh stderr colouring). findings/o_annot_cmp.py now reads DIFFTEST_REPO/DIFFTEST_DISTRO and drops "Process completed with exit code" on both sides.
Environment: host Git 2.55 (MINGW64) vs GitHub Git 2.56.1 (UCRT64): MSYSTEM/PATH diffs are environment. Do not run
fixtures that write into %ProgramFiles%\Git.
Tool cache note: ZA added go 1.19.4/1.20.13/1.21.4/1.22rc1, node 16.20.2/18.16.0/18.17.1, python 3.10.8 to both hosts' caches.
Host note: a Sophos proxy re-signs TLS for some hosts (npmmirror.com): environment, not lci. Multi-commit publish helpers: harness/u_pub.py, u_local.py. Dispatch helper: harness/q_dispatch.py.
Annotation compare helper: `python findings/o_annot_cmp.py <fixture>` (after `all`).
Note: `toJSON(secrets)` in a fixture makes the GitHub run `action_required` (no jobs); do not use it.
Harness: difftest.json may hold "exec": ["path"] (commit mode 100755) and "symlinks": {"link": "target"}.
Pushes use http.postBuffer=1 MiB and retry 3 times.
Harness: lci exit code -1 (no process: shim/expression/timeout failures) is no longer listed as an exit-code diff.
Known design, not bugs: setup-python venv (in_venv), setup-go exports GOROOT (ADR 0073), toJSON key order
(ADR 0117), checkout path: unsupported, remote actions skipped unless remote_actions: true, setup-node
registry-url ignored, node aliases lts/* use the host node. See also findings/*.md "Ruled out".
- Never `sleep` in the shell; use run_in_background and wait for the notification.
