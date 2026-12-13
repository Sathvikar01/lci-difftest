#!/usr/bin/env python3
"""Build findings/issues-sd.json from findings/sd.md (orchestrator helper)."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
md = open(os.path.join(HERE, 'sd.md'), encoding='utf-8').read()
sec = {int(m.group(1)): m for m in re.finditer(r'^## (\d+)\. (.*)$', md, re.M)}
starts = sorted(m.start() for m in re.finditer(r'^## ', md, re.M))


def body(n):
    m = sec[n]
    end = next(s for s in starts if s > m.start())
    text = md[m.end():end].strip('\n')
    # The local driver is not in the issue; the repro section below replaces it.
    text = re.sub(r'^- Repro: `sh findings/sd_run\.sh [^`]*`.*\n', '', text, flags=re.M)
    # Orchestrator notes, not issue text.
    text = re.sub(r'\s*Alternative:?\s+(?:a\s+)?comment\s+on\s+(?:closed\s+)?#\d+[^.\n]*\.', '', text)
    text = re.sub(r',\s+alternative: a comment there', '', text)
    text = re.sub(r'\n  Alternative: comment on #\d+\.', '', text)
    text = text.replace('see "Comment candidates" (#320)', 'see the comment on #320')
    return text


FOUND = ('\n\nFound by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners). '
         'lci version: main 6a2dd183 (5b2d0a9 behaves the same: not a regression).\n')


def repro(*fxs):
    lines = ['\n\n## Reproduce\n']
    for fx in fxs:
        lines.append(f'- `git clone -b fx/{fx} https://github.com/sankalphs/lci-difftest && cd lci-difftest && '
                     'lci run --json --no-cache`, then compare the `DIFF::` lines and step outcomes with the GitHub run above.')
    lines.append('\nOr, with the harness on the `main` branch of that repository: `python harness/difftest.py all '
                 + ' '.join(fxs) + '`.')
    return '\n'.join(lines) + FOUND


common = ('Per-tag rules (#596-#603) start at v3; older pinned tags get the newest-tag rules. '
          'No ADR sets a lowest supported tag (ADR 0010 matches shims with any ref).\n\n')

issues = [
    {'key': 'sd1', 'title': 'setup-node shim on v1/v2 tags: ignores the deprecated `version:` input, and applies `cache:` before v2.2.0 and `node-version-file` before v2.5.0',
     'body': common + '### Part 1: `version:` input\n\n' + body(1) + '\n\n### Part 2: inputs the v2 tag lacks\n\n' + body(3),
     'repro': repro('sd-min-nodever', 'sd-min-nodein')},
    {'key': 'sd2', 'title': 'setup-node shim reads `node-version-file` with the v4.0.2+ parser on every tag: v3.0-v3.4 and v4.0.0 fail on GitHub for a package.json, v4.0.1 has no `volta.extends`',
     'body': body(2), 'repro': repro('sd-min-nodefile')},
    {'key': 'sd4', 'title': 'setup-python shim on v2-v4.5 tags: no `3.x` default on v2/v3; applies python-version-file, allow-prereleases, the python-path output and env vars the tag lacks',
     'body': common + body(4), 'repro': repro('sd-min-pyold', 'sd-min-pydef')},
    {'key': 'sd5', 'title': '(low) setup-python: a pyproject.toml whose requires-python (or poetry python) is not a string passes in lci; setup-python fails `version.split is not a function`',
     'body': body(5), 'repro': repro('sd-min-pytoml')},
    {'key': 'sd6', 'title': 'setup-java shim on v1/v2 tags: `@v1` without `distribution` fails (GitHub v1 installs Zulu); `cache:` on v2.0-v2.2 runs the dependency-file check',
     'body': common + body(6), 'repro': repro('sd-min-javaold')},
    {'key': 'sd7', 'title': '(low) setup-go shim on v3.0-v3.2: `architecture:` (an input from v3.3.0) gives a version-mismatch warning and gap; GitHub ignores it',
     'body': body(7), 'repro': repro('sd-min-goarch')},
]
for it in issues:
    assert len(it['title']) < 200, it['key']
json.dump(issues, open(os.path.join(HERE, 'issues-sd.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
