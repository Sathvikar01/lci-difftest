"""Run `lci plan --json` (and optionally `lci run --json`) once per caller workflow of a fixture.

Usage: python findings/se_percase.py <fixture> <glob-of-caller-files> [run]
Each case is a fresh git repo in %TEMP%/se-percase with all non-matching files plus ONE matching caller file,
so a refused file does not stop the other cases (#639). Prints one line per case.
"""
import fnmatch, json, os, shutil, subprocess, sys, tempfile

fx, pat = sys.argv[1], sys.argv[2]
do_run = len(sys.argv) > 3 and sys.argv[3] == 'run'
src = os.path.join('D:/Coding/lci-difftest/fixtures', fx)
wfd = os.path.join(src, '.github', 'workflows')
files = sorted(os.listdir(wfd))
cases = [f for f in files if fnmatch.fnmatch(f, pat)]
base = os.path.join(tempfile.gettempdir(), 'se-percase')
os.makedirs(base, exist_ok=True)
for c in cases:
    d = os.path.join(base, c.replace('.yml', ''))
    if os.path.exists(d):
        shutil.rmtree(d, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
    # SE_ONLY_WITH="callee.yml:case.yml,..." keeps callee.yml only in that case (an invalid callee stops plan).
    only = dict(x.split(':') for x in os.environ.get('SE_ONLY_WITH', '').split(',') if x)
    shutil.copytree(src, d, ignore=lambda dd, names: [n for n in names if (fnmatch.fnmatch(n, pat) and n != c)
                                                      or (n in only and only[n] != c)])
    g = lambda *a: subprocess.run(['git', *a], cwd=d, capture_output=True, text=True)
    g('init', '-q', '-b', 'fx/' + fx)
    g('add', '-A')
    g('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'case')
    cmd = ['lci', 'run' if do_run else 'plan', '--json'] + (['--no-cache', '--parallel', '1', '--os-policy', 'host'] if do_run else [])
    p = subprocess.run(cmd, cwd=d, capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        j = json.loads(p.stdout)
    except ValueError:
        print(c, 'exit', p.returncode, 'non-json', p.stdout[:200], p.stderr[:200])
        continue
    err = j.get('error') or {}
    jobs = []
    for w in (j.get('result') or {}).get('workflows', []) or []:
        for jb in w.get('jobs', []):
            if c.replace('.yml', '') in jb.get('key', ''):
                jobs.append(f"{jb['key'].split('/', 1)[1]}={jb.get('status')}")
    for jb in (j.get('result') or {}).get('jobs', []) or []:
        if c.replace('.yml', '') in jb.get('key', ''):
            jobs.append(f"{jb['key'].split('/', 1)[1]}={jb.get('status')}")
    print(c, 'exit', p.returncode, err.get('code', ''), (err.get('message') or '')[:160], ' '.join(jobs))
shutil.rmtree(base, ignore_errors=True)
