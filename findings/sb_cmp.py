"""Side-by-side markers: python findings/sb_cmp.py <fixture> [linux|windows] [all]"""
import json, re, sys

fx = sys.argv[1]
side = sys.argv[2] if len(sys.argv) > 2 else 'linux'
show_all = len(sys.argv) > 3
base = 'out/' + fx + '/'
l = json.load(open(base + side + '.json', encoding='utf-8'))
g = json.load(open(base + 'gh.json', encoding='utf-8'))
osname = 'ubuntu-latest' if side == 'linux' else 'windows-latest'


def gh_jobs(d):
    res = {}
    def walk(x):
        if isinstance(x, dict):
            if 'markers' in x and 'name' in x:
                res[x['name']] = x['markers']
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(d)
    return res


gj = {k: v.get('markers', {}) for k, v in g['jobs'].items()}
red = lambda s: re.sub(r'(Ab1){6,}', '<A>', re.sub(r'(a1b2){5,}', '<H>', s))
for job, j in l['jobs'].items():
    if osname not in job:
        continue
    gm = gj.get(job)
    if gm is None:
        print('no gh job for', job, list(gj)[:5])
        continue
    lm = j['markers']
    for k in sorted(set(lm) | set(gm)):
        same = gm.get(k) == lm.get(k)
        if same and not show_all:
            continue
        print(('  ' if same else '!!'), job.split('/')[1][:20], k, 'GH', red(repr(gm.get(k))), 'LCI', red(repr(lm.get(k))))
