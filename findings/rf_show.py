"""rf: per job: conclusion and marker counts on GitHub and lci; steps that differ.
Usage: python rf_show.py <fixture> [windows|linux]"""
import json, os, sys
root = 'D:/Coding/lci-difftest/out/' + sys.argv[1]
side = sys.argv[2] if len(sys.argv) > 2 else 'windows'
gh = json.load(open(os.path.join(root, 'gh.json'), encoding='utf-8'))
lo = json.load(open(os.path.join(root, side + '.json'), encoding='utf-8'))
ljobs = lo.get('jobs', {})
osn = 'windows' if side == 'windows' else 'linux'
for k, j in gh['jobs'].items():
    if j['os'] != osn:
        continue
    l = ljobs.get(k) or {}
    print(f"{k}: gh={j['conclusion']} lci={l.get('conclusion')} marks gh={len(j['markers'])} lci={len(l.get('markers', {}))} url={j['url']}")
    ls = {s[0]: s[1] for s in l.get('steps', [])}
    for name, c in j['steps']:
        if name in ls and ls[name] != c:
            print(f"   step {name!r}: gh={c} lci={ls[name]}")
    miss = set(j['markers']) ^ set(l.get('markers', {}))
    if miss:
        print('   markers only on one side:', sorted(miss))
