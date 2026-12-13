"""SD: print per-case markers of gh/windows/linux side by side, only rows that differ (or all with -a).
usage: python findings/sd_show.py <fixture> [-a]"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name, show_all = sys.argv[1], '-a' in sys.argv
d = os.path.join(ROOT, 'out', name)


def load(f):
    p = os.path.join(d, f)
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


gh, win, lin = load('gh.json'), load('windows.json'), load('linux.json')


def jobs(x):
    return x.get('jobs', {}) if isinstance(x, dict) else {}


for osname, loc in (('windows', win), ('ubuntu', lin)):
    for job, g in sorted(jobs(gh).items()):
        if osname + '-latest' not in job and ('windows' in job or 'ubuntu' in job):
            continue
        l = jobs(loc).get(job)
        if l is None:
            print(f'{osname} {job}: no lci job')
            continue
        gm, lm = g.get('markers', {}), l.get('markers', {})
        keys = sorted(set(gm) | set(lm))
        rows = [(k, gm.get(k), lm.get(k)) for k in keys if show_all or gm.get(k) != lm.get(k)]
        if g.get('conclusion') != l.get('conclusion') or rows:
            print(f"{osname} {job}: gh={g.get('conclusion')} lci={l.get('conclusion')}")
            for k, a, b in rows:
                print(f'    {k}: gh={a!r} lci={b!r}')
for osname, loc in (('windows', win), ('linux', lin)):
    gaps = [x for x in loc.get('gaps', []) if x.get('reason') != 'skip:os-mismatch']
    if gaps:
        print(osname, 'gaps:', json.dumps(gaps)[:1500])
