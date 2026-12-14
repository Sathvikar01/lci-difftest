#!/usr/bin/env python3
"""SK (task cache round 2, copy of si_tool.py): lci reuse layers across runs (leg cache, task cache, ...) against fresh GitHub runs.

Usage (from D:\\Coding\\lci-difftest):
  python findings/sk_tool.py publish <fx>        # commit fixtures/<fx>/c1 (full tree), then c2, c3 ... overlays
                                                 # (an overlay file _delete.txt lists paths to remove); push each
                                                 # to fx/<fx> (first push --force); out/sk/<fx>/meta.json
  python findings/sk_tool.py gh <fx>             # wait for the GitHub runs of every commit -> gh-<label>.json
  python findings/sk_tool.py win <fx> [seq]      # lci on Windows in one clone, private LCI_STATE_DIR
  python findings/sk_tool.py linux <fx> [seq]    # the same in WSL (Linux fs), private state dir
  python findings/sk_tool.py cmp <fx>            # each run vs the GitHub run of its commit
seq: comma list of <label>[:<lci flag>...], default "c1,c1,c2,c2:--no-cache".
No --os-policy, --parallel 1. State dirs: %TEMP%\\sk-state\\<fx>-win, /var/tmp/sk-state/<fx>-linux.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = 'sankalphs/lci-difftest'
URL = 'https://github.com/' + REPO + '.git'
DISTRO = 'Ubuntu-26.04'
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ')
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}
WHO = {'GIT_AUTHOR_NAME': 'difftest', 'GIT_AUTHOR_EMAIL': 'difftest@example.invalid',
       'GIT_COMMITTER_NAME': 'difftest', 'GIT_COMMITTER_EMAIL': 'difftest@example.invalid'}
LINUX_PATH = '$HOME/.local/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
DEFAULT_SEQ = 'c1,c1,c2,c2:--no-cache'


def odir(fx):
    p = os.path.join(ROOT, 'out', 'sk', fx)
    os.makedirs(p, exist_ok=True)
    return p


def run(cmd, **kw):
    env = dict(os.environ, **GITENV, **kw.pop('env', {}))
    return subprocess.run(cmd, check=True, capture_output=True, text=True, encoding='utf-8', errors='replace',
                          env=env, **kw).stdout


def rmtree_rw(path):
    def onerror(func, p, _exc):
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass
    if os.path.exists(path):
        shutil.rmtree(path, onerror=onerror)


def labels(fx):
    src = os.path.join(ROOT, 'fixtures', fx)
    return sorted(x for x in os.listdir(src) if re.fullmatch(r'c\d+', x))


def publish(fx):
    src = os.path.join(ROOT, 'fixtures', fx)
    tmp = os.path.join(tempfile.gettempdir(), 'sk-pub-' + fx)
    rmtree_rw(tmp)
    os.makedirs(tmp)
    g = ['git', '-C', tmp]
    run(g + ['init', '-q', '-b', 'fx/' + fx])
    run(g + ['config', 'core.autocrlf', 'false'])
    meta = {'fx': fx, 'branch': 'fx/' + fx, 'shas': {}, 'pushed': {}, 'order': []}
    cfgp = os.path.join(src, 'sk.json')
    cfg = json.load(open(cfgp)) if os.path.exists(cfgp) else {}
    for i, lab in enumerate(labels(fx)):
        d = os.path.join(src, lab)
        dl = os.path.join(d, '_delete.txt')
        if os.path.exists(dl):
            for line in open(dl, encoding='utf-8'):
                p = line.strip()
                if p:
                    run(g + ['rm', '-q', '-r', '--', p])
        for base, _dirs, files in os.walk(d):
            for f in files:
                if f == '_delete.txt':
                    continue
                rel = os.path.relpath(os.path.join(base, f), d)
                dst = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(os.path.join(base, f), dst)
        run(g + ['add', '-A'])
        for f in cfg.get('exec', []):
            if os.path.exists(os.path.join(tmp, f)):
                run(g + ['update-index', '--chmod=+x', f])
        msg = cfg.get('messages', {}).get(lab, f'fixture {fx} {lab}')
        run(g + ['commit', '-q', '--allow-empty', '-m', msg], env=WHO)
        sha = run(g + ['rev-parse', 'HEAD']).strip()
        for attempt in range(3):
            try:
                run(['git', '-C', tmp, 'push', '-q'] + (['--force'] if i == 0 else []) + [URL, 'HEAD:refs/heads/fx/' + fx])
                break
            except subprocess.CalledProcessError as e:
                if attempt == 2:
                    raise
                print('push retry', e.stderr[-300:])
                time.sleep(10)
        meta['shas'][lab] = sha
        meta['pushed'][lab] = time.time()
        meta['order'].append(lab)
        print('pushed', fx, lab, sha[:10], flush=True)
        if i + 1 < len(labels(fx)):
            time.sleep(cfg.get('gap', 25))
    rmtree_rw(tmp)
    json.dump(meta, open(os.path.join(odir(fx), 'meta.json'), 'w'), indent=1)


def api(path):
    return json.loads(run(['gh', 'api', path]))


def job_os(lbls):
    s = ' '.join(lbls).lower()
    return 'windows' if 'windows' in s else ('linux' if 'ubuntu' in s or 'linux' in s else 'other')


def gh(fx, timeout=3600):
    meta = json.load(open(os.path.join(odir(fx), 'meta.json')))
    for lab in meta['order']:
        sha = meta['shas'][lab]
        t0 = time.time()
        runs = []
        while time.time() - t0 < timeout:
            runs = api(f'repos/{REPO}/actions/runs?head_sha={sha}&per_page=100')['workflow_runs']
            settled = time.time() - meta['pushed'][lab] > 60
            if runs and settled and all(r['status'] == 'completed' for r in runs):
                break
            time.sleep(15)
        res = {'sha': sha, 'runs': [], 'jobs': {}}
        for r in runs:
            res['runs'].append({'id': r['id'], 'path': r['path'], 'conclusion': r['conclusion'], 'url': r['html_url'],
                                'attempt': r.get('run_attempt')})
            wf = os.path.basename(r['path'])
            for j in api(f'repos/{REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest')['jobs']:
                log = ''
                if j.get('conclusion') not in ('skipped', None):
                    try:
                        log = run(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'])
                        log = re.sub(r'\x1b\[[0-9;]*m', '', log)
                    except subprocess.CalledProcessError:
                        log = ''
                marks = {}
                for line in log.splitlines():
                    line = TS.sub('', line.rstrip('\r'))
                    m = MARK.match(line)
                    if m:
                        marks[m.group(1)] = m.group(2)
                res['jobs'][wf + '/' + j['name']] = {'conclusion': j['conclusion'], 'os': job_os(j.get('labels') or []),
                                                     'markers': marks, 'url': j['html_url'], 'id': j['id']}
                open(os.path.join(odir(fx), f'gh-{lab}-{j["id"]}.log'), 'w', encoding='utf-8').write(log)
        json.dump(res, open(os.path.join(odir(fx), f'gh-{lab}.json'), 'w', encoding='utf-8'), indent=1)
        print('gh', fx, lab, len(res['jobs']), 'jobs', [r['conclusion'] for r in res['runs']], flush=True)


def free_mb():
    if sys.platform != 'win32':
        for line in open('/proc/meminfo'):
            if line.startswith('MemAvailable'):
                return int(line.split()[1]) // 1024
        return 99999
    o = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True).stdout.strip()
    try:
        return int(o)
    except ValueError:
        return 99999


def mem_gate(need=1500):
    t0 = time.time()
    m = free_mb()
    while m < need and time.time() - t0 < 1800:
        print(f'LOWMEM {m} MB, waiting', flush=True)
        time.sleep(30)
        m = free_mb()
    return m


def parse(stdout, extra_env=None):
    res = {'jobs': {}, 'error': None, 'warnings': [], 'cache': None, 'reused': []}
    try:
        env = json.loads(stdout)
    except Exception:
        res['error'] = 'bad json: ' + stdout[-800:]
        return res
    res['error'] = env.get('error')
    r = env.get('result') or {}
    res['warnings'] = r.get('warnings') or []
    res['cache'] = r.get('cache')
    res['reused'] = r.get('reused') or []
    log_dir = r.get('log_dir') or ''
    res['run_id'] = r.get('run_id')
    full = {}
    rj = os.path.join(log_dir, 'result.json')
    if os.path.exists(rj):
        full = json.load(open(rj, encoding='utf-8'))
    for job in full.get('jobs', r.get('jobs', [])):
        wf = job['key'].split('/')[0]
        for leg in job.get('legs') or [{}]:
            marks, other = {}, []
            for st in leg.get('steps') or []:
                lp = os.path.join(log_dir, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    for line in open(lp, encoding='utf-8', errors='replace').read().splitlines():
                        m = MARK.match(line.rstrip('\r'))
                        if m:
                            marks[m.group(1)] = m.group(2)
                        elif re.match(r'^[A-Z]{2,5}::', line):
                            other.append(line.rstrip('\r')[:200])
            st = (leg.get('status') or job.get('status') or '').lower()
            res['jobs'][wf + '/' + (leg.get('name') or job.get('name') or job['id'])] = {
                'conclusion': {'passed': 'success', 'failed': 'failure'}.get(st, st),
                'reason': leg.get('reason', job.get('reason', '')), 'cached': leg.get('cached'),
                'cached_from': leg.get('cached_from'), 'markers': marks, 'other': other,
                'steps': [[s.get('name'), s.get('status'), s.get('reason', ''), s.get('mode', '')] for s in leg.get('steps') or []]}
    return res


def build_local(fx, work):
    """Commit c1, c2 ... of the fixture into work (no push): a local screen without GitHub."""
    src = os.path.join(ROOT, 'fixtures', fx)
    g = ['git', '-C', work]
    run(g + ['init', '-q', '-b', 'fx/' + fx])
    run(g + ['config', 'core.autocrlf', 'false'])
    meta = {'shas': {}}
    for lab in labels(fx):
        d = os.path.join(src, lab)
        dl = os.path.join(d, '_delete.txt')
        if os.path.exists(dl):
            for line in open(dl, encoding='utf-8'):
                if line.strip():
                    run(g + ['rm', '-q', '-r', '--', line.strip()])
        for base, _dirs, files in os.walk(d):
            for f in files:
                if f == '_delete.txt':
                    continue
                rel = os.path.relpath(os.path.join(base, f), d)
                dst = os.path.join(work, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy(os.path.join(base, f), dst)
        run(g + ['add', '-A'])
        run(g + ['commit', '-q', '--allow-empty', '-m', f'fixture {fx} {lab}'], env=WHO)
        meta['shas'][lab] = run(g + ['rev-parse', 'HEAD']).strip()
    return meta


def localseq(fx, host, seq):
    screen = host.startswith('scr')
    meta = None if screen else json.load(open(os.path.join(odir(fx), 'meta.json')))
    if screen:
        base, state = os.path.join(tempfile.gettempdir(), 'sk-work'), os.path.join(tempfile.gettempdir(), 'sk-state', 'scr-' + fx)
        if sys.platform != 'win32':
            base, state = '/var/tmp/sk-work', '/var/tmp/sk-state/scr-' + fx
    elif host == 'win':
        base, state = os.path.join(tempfile.gettempdir(), 'sk-work'), os.path.join(tempfile.gettempdir(), 'sk-state', fx + '-win')
    else:
        base, state = '/var/tmp/sk-work', '/var/tmp/sk-state/' + fx + '-linux'
    work = os.path.join(base, fx + '-' + host)
    rmtree_rw(work)
    rmtree_rw(state)
    os.makedirs(work)
    os.makedirs(state)
    g = ['git', '-C', work]
    if screen:
        meta = build_local(fx, work)
        run(g + ['remote', 'add', 'origin', URL])
    else:
        run(g + ['init', '-q'])
        run(g + ['fetch', '-q', URL, '+refs/heads/fx/' + fx + ':refs/sk/tip'])
        run(g + ['remote', 'add', 'origin', URL])
    lci = os.environ.get('LCI', 'lci')
    out = []
    for item in seq.split(','):
        lab, *flags = item.split(':')
        # +NAME=value items set a host env var for this lci process only.
        extra = dict(f[1:].split('=', 1) for f in flags if f.startswith('+'))
        # @name items check the commit out on branch name (default fx/<fx>).
        br = ([f[1:] for f in flags if f.startswith('@')] or ['fx/' + fx])[0]
        flags = [f for f in flags if not f.startswith('+') and not f.startswith('@')]
        sha = meta['shas'][lab]
        run(g + ['checkout', '-q', '-B', br, sha])
        dirty = run(g + ['status', '--porcelain']).strip()
        m = mem_gate()
        cmd = [lci, 'run', '--json', '--parallel', '1'] + flags
        t0 = time.time()
        p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding='utf-8', errors='replace',
                           env=dict(os.environ, LCI_STATE_DIR=state, **GITENV, **extra))
        r = parse(p.stdout)
        r.update({'label': lab, 'sha': sha, 'flags': flags + ['+' + k for k in extra] + ([] if br == 'fx/' + fx else ['@' + br]), 'exit': p.returncode, 'seconds': round(time.time() - t0, 1),
                  'free_mb': m, 'dirty': dirty, 'state': state})
        out.append(r)
        print(host, fx, item, 'exit', p.returncode, 'free', m, 'MB', flush=True)
    rmtree_rw(work)
    json.dump(out, open(os.path.join(odir(fx), host + '.json'), 'w', encoding='utf-8'), indent=1)


def wsl_path(p):
    p = os.path.abspath(p).replace('\\', '/')
    return '/mnt/' + p[0].lower() + p[2:]


def linux(fx, seq):
    m = mem_gate()
    print('free before WSL', m, flush=True)
    cmd = (f"export PATH={LINUX_PATH}; cd ~ || exit 1; python3 '{wsl_path(__file__)}' localseq {fx} linux '{seq}'")
    subprocess.run(['wsl', '-d', DISTRO, '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def cmp(fx):
    d = odir(fx)
    ghs = {}
    for f in os.listdir(d):
        m = re.fullmatch(r'gh-(c\d+)\.json', f)
        if m:
            ghs[m.group(1)] = json.load(open(os.path.join(d, f), encoding='utf-8'))
    lines = [f'# {fx}']
    for lab, g in sorted(ghs.items()):
        lines.append(f'GitHub {lab} {g["sha"][:10]}: ' + ', '.join(f'{r["url"]} {r["conclusion"]}' for r in g['runs']))
    for host, osn in (('scr', 'windows'), ('scrl', 'linux'), ('win', 'windows'), ('linux', 'linux')):
        p = os.path.join(d, host + '.json')
        if not os.path.exists(p):
            continue
        for i, r in enumerate(json.load(open(p, encoding='utf-8'))):
            g = ghs.get(r['label'])
            lines.append(f'\n## {host} run {i + 1}: {r["label"]} {" ".join(r["flags"])} exit {r["exit"]} '
                         f'cache={json.dumps(r["cache"])} dirty={r["dirty"]!r}')
            for w in r['warnings']:
                lines.append('  warn: ' + w[:300])
            if r['error'] and (r['error'] or {}).get('code') != 'run.job_failed':
                lines.append('  ERROR ' + json.dumps(r['error'])[:400])
            for k in sorted(r['jobs']):
                lj = r['jobs'][k]
                gj = (g or {'jobs': {}})['jobs'].get(k)
                if lj['reason'] and 'os-mismatch' in lj['reason']:
                    continue
                gc = gj['conclusion'] if gj else None
                diff = []
                if not gj and g:
                    diff.append('ONLY-IN-LCI')
                if gj and gc != lj['conclusion']:
                    diff.append(f'CONCLUSION gh={gc}')
                # A reused leg (cached, duplicate) has no step logs: compare its conclusion only.
                reused = lj['cached'] or 'duplicate' in (lj['reason'] or '')
                if gj and not reused:
                    for mk in sorted(set(gj['markers']) | set(lj['markers'])):
                        if gj['markers'].get(mk) != lj['markers'].get(mk):
                            diff.append(f'{mk}: gh={gj["markers"].get(mk)!r} lci={lj["markers"].get(mk)!r}')
                lines.append(f'  {"DIFF" if diff else "ok  "} {k}: {lj["conclusion"]} {lj["reason"]} '
                             f'{"(from " + str(lj["cached_from"]) + ")" if lj["cached"] else ""} {"; ".join(diff)} '
                             f'{" ".join(lj["other"])[:200]}')
            if g:
                for k, gj in sorted(g['jobs'].items()):
                    if gj['os'] == osn and k not in r['jobs']:
                        lines.append(f'  DIFF {k}: ONLY-ON-GITHUB {gj["conclusion"]}')
    open(os.path.join(d, 'report.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    c, fx = sys.argv[1], sys.argv[2]
    seq = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_SEQ
    if c == 'publish':
        publish(fx)
    elif c == 'gh':
        gh(fx)
    elif c == 'win':
        localseq(fx, 'win', seq)
    elif c == 'screen':
        localseq(fx, 'scr' if sys.platform == 'win32' else 'scrl', seq)
    elif c == 'lscreen':
        m = mem_gate()
        print('free before WSL', m, flush=True)
        cmd = (f"export PATH={LINUX_PATH}; cd ~ || exit 1; python3 '{wsl_path(__file__)}' screen {fx} '{seq}'")
        subprocess.run(['wsl', '-d', DISTRO, '-e', 'bash', '-c', cmd], check=True, env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    elif c == 'localseq':
        localseq(fx, sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else DEFAULT_SEQ)
    elif c == 'linux':
        linux(fx, seq)
    elif c == 'cmp':
        cmp(fx)
