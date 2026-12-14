"""q_dispatch.py with a dispatch ref per case (a tag): GitHub `gh workflow run --ref <case.ref>`,
lci in a clone of the fixture branch with the case lci_args (`--tag <t>` ...).
Usage (from D:\\Coding\\lci-difftest): python findings/sy_tag.py <fixture> <cases.json> [label...]"""
import calendar, json, os, subprocess, sys, time

H = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness')
sys.path.insert(0, H)
import q_dispatch as q  # noqa: E402

d = q.d


def trigger_gh(case, m):
    inputs = dict(case.get('inputs', {}))
    inputs.setdefault('case', case['label'])
    t0 = time.time()
    p = subprocess.run(['gh', 'workflow', 'run', case['workflow'], '-R', d.REPO, '--ref', case.get('ref', m['branch']),
                        '--json'], input=json.dumps(inputs), capture_output=True, text=True)
    return p.returncode, (p.stderr + p.stdout).strip(), t0


def find_run(case, m, t0, timeout=1800):
    title = 'q ' + case['label']
    end = time.time() + timeout
    while time.time() < end:
        runs = d.api(f'repos/{d.REPO}/actions/runs?event=workflow_dispatch&head_sha={m["sha"]}&per_page=50')['workflow_runs']
        for r in runs:
            created = calendar.timegm(time.strptime(r['created_at'], '%Y-%m-%dT%H:%M:%SZ'))
            if r['display_title'] == title and created >= t0 - 30:
                if r['status'] == 'completed':
                    return r
                break
        time.sleep(15)
    raise TimeoutError(case['label'])


q.trigger_gh = trigger_gh
q.find_run = find_run

if __name__ == '__main__':
    q.main()
