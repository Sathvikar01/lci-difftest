"""Generate fixtures/rb-<mode>-refs (mode sh|iso): one checkout case per matrix leg."""
import json, os, shutil, sys

ROOT = r'D:\Coding\lci-difftest\fixtures'
HERE = os.path.dirname(os.path.abspath(__file__))


def cases(name):
    br = 'fx/' + name
    tag = 'fxtag-' + name
    return [
        {'id': 'c01'},
        {'id': 'c02', 'v': 'v5'},
        {'id': 'c03', 'ref': br},
        {'id': 'c04', 'ref': 'refs/heads/' + br},
        {'id': 'c05', 'ref': '@sha'},
        {'id': 'c06', 'ref': ' ' + br + ' '},
        {'id': 'c07', 'ref': tag},
        {'id': 'c08', 'ref': 'refs/tags/' + tag},
        {'id': 'c09', 'depth': '2'},
        {'id': 'c10', 'depth': '0'},
        {'id': 'c11', 'tags': 'true'},
        {'id': 'c12', 'tags': 'true', 'v': 'v5'},
        {'id': 'c13', 'filter': 'blob:none'},
        {'id': 'c14', 'sparse': 'a'},
        {'id': 'c15', 'sparse': 'a/*', 'cone': 'false'},
        {'id': 'c16', 'persist': 'false'},
        {'id': 'c17', 'repo': 'SANKALPHS/LCI-DIFFTEST'},
        {'id': 'c18', 'path': 'sub/dir', 'dir': 'sub/dir'},
        {'id': 'c19', 'path': 'x/../y', 'dir': 'y'},
        {'id': 'c20', 'path': '../outside', 'dir': '../outside'},
        {'id': 'c21', 'path': '@temp', 'dir': '.'},
        {'id': 'c22', 'ref': 'no-such-rb-ref'},
        {'id': 'c23', 'repo': 'foo'},
        {'id': 'c24', 'repo': 'sankalphs/lci-difftest.git'},
        {'id': 'c25', 'depth': '0', 'ref': br},
        {'id': 'c26', 'depth': '2', 'ref': tag},
        {'id': 'c27', 'ref': '@SHA'},
        {'id': 'c28', 'ref': 'REFS/HEADS/' + br},
        {'id': 'c29', 'path': '@ws/sub', 'dir': 'sub'},
        {'id': 'c30', 'path': './sub/', 'dir': 'sub'},
        {'id': 'c31', 'ref': tag, 'tags': 'true'},
        {'id': 'c32', 'ref': 'refs/heads/' + br, 'depth': '0'},
    ]


WITH = '''        with:
          repository: ${{ matrix.cfg.repo || github.repository }}
          ref: ${{ matrix.cfg.ref == '@sha' && github.sha || matrix.cfg.ref == '@SHA' && env.UPSHA || matrix.cfg.ref }}
          path: ${{ matrix.cfg.path == '@ws/sub' && format('{0}/sub', github.workspace) || matrix.cfg.path }}
          fetch-depth: ${{ matrix.cfg.depth || '1' }}
          fetch-tags: ${{ matrix.cfg.tags || 'false' }}
          filter: ${{ matrix.cfg.filter }}
          sparse-checkout: ${{ matrix.cfg.sparse }}
          sparse-checkout-cone-mode: ${{ matrix.cfg.cone || 'true' }}
          persist-credentials: ${{ matrix.cfg.persist || 'true' }}
'''


def workflow(name, only=None):
    cs = [c for c in cases(name) if (not only or c['id'] in only) and c.get('path') != '@temp']
    m = json.dumps(cs)
    return f'''name: rb refs
on:
  push:
    branches: ['fx/**']
jobs:
  co:
    name: ${{{{ matrix.cfg.id }}}}-${{{{ matrix.os }}}}
    runs-on: ${{{{ matrix.os }}}}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        cfg: {m}
    steps:
      - name: upsha
        shell: bash
        run: echo "UPSHA=$(echo "$GITHUB_SHA" | tr a-f A-F)" >> "$GITHUB_ENV"
      - id: c4
        if: matrix.cfg.v != 'v5'
        continue-on-error: true
        uses: actions/checkout@v4
{WITH}      - id: c5
        if: matrix.cfg.v == 'v5'
        continue-on-error: true
        uses: actions/checkout@v5
{WITH}      - name: report
        shell: bash
        env:
          OUTCOME: ${{{{ steps.c4.outcome || steps.c5.outcome }}}}
          OREF: ${{{{ steps.c4.outputs.ref || steps.c5.outputs.ref }}}}
          OCOMMIT: ${{{{ steps.c4.outputs.commit || steps.c5.outputs.commit }}}}
          DIR: ${{{{ matrix.cfg.dir || '.' }}}}
          DEPTH: ${{{{ matrix.cfg.depth || '1' }}}}
        run: bash "$RUNNER_TEMP/report.sh" "$DIR" "$OUTCOME" "$OREF" "$OCOMMIT" "$DEPTH"
'''


def main():
    mode = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else f'rb-{mode}-refs'
    only = sys.argv[3].split(',') if len(sys.argv) > 3 else None
    d = os.path.join(ROOT, name)
    if os.path.exists(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, '.github', 'workflows'))
    wf = workflow(name, only)
    # report.sh is written to RUNNER_TEMP by a first step, so it exists in every case (also no checkout).
    rep = open(os.path.join(HERE, 'rb_report.sh'), encoding='utf-8').read()
    wf = wf.replace('    steps:\n', '    steps:\n      - name: write report\n        shell: bash\n        run: |\n          cat > "$RUNNER_TEMP/report.sh" <<\'RBEOF\'\n'
                    + ''.join('          ' + l + '\n' if l else '\n' for l in rep.splitlines())
                    + '          RBEOF\n', 1)
    open(os.path.join(d, '.github', 'workflows', 'refs.yml'), 'w', newline='\n').write(wf)
    for f, t in {'README.md': 'rb fixture\n', 'a/a.txt': 'a\n', 'b/b.txt': 'b\n', 'c/d/x.txt': 'x\n', '.gitignore': '*.ign\n'}.items():
        p = os.path.join(d, f)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', newline='\n').write(t)
    args = ['--parallel', '1'] + (['--isolate'] if mode == 'iso' else [])
    json.dump({'lci_args': args}, open(os.path.join(d, 'difftest.json'), 'w'), indent=1)
    json.dump({'commits': 3, 'tags': {'fxtag-' + name: 'head', 'fxtag-' + name + '-2': 'root-annotated'},
               'branches': {'fx/' + name + '-pfx': 'root'}}, open(os.path.join(d, 'rb.json'), 'w'), indent=1)
    print('wrote', d)


main()
