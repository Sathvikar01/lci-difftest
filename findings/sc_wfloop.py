#!/usr/bin/env python3
"""Run lci once per workflow file (--workflow <file>) on one clone, so a file that stops the whole
run does not hide the others. Usage: sc_wfloop.py <url> <branch> <sha> <out.json> <file>... [-- lci args]
"""
import json, os, re, shutil, subprocess, sys, tempfile

MARK = re.compile(r"^DIFF::([A-Za-z0-9_.\-]+)=(.*)$")


def _rw(func, path, _exc):
    os.chmod(path, 0o700)
    func(path)


def main():
    argv = sys.argv[1:]
    extra = []
    if '--' in argv:
        i = argv.index('--')
        argv, extra = argv[:i], argv[i + 1:]
    url, branch, sha, out = argv[:4]
    files = argv[4:]
    base = os.environ.get('DIFFTEST_WORK') or os.path.join(tempfile.gettempdir(), 'lci-difftest-work')
    os.makedirs(base, exist_ok=True)
    work = os.path.join(base, 'wfloop-' + branch.replace('/', '_') + '-' + sha[:8])
    if os.path.exists(work):
        shutil.rmtree(work, onerror=_rw)
    subprocess.run(['git', 'clone', '-q', '--branch', branch, url, work], check=True)
    subprocess.run(['git', '-C', work, 'checkout', '-q', '-B', branch, sha], check=True)
    subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
    subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + branch], check=True)
    lci = os.environ.get('LCI', 'lci')
    res = {}
    wdir = os.path.join(work, '.github', 'workflows')
    for f in files:
        # Keep only f and its callees (<stem>-*.yml, callee.yml) on disk: an invalid other file
        # would make a narrowed run config.workflow_invalid.
        subprocess.run(['git', '-C', work, 'checkout', '-q', '--', '.'], check=True)
        stem = f[:-4]
        for g in os.listdir(wdir):
            if g != f and not g.startswith(stem + '-') and g != 'callee.yml':
                os.remove(os.path.join(wdir, g))
        cmd = [lci, 'run', '--json', '--os-policy', 'strict', '--no-cache', '--parallel', '1'] + extra
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            env = json.loads(p.stdout)
        except Exception:
            res[f] = {'exit': p.returncode, 'bad': (p.stdout + p.stderr)[-400:]}
            continue
        r = env.get('result') or {}
        e = env.get('error') or {}
        jobs = {}
        log_dir = r.get('log_dir') or ''
        rj = os.path.join(log_dir, 'result.json')
        full = json.load(open(rj, encoding='utf-8')) if os.path.exists(rj) else r
        for j in full.get('jobs') or []:
            for leg in j.get('legs') or [{'name': j.get('name'), 'status': j.get('status'), 'reason': j.get('reason')}]:
                marks = {}
                for st in leg.get('steps') or []:
                    lp = os.path.join(log_dir, st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                            m = MARK.match(line.rstrip('\r'))
                            if m:
                                marks[m.group(1)] = m.group(2)
                jobs[leg.get('name')] = [leg.get('status'), leg.get('reason', ''),
                                         (leg.get('error') or j.get('error') or '')[:200], marks]
        res[f] = {'exit': p.returncode, 'code': e.get('code'), 'msg': (e.get('message') or '')[:300], 'jobs': jobs}
        print(f, res[f]['exit'], res[f]['code'], res[f]['msg'][:150], {k: v[:3] for k, v in jobs.items()}, flush=True)
    json.dump(res, open(out, 'w', encoding='utf-8'), indent=1)
    shutil.rmtree(work, onerror=_rw)


if __name__ == '__main__':
    main()
