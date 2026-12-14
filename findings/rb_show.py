"""show.py <fixture> [job-substring]: compact per-job marker diffs, GitHub vs lci, per side."""
import json, os, sys

D = r'D:\Coding\lci-difftest\out'
name = sys.argv[1]
flt = sys.argv[2] if len(sys.argv) > 2 else ''
gh = json.load(open(os.path.join(D, name, 'gh.json'), encoding='utf-8'))
for side, osn in (('windows', 'windows'), ('linux', 'linux')):
    p = os.path.join(D, name, side + '.json')
    if not os.path.exists(p):
        print('##', side, 'missing'); continue
    loc = json.load(open(p, encoding='utf-8'))
    print('##', side, 'exit', loc['exit'], 'error', json.dumps(loc.get('error'))[:200])
    gj = {k: v for k, v in gh['jobs'].items() if v['os'] == osn}
    for k in sorted(set(gj) | set(loc['jobs'])):
        if flt and flt not in k:
            continue
        g, l = gj.get(k), loc['jobs'].get(k)
        if not g or not l:
            if l and 'os-mismatch' in (l.get('reason') or ''):
                continue
            print(' ', k, 'only', 'gh' if g else 'lci'); continue
        out = []
        if g['conclusion'] != l['conclusion']:
            out.append(f"concl {g['conclusion']}|{l['conclusion']} {l.get('reason','')}")
        gs = [s[1] for s in g['steps'] if not s[0].startswith(('Set up', 'Complete', 'Post '))]
        ls = [s[1] for s in l['steps']]
        if gs != ls:
            out.append(f'steps {gs}|{ls}')
        for m in sorted(set(g['markers']) | set(l['markers'])):
            a, b = g['markers'].get(m), l['markers'].get(m)
            if a != b:
                out.append(f'{m}: {a!r} | {b!r}')
        if out:
            print(' ', k)
            for o in out:
                print('     ', o[:300])
