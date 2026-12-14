#!/usr/bin/env python3
"""Regenerate the progress list at the end of findings/sa.md from findings/sa_progress.json."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
prog = json.load(open(os.path.join(ROOT, 'findings', 'sa_progress.json')))
md = os.path.join(ROOT, 'findings', 'sa.md')
head = open(md, encoding='utf-8').read().split('<!-- progress -->')[0]


def cell(k, v, s):
    o, n = v['old'].get(s), v.get('new', {}).get(s)
    if not o:
        return '-'
    ran = v.get('win') if s == 'windows' else v.get('wsl')
    gh = json.load(open(os.path.join(ROOT, 'out', k, 'gh.json'), encoding='utf-8'))['jobs'].values()
    if not ran and not any(j['os'] == s for j in gh):
        return f'{o} (no GitHub {s} jobs) / not run'
    if not ran:
        return f'{o} / not run' + (' (WSL tool)' if s == 'linux' and v.get('wsl_tool') else '')
    if (v.get('win_ok') if s == 'windows' else v.get('linux_ok')) is False:
        return f'{o} / NORUN'
    return f'{o} / {n}'


reg = [k for k, v in prog.items() if any('REGRESSION' in t for t in v.get('tags', []))]
fixed = [k + '(' + ','.join(t.split(':')[0] for t in v['tags'] if 'fixed' in t) + ')'
         for k, v in prog.items() if any('fixed' in t for t in v.get('tags', []))]
norun = [k for k, v in prog.items() if any('NORUN' in t for t in v.get('tags', []))]
wslskip = [k for k, v in prog.items() if v.get('wsl_tool') and v['old'].get('linux')]
lines = ['<!-- progress -->', '', '## Progress (fixtures done)', '',
         f'Done: {len(prog)} fixtures. Old MATCH -> new DIFF (candidates, triaged above): {len(reg)}. '
         f'Old DIFF -> new MATCH (no action): {len(fixed)} sides. NORUN: {len(norun)}.', '',
         'Candidates: ' + (', '.join(reg) or 'none'), '',
         'Old mismatch, now match: ' + (', '.join(fixed) or 'none'), '',
         'NORUN (harness side failed): ' + (', '.join(norun) or 'none'), '',
         'WSL side skipped (tool missing after the reset): ' + (', '.join(wslskip) or 'none'), '',
         '| fixture | windows old / new | linux old / new |', '|---|---|---|']
for k, v in prog.items():
    lines.append(f'| {k} | {cell(k, v, "windows")} | {cell(k, v, "linux")} |')
open(md, 'w', encoding='utf-8').write(head + '\n'.join(lines) + '\n')
print(len(prog), 'done;', len(reg), 'candidates;', len(fixed), 'fixed sides;', len(norun), 'norun')
