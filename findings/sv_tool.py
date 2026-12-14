"""SV: yb_tool with one lci run at a time (--parallel 1) and its own out dir.

  python findings/sv_tool.py local <fx> windows [policy] [glob] [outname]   lci per case file on this host
  python findings/sv_tool.py wsl <fx> [policy] [glob] [outname]              the same in WSL
  python findings/sv_tool.py gh <fx> [outname]                               GitHub runs of the published sha
  python findings/sv_tool.py cmp <fx> [outname]                              write out/<outname>/xk-report.md

outname (default <fx>) lets a sweep of an old fixture keep the old out/<fx> files: copy
out/<fx>/xk-gh.json to out/<outname>/ first and give outname to local/wsl/cmp.
Case files: every workflow file whose name does not start with '_' and matches glob; a copy keeps
the case file and the files it calls (transitively).
"""
import fnmatch, json, os, re, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yb_tool  # noqa: E402
import xi_tool  # noqa: E402

ROOT = xi_tool.ROOT


def run_file(name, src, f, policy):
    d = tempfile.mkdtemp(prefix='sv-')
    try:
        shutil.copytree(src, d, dirs_exist_ok=True)
        wd = os.path.join(d, '.github', 'workflows')
        keep, todo = {f}, [f]
        while todo:
            g = todo.pop()
            p = os.path.join(wd, g)
            if not os.path.isfile(p):
                continue
            for m in re.findall(r"\./\.github/workflows/([^\s@'\"]+)", open(p, encoding='utf-8', errors='replace').read()):
                for h in os.listdir(wd):
                    if h.lower() == m.lower() and h not in keep:
                        keep.add(h)
                        todo.append(h)
        for g in os.listdir(wd):
            if g not in keep and os.path.isfile(os.path.join(wd, g)):
                os.remove(os.path.join(wd, g))
        git = ['git', '-C', d, '-c', 'user.name=x', '-c', 'user.email=x@x', '-c', 'core.autocrlf=false']
        subprocess.run(git + ['init', '-q', '-b', 'fx/' + name], check=True)
        subprocess.run(git + ['add', '-A'], check=True)
        subprocess.run(git + ['commit', '-qm', 'x'], check=True)
        args = [os.environ.get('SV_LCI', 'lci'), 'run', '--json', '--no-cache', '--os-policy', policy, '--parallel', '1']
        p = subprocess.run(args, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
        try:
            j = json.loads(p.stdout)
        except Exception:
            j = {'raw': p.stdout[-500:] + p.stderr[-500:]}
        e = j.get('error') or {}
        rec = {'exit': p.returncode, 'ok': j.get('ok'), 'code': e.get('code', ''), 'error': e.get('message', ''),
               'raw': j.get('raw', ''), 'legs': [], 'jobs': []}
        r = j.get('result') or {}
        full = {}
        if r.get('log_dir') and os.path.exists(os.path.join(r['log_dir'], 'result.json')):
            full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
        for jb in full.get('jobs', r.get('jobs', [])) or []:
            rec['jobs'].append({k: jb.get(k) for k in ('id', 'name', 'status', 'reason', 'error', 'workflow',
                                                        'conclusion', 'result')})
            legs = jb.get('legs') or [{'index': None, 'name': jb.get('name'), 'status': jb.get('status'),
                                       'reason': jb.get('reason', ''), 'error': jb.get('error', ''), 'steps': []}]
            for lg in legs:
                mk = {}
                for st in lg.get('steps') or []:
                    lp = os.path.join(r.get('log_dir', ''), st.get('log') or '')
                    if st.get('log') and os.path.isfile(lp):
                        mk.update(xi_tool.marks(open(lp, encoding='utf-8', errors='replace').read()))
                rec['legs'].append({'job': jb.get('id'), 'index': lg.get('index'), 'name': lg.get('name'),
                                    'status': lg.get('status'), 'reason': lg.get('reason', ''),
                                    'error': (lg.get('error') or '')[:300], 'markers': mk})
        return f, rec
    finally:
        shutil.rmtree(d, ignore_errors=True)


def outdir(outname):
    d = os.path.join(ROOT, 'out', outname)
    os.makedirs(d, exist_ok=True)
    return d


def local(name, side, policy='host', pat='*', outname=''):
    outname = outname or name
    src = os.path.join(ROOT, 'fixtures', name)
    wfs = sorted(f for f in os.listdir(os.path.join(src, '.github', 'workflows'))
                 if not f.startswith('_') and fnmatch.fnmatch(f, pat))
    p = os.path.join(outdir(outname), f'xk-{side}.json')
    res = json.load(open(p, encoding='utf-8')) if pat != '*' and os.path.exists(p) else {}
    for f in wfs:
        f, rec = run_file(name, src, f, policy)
        res[f] = rec
        print(side, f, rec['exit'], rec['code'], rec['error'][:160], len(rec['legs']), 'legs', flush=True)
        json.dump(res, open(p, 'w', encoding='utf-8'), indent=1)


def wsl(name, policy='host', pat='*', outname=''):
    script = '/mnt/d/Coding/lci-difftest/findings/sv_tool.py'
    cmd = (f"export PATH={xi_tool.LINUX_PATH}; cd /tmp; "
           f"python3 '{script}' local '{name}' linux '{policy}' '{pat}' '{outname}'")
    subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def gh(name, outname=''):
    yb_tool.gh(name)
    if outname and outname != name:
        shutil.copy(os.path.join(xi_tool.out(name), 'xk-gh.json'), os.path.join(outdir(outname), 'xk-gh.json'))


def cmp(name, outname=''):
    if outname and outname != name:
        xi_tool_out = yb_tool.out
        yb_tool.out = lambda n: outdir(outname)
        try:
            yb_tool.cmp(name)
        finally:
            yb_tool.out = xi_tool_out
    else:
        yb_tool.cmp(name)


if __name__ == '__main__':
    cmd, name = sys.argv[1], sys.argv[2]
    {'local': local, 'wsl': wsl, 'gh': gh, 'cmp': cmp}[cmd](name, *sys.argv[3:])
