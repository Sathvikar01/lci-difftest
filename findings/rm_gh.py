#!/usr/bin/env python3
"""rm: list GitHub runs of a branch/PR, and DIFF markers per job of a run.

rm_gh.py runs <head_branch>            -> runs (id, event, head_sha, status, conclusion, workflow)
rm_gh.py marks <run_id> <out.json>     -> markers per job
rm_gh.py cmp <gh.json> <lci.json>      -> differing markers per (job name ~ leg name)
"""
import json, re, subprocess, sys

R = 'sankalphs/lci-difftest'
MARK = re.compile(r'^\S+\s(?:##\[group\])?DIFF::([A-Za-z0-9_.-]+)=(.*)$')


def gh(*a):
    return subprocess.run(['gh'] + list(a), check=True, capture_output=True, text=True, encoding='utf-8', errors='replace').stdout


def main():
    cmd = sys.argv[1]
    if cmd == 'runs':
        d = json.loads(gh('run', 'list', '-R', R, '--branch', sys.argv[2], '--limit', '50', '--json',
                          'databaseId,event,headSha,status,conclusion,workflowName,createdAt'))
        for r in d:
            print(r['databaseId'], r['event'], r['headSha'][:8], r['status'], r['conclusion'], r['workflowName'], r['createdAt'])
    elif cmd == 'marks':
        rid, out = sys.argv[2:4]
        jobs = json.loads(gh('api', f'repos/{R}/actions/runs/{rid}/jobs', '--jq', '.jobs'))
        res = {}
        for j in jobs:
            log = gh('run', 'view', str(rid), '-R', R, '--log', '--job', str(j['id']))
            m = {}
            for line in log.splitlines():
                mm = MARK.match(line.rstrip('\r').split('\t')[-1])
                if mm:
                    m[mm.group(1)] = mm.group(2)
            res[j['name']] = {'id': j['id'], 'conclusion': j['conclusion'], 'markers': m}
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        for k, v in res.items():
            print(k, v['id'], v['conclusion'], len(v['markers']))
    elif cmd == 'cmp':
        g = json.load(open(sys.argv[2], encoding='utf-8'))
        l = json.load(open(sys.argv[3], encoding='utf-8'))['jobs']
        for lk, lv in l.items():
            leg = lk.split('/', 1)[1]
            gk = next((k for k in g if k == leg), None)
            if not gk:
                print('no gh job for', lk, lv.get('status'), lv.get('reason'))
                continue
            gm, lm = g[gk]['markers'], lv['markers']
            same = [k for k in gm if gm.get(k) == lm.get(k)]
            print(f'== {lk}: gh {g[gk]["conclusion"]} lci {lv["status"]} {lv.get("reason","")}; {len(same)} same')
            for k in sorted(set(gm) | set(lm)):
                if gm.get(k) != lm.get(k):
                    print(f'   {k}: gh={gm.get(k)!r} lci={lm.get(k)!r}')


if __name__ == '__main__':
    main()
