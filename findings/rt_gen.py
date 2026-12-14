"""RT generator: actions/checkout input combinations, one job per case (matrix ubuntu + windows).

Usage: python rt_gen.py <fixture> <iso|sh> [case,...]
Each job writes the report script to $RUNNER_TEMP first (the checkout empties the workspace).
"""
import json, os, sys

ROOT = r'D:\Coding\lci-difftest'

REPORT = r'''l=$1; d=${2:-.}
fx=${GITHUB_REF_NAME#fx/}
cd "$d" 2>/dev/null || { echo "DIFF::$l.cd=fail"; exit 0; }
g() { git "$@" 2>/dev/null; }
j() { tr '\n' , ; }
cf='extraheader|^core\.(symlinks|ignorecase|autocrlf|eol|longpaths|fscache)$'
echo "DIFF::$l.wt=$(g rev-parse --is-inside-work-tree)"
echo "DIFF::$l.count=$(g rev-list --count HEAD)"
echo "DIFF::$l.shallow=$(g rev-parse --is-shallow-repository)"
echo "DIFF::$l.tags=$(g tag -l "fxtag-$fx-*" | sed "s/^fxtag-$fx-//" | sort | j)"
echo "DIFF::$l.rfv=$(g config --local core.repositoryformatversion)"
echo "DIFF::$l.prom=$(g config --local remote.origin.promisor)/$(g config --local remote.origin.partialclonefilter)"
echo "DIFF::$l.miss=$(g rev-list --objects --missing=print HEAD | grep -c '^?')"
echo "DIFF::$l.cfg=$(g config --local --name-only --list | grep -v -i -E "$cf" | sort -u | j)"
echo "DIFF::$l.st=$(g status --porcelain | j)"
echo "DIFF::$l.br=$(g status -sb | head -1)"
echo "DIFF::$l.files=$(ls -A | grep -v '^\.git$' | sort | j)"
echo "DIFF::$l.sparse=$(g config core.sparsecheckout)/$(g config core.sparsecheckoutcone)/$(g ls-files -t | grep -c '^S')"
echo "DIFF::$l.sub=$(g submodule status --recursive | awk '{print substr($0,1,1) $2}' | j)"
for s in lib lib/inner nolib shal; do
  k=${s//\//_}
  echo "DIFF::$l.$k.files=$(ls -A "$s" 2>/dev/null | sort | j)"
  if [ -e "$s/.git" ]; then
    echo "DIFF::$l.$k.count=$(git -C "$s" rev-list --count HEAD 2>&1)"
    echo "DIFF::$l.$k.shallow=$(git -C "$s" rev-parse --is-shallow-repository 2>&1)"
    echo "DIFF::$l.$k.cfg=$(git -C "$s" config --local --name-only --list 2>/dev/null | grep -v -i -E "$cf" | sort -u | j)"
    echo "DIFF::$l.$k.st=$(git -C "$s" status --porcelain 2>/dev/null | j)"
  fi
done
exit 0
'''

SH_REPORT = r'''l=$1
echo "DIFF::$l.files=$(ls -A | grep -v '^\.git$' | sort | j 2>/dev/null)"
exit 0
'''


def co(id_, with_=None, uses='actions/checkout@v4'):
    s = {'id': id_, 'uses': uses, 'continue-on-error': True}
    if with_:
        s['with'] = with_
    return [s, {'name': f'outcome {id_}',
                'run': f'echo "DIFF::{id_}.outcome=${{{{ steps.{id_}.outcome }}}}"; '
                       f'echo "DIFF::{id_}.ref=${{{{ steps.{id_}.outputs.ref }}}}"; '
                       f'echo "DIFF::{id_}.commit_ok=${{{{ steps.{id_}.outputs.commit == github.sha }}}}"'}]


def rep(label, d=''):
    return [{'name': f'report {label}', 'run': f'bash "$RUNNER_TEMP/r.sh" {label} {d}'.strip()}]


def run(cmd, name=None):
    return [{'name': name or cmd[:40], 'run': cmd}]


SP = 'ci'
CASES = {
    'base': co('a') + rep('a'),
    'd3': co('a', {'fetch-depth': 3}) + rep('a'),
    'd3t': co('a', {'fetch-depth': 3, 'fetch-tags': True}) + rep('a'),
    'd0t': co('a', {'fetch-depth': 0}) + rep('a'),
    'spt': co('a', {'sparse-checkout': SP, 'fetch-tags': True}) + rep('a'),
    'f0': co('a', {'fetch-depth': 0, 'filter': 'blob:none'}) + rep('a')
          + run('echo "DIFF::a.old=$(git show HEAD~2:hist.txt 2>&1 | head -1)"', 'old blob'),
    'ftree': co('a', {'filter': 'tree:0'}) + rep('a'),
    'frefetch': co('a', {'filter': 'blob:none'}) + co('b') + rep('b'),
    'sub': co('a', {'submodules': 'recursive'}) + rep('a'),
    'sub1': co('a', {'submodules': True}) + rep('a'),
    'sub3': co('a', {'submodules': 'recursive', 'fetch-depth': 3}) + rep('a'),
    'sub0': co('a', {'submodules': True, 'fetch-depth': 0}) + rep('a'),
    'subsp': co('a', {'submodules': True, 'sparse-checkout': SP}) + rep('a'),
    'subf': co('a', {'submodules': True, 'filter': 'blob:none'}) + rep('a'),
    'subpath': co('a', {'submodules': True, 'path': 'p/q'}) + rep('a', 'p/q'),
    'subtwice': co('a', {'submodules': True}) + run('echo x > lib/u.txt; echo y > top.txt', 'dirty')
                + co('b', {'clean': False}) + rep('b'),
    'subclean': co('a', {'submodules': True}) + run('echo x > lib/u.txt; echo y > top.txt', 'dirty')
                + co('b', {'submodules': True}) + rep('b'),
    'subrev': co('a') + co('b', {'submodules': 'recursive'}) + rep('b'),
    'sspath': co('a', {'sparse-checkout': SP, 'path': 'p'}) + rep('a', 'p'),
    'spclean': co('a', {'sparse-checkout': SP}) + run('echo j > junk.txt; echo m >> ci/keep.txt', 'dirty')
               + co('b', {'sparse-checkout': SP, 'clean': False}) + rep('b'),
    'spnc': co('a', {'sparse-checkout': '--no-cone\n/ci/*'}) + rep('a'),
    'spsi': co('a', {'sparse-checkout': '--sparse-index\nci'}) + rep('a'),
    'planted': run('echo "DIFF::planted=1"; exit 3', 'planted failure'),
}


def main():
    name, mode = sys.argv[1], sys.argv[2]
    pick = sys.argv[3].split(',') if len(sys.argv) > 3 else list(CASES)
    d = os.path.join(ROOT, 'fixtures', name)
    os.makedirs(os.path.join(d, '.github', 'workflows'), exist_ok=True)
    os.makedirs(os.path.join(d, 'ci'), exist_ok=True)
    os.makedirs(os.path.join(d, 'src'), exist_ok=True)
    open(os.path.join(d, 'ci', 'keep.txt'), 'w', newline='\n').write('keep\n')
    open(os.path.join(d, 'src', 'app.txt'), 'w', newline='\n').write('app\n')
    open(os.path.join(d, 'README.txt'), 'w', newline='\n').write('rt fixture\n')
    report = REPORT if mode == 'iso' else REPORT
    jobs = {}
    for c in pick:
        steps = [{'name': 'write report', 'run': "cat > \"$RUNNER_TEMP/r.sh\" <<'RTEOF'\n" + report + "RTEOF\n"}]
        steps += CASES[c]
        jobs[c] = {'strategy': {'fail-fast': False, 'matrix': {'os': ['ubuntu-latest', 'windows-latest']}},
                   'runs-on': '${{ matrix.os }}', 'timeout-minutes': 10,
                   'defaults': {'run': {'shell': 'bash'}}, 'steps': steps}
    wf = {'name': name, 'on': {'push': {'branches': ['fx/**']}}, 'jobs': jobs}
    open(os.path.join(d, '.github', 'workflows', 'ci.yml'), 'w', newline='\n').write(json.dumps(wf, indent=1))
    args = ['--parallel', '1'] + (['--isolate'] if mode == 'iso' else [])
    json.dump({'lci_args': args}, open(os.path.join(d, 'difftest.json'), 'w'), indent=1)
    rt = {'hist': 3, 'tags': {'c1': ['1', 'lw'], 'c2': ['2', 'ann'], 'c3': ['3', 'lw'],
                              'c4': ['head', 'lw'], 'c4a': ['head', 'ann']},
          'submodules': {'lib': {'url': '../lci-difftest.git', 'extra': {'branch': 'fx/rt-subtgt'}},
                         'nolib': {'url': '../lci-difftest', 'extra': {'update': 'none'}},
                         'shal': {'url': '../lci-difftest.git', 'extra': {'shallow': 'true'}}}}
    json.dump(rt, open(os.path.join(d, 'rt.json'), 'w'), indent=1)
    print('wrote', name, len(jobs), 'jobs')


main()
