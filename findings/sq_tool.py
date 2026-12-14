#!/usr/bin/env python3
"""SQ driver: harness publish/gh/compare, but lci legs with a private LCI_ACTIONS_DIR and LCI_STATE_DIR.

  sq_tool.py all <fixture>...    publish, win, linux, gh, compare (one lci run at a time)
  sq_tool.py win|linux|gh|compare <fixture>...
Windows: %TEMP%/sq/{state,work}, actions %TEMP%/sq-actions. WSL: /tmp/sq/{actions,state,work}. Delete with: sq_tool.py clean
"""
import os, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as H  # noqa: E402

TMP = os.path.join(tempfile.gettempdir(), 'sq')
GITCFG = dict(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
WSL_SH = os.path.join(TMP, 'wsl_run.sh')


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def wait_mem():
    t0 = time.time()
    while (m := free_mb()) < 1500:
        print(f'[mem] free commit {m} MB < 1500, waiting', flush=True)
        time.sleep(30)
    if time.time() - t0 > 5:
        print(f'[mem] waited {int(time.time() - t0)} s', flush=True)
    print(f'[mem] free commit {m} MB', flush=True)


def win(name):
    wait_mem()
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'windows.json')
    env = dict(os.environ, **GITCFG, LCI_ACTIONS_DIR=os.path.join(tempfile.gettempdir(), 'sq-actions'),
               LCI_STATE_DIR=os.path.join(TMP, 'state'), DIFFTEST_WORK=os.path.join(TMP, 'work'),
               PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH'])
    subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'local.py'), H.URL, m['branch'], m['sha'], out]
                   + H.cfg(name).get('lci_args', []), check=True, env=env)
    print('win', name, 'done', flush=True)


def linux(name):
    wait_mem()
    os.makedirs(TMP, exist_ok=True)
    with open(WSL_SH, 'w', newline='\n') as f:
        f.write('#!/bin/bash\n'
                f'export PATH={H.LINUX_PATH}\n'
                'export DIFFTEST_WORK=/tmp/sq/work LCI_ACTIONS_DIR=/tmp/sq/actions LCI_STATE_DIR=/tmp/sq/state\n'
                'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576\n'
                'mkdir -p /tmp/sq && cd ~ && exec python3 "$@"\n')
    m = H.meta(name)
    args = [H.wsl_path(os.path.join(ROOT, 'harness', 'local.py')), H.URL, m['branch'], m['sha'],
            H.wsl_path(os.path.join(H.out_dir(name), 'linux.json'))] + H.cfg(name).get('lci_args', [])
    subprocess.run(['wsl', '-d', H.DISTRO, 'bash', H.wsl_path(WSL_SH)] + args, check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux', name, 'done', flush=True)


def clean():
    subprocess.run(['wsl', '-d', H.DISTRO, 'rm', '-rf', '/tmp/sq'])
    H.rmtree_rw(TMP)
    H.rmtree_rw(os.path.join(tempfile.gettempdir(), 'sq-actions'))
    print('cleaned', TMP, 'and WSL /tmp/sq')


def run_all(names):
    for n in names:
        H.publish(n)
    for n in names:
        try:
            win(n)
        except subprocess.CalledProcessError as e:
            print('win failed', n, e, flush=True)
        try:
            linux(n)
        except subprocess.CalledProcessError as e:
            print('linux failed', n, e, flush=True)
    for n in names:
        H.gh(n)
        H.compare(n)


if __name__ == '__main__':
    os.environ.update(GITCFG)
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'clean':
        clean()
    elif cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'win': win, 'linux': linux, 'gh': H.gh, 'compare': H.compare, 'publish': H.publish}[cmd](n)
