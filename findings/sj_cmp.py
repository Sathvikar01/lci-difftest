"""Early compare of DIFF markers and exit codes: GitHub job logs vs one lci side.
Usage: python findings/sj_cmp.py <fixture> <windows|linux> [key regex]"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sankalphs/lci-difftest'
fx, side = sys.argv[1], sys.argv[2]
kre = re.compile(sys.argv[3] if len(sys.argv) > 3 else '.')
OSN = {'windows': 'Windows', 'linux': 'Linux'}[side]
TS = re.compile(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ')
EXIT = re.compile(r'##\[error\]Process completed with exit code (-?\d+)')


def gh_logs():
    run = json.loads(subprocess.run(['gh', 'run', 'list', '-R', REPO, '--branch', 'fx/' + fx, '--limit', '1', '--json',
                                     'databaseId'], capture_output=True, text=True).stdout)[0]['databaseId']
    jobs = json.loads(subprocess.run(['gh', 'run', 'view', str(run), '-R', REPO, '--json', 'jobs'], capture_output=True,
                                     text=True, encoding='utf-8').stdout)['jobs']
    marks, codes = {}, {}
    for j in jobs:
        lab = ' '.join(j.get('labels') or [])
        log = subprocess.run(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["databaseId"]}/logs'],
                             capture_output=True, text=True, encoding='utf-8', errors='replace').stdout
        for ln in log.splitlines():
            ln = TS.sub('', ln).strip()
            if ln.startswith('DIFF::') and '=' in ln:
                k, v = ln[6:].split('=', 1)
                marks[k] = v
            m = EXIT.search(ln)
            if m:
                codes.setdefault(j['name'], []).append(int(m.group(1)))
    return run, marks, codes


run, gm, gc = gh_logs()
loc = json.load(open(os.path.join(ROOT, 'out', fx, side + '.json'), encoding='utf-8'))
lm, lc = {}, {}
for k, j in loc['jobs'].items():
    ms = j.get('markers') or {}
    for m, v in (ms.items() if isinstance(ms, dict) else ms):
        lm[m] = v
    if j.get('exit_codes'):
        lc[k.split('/', 1)[1]] = j['exit_codes']
print('GitHub run', run)
for k in sorted(set(gm) | set(lm)):
    if not kre.search(k):
        continue
    if k in lm or (k not in lm and any(k.startswith(p) for p in {x.split('_')[0] + '_' for x in lm})):
        flag = '   ' if gm.get(k) == lm.get(k) else 'XX '
        print(flag, k, 'gh=' + str(gm.get(k)), 'lci=' + str(lm.get(k)))
for name in sorted(set(lc) | {n for n in gc}):
    if name in lc or name in loc['jobs']:
        print('codes', name, 'gh=' + str(gc.get(name)), 'lci=' + str(lc.get(name)))
