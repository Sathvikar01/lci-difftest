"""rf: run lci by hand on a clone with odd cwd / TEMP / env spellings and print the markers that differ
from a reference (the GitHub job markers of out/<fixture>/gh.json).

Usage: python rf_manual.py <fixture> <variant>... [--lci <exe>]
Variants: base, Path, lowdrive, short, tmpshort, tmplow, tmptrail, tmpslash, tcshort, tclow, tctrail, tcslash
The clone is %TEMP%\\rf-scratch\\clone_<fixture>_longname (made once).
"""
import json, os, re, subprocess, sys

ROOT = 'D:/Coding/lci-difftest'
S = os.path.join(os.environ['TEMP'], 'rf-scratch')
sys.path.insert(0, ROOT + '/harness')
import local  # noqa: E402  (markers_from, norm_status)

URL = 'https://github.com/sankalphs/lci-difftest.git'
PROFILE = os.environ['USERPROFILE']
USER = os.path.basename(PROFILE)


def redact(s):
    return s.replace(PROFILE, '%USERPROFILE%').replace(PROFILE.lower(), '%USERPROFILE%').replace(USER, '<user>')


def short(p):
    import ctypes
    buf = ctypes.create_unicode_buffer(1024)
    ctypes.windll.kernel32.GetShortPathNameW(p, buf, 1024)
    return buf.value


def clone(fx):
    meta = json.load(open(f'{ROOT}/out/{fx}/meta.json'))
    work = os.path.join(S, f'clone_{fx}_longname')
    if not os.path.exists(work):
        env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
        subprocess.run(['git', 'clone', '-q', '--branch', meta['branch'], URL, work], check=True, env=env)
        subprocess.run(['git', '-C', work, 'branch', '--unset-upstream'], capture_output=True)
        subprocess.run(['git', '-C', work, 'update-ref', '-d', 'refs/remotes/origin/' + meta['branch']], check=True)
    return work


def variant(name, work):
    env = dict(os.environ)
    cwd = work
    tdir = os.path.join(S, 'tempdir_longname')
    tcdir = os.path.join(S, 'toolcache_longname')
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(tcdir, exist_ok=True)
    if name == 'Path':
        env = {k: v for k, v in env.items()}
        env['Path'] = env.pop('PATH')
    elif name == 'lowdrive':
        cwd = work[0].lower() + work[1:]
    elif name == 'short':
        cwd = short(work)
    elif name.startswith('tmp') or name.startswith('tc'):
        key = ['TEMP', 'TMP'] if name.startswith('tmp') else ['LCI_TOOL_CACHE']
        d = tdir if name.startswith('tmp') else tcdir
        kind = name[3:] if name.startswith('tmp') else name[2:]
        v = {'short': short(d), 'low': d[0].lower() + d[1:], 'trail': d + '\\', 'slash': d.replace('\\', '/')}[kind]
        for k in key:
            env[k] = v
    return cwd, env


def run(fx, name, lci):
    work = clone(fx)
    cwd, env = variant(name, work)
    p = subprocess.run([lci, 'run', '--json', '--no-cache', '--parallel', '1', '--os-policy', 'strict'], cwd=cwd, env=env,
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    try:
        r = json.loads(p.stdout)['result']
    except Exception:
        print(name, 'bad json', redact(p.stdout[-600:] + p.stderr[-600:]))
        return
    full = json.load(open(os.path.join(r['log_dir'], 'result.json'), encoding='utf-8'))
    gh = json.load(open(f'{ROOT}/out/{fx}/gh.json', encoding='utf-8'))
    print(f'== {name}: exit {p.returncode} cwd-shape={"short" if "~" in cwd else "low" if cwd[0].islower() else "plain"}')
    for job in full['jobs']:
        for leg in job.get('legs') or []:
            key = job['key'].split('/')[0] + '/' + leg.get('name', job['id'])
            marks = {}
            for st in leg.get('steps') or []:
                lp = os.path.join(r['log_dir'], st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(local.markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            ref = (gh['jobs'].get(key) or {}).get('markers', {})
            print(f'  {key}: status={leg.get("status")} markers={len(marks)} gh={len(ref)}')
            for k in sorted(set(ref) | set(marks)):
                if ref.get(k) != marks.get(k):
                    print(f'    {k}: gh={redact(str(ref.get(k)))!r} lci={redact(str(marks.get(k)))!r}')


if __name__ == '__main__':
    args = sys.argv[1:]
    lci = 'lci'
    if '--lci' in args:
        i = args.index('--lci')
        lci = args[i + 1]
        del args[i:i + 2]
    fx = args[0]
    for v in args[1:]:
        run(fx, v, lci)
