#!/usr/bin/env python3
"""SU driver for one-file-per-case fixtures (su-ld*): publish, one lci run per workflow file on Windows and
in WSL (findings/sc_wfloop.py), GitHub, then a table per file.

Usage (from D:\\Coding\\lci-difftest):
  python findings/su_ld.py all <fixture>      publish, win, linux, gh, table
  python findings/su_ld.py <step> <fixture>   step = publish|win|linux|gh|table
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as H  # noqa: E402


def files(name):
    d = os.path.join(ROOT, 'fixtures', name, '.github', 'workflows')
    return sorted(f for f in os.listdir(d) if f.endswith('.yml'))


def win(name):
    m = H.meta(name)
    out = os.path.join(H.out_dir(name), 'wfwin.json')
    subprocess.run([sys.executable, os.path.join(ROOT, 'findings', 'sc_wfloop.py'), H.URL, m['branch'], m['sha'], out]
                   + files(name), check=True)


def linux(name):
    m = H.meta(name)
    out = H.wsl_path(os.path.join(H.out_dir(name), 'wflinux.json'))
    script = H.wsl_path(os.path.join(ROOT, 'findings', 'sc_wfloop.py'))
    cmd = (f'export PATH={H.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; cd ~; '
           f"python3 '{script}' '{H.URL}' '{m['branch']}' '{m['sha']}' '{out}' " + ' '.join(files(name)))
    subprocess.run(['wsl', '-d', H.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))


def table(name):
    od = H.out_dir(name)
    gh = json.load(open(os.path.join(od, 'gh.json'), encoding='utf-8'))
    ghj = gh.get('jobs') or {}
    res = {}
    for side in ('wfwin', 'wflinux'):
        p = os.path.join(od, side + '.json')
        res[side] = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    cases = {}
    cp = os.path.join(ROOT, 'fixtures', name, 'cases.json')
    if os.path.exists(cp):
        cases = json.load(open(cp, encoding='utf-8'))
    rows = []
    for f in files(name):
        k = f[3:-4] if f.startswith('ld-') else f[:-4]
        g = {jn: (j['conclusion'], j['os'], j['markers']) for jn, j in ghj.items() if jn.startswith(f + '/')}
        gtxt = '; '.join(f"{o}:{c}:{json.dumps(mk, ensure_ascii=False)}" for jn, (c, o, mk) in sorted(g.items())) or 'NO JOBS'
        out = [f'{f} case={json.dumps(cases.get(k), ensure_ascii=False)}', f'  gh   : {gtxt[:400]}']
        for side in ('wfwin', 'wflinux'):
            r = res[side].get(f)
            if r is None:
                out.append(f'  {side}: -')
                continue
            jt = '; '.join(f"{v[0]}:{v[1]}:{json.dumps(v[3], ensure_ascii=False)}" for jn, v in sorted((r.get('jobs') or {}).items()))
            out.append(f"  {side}: exit={r.get('exit')} code={r.get('code')} {r.get('msg', '')[:160]} | {jt[:300]}")
        rows.append('\n'.join(out))
    txt = '\n'.join(rows) + '\n'
    open(os.path.join(od, 'table.txt'), 'w', encoding='utf-8').write(txt)
    print(txt)


def main():
    step, names = sys.argv[1], sys.argv[2:]
    for n in names:
        if step in ('publish', 'all'):
            H.publish(n)
        if step in ('win', 'all'):
            win(n)
        if step in ('linux', 'all'):
            linux(n)
        if step in ('gh', 'all'):
            H.gh(n)
        if step in ('table', 'all'):
            table(n)


if __name__ == '__main__':
    main()
