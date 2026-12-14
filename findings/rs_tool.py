"""RS driver (copy of th_tool.py): like `difftest.py all`, one lci run at a time, private lci state dirs,
memory check.

python findings/rs_tool.py all|win|linux|gh|compare|publish|local <fixture>...
Windows: LCI_STATE_DIR/LCI_ACTIONS_DIR/DIFFTEST_WORK under %TEMP%/rs-scratch/*.
WSL: the same under /tmp/rs-*. Waits while free commit memory < 1500 MB.
RS_MAIN=1: run the main build (%TEMP%/rs-scratch/lci-main.exe, WSL /tmp/rs-lci-main) instead of the installed lci.
"""
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'harness'))
import difftest as H  # noqa: E402

TMP = os.path.join(tempfile.gettempdir(), 'rs-scratch')
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
MAIN = os.environ.get('RS_MAIN') == '1'


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    try:
        return int(out)
    except ValueError:
        return 0


def wait_mem():
    t0 = time.time()
    while True:
        f = free_mb()
        if f >= 1500:
            if time.time() - t0 > 5:
                print(f'memory: waited {int(time.time() - t0)} s, now {f} MB', flush=True)
            return
        print(f'memory: {f} MB free, waiting', flush=True)
        time.sleep(30)


def win(name):
    wait_mem()
    env = dict(os.environ, **GITENV)
    env['LCI_STATE_DIR'] = os.path.join(TMP, 'state')
    env['LCI_ACTIONS_DIR'] = os.path.join(TMP, 'actions')
    env['DIFFTEST_WORK'] = os.path.join(TMP, 'work')
    env['PATH'] = os.path.expanduser('~/.cargo/bin') + os.pathsep + env['PATH']
    if MAIN:
        env['LCI'] = os.path.join(TMP, 'lci-main.exe')
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'windows.json')
    subprocess.run([sys.executable, os.path.join(H.ROOT, 'harness', 'local.py'), H.URL, m['branch'], m['sha'], out]
                   + H.cfg(name).get('lci_args', []), check=True, env=env)
    runs = os.path.join(TMP, 'state', 'runs')
    last = max((os.path.join(runs, d) for d in os.listdir(runs)), key=os.path.getmtime)
    import shutil
    shutil.copy(os.path.join(last, 'result.json'), os.path.join(H.out_dir(name), 'windows-result.json'))
    print('win', name, 'done', flush=True)


def linux(name):
    wait_mem()
    m = H.meta(name)
    out = H.wsl_path(os.path.join(H.out_dir(name), 'linux.json'))
    script = H.wsl_path(os.path.join(H.ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in H.cfg(name).get('lci_args', []))
    src = H.wsl_path(os.path.join(TMP, 'lci-main-linux'))
    lci = (f"cp '{src}' /tmp/rs-lci-main && chmod +x /tmp/rs-lci-main || exit 1; export LCI=/tmp/rs-lci-main; "
           if MAIN else '')
    cmd = (f'export PATH={H.LINUX_PATH}; export DIFFTEST_WORK=/tmp/rs-work; {lci}'
           'export LCI_STATE_DIR=/tmp/rs-state LCI_ACTIONS_DIR=/tmp/rs-actions; '
           'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; cd /tmp || exit 1; '
           f"python3 '{script}' '{H.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}; "
           f"cp \"$(ls -td /tmp/rs-state/runs/*/ | head -1)result.json\" '{out[:-len('linux.json')]}linux-result.json'")
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', H.DISTRO, '--cd', '/tmp', '-e', 'bash', '-c', cmd], check=True, env=env)
    print('linux', name, 'done', flush=True)


def publish(name):
    os.environ.update(GITENV)
    H.publish(name)


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    steps = {'publish': [publish], 'win': [win], 'linux': [linux], 'gh': [H.gh], 'compare': [H.compare],
             'all': [publish, win, linux, H.gh, H.compare], 'local': [win, linux, H.compare]}[cmd]
    print('build:', 'main' if MAIN else 'installed', flush=True)
    for f in steps:
        for n in names:
            try:
                f(n)
            except Exception as e:  # keep going
                print('ERROR', f.__name__, n, e, flush=True)


if __name__ == '__main__':
    main()
