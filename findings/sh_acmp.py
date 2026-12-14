#!/usr/bin/env python3
"""SH: compare GitHub check-run annotations with the annotations of the newest SH lci run of a fixture.

  python findings/sh_acmp.py win|wsl <fx>...

lci runs: %TEMP%/sh-state/state/runs (win) or \\\\wsl.localhost\\Ubuntu-26.04\\var\\tmp\\sh-state\\state\\runs (wsl);
the run is the newest result.json with the sha of out/<fx>/meta.json. GitHub: the jobs of out/<fx>/gh.json for that OS.
Prints the (level, message) pairs only on one side, as counts. 'Process completed with exit code' is skipped.
"""
import collections, glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOISE = re.compile(r'^Process completed with exit code')
LEVEL = {'failure': 'error'}
side, fxs = sys.argv[1], sys.argv[2:]
RUNS = (os.path.join(os.environ['TEMP'], 'sh-state', 'state', 'runs') if side == 'win'
        else r'\\wsl.localhost\Ubuntu-26.04\var\tmp\sh-state\state\runs')
OS = 'windows' if side == 'win' else 'linux'


def norm(m):
    return re.sub(r'\s+', ' ', (m or '').strip())[:150]


for fx in fxs:
    gh = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json'), encoding='utf-8'))
    g = collections.Counter()
    for k, j in gh['jobs'].items():
        if j.get('os') != OS or not j.get('url'):
            continue
        jid = j['url'].rstrip('/').split('/')[-1]
        out = subprocess.run(['gh', 'api', '--paginate', f'repos/sankalphs/lci-difftest/check-runs/{jid}/annotations'],
                             capture_output=True, text=True, encoding='utf-8').stdout
        for a in json.loads(out or '[]'):
            if not NOISE.match(a['message'] or ''):
                g[(LEVEL.get(a['annotation_level'], a['annotation_level']), norm(a['message']))] += 1
    sha = json.load(open(os.path.join(ROOT, 'out', fx, 'meta.json'), encoding='utf-8'))['sha']
    cands = []
    for f in glob.glob(os.path.join(RUNS, '*', 'result.json')):
        try:
            if json.load(open(f, encoding='utf-8')).get('sha') == sha:
                cands.append(f)
        except (OSError, ValueError):
            continue
    if not cands:
        print(fx, side, 'no lci run')
        continue
    r = json.load(open(sorted(cands)[-1], encoding='utf-8'))
    res = r.get('result', r)
    lc = collections.Counter()
    for a in res.get('annotations', []):
        if not NOISE.match(a.get('message') or ''):
            lc[(a.get('level'), norm(a.get('message')))] += 1
    print(f'{fx} {side}: run {os.path.basename(os.path.dirname(sorted(cands)[-1]))} gh={sum(g.values())} lci={sum(lc.values())}')
    for k in sorted(set(g) | set(lc)):
        if g[k] != lc[k]:
            print(f'  gh={g[k]} lci={lc[k]} {k[0]}: {k[1]}')
