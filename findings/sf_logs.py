"""SF: print the lci (Windows) log of one step of a case. usage: python findings/sf_logs.py <fixture> <case> [s1]
The leg number is the os x case order (ubuntu legs first); the step number is the position in the steps list."""
import json, os, re, subprocess, sys, yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fx, case = sys.argv[1], sys.argv[2]
sid = (sys.argv[3] if len(sys.argv) > 3 else 's1') + '_' + case
wf = yaml.safe_load(open(os.path.join(ROOT, 'fixtures', fx, '.github', 'workflows', 'ci.yml'), encoding='utf-8'))
cases = wf['jobs']['t']['strategy']['matrix']['case']
steps = wf['jobs']['t']['steps']
leg = len(cases) + cases.index(case)
step = [s.get('id') for s in steps].index(sid) + int(os.environ.get('SF_STEP_BASE', '1'))
work = json.load(open(os.path.join(ROOT, 'out', fx, 'windows.json'), encoding='utf-8'))['work']
out = subprocess.run(['lci', 'logs', 'ci.yml/t', '--leg', str(leg), '--step', str(step)], cwd=work,
                     capture_output=True, text=True, encoding='utf-8', errors='replace')
user = os.environ.get('USERNAME', 'x')
print((out.stdout + out.stderr).replace(user, 'USER')[:4000])
