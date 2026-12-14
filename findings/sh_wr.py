#!/usr/bin/env python3
"""sh (copy of tp_wr.py): rerun the x-min-wr workflow_run replays (#125, #126) with the main build.

Usage: python findings/tp_wr.py win|wsl|compare
Plans: out/x-min-wr-wfrun/plan-{win,linux}.json (+ --parallel 1).
Output: out/sh-main/x-min-wr-wfrun/{windows,linux}.json and report.md.
"""
import json, os, shutil, subprocess, sys

ROOT = 'D:/Coding/lci-difftest'
sys.path.insert(0, ROOT + '/harness')
import difftest as D  # noqa: E402

TEMP = os.environ['TEMP']
FX = 'x-min-wr'
SRC = f'{ROOT}/out/{FX}-wfrun'
DST = f'{ROOT}/out/sh-main/{FX}-wfrun'
os.makedirs(DST, exist_ok=True)
m = D.meta(FX)
script = ROOT + '/harness/x_wfrun.py'


def plan(host):
    p = json.load(open(f'{SRC}/plan-{host}.json', encoding='utf-8'))
    for s in p:
        s['args'] = s['args'] + ['--parallel', '1']
    out = f'{DST}/plan-{host}.json'
    json.dump(p, open(out, 'w', encoding='utf-8'), indent=1)
    return out


side = sys.argv[1]
if side == 'win':
    env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
    env['PATH'] = os.path.join(TEMP, 'sh-bin') + os.pathsep + os.path.expanduser('~/.cargo/bin') + os.pathsep + env['PATH']
    env['LCI'] = os.path.join(TEMP, 'sh-bin', 'lci.exe')
    env['DIFFTEST_WORK'] = os.path.join(TEMP, 'sh-work-wr')
    for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
        env[k] = ''+os.path.join(TEMP,'sh-state-wr','')+'' + sub
    subprocess.run([sys.executable, script, 'local', m['branch'], m['sha'], plan('win'), f'{DST}/windows.json'],
                   env=env, timeout=3600)
elif side == 'wsl':
    S = '/var/tmp/sh-state-wr'
    cmd = ('export PATH=/tmp/sh-bin:' + D.LINUX_PATH + '; export LCI=/tmp/sh-bin/lci; '
           f'export LCI_STATE_DIR={S}/state LCI_TOOL_CACHE={S}/tools LCI_ACTIONS_DIR={S}/actions; '
           'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; '
           'export DIFFTEST_WORK=/var/tmp/sh-work-wr; mkdir -p /var/tmp/sh-work-wr; cd ~; '
           f"timeout 3600 python3 '{D.wsl_path(script)}' local '{m['branch']}' '{m['sha']}' "
           f"'{D.wsl_path(plan('linux'))}' '{D.wsl_path(DST + '/linux.json')}'")
    subprocess.run(['wsl', '-d', D.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd],
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'), timeout=3700)
else:
    import x_wfrun
    shutil.copy(f'{SRC}/gh.json', f'{DST}/gh.json')
    orig = D.out_dir
    D.out_dir = lambda name: DST if name == FX + '-wfrun' else orig(name)
    x_wfrun.compare(FX)
print('done', side, flush=True)
