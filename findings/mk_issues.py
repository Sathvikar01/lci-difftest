#!/usr/bin/env python3
"""Orchestrator helper: build issues-<p>.json and comment files <p>_c<N>.md from findings/<p>.md.

Usage: mk_issues.py <prefix> <N>=<fixture>[,<fixture>...] ...   (main-only findings: put "(main only)" in the title)
Each finding section `## N. <title>` becomes one issue; lines starting with "- Steps:" or "- Repro:" are dropped
(the repro section replaces them). Each `- **#N** (checked on main X): ...` candidate becomes <p>_c<N>.md.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
p = sys.argv[1]
fxmap = dict(a.split('=', 1) for a in sys.argv[2:])
md = open(os.path.join(HERE, p + '.md'), encoding='utf-8').read()
heads = list(re.finditer(r'^## (.*)$', md, re.M))
FOUND = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
         'lci version: main 6a2dd183 ({}).\n')


def clean(text):
    text = re.sub(r'^- (?:Steps|Repro): .*\n(?:  .*\n)*', '', text, flags=re.M)
    return text.strip('\n')


issues = []
for i, h in enumerate(heads):
    m = re.match(r'(\d+)\. (.*)', h.group(1))
    if not m or m.group(1) not in fxmap:
        continue
    end = heads[i + 1].start() if i + 1 < len(heads) else len(md)
    fxs = fxmap[m.group(1)].split(',')
    rep = ['\n\n## Reproduce\n']
    for fx in fxs:
        rep.append(f'- `git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest && cd lci-difftest && '
                   'lci run --json --no-cache`, then compare the jobs, step outcomes and `DIFF::` lines with the GitHub run above.')
    rep.append('\nOr, with the harness on the `main` branch of that repository: `python harness/difftest.py all '
               + ' '.join(fxs) + '`.')
    title = m.group(2).strip()
    note = ('5b2d0a9 matches GitHub here; regression on main' if '(main only)' in title
            else '5b2d0a9 also differs: not a regression')
    issues.append({'key': f'{p}{m.group(1)}', 'title': title, 'body': clean(md[h.end():end]),
                   'repro': '\n'.join(rep) + FOUND.format(note)})
json.dump(issues, open(os.path.join(HERE, f'issues-{p}.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

cc = next((h for h in heads if h.group(1).strip() == 'Comment candidates'), None)
if cc:
    end = next((h.start() for h in heads if h.start() > cc.start()), len(md))
    parts = re.split(r'\n- \*\*#(\d+)\*\* ', '\n' + md[cc.end():end])
    for j in range(1, len(parts), 2):
        n, t = parts[j], re.sub(r'\n  ', '\n', parts[j + 1]).strip()
        t = re.sub(r'^\(checked on main (\w+)\):\s*(.)', lambda m: f'Checked on main {m.group(1)}: ' + m.group(2).upper(), t)
        t += ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); '
              'fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.\n')
        open(os.path.join(HERE, f'{p}_c{n}.md'), 'w', encoding='utf-8').write(t)
        print('comment', n, len(t))
for it in issues:
    b = it['body']
    print('issue', it['key'], len(it['title']), 'findings/' in b, bool(re.search(r'users[\\/]sanka', b, re.I)))
