"""SD: print GitHub job URL and the error/warning lines of the cases given.
usage: python findings/sd_ghlog.py <fixture> <case>..."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f, cases = sys.argv[1], sys.argv[2:]
d = os.path.join(ROOT, 'out', f)
g = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
for k, v in sorted(g['jobs'].items()):
    if '(' not in k:
        continue
    c = k.split(', ')[1].rstrip(')')
    if c not in cases:
        continue
    jid = v['url'].rstrip('/').split('/')[-1]
    out = []
    p = os.path.join(d, f'gh-{jid}.log')
    if os.path.exists(p):
        for l in open(p, encoding='utf-8', errors='replace'):
            if re.search(r'##\[(error|warning)\]|Unexpected input', l):
                l = re.sub(r'^\S+Z ', '', l.strip())
                out.append(l[:260])
    print(k.split('(')[1][:-1], v['url'])
    for l in out[:6]:
        print('   ', l)
