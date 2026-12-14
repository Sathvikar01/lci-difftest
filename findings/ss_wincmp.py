"""Compare all GitHub jobs (any OS label) with a Windows-host lci run (--os-policy all): conclusion and markers.
usage: python findings/ss_wincmp.py <fixture>..."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fx in sys.argv[1:]:
    d = os.path.join(ROOT, 'out', fx)
    g = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))['jobs']
    w = json.load(open(os.path.join(d, 'windows.json'), encoding='utf-8'))
    lj = w.get('jobs') or {}
    diffs = []
    for k in sorted(set(g) | set(lj)):
        a, b = g.get(k), lj.get(k)
        if not a or not b:
            diffs.append(f'{k}: only {"lci" if b else "GitHub"}')
            continue
        if a['conclusion'] != b['conclusion']:
            diffs.append(f'{k}: conclusion GH={a["conclusion"]} lci={b["conclusion"]}')
        for m in sorted(set(a['markers']) | set(b.get('markers', {}))):
            if a['markers'].get(m) != b.get('markers', {}).get(m):
                diffs.append(f'{k} {m}: GH={a["markers"].get(m)!r} lci={b.get("markers", {}).get(m)!r}')
    print(f'== {fx} (lci exit {w.get("exit")}, {len(lj)} lci jobs, {len(g)} GH jobs)')
    print('\n'.join(d[:200] for d in diffs) or 'MATCH')
