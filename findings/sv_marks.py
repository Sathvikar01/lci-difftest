"""Collate DIFF markers and job conclusions of a harness fixture: python findings/sv_marks.py <fx> [--all]
Prints, per marker key, the GitHub / Windows / Linux values (one value per side, the set if legs differ),
only keys that differ unless --all. Also prints per workflow file: GitHub run conclusion and job count."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx = sys.argv[1]
d = os.path.join(ROOT, 'out', fx)


def load(n):
    p = os.path.join(d, n)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else None


sides = {'gh': load('gh.json'), 'win': load('windows.json'), 'lin': load('linux.json')}
vals = {}
for s, data in sides.items():
    if not data:
        continue
    for jk, jb in data['jobs'].items():
        for k, v in (jb.get('markers') or {}).items():
            vals.setdefault(k, {}).setdefault(s, set()).add(v)
for k in sorted(vals):
    row = vals[k]
    g = row.get('gh')
    show = '--all' in sys.argv
    for s in ('win', 'lin'):
        if s in row and row[s] != g:
            show = True
    if show:
        print(k, '| gh=', sorted(g) if g else None, '| win=', sorted(row.get('win', [])) or None,
              '| lin=', sorted(row.get('lin', [])) or None)
g = sides['gh']
if g:
    runs = g.get('runs') or {}
    for wf, r in sorted(runs.items()) if isinstance(runs, dict) else []:
        print('RUN', wf, r.get('conclusion'), r.get('url', ''))
