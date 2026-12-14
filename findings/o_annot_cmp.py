"""Compare GitHub check-run annotations with lci result.json annotations.

Usage: python findings/o_annot_cmp.py <fixture>...  (from D:\\Coding\\lci-difftest)
Writes out/<fixture>/annotations.md and prints it.
"""
import glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get('DIFFTEST_REPO', 'sankalphs/lci-difftest')
LEVEL = {'failure': 'error', 'warning': 'warning', 'notice': 'notice'}
NOISE = re.compile(r'^Process completed with exit code')


def gh_ann(job_id):
    out = subprocess.run(['gh', 'api', '--paginate', f'repos/{REPO}/check-runs/{job_id}/annotations'],
                         capture_output=True, text=True, encoding='utf-8').stdout
    res = []
    for a in json.loads(out or '[]'):
        if NOISE.match(a['message'] or ''):
            continue
        path = a.get('path') or ''
        nofile = path in ('', '.github')
        res.append((LEVEL.get(a['annotation_level'], a['annotation_level']), a['message'], a.get('title') or '',
                    '' if nofile else path,
                    0 if nofile else (a.get('start_line') or 0), 0 if nofile else (a.get('end_line') or 0),
                    0 if nofile else (a.get('start_column') or 0), 0 if nofile else (a.get('end_column') or 0)))
    return res


def lci_result(side, work):
    if side == 'windows':
        fs = glob.glob(os.path.join(work, '.git', 'lci', 'runs', '*', 'result.json'))
        return json.load(open(fs[0], encoding='utf-8')) if fs else {}
    out = subprocess.run(['wsl', '-d', os.environ.get('DIFFTEST_DISTRO', 'Ubuntu-26.04'), '-e', 'bash', '-c',
                          f"cat {work}/.git/lci/runs/*/result.json"], capture_output=True, text=True,
                         encoding='utf-8', env=dict(os.environ, MSYS_NO_PATHCONV='1')).stdout
    return json.loads(out) if out.strip() else {}


def lci_ann(res):
    names = {}
    for job in res.get('jobs', []):
        for i, leg in enumerate(job.get('legs') or []):
            wf = job['key'].split('/')[0]
            names[(job['key'], leg.get('index', i))] = wf + '/' + leg.get('name', job['id'])
            names.setdefault((job['id'], leg.get('index', i)), wf + '/' + leg.get('name', job['id']))
    by = {}
    for a in res.get('annotations', []):
        if NOISE.match(a.get('message') or ''):
            continue
        k = names.get((a['job'], a['leg'])) or f"{a['job']}#{a['leg']}"
        line, el = a.get('line', 0), a.get('end_line', 0)
        if line and not el:
            el = line
        col, ec = a.get('col', 0), a.get('end_column', 0)
        if col and not ec:
            ec = col
        by.setdefault(k, []).append((a['level'], a['message'], a.get('title', ''), a.get('file', ''),
                                     line, el, col, ec))
    return by


def main(names):
    for name in names:
        d = os.path.join(ROOT, 'out', name)
        ghr = json.load(open(os.path.join(d, 'gh.json'), encoding='utf-8'))
        lines = [f'# annotations {name}', '']
        for side in ('windows', 'linux'):
            p = os.path.join(d, side + '.json')
            if not os.path.exists(p):
                continue
            loc = json.load(open(p, encoding='utf-8'))
            la = lci_ann(lci_result(side, loc['work']))
            lines += [f'## {side}', '']
            for k, g in sorted(ghr['jobs'].items()):
                if g['os'] != side or g['conclusion'] == 'skipped':
                    continue
                jid = g['url'].rstrip('/').split('/')[-1]
                ga = gh_ann(jid)
                ll = la.get(k, [])
                miss = [x for x in ga if x not in ll]
                extra = [x for x in ll if x not in ga]
                if not miss and not extra:
                    lines.append(f'- `{k}`: MATCH ({len(ga)})')
                    continue
                lines.append(f'- `{k}`: GitHub {len(ga)}, lci {len(ll)}')
                lines += [f'  - only GitHub: {x!r}' for x in miss]
                lines += [f'  - only lci:    {x!r}' for x in extra]
            lines.append('')
        open(os.path.join(d, 'annotations.md'), 'w', encoding='utf-8').write('\n'.join(lines))
        print('\n'.join(lines))


if __name__ == '__main__':
    main(sys.argv[1:])
