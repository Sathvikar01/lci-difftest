"""Table of ss-mx include/exclude cases: which include tags merged into the original leg, and the leg values.

usage: python findings/ss_mxtab.py <fixture> [linux|windows]
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx = sys.argv[1]
side = sys.argv[2] if len(sys.argv) > 2 else 'linux'
d = os.path.join(ROOT, 'out', fx)
g = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))['jobs']
l = json.load(open(os.path.join(d, side + '.json'), encoding='utf-8'))
lj = l.get('jobs') or l.get('result', {}).get('jobs') or {}


def legs(jobs):
    out = {}
    for k, v in jobs.items():
        m = re.match(r'.*/(\w+)-(\d+)$', k)
        if not m:
            continue
        mk = v.get('markers', {})
        jid = m.group(1)
        out.setdefault(jid, []).append((int(m.group(2)), mk.get(jid + '.a', '?'), mk.get(jid + '.tags', '')))
    return {k: sorted(v) for k, v in out.items()}


G, L = legs(g), legs(lj)
for jid in sorted(set(G) | set(L)):
    gs = ' '.join(f'{a}[{t}]' for _, a, t in G.get(jid, []))
    ls = ' '.join(f'{a}[{t}]' for _, a, t in L.get(jid, []))
    flag = 'SAME' if gs == ls else 'DIFF'
    print(f'{flag} {jid}\n  GH : {gs}\n  lci: {ls}')
