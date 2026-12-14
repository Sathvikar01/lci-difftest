# Findings lb (Ruby: custom `shell: ruby {0}`, bundler, rake/minitest, rubocop, remote setup-ruby)

lci 0.1.1-1907-g138b83f2 (Windows and WSL Ubuntu 24.04). Host: GitHub URLs are on the fork Sathvikar01/lci-difftest.

## Result

No new lci bug. Every fixture matches on Linux except two environment/known items (see Ruled out).
All fixtures are ubuntu-latest only: the Windows host has no Ruby and ruby/setup-ruby does not support it, so the
Windows legs are `skip:os-mismatch` (MATCH, 0 jobs).

## Fixtures

| fixture | what | windows | linux | GitHub run |
|---|---|---|---|---|
| lb-shell | `shell: ruby {0}`: exit 3 / abort / raise / exit false / exit(-1) / exit(256) / exit! / syntax error / at_exit exit 9, `ruby -w`, stdin, env (empty, quoting), GITHUB_OUTPUT/ENV from Ruby, `::notice/::warning/::error`, add-mask, working-directory, UTF-8, job RUBYOPT/RUBYLIB; annotations compared by hand (exit-code annotations x8 and the three commands match) | MATCH (ubuntu-only, skipped) | 2 env diffs (cwd basename, host Ruby minor): ruled out | https://github.com/Sathvikar01/lci-difftest/actions/runs/49324372281 |
| lb-shell2 | custom shell template forms: args after `{0}`, `ruby -s`, tab/extra spaces, `-r` flags, `-e` in template, absolute path, `/usr/bin/env ruby`, `{0} {0}`, no `{0}`, heredoc + `${{ }}` | MATCH (skipped) | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49325250124 |
| lb-bundle | default mode (setup-ruby skipped, gap): bundle install, `bundle exec` exit status propagation (exit 3, abort, raise, missing command, rake task failure, unknown task), `BUNDLE_GEMFILE` (alt / missing), bundle check/list/config/unknown subcommand, pipe status, planted `rake = 99.0.0` install failure (exit 7), failing minitest via rake | MATCH (skipped) | MATCH (only the known setup-ruby gap: `setup.outcome` skipped) | https://github.com/Sathvikar01/lci-difftest/actions/runs/49325914636 |
| lb-rake | rake/minitest failure and error, skip, `ruby` exit/signal (KILL/INT/TERM), SIGPIPE/EPIPE, gem install of a missing gem, require failure, locale/encoding/env facts (CI, LANG, BUNDLE_*, GEM_HOME, RUBYOPT, RUBYLIB, TTY), `if: always()` after failure | MATCH (skipped) | 1 diff `rb.minor` 3.3 vs 3.2: ruled out | https://github.com/Sathvikar01/lci-difftest/actions/runs/49325925467 |
| lb-rubocop | `gem install rubocop` into GEM_HOME (default mode), `--format github` annotations (10 offenses), json format, autocorrect exit code, c-o-e + final failure | MATCH (skipped) | MATCH (annotations compared with a patched copy of o_annot_cmp.py: same 10 offense annotations and exit-code annotations) | https://github.com/Sathvikar01/lci-difftest/actions/runs/49324407528 |
| lb-remote | `remote_actions: true`, setup-ruby `ruby-version: '3.3'` + `.ruby-version`, job `ImageOS: ubuntu24`, then `shell: ruby {0}` and `rake` using the Ruby from setup-ruby's PATH, `ruby-prefix` output | MATCH (skipped) | MATCH | https://github.com/Sathvikar01/lci-difftest/actions/runs/49325262166 |

6 fixtures, 0 findings. lb-bundle and lb-rake were first run with a bug in my `t.sh` helper (`out=$(cmd)` under `bash -e`
aborted at the first failing command, same on both sides); fixed and rerun, the numbers above are from the rerun
(37 and 65 markers compared).

## Ruled out

- `rb.minor` / `o.rv` 3.3 vs 3.2: GitHub ubuntu-latest has Ruby 3.3 preinstalled, WSL apt has 3.2.3. Environment.
- `env.cwd`: workspace directory name (`lci-difftest` vs `fx_lb-shell-...`). Environment.
- `setup.outcome` skipped in default mode: setup-ruby has no shim (#772); a gap, reported as `skip:unknown-action`.
- bundler on GitHub ubuntu-latest is not on PATH without setup-ruby (exit 127); WSL needed `apt install bundler` (done by
  me, as root). Not an lci bug. `/opt/hostedtoolcache/Ruby` was created for the remote run (owner sathvik).
- The harness helper `findings/o_annot_cmp.py` hard-codes `Ubuntu-26.04` and `sankalphs/lci-difftest`; on this host it
  needs a patched copy. Its NOISE filter drops GitHub's "Process completed with exit code N." but not lci's, so it
  lists them as "only lci": a helper artifact (GitHub makes them too, checked via the check-run API).
- Not retested, known: #45 (gems in shared Ruby prefix), #209 (~/.gemrc), #68 (ImageOS only with --hosted; lb-remote sets
  `ImageOS` in the workflow to get past it), #772, #161, #165 (shell without `{0}` now fails only that step: matches),
  #689 (`{0}` in program word), #331 (relative shell).
- `--hosted` run of setup-ruby (ImageOS from lci) was not tried: needs a Linux host as user `runner`.
