#!/usr/bin/env python3
"""SR helper: actions/cache scope across branches with --actions-cache persist, in one clone.

Usage: sr_scope.py <work clone> <pb sha>
Runs lci on fx/sr-pa twice, on fx/sr-pb twice, on main (pa commit) once, then on a new branch fx/sr-pc,
and prints the DIFF::hit marker of each run.
"""
import json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'harness'))
from local import markers_from  # noqa: E402


def git(work, *a):
    subprocess.run(['git', '-C', work] + list(a), check=True, capture_output=True)


def run(work, label):
    lci = os.environ.get('LCI', 'lci')
    p = subprocess.run([lci, 'run', '--json', '--os-policy', 'strict', '--no-cache', '--parallel', '1',
                        '--actions-cache', 'persist'], cwd=work, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    env = json.loads(p.stdout)
    r = env.get('result') or {}
    full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
    marks = {}
    for job in full['jobs']:
        for leg in job.get('legs') or []:
            for st in leg.get('steps') or []:
                lp = os.path.join(r['log_dir'], st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(markers_from(open(lp, encoding='utf-8', errors='replace').read()))
    print(label, 'exit', p.returncode, 'actions_cache', full.get('actions_cache'), marks)


def main():
    work, pb = sys.argv[1:3]
    pa = subprocess.run(['git', '-C', work, 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    git(work, 'checkout', '-q', 'fx/sr-pa')
    run(work, 'pa-1')
    run(work, 'pa-2')
    git(work, 'fetch', '-q', 'origin', pb)
    git(work, 'checkout', '-q', '-B', 'fx/sr-pb', pb)
    git(work, 'update-ref', '-d', 'refs/remotes/origin/fx/sr-pb')
    run(work, 'pb-1')
    run(work, 'pb-2')
    git(work, 'checkout', '-q', '-B', 'main', pa)
    run(work, 'main-1')
    git(work, 'checkout', '-q', '-B', 'fx/sr-pc', pb)
    run(work, 'pc-1')


if __name__ == '__main__':
    main()
