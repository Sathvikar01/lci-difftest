#!/usr/bin/env python3
"""SA regression sweep driver: rerun old fixtures locally (Windows, WSL) against the recorded GitHub result.

Usage (from D:\\Coding\\lci-difftest):
  python findings/sa_tool.py run <fixture>...      run win (+linux), compare, keep new report, restore old files
  python findings/sa_tool.py list                  print progress
Per fixture: backs up out/<fx>/{windows.json,linux.json,report.md,summary.json} to %TEMP%/sa-backup/<fx>,
runs the harness win/linux/compare (gh.json is never touched), copies the new files to %TEMP%/sa-new/<fx>,
restores the backup and records old/new status in findings/sa_progress.json.
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.gettempdir()
SAW = os.environ.get('SA_WORK', 'D:/Coding/sa-work')  # outside %TEMP%: something deleted entries there
BK = os.path.join(SAW, 'sa-backup')
NEW = os.path.join(SAW, 'sa-new')
PROG = os.path.join(ROOT, 'findings', 'sa_progress.json')
FILES = ('windows.json', 'linux.json', 'report.md', 'summary.json')
# WSL lost these tools in the 2026-12-10 reset.
WSL_SKIP = re.compile(r'\bpwsh\b|shell: *powershell|\bbun\b|setup-bun|cargo|rustup|setup-java|\bjava\b|dotnet', re.I)


HOMEP = os.path.expanduser('~')
USER = os.path.basename(HOMEP)


def norm(s):
    s = s.replace(HOMEP, '%USERPROFILE%').replace(HOMEP.replace('\\', '/'), '%USERPROFILE%')
    for pre in ('\\Users\\', '\\\\Users\\\\', '/Users/', '/home/'):
        s = s.replace(pre + USER, pre + '<user>')
    return s


def log(*a):
    s = time.strftime('%H:%M:%S ') + ' '.join(str(x) for x in a)
    print(norm(s), flush=True)


NODE_CMD = re.compile(r'(?:run:|^\s+|&& *|; *)(?:node|npm|npx) ', re.M)
GO_CMD = re.compile(r'(?:run:|^\s+|&& *|; *)go (?:test|build|run|vet|mod|version|env)', re.M)


def wsl_lacks(txt):
    if WSL_SKIP.search(txt):
        return True
    if NODE_CMD.search(txt) and 'setup-node' not in txt:
        return True
    return bool(GO_CMD.search(txt) and 'setup-go' not in txt)


def free_mb():
    try:
        o = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                            '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                           capture_output=True, text=True, timeout=60).stdout.strip()
        return int(o)
    except Exception:
        return 99999


def wait_mem():
    waited = 0
    while True:
        f = free_mb()
        if f >= 1500:
            if waited:
                log(f'memory ok after {waited}s wait ({f} MB)')
            return
        if waited == 0:
            log(f'low commit memory {f} MB: waiting')
        time.sleep(30)
        waited += 30


def sides(report):
    out = {}
    if not os.path.exists(report):
        return out
    txt = open(report, encoding='utf-8', errors='replace').read()
    for m in re.finditer(r'^## (windows|linux) \(lci exit (-?\d+), ([\d.]+)s, (\d+) GitHub jobs\)\n\n(.*?)(?=^## |\Z)',
                         txt, re.M | re.S):
        body = m.group(5).strip()
        out[m.group(1)] = 'MATCH' if body.startswith('- MATCH') else 'DIFF'
    return out


def fx_text(name):
    txt = ''
    for p in glob.glob(os.path.join(ROOT, 'fixtures', name, '**', '*'), recursive=True, include_hidden=True):
        if os.path.isfile(p) and p.endswith(('.yml', '.yaml', '.json', '.sh', '.ps1')):
            txt += open(p, encoding='utf-8', errors='replace').read()
    return txt


def harness(cmd, name, timeout=900):
    t0 = time.time()
    env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
    fx = os.path.join(ROOT, 'fixtures', name)
    drv = ('zl_pub.py' if os.path.exists(os.path.join(fx, 'zl.json')) else
           'u_pub.py' if os.path.exists(os.path.join(fx, 'u.json')) else 'difftest.py')
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, 'harness', drv), cmd, name], cwd=ROOT, env=env,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    try:
        outp, _ = p.communicate(timeout=timeout)
        ok = p.returncode == 0
        tail = outp[-600:]
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True)
        if cmd == 'linux':
            subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '-e', 'pkill', '-f', 'lci run'], capture_output=True)
        try:
            p.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            pass
        ok, tail = False, 'TIMEOUT'
    log(f'  {cmd} {name}: {"ok" if ok else "FAIL"} {round(time.time() - t0)}s' + ('' if ok else ' ' + tail))
    return ok


def load():
    return json.load(open(PROG)) if os.path.exists(PROG) else {}


def run(name):
    d = os.path.join(ROOT, 'out', name)
    bk = os.path.join(BK, name)
    if not os.path.exists(os.path.join(d, 'gh.json')) or not os.path.exists(os.path.join(d, 'meta.json')):
        log('skip', name, 'no gh.json/meta.json')
        return
    if not os.path.isdir(bk):  # first time: back up the recorded files
        os.makedirs(bk)
        for f in FILES:
            if os.path.exists(os.path.join(d, f)):
                shutil.copy2(os.path.join(d, f), os.path.join(bk, f))
    old = sides(os.path.join(bk, 'report.md'))
    gj = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))['jobs'].values()
    gos = {j['os'] for j in gj}
    do_win = 'windows' in old and 'windows' in gos
    wsl_tool = wsl_lacks(fx_text(name))
    do_linux = 'linux' in old and 'linux' in gos and not wsl_tool
    log('fixture', name, 'old', old, 'win' if do_win else '-', 'linux' if do_linux else ('-(WSL tool)' if wsl_tool else '-'))
    for f in FILES:  # start clean so a failed side does not compare stale data
        if os.path.exists(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
    res = {'old': old, 'wsl': do_linux, 'win': do_win, 'wsl_tool': wsl_tool}
    if do_win:
        wait_mem()
        res['win_ok'] = harness('win', name)
    if do_linux:
        wait_mem()
        res['linux_ok'] = harness('linux', name)
    if os.path.exists(os.path.join(d, 'windows.json')) or os.path.exists(os.path.join(d, 'linux.json')):
        harness('compare', name)
    nd = os.path.join(NEW, name)
    os.makedirs(nd, exist_ok=True)
    for f in FILES:
        if os.path.exists(os.path.join(d, f)):
            shutil.copy2(os.path.join(d, f), os.path.join(nd, f))
    res['new'] = sides(os.path.join(nd, 'report.md'))
    rp = os.path.join(nd, 'report.md')
    res['diffs'] = norm(open(rp, encoding='utf-8', errors='replace').read())[:3000] if os.path.exists(rp) else ''
    # restore recorded files
    for f in FILES:
        if os.path.exists(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
        if os.path.exists(os.path.join(bk, f)):
            shutil.copy2(os.path.join(bk, f), os.path.join(d, f))
    res['ts'] = time.strftime('%Y-%m-%d %H:%M')
    tags = []
    for s in ('windows', 'linux'):
        o, n = old.get(s), res['new'].get(s)
        ran = res.get('win_ok') if s == 'windows' else res.get('linux_ok')
        if o and ran is False:
            tags.append(s + ':NORUN')
        elif o == 'MATCH' and n == 'DIFF':
            tags.append(s + ':REGRESSION?')
        elif o == 'DIFF' and n == 'MATCH':
            tags.append(s + ':fixed')
    res['tags'] = tags
    log('  result', name, res['new'], tags)
    # remove matching work clones, keep differing ones for triage
    meta = json.load(open(os.path.join(d, 'meta.json')))
    wd = meta['branch'].replace('/', '_') + '-' + meta['sha'][:8]
    if not any('REGRESSION' in t for t in tags):
        p = os.path.join(TMP, 'lci-difftest-work', wd)
        if os.path.exists(p):
            subprocess.run(['cmd', '/c', 'attrib', '-R', '/S', '/D', p + '\\*'], capture_output=True)
            shutil.rmtree(p, ignore_errors=True)
        if do_linux:
            subprocess.run(['wsl', '-d', 'Ubuntu-26.04', '--cd', '~', '-e', 'rm', '-rf', 'difftest-work/' + wd],
                           capture_output=True, env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    prog = load()
    prog[name] = res
    json.dump(prog, open(PROG, 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'run':
        for n in sys.argv[2:]:
            try:
                run(n)
            except Exception as e:
                log('ERROR', n, repr(e))
    elif sys.argv[1] == 'list':
        for k, v in load().items():
            print(k, v.get('old'), v.get('new'), v.get('tags'))
