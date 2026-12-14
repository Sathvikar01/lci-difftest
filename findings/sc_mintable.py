#!/usr/bin/env python3
"""Per workflow file of a minimal fixture: GitHub vs lci main (Windows, Linux) vs lci 5b2d0a9 (Windows).
Usage: python findings/sc_mintable.py <fixture>..."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(p):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def side(r):
    if not r:
        return 'n/a'
    s = f"exit {r.get('exit')}"
    if r.get('code'):
        s += f" {r['code']}: {(r.get('msg') or '')[:160]}"
    for leg, v in sorted(r.get('jobs', {}).items()):
        st, reason, err, marks = v
        s += f"\n      [{leg}] {st} {reason} {err[:160]} {json.dumps(marks, ensure_ascii=False)[:200]}"
    return s


for name in sys.argv[1:]:
    o = os.path.join(ROOT, 'out', name)
    g, e = load(os.path.join(o, 'gh.json')), load(os.path.join(o, 'gh_errors.json'))
    W, L, O = (load(os.path.join(o, f'{s}_wf.json')) for s in ('windows', 'linux', 'old'))
    print(f'#### {name}')
    runs = {r['path'].split('/')[-1]: r for r in g.get('runs', [])}
    files = sorted(set(W) | set(L) | set(runs))
    for f in files:
        r = runs.get(f)
        if r is None:
            gh = 'NO RUN'
        else:
            jobs = [(k.split('/', 1)[1], j['conclusion'], j['markers']) for k, j in g['jobs'].items() if k.split('/')[0] == f]
            if not jobs:
                gh = f"INVALID ({r['conclusion']}) {r['id']}: " + ' | '.join(x[:220] for x in e.get(f, []))
            else:
                gh = f"{r['id']} " + '; '.join(f"[{a}] {c} {json.dumps(m, ensure_ascii=False)[:200]}" for a, c, m in sorted(jobs))
        print(f'== {f}\n  GH : {gh}\n  WIN: {side(W.get(f))}\n  LIN: {side(L.get(f))}\n  OLD: {side(O.get(f))}')
