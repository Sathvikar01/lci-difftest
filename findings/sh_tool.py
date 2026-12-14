#!/usr/bin/env python3
"""SH: run fixtures with the lci MAIN build (private state) and compare with existing GitHub results.
Copy of findings/ts_tool.py with sh paths; --isolate allowed; --base also uses private dirs, one leg at a time, a free-memory gate and a version file per leg.

Usage (from D:\\Coding\\lci-difftest):
  python findings/sh_tool.py [--base] [--tag T] win|wsl|both <fx>...   legs into out/sh-main[-T]/<fx>/ (or out/sh-base[-T]/)
  python findings/sh_tool.py [--tag T] cmp <fx>...                     compare main (and base) with GitHub and the old report
  extra lci args after `--`: python findings/sh_tool.py win ue-x -- --os-policy host
Main binaries: %TEMP%/sh-bin/lci.exe (Windows) and /tmp/sh-bin/lci (WSL, copied from %TEMP%/sh-bin/lci-linux).
Main runs set LCI_STATE_DIR / LCI_ACTIONS_DIR (and LCI_TOOL_CACHE with SH_PRIVTOOLS=1) to private dirs: %TEMP%/sh-state, /var/tmp/sh-state.
--base runs the installed lci (Windows abdb238b, WSL 6a2dd183) with the default state dirs.
Each leg writes <side>.version: the `lci version` line of the binary that ran.
"""
import json, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest  # noqa: E402

TEMP = os.environ.get('TEMP') or os.environ.get('TMP') or '/tmp'
WIN_BIN = os.path.join(TEMP, 'sh-bin')
# SH_SUFFIX: separate private state (e.g. -vm); SH_FORCE=1: run SKIP fixtures; SH_PARALLEL: --parallel N;
# SH_SEED_WIN / SH_SEED_WSL: extra seeds 'node:22.23.5,node:20.20.2' copied from the shared caches.
SUFFIX = os.environ.get('SH_SUFFIX', '')
PRIV = os.environ.get('SH_PRIVTOOLS') == '1'  # default: shared tool cache (disk limit)
WIN_STATE = os.path.join(TEMP, 'sh-state' + SUFFIX)
WIN_SHARED = os.path.join(os.environ.get('LOCALAPPDATA', ''), 'lci', 'toolcache')


def _seeds(var):
    return [tuple(x.split(':', 1)) for x in os.environ.get(var, '').split(',') if ':' in x]


SEED_WIN = [('node', '24.22.3')] + _seeds('SH_SEED_WIN')
SEED_WSL = [('node', '24.23.0')] + _seeds('SH_SEED_WSL')
BASE_WIN = os.path.expanduser('~/AppData/Local/Programs/lci/lci.exe')
argv = sys.argv[1:]
EXTRA = []
if '--' in argv:
    i = argv.index('--')
    EXTRA, argv = argv[i + 1:], argv[:i]
BASE = '--base' in argv
YV = '--yv' in argv  # dirty-tree / gitlink fixtures: findings/yv_local.py with YV_CFG (as findings/yv_pub.py)
argv = [a for a in argv if a not in ('--base', '--yv')]
TAG = ''
if '--tag' in argv:
    i = argv.index('--tag')
    TAG = '-' + argv[i + 1]
    del argv[i:i + 2]
OUT = ('sh-base' if BASE else 'sh-main') + TAG
_cfg = difftest.cfg
difftest.cfg = lambda n: _cfg(n.split('/')[-1].split('--')[0])
SKIP = {'vm-nodefork2', 'vm-noderun', 'vm-race', 'vv-subssh', 'zw-cache', 'vy-fuzz1'}
GITENV = {'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'http.postBuffer', 'GIT_CONFIG_VALUE_0': '1048576'}


def free_mb():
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
    if m < need:
        print(f'LOWMEM {m} MB after 30 min, running anyway', flush=True)
    return m


def excluded(fx):
    if fx in SKIP and os.environ.get('SH_FORCE') != '1':
        return 'skip list'
    if json.load(open(os.path.join(ROOT, 'out', fx, 'meta.json'))).get('u'):
        return 'multi-commit fixture'
    a = _cfg(fx.split('--')[0]).get('lci_args', [])
    for bad in ('--secret', '--hosted', '--pr', '--event-file'):
        if any(x == bad or x.startswith(bad + '=') for x in a):
            return 'lci_args ' + bad
    return ''


def disp_args(fx, side):
    # pseudo fixture <fx>--<label> (q_dispatch): dispatch args from the recorded inputs.json
    if '--' not in fx:
        return []
    base, label = fx.split('--', 1)
    import glob
    for cf in glob.glob(os.path.join(ROOT, 'findings', '*_cases_*.json')):
        try:
            cases = json.load(open(cf, encoding='utf-8'))
        except Exception:  # noqa: BLE001
            continue
        for c in cases if isinstance(cases, list) else []:
            if isinstance(c, dict) and c.get('label') == label and os.path.exists(os.path.join(ROOT, 'fixtures', base, '.github', 'workflows', c.get('workflow', '-'))):
                f = os.path.join(ROOT, 'out', fx, 'inputs.json')
                a = ['--event', 'workflow_dispatch', '--workflow', c['workflow']]
                if os.path.exists(f):
                    a += ['--inputs', '@' + (difftest.wsl_path(f) if side == 'wsl' else f)]
                return a + c.get('lci_args', [])
    raise SystemExit('no case for ' + fx)


def args_for(fx, side='win'):
    a = list(_cfg(fx.split('--')[0]).get('lci_args', [])) + disp_args(fx, side)
    out, skip = [], False
    for x in a:
        if skip:
            skip = False
            continue
        if x == '--parallel':
            skip = True
            continue
        if x.startswith('--parallel='):
            continue
        out.append(x)
    return out + ['--parallel', os.environ.get('SH_PARALLEL', '1')] + EXTRA


def prep(fx, side):
    d = os.path.join(ROOT, 'out', OUT, fx)
    os.makedirs(d, exist_ok=True)
    for f in ('meta.json', 'gh.json'):
        shutil.copy(os.path.join(ROOT, 'out', fx, f), os.path.join(d, f))
    for p in (os.path.join(d, side + '.json'), os.path.join(d, side + '.version')):
        if os.path.exists(p):
            os.remove(p)
    return d


def seed_win(tools):
    for tool, v in SEED_WIN:
        dst = os.path.join(tools, tool, v)
        if not os.path.isdir(dst) and os.path.isdir(os.path.join(WIN_SHARED, tool, v)):
            shutil.copytree(os.path.join(WIN_SHARED, tool, v), dst, symlinks=True)
            open(dst + '.complete', 'w').close() if os.path.exists(os.path.join(WIN_SHARED, tool, v + '.complete')) else None


def local_script():
    return os.path.join(ROOT, 'findings', 'yv_local.py') if YV else os.path.join(ROOT, 'harness', 'local.py')


def yv_env(fx):
    if not YV:
        return {}
    sys.path.insert(0, os.path.join(ROOT, 'findings'))
    import yv_pub
    return {'YV_CFG': yv_pub.env_cfg(fx)}


def win(fx):
    d = prep(fx, 'windows')
    m = dict(difftest.meta(fx)); m["sha"] = os.environ.get("SH_SHA") or m["sha"]
    env = dict(os.environ, **GITENV, **yv_env(fx))
    env['DIFFTEST_WORK'] = os.path.join(TEMP, 'sh-work')
    if BASE:
        env['LCI'] = BASE_WIN
        for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
            if k == 'LCI_TOOL_CACHE' and not PRIV:
                continue
            env[k] = os.path.join(WIN_STATE + '-base', sub)
            os.makedirs(env[k], exist_ok=True)
        if PRIV:
            seed_win(env['LCI_TOOL_CACHE'])
    else:
        env['PATH'] = WIN_BIN + os.pathsep + env['PATH']
        env['LCI'] = os.path.join(WIN_BIN, 'lci.exe')
        for k, sub in (('LCI_STATE_DIR', 'state'), ('LCI_TOOL_CACHE', 'tools'), ('LCI_ACTIONS_DIR', 'actions')):
            if k == 'LCI_TOOL_CACHE' and not PRIV:
                continue
            env[k] = os.path.join(WIN_STATE, sub)
            os.makedirs(env[k], exist_ok=True)
        if PRIV:
            seed_win(env['LCI_TOOL_CACHE'])
    env['PATH'] = os.path.expanduser('~/.cargo/bin') + os.pathsep + env['PATH']
    v = subprocess.run([env['LCI'], 'version'], capture_output=True, text=True, env=env).stdout.strip()
    open(os.path.join(d, 'windows.version'), 'w').write(v + '\n')
    mem_gate()
    subprocess.run([sys.executable, local_script(), difftest.URL, m['branch'], m['sha'],
                    os.path.join(d, 'windows.json')] + args_for(fx, 'win'), env=env, timeout=1800)
    print('win', OUT, fx, 'done', v[:60], flush=True)


def wsl(fx):
    d = prep(fx, 'linux')
    m = dict(difftest.meta(fx)); m["sha"] = os.environ.get("SH_SHA") or m["sha"]
    out = difftest.wsl_path(os.path.join(d, 'linux.json'))
    vout = difftest.wsl_path(os.path.join(d, 'linux.version'))
    script = difftest.wsl_path(local_script())
    yv = ''.join(f"export {k}='{v}'; " for k, v in yv_env(fx).items())
    args = ' '.join("'" + a + "'" for a in args_for(fx, 'wsl'))
    gitenv = 'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; '
    if BASE:
        S = '/var/tmp/sh-state-base'
        seed = ''.join(f'[ -d {S}/tools/{t}/{v} ] || {{ mkdir -p {S}/tools/{t}; cp -a "$HOME/.cache/lci/toolcache/{t}/{v}" {S}/tools/{t}/; '
                       f'[ -e "$HOME/.cache/lci/toolcache/{t}/{v}.complete" ] && touch {S}/tools/{t}/{v}.complete; }}; '
                       for t, v in SEED_WSL)
        pre = ('export PATH=' + difftest.LINUX_PATH + '; export LCI=$HOME/.local/bin/lci; ' +
               (f'export LCI_STATE_DIR={S}/state LCI_TOOL_CACHE={S}/tools LCI_ACTIONS_DIR={S}/actions; '
                f'mkdir -p {S}/state {S}/tools {S}/actions; ' + seed if PRIV else
                f'export LCI_STATE_DIR={S}/state LCI_ACTIONS_DIR={S}/actions; mkdir -p {S}/state {S}/actions; '))
        work = '/var/tmp/sh-work-base'
    else:
        src = difftest.wsl_path(os.path.join(WIN_BIN, 'lci-linux'))
        S = '/var/tmp/sh-state' + SUFFIX
        seed = ''.join(f'[ -d {S}/tools/{t}/{v} ] || {{ mkdir -p {S}/tools/{t}; cp -a "$HOME/.cache/lci/toolcache/{t}/{v}" {S}/tools/{t}/; '
                       f'[ -e "$HOME/.cache/lci/toolcache/{t}/{v}.complete" ] && touch {S}/tools/{t}/{v}.complete; }}; '
                       for t, v in SEED_WSL)
        pre = (f"[ -x /tmp/sh-bin/lci ] || {{ mkdir -p /tmp/sh-bin && cp '{src}' /tmp/sh-bin/lci && chmod +x /tmp/sh-bin/lci; }}; "
               'export PATH=/tmp/sh-bin:' + difftest.LINUX_PATH + '; export LCI=/tmp/sh-bin/lci; ' +
               (f'export LCI_STATE_DIR={S}/state LCI_TOOL_CACHE={S}/tools LCI_ACTIONS_DIR={S}/actions; '
                f'mkdir -p {S}/state {S}/tools {S}/actions; ' + seed if PRIV else
                f'export LCI_STATE_DIR={S}/state LCI_ACTIONS_DIR={S}/actions; mkdir -p {S}/state {S}/actions; '))
        work = '/var/tmp/sh-work'
    mem_gate()
    cmd = (pre + gitenv + yv + f'export DIFFTEST_WORK={work}; mkdir -p {work}; cd ~; "$LCI" version > \'{vout}\'; '
           f"timeout 1800 python3 '{script}' '{difftest.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    subprocess.run(['wsl', '-d', difftest.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd],
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'), timeout=2000)
    v = open(os.path.join(d, 'linux.version')).read().strip() if os.path.exists(os.path.join(d, 'linux.version')) else 'NOVERSION'
    print('wsl', OUT, fx, 'done', v[:60], flush=True)


def report_diffs(path):
    res = {}
    if not os.path.exists(path):
        return res
    side = None
    for line in open(path, encoding='utf-8'):
        mm = re.match(r'^## (windows|linux) ', line)
        if mm:
            side = mm.group(1)
            res[side] = []
            continue
        if side and line.startswith('- ') and line.strip() != '- MATCH':
            res[side].append(re.sub(r'"(work|log_dir|hint)": "[^"]*"', '', line.rstrip())[:400])
    return res


def run_cmp(out, fx):
    import io, contextlib
    d = os.path.join(ROOT, 'out', out, fx)
    if not os.path.isdir(d):
        return None
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            difftest.compare(out + '/' + fx)
        except Exception as e:  # noqa: BLE001
            return {'error': str(e)}
    return report_diffs(os.path.join(d, 'report.md'))


def lci_err(out, fx, side):
    p = os.path.join(ROOT, 'out', out, fx, side + '.json')
    if not os.path.exists(p):
        return 'MISSING'
    e = json.load(open(p, encoding='utf-8')).get('error')
    return (e.get('code') if isinstance(e, dict) else str(e)[:80]) if e else 'ok'


def ver(out, fx, side):
    p = os.path.join(ROOT, 'out', out, fx, side + '.version')
    if not os.path.exists(p):
        return '?'
    t = open(p).read()
    mm = re.search(r'\(([0-9a-f]{8})', t) or re.search(r'\+([0-9a-f]{7})', t)
    return mm.group(1) if mm else t[:30]


def cmp(fx):
    g = json.load(open(os.path.join(ROOT, 'out', fx, 'gh.json'), encoding='utf-8'))
    concl = ','.join(sorted({str(r['conclusion']) for r in g['runs']}))
    old = report_diffs(os.path.join(ROOT, 'out', fx, 'report.md'))
    mainout = 'sh-main' + TAG
    new = run_cmp(mainout, fx) or {}
    base = run_cmp('sh-base' + TAG, fx)
    for side in ('windows', 'linux'):
        nj = sum(1 for v in g['jobs'].values() if v['os'] == side)
        ref = base.get(side) if base and side in base else old.get(side, [])
        refname = 'base' if base and side in base else 'old'
        n = new.get(side)
        if n is None:
            print(f'{fx} {side}: main MISSING ({lci_err(mainout, fx, side)})')
            continue
        o = set(ref)
        tag = 'SAME' if o == set(n) else 'CHANGED'
        print(f'{fx} {side}: ver={ver(mainout, fx, side)} gh_jobs={nj} gh={concl} main_err={lci_err(mainout, fx, side)} '
              f'{refname}={len(o)} main={len(n)} {tag}')
        for x in sorted(o - set(n)):
            print('   gone:', x[:300])
        for x in sorted(set(n) - o):
            print('   new: ', x[:300])
        for x in sorted(set(n) & o):
            print('   still:', x[:300])


if __name__ == '__main__':
    cmd, names = argv[0], argv[1:]
    if cmd == 'cmp':
        for n in names:
            cmp(n)
        sys.exit(0)
    run = []
    for n in names:
        why = excluded(n)
        if why:
            print('EXCLUDED', n, why, flush=True)
        else:
            run.append(n)
    for n in run:
        for side in (('win', 'wsl') if cmd == 'both' else (cmd,)):
            try:
                {'win': win, 'wsl': wsl}[side](n)
            except Exception as e:  # noqa: BLE001
                print('ERROR', side, n, e, flush=True)
