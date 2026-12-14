#!/usr/bin/env python3
"""RG helper (copy of uw_envstep.py): insert the 'rg caches under runner.temp' step as the first step of every job.

usage: python findings/uw_envstep.py <workflow.yml>...
The runner context is not allowed in workflow- or job-level env:, so a first step writes
GITHUB_ENV. Tool caches go under RUNNER_TEMP; package stores and module caches go under
RG_HOSTSHARE when it is set (only in lci's host env, see sg_tool.py), else under RUNNER_TEMP.
Linux legs get HOME=$RUNNER_TEMP/home (golangci-lint-action extracts into HOME, codecov runs
git config --global and gpg --import). Windows legs get APPDATA/LOCALAPPDATA under RUNNER_TEMP
(go telemetry, npm/pnpm defaults). All legs get GIT_CONFIG_GLOBAL under RUNNER_TEMP.
"""
import re, sys

STEP = '''- name: rg caches under runner.temp
  shell: bash
  run: |
    t="$RUNNER_TEMP"; s="${RG_HOSTSHARE:-$RUNNER_TEMP}"
    for kv in npm_config_cache=npm-cache YARN_CACHE_FOLDER=yarn-cache npm_config_cache_dir=pnpm-cache npm_config_state_dir=pnpm-state GOCACHE=gocache GOLANGCI_LINT_CACHE=golangci-lint-cache GIT_CONFIG_GLOBAL=gitconfig; do
      echo "${kv%%=*}=$t/${kv#*=}" >> "$GITHUB_ENV"
    done
    for kv in npm_config_store_dir=pnpm-store pnpm_config_store_dir=pnpm-store GOPATH=gopath GOMODCACHE=gomodcache; do
      echo "${kv%%=*}=$s/${kv#*=}" >> "$GITHUB_ENV"
    done
    for kv in UV_CACHE_DIR=uv-cache UV_TOOL_DIR=uv-tools UV_TOOL_BIN_DIR=uv-tool-bin UV_PYTHON_INSTALL_DIR=uv-python UV_PYTHON_BIN_DIR=uv-python-bin PRE_COMMIT_HOME=pre-commit DENO_DIR=deno-dir PIP_CACHE_DIR=pip-cache VIRTUALENV_OVERRIDE_APP_DATA=venv-appdata XDG_CACHE_HOME=xdg-cache XDG_DATA_HOME=xdg-data XDG_CONFIG_HOME=xdg-config; do
      echo "${kv%%=*}=$t/${kv#*=}" >> "$GITHUB_ENV"
    done
    echo "UV_PYTHON_INSTALL_REGISTRY=0" >> "$GITHUB_ENV"
    echo "$t/uv-tool-bin" >> "$GITHUB_PATH"; echo "$t/uv-python-bin" >> "$GITHUB_PATH"
    if [ "$RUNNER_OS" = Windows ] && [ -n "$TEST_RESULTS" ]; then echo "TEST_RESULTS=$t/test-results" >> "$GITHUB_ENV"; fi
    if [ "$RUNNER_OS" = Linux ]; then
      mkdir -p "$t/home"; echo "HOME=$t/home" >> "$GITHUB_ENV"
    fi
    if [ "$RUNNER_OS" = Windows ]; then
      mkdir -p "$t/appdata" "$t/localappdata"
      echo "APPDATA=$(cygpath -w "$t/appdata")" >> "$GITHUB_ENV"
      echo "LOCALAPPDATA=$(cygpath -w "$t/localappdata")" >> "$GITHUB_ENV"
    fi
'''


def main():
    for p in sys.argv[1:]:
        lines = open(p, encoding='utf-8').read().split('\n')
        out, i = [], 0
        while i < len(lines):
            out.append(lines[i])
            if re.match(r'^\s*steps:\s*$', lines[i]) and 'rg caches' not in (lines[i + 1] if i + 1 < len(lines) else ''):
                j = i + 1
                while not lines[j].strip():
                    j += 1
                ind = re.match(r'^(\s*)', lines[j]).group(1)
                out += [ind + s if s else s for s in STEP.rstrip('\n').split('\n')]
            i += 1
        open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
        print('ok', p)


if __name__ == '__main__':
    main()
