#!/usr/bin/env python3
"""SR helper: run `lci run --rerun last --failed` in an existing harness work clone.

Usage: sr_rerun.py <workdir> <out.json> [lci args...]
Writes the same normalized JSON as harness/local.py (jobs -> conclusion, markers).
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'harness'))
from local import markers_from, norm_status  # noqa: E402


def main():
    work, out = sys.argv[1:3]
    extra = sys.argv[3:]
    lci = os.environ.get('LCI', 'lci')
    cmd = [lci, 'run', '--rerun', 'last', '--failed', '--json', '--os-policy', 'strict', '--no-cache'] + extra
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    res = {'cmd': cmd, 'exit': p.returncode, 'jobs': {}, 'error': None}
    try:
        env = json.loads(p.stdout)
    except Exception:
        res['error'] = 'bad json: ' + p.stdout[-800:] + p.stderr[-800:]
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        print(json.dumps(res, indent=1))
        return
    res['error'] = env.get('error')
    r = env.get('result') or {}
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    res['workflow_runs'] = full.get('workflow_runs')
    for job in full.get('jobs', r.get('jobs', [])):
        for leg in job.get('legs') or []:
            marks, steps = {}, []
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), norm_status(st.get('conclusion') or st.get('status'))])
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            res['jobs'][job['key'] + '/' + leg.get('name', job['id'])] = {
                'conclusion': norm_status(leg.get('status')), 'reason': leg.get('reason', ''),
                'cached': leg.get('cached'), 'steps': steps, 'markers': marks}
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
