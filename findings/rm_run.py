#!/usr/bin/env python3
"""rm driver: run lci for a PR in a fresh clone and print markers per leg.

Usage: rm_run.py <head_branch> <pr_number|-> <mode> <out.json> [extra lci args...]
mode: pr     detach at the merge commit (refs/pull/N/merge), lci run --pr N
      iso    stay on the head branch, lci run --pr N --isolate
      plain  stay on the head branch, lci run --event pull_request
      ef     detach at merge commit, lci run --event-file <payload> (payload built from gh api; Windows only)
      efw    like ef, payload path given as first extra arg (WSL)
      plan   stay on head branch, lci plan --json --pr N
      planplain stay on head branch, lci plan --json --event pull_request
Work dir: $RM_WORK (default <tmp>/rm-scratch/work).
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

URL = 'https://github.com/sankalphs/lci-difftest'
MARK = re.compile(r'^(?:.*?\s)?DIFF::([A-Za-z0-9_.-]+)=(.*)$')


def rmtree(p):
    def _rw(func, path, _exc):
        os.chmod(path, 0o700)
        func(path)
    if sys.version_info >= (3, 12):
        shutil.rmtree(p, onexc=_rw)
    else:
        shutil.rmtree(p, onerror=_rw)


def git(work, *a, check=True):
    return subprocess.run(['git', '-C', work] + list(a), check=check, capture_output=True, text=True).stdout.strip()


def markers(text):
    out = {}
    for line in text.splitlines():
        m = MARK.match(line.rstrip('\r'))
        if m:
            out[m.group(1)] = m.group(2)
    return out


def main():
    branch, n, mode, out = sys.argv[1:5]
    extra = sys.argv[5:]
    os.environ.update({'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'})
    base = os.environ.get('RM_WORK') or os.path.join(tempfile.gettempdir(), 'rm-scratch', 'work')
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, branch.replace('/', '_') + '-' + mode)
    if os.path.exists(work):
        rmtree(work)
    subprocess.run(['git', 'clone', '-q', '--single-branch', '--branch', branch, URL, work], check=True)
    lci = os.environ.get('LCI', 'lci')
    common = ['--json', '--no-cache', '--parallel', '1', '--os-policy', 'strict']
    if mode in ('pr', 'ef', 'efw'):
        git(work, 'fetch', '-q', 'origin', f'+refs/pull/{n}/merge:refs/remotes/pull/{n}/merge', f'+refs/pull/{n}/head:refs/remotes/pull/{n}/head')
        merge = git(work, 'rev-parse', f'refs/remotes/pull/{n}/merge')
        git(work, 'checkout', '-q', '--detach', merge)
    if mode == 'pr':
        cmd = [lci, 'run'] + common + ['--pr', n]
    elif mode == 'iso':
        cmd = [lci, 'run'] + common + ['--pr', n, '--isolate']
    elif mode == 'plain':
        cmd = [lci, 'run'] + common + ['--event', 'pull_request']
    elif mode == 'ef':
        pr = json.loads(subprocess.run(['gh', 'api', f'repos/sankalphs/lci-difftest/pulls/{n}'], check=True,
                                       capture_output=True, text=True, encoding='utf-8').stdout)
        pf = os.path.join(base, f'payload-{n}.json')
        json.dump({'action': 'synchronize', 'number': int(n), 'pull_request': pr}, open(pf, 'w', encoding='utf-8'))
        cmd = [lci, 'run'] + common + ['--event-file', pf]
    elif mode == 'efw':
        cmd = [lci, 'run'] + common + ['--event-file', extra.pop(0)]
    elif mode == 'plan':
        cmd = [lci, 'plan', '--json', '--pr', n]
    elif mode == 'planplain':
        cmd = [lci, 'plan', '--json', '--event', 'pull_request']
    else:
        sys.exit('bad mode')
    cmd += extra
    t0 = time.time()
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
    res = {'cmd': cmd[1:], 'exit': p.returncode, 'seconds': round(time.time() - t0, 1),
           'head': git(work, 'rev-parse', 'HEAD'), 'jobs': {}, 'workflows': []}
    try:
        env = json.loads(p.stdout)
    except Exception:
        res['error'] = 'bad json: ' + p.stdout[-600:] + p.stderr[-600:]
        json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
        print(json.dumps(res, indent=1))
        return
    res['ok'] = env.get('ok')
    if env.get('error'):
        res['error'] = {k: env['error'].get(k) for k in ('code', 'message', 'hint')}
    r = env.get('result') or {}
    for w in r.get('workflows') or []:
        res['workflows'].append({k: w.get(k) for k in ('file', 'path', 'event', 'status', 'reason', 'filter_notes') if w.get(k) is not None})
    log_dir = r.get('log_dir') or ''
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
        if not res['workflows']:
            for w in full.get('workflows') or []:
                res['workflows'].append({k: w.get(k) for k in ('path', 'event', 'status', 'reason', 'filter_notes') if w.get(k) is not None})
    for job in full.get('jobs', r.get('jobs', [])):
        for leg in job.get('legs') or [job]:
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(markers(open(lp, encoding='utf-8', errors='replace').read()))
            res['jobs'][job['key'].split('/')[0] + '/' + leg.get('name', job.get('id', ''))] = {
                'status': leg.get('status'), 'reason': leg.get('reason', ''), 'markers': marks}
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
    print(json.dumps(res, indent=1)[:6000])


if __name__ == '__main__':
    main()
