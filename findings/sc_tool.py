#!/usr/bin/env python3
"""SC driver: publish, lci Windows, lci WSL (one at a time), GitHub, compare + invalid-workflow table.

Usage (from D:\\Coding\\lci-difftest):
  python findings/sc_tool.py all <fixture>...    each fixture in turn
  python findings/sc_tool.py <step> <fixture>... step = publish|win|linux|gh|compare
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as d  # noqa: E402

LOCAL = os.path.join(ROOT, 'findings', 'sc_local.py')
os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    try:
        return int(out)
    except ValueError:
        return -1


def memwait():
    import time
    for _ in range(60):
        mb = free_mb()
        if mb >= 1500 or mb < 0:
            print('free commit MB', mb, flush=True)
            return
        print('low memory, waiting', mb, flush=True)
        time.sleep(30)


def win(name):
    memwait()
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'windows.json')
    subprocess.run([sys.executable, LOCAL, d.URL, m['branch'], m['sha'], out] + d.cfg(name).get('lci_args', []),
                   check=True)
    print('win', name, 'done', flush=True)


def linux(name):
    memwait()
    m = d.meta(name)
    out = d.wsl_path(os.path.join(d.out_dir(name), 'linux.json'))
    script = d.wsl_path(LOCAL)
    args = ' '.join("'" + a + "'" for a in d.cfg(name).get('lci_args', []))
    cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; '
           f'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; cd ~; '
           f"python3 '{script}' '{d.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux', name, 'done', flush=True)


def invalid_table(name):
    o = d.out_dir(name)
    ghr = json.load(open(os.path.join(o, 'gh.json'), encoding='utf-8'))
    rows = []
    sides = {}
    for side in ('windows', 'linux'):
        p = os.path.join(o, side + '.json')
        if os.path.exists(p):
            loc = json.load(open(p, encoding='utf-8'))
            inv = loc.get('invalid') or []
            sides[side] = {os.path.basename(x.get('path') or x.get('file') or x.get('workflow') or str(x))
                           if isinstance(x, dict) else os.path.basename(str(x)): x for x in inv}
            sides[side + '_err'] = loc.get('error')
    runs = {os.path.basename(r['path']): r for r in ghr['runs']}
    locs = {s: json.load(open(os.path.join(o, s + '.json'), encoding='utf-8'))
            for s in ('windows', 'linux') if os.path.exists(os.path.join(o, s + '.json'))}
    files = sorted(os.listdir(os.path.join(d.ROOT, 'fixtures', name, '.github', 'workflows')))
    for wf in files:
        r = runs.get(wf)
        if r is None:
            rows.append(f'**NO RUN** | {wf} | GitHub has no run |')
            continue
        gj = sorted(f"{v['conclusion']}" for k, v in ghr['jobs'].items() if k.startswith(wf + '/'))
        g_inv = not gj and r['conclusion'] in ('failure', 'startup_failure')
        line = f"| {wf} | {'INVALID' if g_inv else 'ok ' + ','.join(gj)} ({r['conclusion']}) |"
        diff = False
        for side in ('windows', 'linux'):
            if side not in sides:
                line += ' - |'
                continue
            l_inv = wf in sides[side]
            if l_inv:
                x = sides[side][wf]
                line += ' INVALID ' + (json.dumps(x.get('message', ''))[:200] if isinstance(x, dict) else '') + ' |'
            else:
                lj = sorted(f"{v['conclusion']}{'(' + v.get('reason', '') + ')' if v.get('reason') else ''}"
                            for k, v in locs[side]['jobs'].items() if k.startswith(wf + '/'))
                line += (' ok ' + ','.join(lj) if lj else ' NOTHING') + ' |'
            diff |= l_inv != g_inv
        rows.append(('**DIFF** ' if diff else '') + line + ' ' + r['url'])
    txt = '\n'.join(['', '## load table (GitHub | windows | linux)', ''] + rows +
                    ['', 'windows error: ' + json.dumps(sides.get('windows_err'))[:300],
                     'linux error: ' + json.dumps(sides.get('linux_err'))[:300]])
    with open(os.path.join(o, 'report.md'), 'a', encoding='utf-8') as f:
        f.write(txt + '\n')
    print(txt, flush=True)


def compare(name):
    d.compare(name)
    invalid_table(name)


def errs(name):
    """Print GitHub's load error text (public run page) for each run without jobs."""
    import html, re, urllib.request
    o = d.out_dir(name)
    ghr = json.load(open(os.path.join(o, 'gh.json'), encoding='utf-8'))
    res = {}
    for r in sorted(ghr['runs'], key=lambda r: r['path']):
        wf = os.path.basename(r['path'])
        if any(k.startswith(wf + '/') for k in ghr['jobs']):
            continue
        t = urllib.request.urlopen(r['url']).read().decode('utf-8', 'replace')
        ms = sorted({html.unescape(m.group(1)).strip() for m in
                     re.finditer(r'(\(Line: \d+[^<]{0,300}|Error: [^<]{0,300})', t)})
        res[wf] = ms
        print(wf, '|', ' || '.join(ms)[:400], flush=True)
    json.dump(res, open(os.path.join(o, 'gh_errors.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


WFLOOP = os.path.join(ROOT, 'findings', 'sc_wfloop.py')


def wf_files(name):
    return sorted(f for f in os.listdir(os.path.join(d.ROOT, 'fixtures', name, '.github', 'workflows'))
                  if '-callee' not in f and f != 'callee.yml')


def wfwin(name):
    memwait()
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'windows_wf.json')
    subprocess.run([sys.executable, WFLOOP, d.URL, m['branch'], m['sha'], out] + wf_files(name), check=True)


def wflinux(name):
    memwait()
    m = d.meta(name)
    out = d.wsl_path(os.path.join(d.out_dir(name), 'linux_wf.json'))
    files = ' '.join("'" + f + "'" for f in wf_files(name))
    cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; '
           f'export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576; cd ~; '
           f"python3 '{d.wsl_path(WFLOOP)}' '{d.URL}' '{m['branch']}' '{m['sha']}' '{out}' {files}")
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


OLD_LCI = os.path.join(os.environ['TEMP'], 'sc-old', 'lci-old.exe')


def wfold(name):
    """Per-workflow loop with the 5b2d0a9 build on Windows (regression check)."""
    memwait()
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'old_wf.json')
    subprocess.run([sys.executable, WFLOOP, d.URL, m['branch'], m['sha'], out] + wf_files(name), check=True,
                   env=dict(os.environ, LCI=OLD_LCI))


def mall(name):
    """Minimal-fixture flow: per-workflow loops on main (Win+WSL) and 5b2d0a9 (Win), then GitHub."""
    for f in (wfwin, wflinux, wfold):
        try:
            f(name)
        except Exception as e:
            print('ERROR', f.__name__, name, e, flush=True)


STEPS = {'errs': errs, 'wfwin': wfwin, 'wflinux': wflinux, 'wfold': wfold, 'publish': d.publish, 'win': win,
         'linux': linux, 'gh': d.gh, 'compare': compare}

if __name__ == '__main__':
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'all':
        for n in names:
            d.publish(n)
        for n in names:
            for f in (win, linux):
                try:
                    f(n)
                except Exception as e:
                    print('ERROR', f.__name__, n, e, flush=True)
        for n in names:
            d.gh(n)
            compare(n)
    elif cmd == 'mall':
        for n in names:
            d.publish(n)
        for n in names:
            mall(n)
        for n in names:
            d.gh(n)
            errs(n)
    else:
        for n in names:
            STEPS[cmd](n)
