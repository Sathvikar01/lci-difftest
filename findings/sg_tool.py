#!/usr/bin/env python3
"""SG helper (copy of sg_tool.py): run fixtures with lci on a PRIVATE tool cache (LCI_TOOL_CACHE) on both hosts.

usage: python findings/sg_tool.py run <fx>...     publish, win+linux on the private caches, gh, compare
       python findings/sg_tool.py local <fx>...   win+linux only (fixture already published), then compare
       python findings/sg_tool.py win <fx>...     windows only (+ compare)
       python findings/sg_tool.py linux <fx>...   linux only (+ compare)
       python findings/sg_tool.py gh <fx>...      wait for GitHub, then compare
       python findings/sg_tool.py wipe            delete both private caches and share dirs

Windows private cache: %TEMP%\\sg-tc ; WSL private cache: /var/tmp/sg-tc (disk, not tmpfs).
SG_HOSTSHARE (%TEMP%\\sg-share, /var/tmp/sg-share) is set in the host env of lci only: the fixture
env step then puts package stores / module caches there (shared by legs, saves downloads); on GitHub
it is unset and they go under runner.temp.
Seeded by copy (never links) from the shared cache: SEED_* lists below.
git runs with http.postBuffer=1 MiB (host global is 1000 MB, #571).
"""
import os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as h  # noqa: E402

WIN_TC = os.path.join(tempfile.gettempdir(), 'sg-tc')
WIN_SHARE = os.path.join(tempfile.gettempdir(), 'sg-share')
UVBIN = os.path.join(tempfile.gettempdir(), 'sg', 'uvbin')
WSL_TC = '/var/tmp/sg-tc'
WSL_SHARE = '/var/tmp/sg-share'
WIN_SHARED = os.path.join(os.environ['LOCALAPPDATA'], 'lci', 'toolcache')
SEED_WIN = [('node', '24.24.0'), ('go', '1.24.13')]
SEED_WSL = [('node', '24.24.0'), ('go', '1.24.13')]
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
os.environ.update(GITENV)


def wsl(cmd):
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', h.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)


def seed_win():
    for tool, v in SEED_WIN:
        dst = os.path.join(WIN_TC, tool, v)
        if not os.path.exists(dst):
            shutil.copytree(os.path.join(WIN_SHARED, tool, v), dst, symlinks=True)


def win(name):
    seed_win()
    os.makedirs(WIN_SHARE, exist_ok=True)
    os.environ['LCI_TOOL_CACHE'] = WIN_TC
    os.environ['SG_HOSTSHARE'] = WIN_SHARE
    old_path = os.environ['PATH']
    # Portable uv 0.13.15 (same as WSL and GitHub) first on PATH for this lci run only; host uv is 0.8.13.
    os.environ['PATH'] = UVBIN + os.pathsep + old_path
    try:
        h.win(name)
    finally:
        os.environ['PATH'] = old_path
        del os.environ['LCI_TOOL_CACHE']
        del os.environ['SG_HOSTSHARE']


def linux(name):
    m = h.meta(name)
    out = h.wsl_path(os.path.join(h.out_dir(name), 'linux.json'))
    script = h.wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in h.cfg(name).get('lci_args', []))
    seed = ''.join(f'[ -d {WSL_TC}/{t}/{v} ] || {{ mkdir -p {WSL_TC}/{t}; cp -a "$HOME/.cache/lci/toolcache/{t}/{v}" {WSL_TC}/{t}/; }}; '
                   for t, v in SEED_WSL)
    gitenv = ' '.join(f'export {k}={v};' for k, v in GITENV.items())
    # WSL sets NAME to the host name; GitHub runners have no NAME (caarlos0/env tests read it).
    wsl(f'set -e; unset NAME; {seed}mkdir -p {WSL_SHARE}; export PATH={h.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; '
        f'export LCI_TOOL_CACHE={WSL_TC}; export SG_HOSTSHARE={WSL_SHARE}; {gitenv} '
        f"cd ~; python3 '{script}' '{h.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    print('linux', name, 'done (private tool cache)')


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'wipe':
        shutil.rmtree(WIN_TC, ignore_errors=True)
        shutil.rmtree(WIN_SHARE, ignore_errors=True)
        wsl(f'chmod -R u+w {WSL_SHARE} 2>/dev/null; rm -rf {WSL_TC} {WSL_SHARE}')
        return
    if cmd not in ('run', 'local', 'win', 'linux', 'gh'):
        sys.exit(__doc__)
    if cmd == 'run':
        for n in names:
            h.publish(n)
    for n in names:
        if cmd in ('run', 'local', 'win'):
            try:
                win(n)
            except Exception as e:  # keep going to the linux leg
                print('win failed', n, e)
        if cmd in ('run', 'local', 'linux'):
            try:
                linux(n)
            except Exception as e:
                print('linux failed', n, e)
    for n in names:
        if cmd in ('run', 'gh'):
            h.gh(n)
        h.compare(n)


if __name__ == '__main__':
    main()
