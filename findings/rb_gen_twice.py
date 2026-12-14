"""Generate fixtures/rb-<mode>-twice: checkout run twice, nested paths, composite checkout."""
import json, os, shutil, sys

ROOT = r'D:\Coding\lci-difftest\fixtures'
HERE = os.path.dirname(os.path.abspath(__file__))


def co(id_, ver='v4', **w):
    s = f'      - id: {id_}\n        continue-on-error: true\n        uses: actions/checkout@{ver}\n'
    if w:
        s += '        with:\n' + ''.join(f'          {k.replace("_", "-")}: {v}\n' for k, v in w.items())
    return s


def rep(tag, dir_='.', step=None, depth='1'):
    o = f'${{{{ steps.{step}.outcome }}}}' if step else 'none'
    r = f'${{{{ steps.{step}.outputs.ref }}}}' if step else ''
    c = f'${{{{ steps.{step}.outputs.commit }}}}' if step else ''
    return (f'      - name: report {tag}\n        shell: bash\n'
            f'        run: bash "$RUNNER_TEMP/report.sh" "{dir_}" "{o}" "{r}" "{c}" "{depth}" | sed "s/^DIFF::/DIFF::{tag}./"\n')


def sh(name, script):
    body = ''.join('          ' + l + '\n' for l in script.strip().splitlines())
    return f'      - name: {name}\n        shell: bash\n        run: |\n{body}'


DIRTY = sh('dirty', '''
echo u > u.txt; echo i > x.ign; mkdir -p nd; echo f > nd/f.txt
echo changed > a/a.txt; echo s > s.txt; git add s.txt
''')
LS = lambda tag, d='.': sh(f'ls {tag}', f'''
cd "{d}" || exit 0
echo "DIFF::{tag}.files=$(ls -1A | grep -v '^.git$' | sort | tr '\\n' ' ')"
echo "DIFF::{tag}.a=$(cat a/a.txt 2>/dev/null || echo none)"
echo "DIFF::{tag}.st=$(git status --porcelain 2>/dev/null | sort | tr '\\n' ' ')"
''')


def jobs():
    j = {}
    j['clean'] = co('c1') + DIRTY + co('c2', clean='false') + LS('k2') + rep('r2', step='c2') + co('c3') + LS('k3') + rep('r3', step='c3')
    j['cleanno'] = co('c1') + DIRTY + co('c2', clean='no') + LS('k2')
    j['depth10'] = co('c1') + co('c2', fetch_depth='0') + rep('r2', step='c2', depth='0')
    j['depth01'] = co('c1', fetch_depth='0') + co('c2') + rep('r2', step='c2')
    j['depth02'] = co('c1', fetch_depth='0') + co('c2', fetch_depth='2') + rep('r2', step='c2')
    j['brsha'] = co('c1') + co('c2', ref='${{ github.sha }}') + rep('r2', step='c2')
    j['shabr'] = co('c1', ref='${{ github.sha }}') + co('c2') + rep('r2', step='c2')
    j['subroot'] = co('c1', path='sub') + rep('r1', 'sub', 'c1') + co('c2') + LS('k2') + rep('r2', step='c2')
    j['rootsub'] = co('c1') + co('c2', path='sub', fetch_depth='2') + LS('k2') + rep('r2', 'sub', 'c2', '2')
    j['twopaths'] = co('c1', path='p1') + co('c2', 'v5', path='p2', ref='${{ github.sha }}') + rep('r1', 'p1', 'c1') + rep('r2', 'p2', 'c2') + LS('k0')
    j['samepath'] = co('c1', path='p') + sh('dirty p', 'echo u > p/u.txt') + co('c2', path='p', fetch_depth='2', clean='false') + LS('k2', 'p') + rep('r2', 'p', 'c2', '2')
    j['v5twice'] = co('c1', 'v5') + DIRTY + co('c2', 'v5') + LS('k2') + rep('r2', step='c2')
    j['comp'] = co('c0') + ('      - id: cc\n        continue-on-error: true\n        uses: ./.github/actions/co\n'
                           '        with:\n          where: inner\n') + rep('rc', 'inner', None) + \
        sh('outs', 'echo "DIFF::comp.out=${{ steps.cc.outputs.commit == github.sha }}"; echo "DIFF::comp.outcome=${{ steps.cc.outcome }}"') + LS('k1') + LS('k2', 'inner')
    j['comproot'] = co('c0') + DIRTY + ('      - id: cc\n        continue-on-error: true\n        uses: ./.github/actions/co\n'
                                        '        with:\n          where: .\n') + LS('k1') + rep('rc', '.', None) + \
        sh('outs', 'echo "DIFF::comp.outcome=${{ steps.cc.outcome }}"')
    j['safedir'] = co('c1', set_safe_directory='false') + rep('r1', step='c1')
    return {k: v for k, v in j.items() if v}


ACTION = '''name: co
inputs:
  where:
    required: true
outputs:
  commit:
    value: ${{ steps.c.outputs.commit }}
runs:
  using: composite
  steps:
    - id: c
      uses: actions/checkout@v4
      with:
        path: ${{ inputs.where }}
        fetch-depth: 2
'''


def main():
    mode = sys.argv[1]
    name = f'rb-{mode}-twice'
    d = os.path.join(ROOT, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    os.makedirs(os.path.join(d, '.github', 'actions', 'co'))
    open(os.path.join(d, '.github', 'actions', 'co', 'action.yml'), 'w', newline='\n').write(ACTION)
    rep_sh = open(os.path.join(HERE, 'rb_report.sh'), encoding='utf-8').read()
    write = ('      - name: write report\n        shell: bash\n        run: |\n          cat > "$RUNNER_TEMP/report.sh" <<\'RBEOF\'\n'
             + ''.join('          ' + l + '\n' if l else '\n' for l in rep_sh.splitlines()) + '          RBEOF\n')
    out = ["name: rb twice\non:\n  push:\n    branches: ['fx/**']\njobs:\n"]
    for k, steps in jobs().items():
        out.append(f'  {k}:\n    strategy:\n      fail-fast: false\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
                   f'    runs-on: ${{{{ matrix.os }}}}\n    steps:\n' + write + steps)
    open(os.path.join(d, '.github', 'workflows', 'twice.yml'), 'w', newline='\n').write(''.join(out))
    for f, t in {'README.md': 'rb fixture\n', 'a/a.txt': 'a\n', 'b/b.txt': 'b\n', '.gitignore': '*.ign\n'}.items():
        p = os.path.join(d, f)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', newline='\n').write(t)
    args = ['--parallel', '1'] + (['--isolate'] if mode == 'iso' else [])
    json.dump({'lci_args': args}, open(os.path.join(d, 'difftest.json'), 'w'), indent=1)
    json.dump({'commits': 3, 'tags': {}, 'branches': {}}, open(os.path.join(d, 'rb.json'), 'w'), indent=1)
    print('wrote', d)


main()
