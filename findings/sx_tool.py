#!/usr/bin/env python3
"""SX: workflow-level and job-level keys. Per-file lci runs (one at a time), GitHub collection, compare.

  python harness/difftest.py publish <fx>
  python findings/sx_tool.py local <fx> windows [glob]   lci run per case file on this host (sequential)
  python findings/sx_tool.py wsl <fx> [glob]              the same in WSL (sequential)
  python findings/sx_tool.py gh <fx>                      GitHub runs of the published sha (+ refusal texts)
  python findings/sx_tool.py cmp <fx>                     write out/<fx>/sx-report.md

Each case file is copied alone into a fresh git repo (files starting with '_' stay in every copy) and run with
`lci run --json --no-cache --parallel 1 --os-policy all`. LCI_STATE_DIR / LCI_ACTIONS_DIR are private
(%TEMP%/sx-scratch/state, /tmp/sx-state). Before each run the free commit memory is checked (Windows).
"""
import fnmatch, json, os, re, shutil, subprocess, sys, tempfile, time
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xi_tool  # noqa: E402

ROOT = xi_tool.ROOT
marks = xi_tool.marks
out = xi_tool.out
LINUX_PATH = xi_tool.LINUX_PATH
WIN = os.name == 'nt'
SCR = os.path.join(tempfile.gettempdir(), 'sx-scratch') if WIN else '/tmp/sx-scratch'


def free_mb():
    if not WIN:
        return 99999
    p = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                        '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                       capture_output=True, text=True)
    try:
        return int(p.stdout.strip())
    except ValueError:
        return 99999


def wait_mem():
    t0 = time.time()
    while True:
        m = free_mb()
        if m >= 1500:
            return m
        print(f'low commit memory {m} MB, waiting', flush=True)
        if time.time() - t0 > 1800:
            return m
        time.sleep(30)


def run_file(src, f, branch):
    os.makedirs(SCR, exist_ok=True)
    d = tempfile.mkdtemp(prefix='sx-', dir=SCR)
    try:
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        for g in os.listdir(wd):
            if g != f and not g.startswith('_'):
                os.remove(os.path.join(wd, g))
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', branch], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        env = dict(os.environ, LCI_STATE_DIR=os.path.join(SCR, 'state'), LCI_ACTIONS_DIR=os.path.join(SCR, 'actions'),
                   GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
        args = [os.environ.get('SX_LCI', 'lci'), 'run', '--json', '--no-cache', '--os-policy', 'all', '--parallel', '1']
        p = subprocess.run(args, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        e = j.get('error') or {}
        r = j.get('result') or {}
        rec = {'exit': p.returncode, 'ok': j.get('ok'), 'code': e.get('code', ''), 'error': e.get('message', ''),
               'details': e.get('details'), 'raw': j.get('raw', ''), 'invalid': r.get('invalid_workflows') or [],
               'warnings': r.get('warnings') or [], 'gaps': r.get('gaps') or [], 'legs': []}
        full = {}
        if r.get('log_dir') and os.path.exists(os.path.join(r['log_dir'], 'result.json')):
            full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
            rec['invalid'] = rec['invalid'] or full.get('invalid_workflows') or []
        for jb in full.get('jobs', r.get('jobs', [])) or []:
            legs = jb.get('legs') or [{'index': None, 'name': jb.get('name'), 'status': jb.get('status'),
                                       'reason': jb.get('reason', ''), 'error': jb.get('error', ''), 'steps': []}]
            for lg in legs:
                mk = {}
                for st in lg.get('steps') or []:
                    lp = os.path.join(r.get('log_dir', ''), st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        mk.update(marks(open(lp, encoding='utf-8', errors='replace').read()))
                rec['legs'].append({'job': jb.get('id'), 'index': lg.get('index'), 'name': lg.get('name'),
                                    'status': lg.get('status'), 'reason': lg.get('reason', ''),
                                    'error': (lg.get('error') or '')[:300], 'markers': mk,
                                    'steps': [[s.get('name'), s.get('conclusion') or s.get('status')]
                                              for s in lg.get('steps') or []]})
        return rec
    finally:
        shutil.rmtree(d, ignore_errors=True)


def local(name, side, pat='*'):
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(f for f in os.listdir(os.path.join(src, '.github', 'workflows'))
                 if not f.startswith('_') and fnmatch.fnmatch(f, pat))
    p = os.path.join(out(name), f'sx-{side}{os.environ.get("SX_TAG", "")}.json')
    res = json.load(open(p, encoding='utf-8')) if pat != '*' and os.path.exists(p) else {}
    for f in wfs:
        m = wait_mem()
        rec = run_file(src, f, 'fx/' + name)
        rec['free_mb'] = m
        res[f] = rec
        inv = '; '.join((i.get('message') or str(i))[:140] for i in rec['invalid'])
        print(side, f, rec['exit'], rec['code'], (rec['error'] or inv)[:160], len(rec['legs']), 'legs', flush=True)
    json.dump(res, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


def wsl(name, pat='*'):
    script = '/mnt/d/Coding/lci-difftest/findings/sx_tool.py'
    sh = os.path.join(tempfile.gettempdir(), 'sx-scratch', 'sx_wsl.sh')
    os.makedirs(os.path.dirname(sh), exist_ok=True)
    with open(sh, 'w', newline='\n') as fh:
        envs = ''.join(f"export {k}='{os.environ[k]}'\n" for k in ('SX_LCI_LINUX', 'SX_TAG') if os.environ.get(k))
        if os.environ.get('SX_LCI_LINUX'):
            envs += "export SX_LCI=\"$SX_LCI_LINUX\"\n"
        fh.write(f"export PATH={LINUX_PATH}\n{envs}cd /tmp || exit 1\npython3 '{script}' local '{name}' linux '{pat}'\n")
    wp = '/mnt/' + sh[0].lower() + sh[2:].replace('\\', '/')
    subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'bash', wp], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def gh(name):
    xi_tool.gh(name)
    os.replace(os.path.join(out(name), 'xi-gh.json'), os.path.join(out(name), 'sx-gh.json'))
    g = json.load(open(os.path.join(out(name), 'sx-gh.json'), encoding='utf-8'))
    for wf, v in g.items():
        r = xi_tool.api(f'repos/{xi_tool.REPO}/actions/runs/{v["run"]}')
        v['display_title'] = r.get('display_title')
        v['name'] = r.get('name')
    json.dump(g, open(os.path.join(out(name), 'sx-gh.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    subprocess.run([sys.executable, os.path.join(ROOT, 'findings', 'up_ghload.py'), name])


def own_invalid(rec):
    # entries for helper files (_*.yml) that stay in every copy are not the case file's verdict
    errs = list(rec.get('invalid') or []) + list(((rec.get('details') or {}).get('errors')) or [])
    if not errs and rec.get('code') in ('config.workflow_invalid', 'config.expression_invalid'):
        errs = [{'file': (rec.get('details') or {}).get('file') or '', 'message': rec.get('error')}]
    return [i for i in errs if not os.path.basename(i.get('file') or '').startswith('_')]


def lverdict(rec):
    if own_invalid(rec):
        return 'refused'
    return 'ran'


def cmp(name):
    d = out(name)
    g = json.load(open(os.path.join(d, 'sx-gh.json'), encoding='utf-8'))
    ge = {}
    pe = os.path.join(d, 'up-gh-errors.json')
    if os.path.exists(pe):
        ge = json.load(open(pe, encoding='utf-8'))
    wfs = sorted(os.listdir(os.path.join(ROOT, 'fixtures', name, '.github', 'workflows')))
    lines = [f'# {name}', '']
    for side in ('windows', 'linux', 'windows-main', 'linux-main'):
        p = os.path.join(d, f'sx-{side}.json')
        if not os.path.exists(p):
            continue
        loc = json.load(open(p, encoding='utf-8'))
        lines += [f'## {side}', '']
        for f in wfs:
            if f.startswith('_'):
                continue
            gr, lr = g.get(f), loc.get(f)
            if not gr:
                gerr = ge.get(f, {})
                gv = 'refused' if gerr.get('errors') else ('NO-RUN' if not gerr else gerr.get('conclusion'))
            else:
                gv = 'refused' if not gr['legs'] and gr['conclusion'] in ('failure', 'startup_failure') else 'ran'
            if lr is None:
                lines.append(f'- `{f}`: no lci record')
                continue
            lv = lverdict(lr)
            gtxt = '; '.join((ge.get(f) or {}).get('errors') or [])[:200]
            ltxt = '; '.join((i.get('message') or str(i)) for i in own_invalid(lr))[:200] or lr['error'][:200]
            if gv != lv:
                lines.append(f'- `{f}`: VERDICT GitHub={gv} ({gtxt}) lci={lv} exit {lr["exit"]} ({ltxt})')
                continue
            if gv != 'ran':
                lines.append(f'- `{f}`: both {gv} | gh: {gtxt[:120]} | lci: {ltxt[:120]}')
                continue
            gl = sorted((x['name'], x['status'], json.dumps(x['markers'], sort_keys=True)) for x in gr['legs'])
            ll = sorted((x['name'], {'passed': 'success', 'failed': 'failure'}.get(x['status'], x['status']),
                         json.dumps(x['markers'], sort_keys=True)) for x in lr['legs'])
            # compare only legs of this side's OS when GitHub ran both; markers carry os where needed
            if gl == ll:
                lines.append(f'- `{f}`: match ({len(gl)} legs)')
            else:
                lines.append(f'- `{f}`: DIFF\n  - GitHub: {gl}\n  - lci:    {ll}')
                errs = [x['error'] for x in lr['legs'] if x['error']]
                if errs:
                    lines.append(f'  - lci errors: {errs[:3]}')
        lines.append('')
    open(os.path.join(d, 'sx-report.md'), 'w', encoding='utf-8').write('\n'.join(lines))
    print('\n'.join(lines))


if __name__ == '__main__':
    cmd, name, *rest = sys.argv[1:]
    {'local': local, 'wsl': wsl, 'gh': gh, 'cmp': cmp}[cmd](name, *rest)
