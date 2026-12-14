"""RQ (copy of rq_tool.py with rq names): per-file lci plan/run, GitHub collection and compare.

  python harness/difftest.py publish <fx>
  python findings/rq_tool.py local <fx> windows [plan|run] [glob]   lci once per case file on this host
  python findings/rq_tool.py wsl <fx> [plan|run] [glob]              the same in WSL (script file)
  python findings/rq_tool.py gh <fx>                                 GitHub runs of the published sha
  python findings/rq_tool.py cmp <fx>                                write out/<fx>/sp-report.md

Files that start with '_' (called workflows) stay in every local copy and are not run alone.
One lci process at a time, --parallel 1, a free commit memory check (Windows) before each run.
"""
import fnmatch, html, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xi_tool  # noqa: E402

ROOT = xi_tool.ROOT
marks = xi_tool.marks
out = xi_tool.out
LINUX_PATH = xi_tool.LINUX_PATH
SCR = os.path.join(os.environ.get('TEMP', '/tmp'), 'rq-scratch') if os.name == 'nt' else '/tmp/rq-scratch'
os.makedirs(SCR, exist_ok=True)


def free_mb():
    if os.name != 'nt':
        return 99999
    p = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True)
    try:
        return int(p.stdout.strip())
    except ValueError:
        return 99999


def wait_mem():
    while True:
        m = free_mb()
        if m >= 1500:
            return
        print('low commit memory', m, 'MB; waiting', flush=True)
        time.sleep(30)


def run_file(name, src, f, mode):
    d = tempfile.mkdtemp(prefix='rq-pc-', dir=SCR)
    try:
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        for g in os.listdir(wd):
            if g != f and not g.startswith('_'):
                os.remove(os.path.join(wd, g))
        dj = os.path.join(d, 'difftest.json')
        if os.path.exists(dj):
            os.remove(dj)
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        if mode == 'run':
            wait_mem()
            args = ['lci', 'run', '--json', '--no-cache', '--parallel', '1']
        else:
            args = ['lci', 'plan', '--json']
        p = subprocess.run(args, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        e = j.get('error') or {}
        rec = {'exit': p.returncode, 'ok': j.get('ok'), 'code': e.get('code', ''), 'error': e.get('message', ''),
               'raw': j.get('raw', ''), 'legs': [], 'jobs': [], 'warnings': [], 'missing_secrets': []}
        r = j.get('result') or {}
        rec['warnings'] = [w[:300] for w in r.get('warnings') or []]
        rec['missing_secrets'] = r.get('missing_secrets') or []
        full = {}
        if r.get('log_dir') and os.path.exists(os.path.join(r['log_dir'], 'result.json')):
            full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
        for jb in full.get('jobs', r.get('jobs', [])) or []:
            rec['jobs'].append({k: jb.get(k) for k in ('id', 'name', 'status', 'reason', 'error')})
            for lg in jb.get('legs') or []:
                mk = {}
                for st in lg.get('steps') or []:
                    lp = os.path.join(r.get('log_dir', ''), st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        mk.update(marks(open(lp, encoding='utf-8', errors='replace').read()))
                rec['legs'].append({'job': jb.get('id'), 'name': lg.get('name'), 'status': lg.get('status'),
                                    'reason': lg.get('reason', ''), 'error': (lg.get('error') or '')[:300],
                                    'markers': mk})
        return rec
    finally:
        def _rw(func, path, _exc):  # git objects are read-only on Windows
            os.chmod(path, 0o700)
            func(path)
        shutil.rmtree(d, onerror=_rw)


def local(name, side, mode='plan', pat='*'):
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(f for f in os.listdir(os.path.join(src, '.github', 'workflows'))
                 if not f.startswith('_') and fnmatch.fnmatch(f, pat))
    p = os.path.join(out(name), f'rq-{side}-{mode}.json')
    res = json.load(open(p, encoding='utf-8')) if pat != '*' and os.path.exists(p) else {}
    for f in wfs:
        rec = run_file(name, src, f, mode)
        res[f] = rec
        print(side, f, rec['exit'], rec['code'], rec['error'][:160], len(rec['legs']), 'legs', flush=True)
        json.dump(res, open(p, 'w', encoding='utf-8'), indent=1)


def wsl(name, mode='plan', pat='*'):
    sh = os.path.join(ROOT, 'findings', 'rq_wsl.sh')
    with open(sh, 'w', newline='\n') as fh:
        fh.write('#!/bin/bash\n')
        fh.write(f'export PATH="{LINUX_PATH}"\n')
        fh.write('cd /tmp || exit 1\n')
        fh.write('python3 /mnt/d/Coding/lci-difftest/findings/rq_tool.py local "$1" linux "$2" "$3"\n')
    subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash',
                    '/mnt/d/Coding/lci-difftest/findings/rq_wsl.sh', name, mode, pat], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def gh(name):
    xi_tool.gh(name)
    os.replace(os.path.join(out(name), 'xi-gh.json'), os.path.join(out(name), 'rq-gh.json'))
    g = json.load(open(os.path.join(out(name), 'rq-gh.json'), encoding='utf-8'))
    for wf, r in sorted(g.items()):
        if r['legs']:
            continue
        try:
            t = urllib.request.urlopen(r['url']).read().decode('utf-8', 'replace')
            s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t)))
            i = s.find('Invalid workflow file')
            if i < 0:
                i = s.find('Error ')
            r['err'] = (s[i:i + 600] if i >= 0 else '?').split(' Show more')[0][:500]
        except Exception as e:  # noqa: BLE001
            r['err'] = f'? {e}'
    json.dump(g, open(os.path.join(out(name), 'rq-gh.json'), 'w', encoding='utf-8'), indent=1)
    print('runs', len(g))


def cmp(name):
    o = out(name)
    g = json.load(open(os.path.join(o, 'rq-gh.json'), encoding='utf-8'))
    lines = [f'# {name} (rq_tool cmp)', '']
    for fn in sorted(os.listdir(o)):
        m = re.match(r'rq-(windows|linux)-(plan|run)\.json$', fn)
        if not m:
            continue
        loc = json.load(open(os.path.join(o, fn), encoding='utf-8'))
        lines += [f'## {m.group(1)} {m.group(2)}', '']
        for wf in sorted(loc):
            lr, gr = loc[wf], g.get(wf)
            lref = lr['exit'] == 2 or lr['code'].startswith('config')
            if gr is None:
                lines.append(f'- **{wf}**: NO GitHub run. lci exit {lr["exit"]} {lr["code"]} {lr["error"][:200]}')
                continue
            gref = not gr['legs']
            gj = {x['name']: x['status'] for x in gr['legs']}
            gm = {}
            for x in gr['legs']:
                gm.update(x['markers'])
            lm = {}
            for x in lr['legs']:
                lm.update(x['markers'])
            lj = {x['job']: x['status'] for x in lr['legs']} or {x['id']: x['status'] for x in lr['jobs']}
            if gref and lref:
                lines.append(f'- {wf}: both refuse. GitHub: {gr.get("err", "?")[:200]} | lci: {lr["error"][:200]}')
            elif gref:
                lines.append(f'- **{wf}** ({gr["url"]}): GITHUB REFUSES ({gr["conclusion"]}: {gr.get("err", "?")[:250]}), '
                             f'lci exit {lr["exit"]} {lr["code"]}')
            elif lref:
                lines.append(f'- **{wf}** ({gr["url"]}): LCI REFUSES, GitHub runs ({gr["conclusion"]}). lci: {lr["error"][:300]}')
            else:
                md = {k: (gm.get(k), lm.get(k)) for k in sorted(set(gm) | set(lm)) if gm.get(k) != lm.get(k)}
                lines.append(f'- {wf}: both run. GitHub {gr["conclusion"]} {gj} | lci exit {lr["exit"]} {lj}'
                             + (f' | **marker diffs** {md}' if md and m.group(2) == 'run' else ''))
        lines.append('')
    open(os.path.join(o, 'rq-report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    {'local': local, 'wsl': wsl, 'gh': gh, 'cmp': cmp}[cmd](*args)
