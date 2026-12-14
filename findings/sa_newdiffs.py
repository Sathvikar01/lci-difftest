#!/usr/bin/env python3
"""List diff lines that are new in the SA rerun on sides that already differed (old DIFF, new DIFF)."""
import json, os, re
T = os.environ.get('SA_WORK', 'D:/Coding/sa-work')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
prog = json.load(open(os.path.join(ROOT, 'findings', 'sa_progress.json')))


def parse(p):
    out = {}
    if not os.path.exists(p):
        return out
    txt = open(p, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'^## (windows|linux) .*?\n\n(.*?)(?=^## |\Z)', txt, re.M | re.S):
        items = set()
        for line in m.group(2).splitlines():
            if line.startswith('- '):
                items.add(re.sub(r'\s+', ' ', line).strip())
        out[m.group(1)] = items
    return out


for k, v in prog.items():
    o = parse(os.path.join(ROOT, 'out', k, 'report.md'))
    n = parse(os.path.join(T, 'sa-new', k, 'report.md'))
    for s in ('windows', 'linux'):
        if v['old'].get(s) == 'DIFF' and v.get('new', {}).get(s) == 'DIFF':
            new = sorted(n.get(s, set()) - o.get(s, set()))
            gone = len(o.get(s, set()) - n.get(s, set()))
            if new:
                print(f'{k} {s} new={len(new)} gone={gone} | ' + ' || '.join(x[:200] for x in new[:3]))
