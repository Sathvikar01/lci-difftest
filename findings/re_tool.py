#!/usr/bin/env python3
"""RE driver: leg-cache checks with lci in scratch clones.

  re_tool.py clone <branch> <dir>          clone fx/<branch> of lci-difftest into <dir>
  re_tool.py run <dir> <tag> [lci args...]  lci run --json --parallel 1 <args>; print one line per job
  re_tool.py sh <dir> <cmd...>              run a command in <dir> (git, file edits)

The JSON of each run goes to <dir>/../<basename>-<tag>.json. Set RE_LCI to another lci binary.
"""
import json, os, subprocess, sys

URL = 'https://github.com/sankalphs/lci-difftest.git'
ENV = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def free_mb():
    if os.name != 'nt':
        return 99999
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    try:
        return int(out)
    except ValueError:
        return 99999


def summary(d):
    r = d.get('result') or {}
    parts = []
    for j in r.get('jobs', []):
        legs = j.get('legs') or []
        if not legs:
            parts.append('%s=%s/%s' % (j['id'], j.get('status'), j.get('reason') or '-'))
            continue
        for l in legs:
            tag = 'C' if l.get('cached') else 'R'
            parts.append('%s=%s:%s/%s' % (l.get('name') or j['id'], tag, l.get('status'), l.get('reason') or '-'))
    c = r.get('cache') or {}
    err = (d.get('error') or {}).get('code', '')
    return 'ok=%s err=%s cache.off=%s stored=%s | %s' % (d.get('ok'), err, c.get('off', ''), c.get('stored', ''),
                                                       ' '.join(parts))


def main():
    cmd = sys.argv[1]
    if cmd == 'clone':
        br, dest = sys.argv[2], sys.argv[3]
        subprocess.run(['git', 'clone', '-q', '--branch', 'fx/' + br, URL, dest], check=True, env=ENV)
        return
    if cmd == 'sh':
        subprocess.run(sys.argv[3:], cwd=sys.argv[2], check=False, env=ENV)
        return
    if cmd == 'run':
        d, tag = sys.argv[2], sys.argv[3]
        mb = free_mb()
        if mb < 1500:
            print('LOWMEM %d MB: not run' % mb)
            sys.exit(9)
        lci = os.environ.get('RE_LCI', 'lci')
        p = subprocess.run([lci, 'run', '--json', '--parallel', '1'] + sys.argv[4:], cwd=d, capture_output=True,
                           text=True, encoding='utf-8', errors='replace', env=ENV)
        out = os.path.join(os.path.dirname(os.path.abspath(d)), os.path.basename(os.path.abspath(d)) + '-' + tag + '.json')
        open(out, 'w', encoding='utf-8').write(p.stdout)
        try:
            data = json.loads(p.stdout)
        except ValueError:
            print('[%s] exit=%d no JSON: %s' % (tag, p.returncode, (p.stdout + p.stderr)[-400:]))
            return
        print('[%s] exit=%d mem=%d %s' % (tag, p.returncode, mb, summary(data)))
        return
    sys.exit('unknown command')


main()
