#!/usr/bin/env python3
"""Compare GitHub markers (gh.json) with sc_wfloop output (<side>_wf.json) per workflow and leg."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, side = sys.argv[1], sys.argv[2]
o = os.path.join(ROOT, 'out', name)
g = json.load(open(os.path.join(o, 'gh.json'), encoding='utf-8'))
w = json.load(open(os.path.join(o, side + '_wf.json'), encoding='utf-8'))
osn = 'windows' if side.startswith('win') else 'linux'
cases = {}
cp = os.path.join(ROOT, 'fixtures', name, 'cases.json')
if os.path.exists(cp):
    cases = json.load(open(cp, encoding='utf-8'))
n = 0
for wf, r in sorted(w.items()):
    for leg, (st, reason, err, marks) in sorted(r.get('jobs', {}).items()):
        gk = wf + '/' + leg
        gj = g['jobs'].get(gk)
        if gj is None or gj['os'] != osn:
            continue
        gst = [s for s in gj['steps'] if s[0] not in ('Set up job', 'Complete job') and not s[0].startswith('Post ')]
        print(f'== {gk}: GitHub {gj["conclusion"]} lci {st} {reason} {err[:100]}')
        for k in sorted(set(gj['markers']) | set(marks)):
            gv, lv = gj['markers'].get(k), marks.get(k)
            if gv != lv:
                n += 1
                ck = k[2:] if k.startswith('s_') else k
                print(f'  {k}: GitHub={gv!r} lci={lv!r}   expr: {cases.get(ck, "")}')
print('diffs', n)
