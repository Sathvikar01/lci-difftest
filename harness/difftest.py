#!/usr/bin/env python3
"""Differential test: lci (Windows host + WSL) against real GitHub Actions.

Commands (run from Windows):
  difftest.py publish <fixture>...   push fixtures/<name> to branch fx/<name>, record sha
  difftest.py gh <fixture>...        wait for GitHub runs of that sha, normalize jobs/steps/logs
  difftest.py win <fixture>...       run lci on Windows (clone of the branch)
  difftest.py linux <fixture>...     run lci in WSL (native fs, clean PATH)
  difftest.py compare <fixture>...   diff and write out/<name>/report.md
  difftest.py all <fixture>...       publish, win+linux, gh, compare
Fixture dir may hold difftest.json: {"ignore_markers": [regex...], "lci_args": [...]}.
Markers: a log line that is exactly DIFF::<key>=<value>.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, concurrent.futures as cf

# A cp1252 console cannot print every report line (non-ASCII values).
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8', errors='replace')
    except (AttributeError, ValueError):
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get('DIFFTEST_REPO', 'sankalphs/lci-difftest')
URL = 'https://github.com/' + REPO + '.git'
DISTRO = os.environ.get('DIFFTEST_DISTRO', 'Ubuntu-26.04')
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
TS = re.compile(r'^﻿?\d{4}-\d\d-\d\dT[\d:.]+Z ')
ANSI = re.compile(r'\[[0-9;]*[A-Za-z]')
EXIT = re.compile(r'##\[error\]Process completed with exit code (-?\d+)')
LINUX_PATH = '$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'


def out_dir(name):
    d = os.path.join(ROOT, 'out', name)
    os.makedirs(d, exist_ok=True)
    return d


def meta(name):
    return json.load(open(os.path.join(out_dir(name), 'meta.json')))


def cfg(name):
    p = os.path.join(ROOT, 'fixtures', name, 'difftest.json')
    return json.load(open(p)) if os.path.exists(p) else {}


def sh(cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, encoding='utf-8', errors='replace', **kw).stdout


def rmtree_rw(path):
    """Remove a tree; git object files are read-only on Windows, so clear the bit and retry."""
    def onerror(func, p, _exc):
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass
    shutil.rmtree(path, onerror=onerror)


def publish(name):
    src = os.path.join(ROOT, 'fixtures', name)
    tmp = tempfile.mkdtemp(prefix='fx-')
    shutil.copytree(src, tmp, dirs_exist_ok=True)
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(ROOT, '.gitattributes'), tmp)
    g = ['git', '-C', tmp]
    sh(g + ['init', '-q', '-b', 'fx/' + name])
    sh(g + ['config', 'core.autocrlf', 'false'])
    sh(g + ['add', '-A'])
    c = cfg(name)
    for f in c.get('exec', []):  # difftest.json "exec": ["run.sh"] -> mode 100755
        sh(g + ['update-index', '--chmod=+x', f])
    for link, target in c.get('symlinks', {}).items():  # "symlinks": {"link": "target"} -> mode 120000
        blob = subprocess.run(g + ['hash-object', '-w', '--stdin'], input=target, check=True,
                              capture_output=True, text=True).stdout.strip()
        sh(g + ['update-index', '--add', '--cacheinfo', '120000,' + blob + ',' + link])
    env = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
               GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
    subprocess.run(g + ['commit', '-qm', 'fixture ' + name], check=True, env=env)
    sha = sh(g + ['rev-parse', 'HEAD']).strip()
    # The global http.postBuffer (1 GB) makes git push run out of memory on this host.
    for attempt in range(3):
        try:
            sh(['git', '-c', 'http.postBuffer=1048576', '-C', tmp, 'push', '-q', '--force', URL, 'fx/' + name])
            break
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(10)
    rmtree_rw(tmp)
    json.dump({'name': name, 'branch': 'fx/' + name, 'sha': sha, 'pushed': time.time()},
              open(os.path.join(out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, sha[:10])


def api(path):
    return json.loads(sh(['gh', 'api', path]))


def job_os(labels):
    s = ' '.join(labels).lower()
    for k in ('windows', 'ubuntu', 'macos'):
        if k in s:
            return 'linux' if k == 'ubuntu' else k
    return 'linux' if 'linux' in s else 'other'


def gh(name, timeout=3600):
    m = meta(name)
    t0 = time.time()
    runs = []
    while time.time() - t0 < timeout:
        runs = api(f'repos/{REPO}/actions/runs?head_sha={m["sha"]}&per_page=100')['workflow_runs']
        settled = time.time() - m['pushed'] > 45
        if runs and settled and all(r['status'] == 'completed' for r in runs):
            break
        time.sleep(15)
    res = {'runs': [], 'jobs': {}}
    for r in runs:
        res['runs'].append({'id': r['id'], 'path': r['path'], 'conclusion': r['conclusion'], 'url': r['html_url']})
        wf = os.path.basename(r['path'])
        jobs = api(f'repos/{REPO}/actions/runs/{r["id"]}/jobs?per_page=100&filter=latest')['jobs']
        for j in jobs:
            log = ''
            if j.get('conclusion') not in ('skipped', None):
                try:
                    log = sh(['gh', 'api', '--allow-escape-sequences', f'repos/{REPO}/actions/jobs/{j["id"]}/logs'])
                except subprocess.CalledProcessError:
                    log = ''
            marks, codes = {}, []
            for line in log.splitlines():
                line = TS.sub('', line.rstrip('\r'))
                mm = MARK.match(line)
                if mm:
                    marks[mm.group(1)] = mm.group(2)
                ee = EXIT.search(line)
                if ee:
                    codes.append(int(ee.group(1)))
            steps = [[s['name'], s['conclusion']] for s in j.get('steps') or []]
            res['jobs'][wf + '/' + j['name']] = {'conclusion': j['conclusion'], 'os': job_os(j.get('labels') or []),
                                                 'labels': j.get('labels'), 'steps': steps, 'markers': marks,
                                                 'exit_codes': codes, 'url': j['html_url']}
            open(os.path.join(out_dir(name), 'gh-' + str(j['id']) + '.log'), 'w', encoding='utf-8').write(log)
    json.dump(res, open(os.path.join(out_dir(name), 'gh.json'), 'w', encoding='utf-8'), indent=1)
    print('gh', name, len(res['jobs']), 'jobs')


def win(name):
    m = meta(name)
    out = os.path.join(out_dir(name), 'windows.json')
    subprocess.run([sys.executable, os.path.join(ROOT, 'harness', 'local.py'), URL, m['branch'], m['sha'], out]
                   + cfg(name).get('lci_args', []), check=True,
                   env=dict(os.environ, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH']))
    print('win', name, 'done')


def wsl_path(p):
    p = os.path.abspath(p).replace('\\', '/')
    return '/mnt/' + p[0].lower() + p[2:]


def linux(name):
    m = meta(name)
    out = wsl_path(os.path.join(out_dir(name), 'linux.json'))
    script = wsl_path(os.path.join(ROOT, 'harness', 'local.py'))
    args = ' '.join("'" + a + "'" for a in cfg(name).get('lci_args', []))
    cmd = (f'export PATH={LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; cd ~; '
           f"python3 '{script}' '{URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    env = dict(os.environ, MSYS_NO_PATHCONV='1')
    subprocess.run(['wsl', '-d', DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True, env=env)
    print('linux', name, 'done')


# Known design gaps (ADRs) that are not bugs.
GLOBAL_IGNORE = [r'^in_venv$']  # ADR 0076: setup-python makes a venv
SKIP_GH_STEPS = re.compile(r'^(Set up job|Complete job|Post .*|Set up runner|Initialize containers|Stop containers)$')


def compare(name):
    d = out_dir(name)
    ghr = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
    ign = [re.compile(x) for x in GLOBAL_IGNORE + cfg(name).get('ignore_markers', [])]
    lines = [f'# {name}', '', 'GitHub runs: ' + ', '.join(r['url'] for r in ghr['runs']), '']
    summary = {'name': name, 'sides': {}}
    for side, osname in (('windows', 'windows'), ('linux', 'linux')):
        p = os.path.join(d, side + '.json')
        if not os.path.exists(p):
            continue
        loc = json.load(open(p, encoding='utf-8'))
        diffs = []
        if loc.get('error') and (loc['error'] or {}).get('code') != 'run.job_failed':
            diffs.append(f'lci error: {json.dumps(loc["error"])[:400]}')
        gj = {k: v for k, v in ghr['jobs'].items() if v['os'] == osname}
        lj = loc['jobs']
        for k in sorted(set(gj) | set(lj)):
            g, l = gj.get(k), lj.get(k)
            if g is None:
                if k in ghr['jobs'] or (l and l['conclusion'] in ('skipped',) and 'os' in (l.get('reason') or '')):
                    continue  # other-OS job
                diffs.append(f'`{k}`: only in lci ({l["conclusion"]} {l.get("reason","")})')
                continue
            if l is None:
                diffs.append(f'`{k}`: only on GitHub ({g["conclusion"]})')
                continue
            if g['conclusion'] != l['conclusion']:
                diffs.append(f'`{k}`: conclusion GitHub={g["conclusion"]} lci={l["conclusion"]} {l.get("reason","")} {l.get("error","")}'.rstrip())
            gs = [s for s in g['steps'] if not SKIP_GH_STEPS.match(s[0])]
            ls = [s[:2] for s in l['steps'] if not SKIP_GH_STEPS.match(s[0] or '')]
            if [s[1] for s in gs] != [s[1] for s in ls] or len(gs) != len(ls):
                diffs.append(f'`{k}`: steps differ\n  - GitHub: {gs}\n  - lci:    {l["steps"]}')
            if g['exit_codes'] != l['exit_codes']:
                diffs.append(f'`{k}`: failing exit codes GitHub={g["exit_codes"]} lci={l["exit_codes"]}')
            for mk in sorted(set(g['markers']) | set(l['markers'])):
                if any(x.search(mk) for x in ign):
                    continue
                gv, lv = g['markers'].get(mk), l['markers'].get(mk)
                if gv != lv:
                    diffs.append(f'`{k}` marker `{mk}`: GitHub={gv!r} lci={lv!r}')
        summary['sides'][side] = {'jobs': len(gj), 'diffs': len(diffs), 'gaps': len(loc.get('gaps') or [])}
        lines += [f'## {side} (lci exit {loc["exit"]}, {loc["seconds"]}s, {len(gj)} GitHub jobs)', '']
        lines += ['- ' + x for x in diffs] or ['- MATCH']
        if loc.get('gaps'):
            lines += ['', 'lci gaps: ' + json.dumps(loc['gaps'])[:600]]
        lines.append('')
    open(os.path.join(d, 'report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    json.dump(summary, open(os.path.join(d, 'summary.json'), 'w'), indent=1)
    print('\n'.join(lines))


def run_all(names):
    for n in names:
        publish(n)
    with cf.ThreadPoolExecutor(4) as ex:
        futs = [ex.submit(f, n) for n in names for f in (win, linux, gh)]
        for f in futs:
            try:
                f.result()
            except Exception as e:  # keep going; report shows what is missing
                print('ERROR', e)
    for n in names:
        compare(n)


if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        run_all(names)
    else:
        for n in names:
            {'publish': publish, 'gh': gh, 'win': win, 'linux': linux, 'compare': compare}[cmd](n)
