#!/usr/bin/env python3
"""SX generator: python findings/sx_gen.py load   -> fixtures/sx-load (one workflow file per case)."""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

JOB = """jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::c=ok"
"""


def top(extra='', jobs=JOB):
    return 'on: push\n' + extra + jobs


def job(extra_job='', extra_top='', jid='j', steps='      - run: echo "DIFF::c=ok"\n', runs_on='ubuntu-latest'):
    return ('on: push\n' + extra_top + 'jobs:\n  ' + jid + ':\n    runs-on: ' + runs_on + '\n' + extra_job
            + '    steps:\n' + steps)


LOAD = {
    # run-name
    'rn-secrets': top("run-name: x ${{ secrets.SX_NOPE }}\n"),
    'rn-env': top("run-name: x ${{ env.A }}\nenv:\n  A: a\n"),
    'rn-runner': top("run-name: x ${{ runner.os }}\n"),
    'rn-hashfiles': top("run-name: x ${{ hashFiles('x') }}\n"),
    'rn-always': top("run-name: x ${{ always() }}\n"),
    'rn-success': top("run-name: x ${{ success() }}\n"),
    'rn-ghwhole': top("run-name: ${{ github }}\n"),
    'rn-objinstr': top("run-name: x ${{ fromJSON('{\"a\":1}') }}\n"),
    'rn-arrinstr': top("run-name: x ${{ fromJSON('[1]') }}\n"),
    'rn-empty': top("run-name: ${{ '' }}\n"),
    'rn-null': top("run-name: ${{ null }}\n"),
    'rn-map': top("run-name:\n  a: b\n"),
    'rn-seq': top("run-name: [a]\n"),
    'rn-inputs': top("run-name: x ${{ inputs.x }}\n"),
    'rn-fromjsonref': top("run-name: x ${{ fromJSON(github.ref_name) }}\n"),
    'rn-job': top("run-name: x ${{ job.status }}\n"),
    'rn-strategy': top("run-name: x ${{ strategy.fail-fast }}\n"),
    'rn-number': top("run-name: 1.50\n"),
    'rn-ghjob': top("run-name: x ${{ github.job }}\n"),
    'rn-payload': top("run-name: x ${{ github.event.commits[0].id }}\n"),
    'rn-fmtbad': top("run-name: x ${{ format('{0', 'a') }}\n"),
    'rn-emptyexpr': top("run-name: x ${{ }}\n"),
    'rn-bool': top("run-name: ${{ true }}\n"),
    'rn-ghworkspace': top("run-name: x ${{ github.workspace }}\n"),
    'rn-cmpobj': top("run-name: x ${{ github.event == github.event }}\n"),
    # workflow name
    'wn-map': "name:\n  a: b\n" + top(),
    'wn-seq': "name: [a]\n" + top(),
    'wn-badexpr': "name: wf ${{ fromJSON('x') }}\n" + top(),
    'wn-secrets': "name: wf ${{ secrets.SX_NOPE }}\n" + top(),
    'wn-env': "name: wf ${{ env.A }}\n" + top(),
    # workflow env
    'we-env': top("env:\n  A: a\n  B: ${{ env.A }}\n"),
    'we-secrets': top("env:\n  A: ${{ secrets.SX_NOPE }}\n"),
    'we-vars': top("env:\n  A: ${{ vars.SX_NOPE }}\n"),
    'we-runner': top("env:\n  A: ${{ runner.os }}\n"),
    'we-hashfiles': top("env:\n  A: ${{ hashFiles('x') }}\n"),
    'we-matrix': top("env:\n  A: ${{ matrix.x }}\n"),
    'we-job': top("env:\n  A: ${{ job.status }}\n"),
    'we-always': top("env:\n  A: ${{ always() }}\n"),
    'we-strategy': top("env:\n  A: ${{ strategy.job-index }}\n"),
    'we-needs': top("env:\n  A: ${{ needs.x }}\n"),
    'we-steps': top("env:\n  A: ${{ steps.x }}\n"),
    # job env
    'je-env': job("    env:\n      B: ${{ env.A }}\n", "env:\n  A: a\n"),
    'je-runner': job("    env:\n      B: ${{ runner.os }}\n"),
    'je-steps': job("    env:\n      B: ${{ steps.x }}\n"),
    'je-job': job("    env:\n      B: ${{ job.status }}\n"),
    'je-hashfiles': job("    env:\n      B: ${{ hashFiles('x') }}\n"),
    'je-always': job("    env:\n      B: ${{ always() }}\n"),
    'je-secrets': job("    env:\n      B: ${{ secrets.SX_NOPE }}\n"),
    # job name
    'jn-runner': job("    name: n ${{ runner.os }}\n"),
    'jn-hashfiles': job("    name: n ${{ hashFiles('x') }}\n"),
    'jn-always': job("    name: n ${{ always() }}\n"),
    'jn-job': job("    name: n ${{ job.status }}\n"),
    'jn-map': job("    name:\n      a: b\n"),
    # runs-on contexts
    'ro-env': job('', "env:\n  W: ubuntu-latest\n", runs_on='${{ env.W }}'),
    'ro-secrets': job('', '', runs_on="${{ secrets.SX_NOPE || 'ubuntu-latest' }}"),
    'ro-runner': job('', '', runs_on="${{ runner.os || 'ubuntu-latest' }}"),
    'ro-hashfiles': job('', '', runs_on="${{ hashFiles('x') || 'ubuntu-latest' }}"),
    'ro-always': job('', '', runs_on="${{ always() && 'ubuntu-latest' }}"),
    'ro-mapextra': job('', '', runs_on='{labels: ubuntu-latest, foo: 1}'),
    'ro-mapempty': job('', '', runs_on='{}'),
    # defaults
    'dw-shellexpr': top("defaults:\n  run:\n    shell: ${{ 'bash' }}\n"),
    'dw-wdexpr': top("defaults:\n  run:\n    working-directory: ${{ github.workspace }}\n"),
    'dw-env': top("env:\n  S: bash\ndefaults:\n  run:\n    shell: ${{ env.S }}\n"),
    'dw-vars': top("defaults:\n  run:\n    shell: ${{ vars.SX_NOPE || 'bash' }}\n"),
    'dw-secrets': top("defaults:\n  run:\n    shell: ${{ secrets.SX_NOPE || 'bash' }}\n"),
    'dw-unkrun': top("defaults:\n  run:\n    foo: x\n"),
    'dw-unk': top("defaults:\n  foo: x\n"),
    'dw-empty': top("defaults: {}\n"),
    'dw-runempty': top("defaults:\n  run: {}\n"),
    'dw-null': top("defaults:\n"),
    'dj-env': job("    env:\n      S: bash\n    defaults:\n      run:\n        shell: ${{ env.S }}\n"),
    'dj-matrix': job("    strategy:\n      matrix:\n        s: [bash]\n    defaults:\n      run:\n        shell: ${{ matrix.s }}\n"),
    'dj-hashfiles': job("    defaults:\n      run:\n        shell: ${{ hashFiles('x') || 'bash' }}\n"),
    'dj-always': job("    defaults:\n      run:\n        shell: ${{ always() && 'bash' }}\n"),
    'dj-unk': job("    defaults:\n      foo: x\n"),
    # unknown keys and key case
    'uk-top': top("foo: bar\n"),
    'uk-job': job("    foo: 1\n"),
    'kc-jobs': 'on: push\nJobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n',
    'kc-runson': 'on: push\njobs:\n  j:\n    Runs-On: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n',
    'kc-steps': 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    Steps:\n      - run: echo "DIFF::c=ok"\n',
    'kc-on': 'On: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n',
    'kc-name': 'Name: x\n' + top(),
    'kc-env': top("Env:\n  A: a\n"),
    'kc-run': 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - Run: echo "DIFF::c=ok"\n',
    # job ids
    'id-dash': job(jid='-x'),
    'id-digit': job(jid='1x'),
    'id-long300': job(jid='a' * 300),
    'id-dunder-callee': 'on: push\njobs:\n  c:\n    uses: ./.github/workflows/_dunder.yml\n',
    # jobs count
    'jobs300': 'on: push\njobs:\n  j0:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n'
               + ''.join(f'  j{i}:\n    if: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo x\n'
                         for i in range(1, 300)),
    'jobs257needs': 'on: push\njobs:\n  j0:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n'
               + ''.join(f'  j{i}:\n    needs: j0\n    if: false\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo x\n'
                         for i in range(1, 257)),
    'control': top(),
}

RO = {
    'ro-emptyarr': job(runs_on='[]'),
    'ro-labelsempty': job(runs_on='{labels: []}'),
    'ro-exprempty': job(runs_on="${{ fromJSON('[]') }}"),
    'ro-exprobj': job(runs_on="${{ fromJSON('{\"labels\":[\"ubuntu-latest\"]}') }}"),
    'ro-labelsexpr': job(runs_on="{labels: \"${{ fromJSON('[]') }}\"}"),
    'ro-exprnull': job(runs_on='${{ null }}'),
    'ro-labelscase': job(runs_on='{Labels: ubuntu-latest}'),
    'ro-seqnested': job(runs_on='[[ubuntu-latest]]'),
    'ro-dupe': job(runs_on='[ubuntu-latest, ubuntu-latest]'),
    'ro-dupecase': job(runs_on='[ubuntu-latest, Ubuntu-Latest]'),
    'ro-mapempty': job(runs_on='{}'),
    'control': top(),
}

LOAD2 = {
    'rn-inputswhole': top("run-name: ${{ inputs }}\n"),
    'rn-varswhole': top("run-name: ${{ vars }}\n"),
    'rn-ghupper': top("run-name: ${{ GITHUB }}\n"),
    'rn-ghidx': top("run-name: ${{ github['event'] }}\n"),
    'rn-evtidx': top("run-name: ${{ github.event['head_commit'] }}\n"),
    'rn-ghfilter': top("run-name: ${{ github.* }}\n"),
    'rn-arrand': top("run-name: ${{ github.event_name == 'push' && fromJSON('[1]') }}\n"),
    'rn-ghobjinstr': top("run-name: x ${{ github }}\n"),
    'rn-varsx': top("run-name: ${{ fromJSON(vars.SX_NOPE) }}\n"),
    'rn-inputsx': top("run-name: ${{ fromJSON(inputs.x) }}\n"),
    'rn-ghlit': top("run-name: ${{ fromJSON(github.event_name) }}\n"),
    'rn-ghserver': top("run-name: ${{ fromJSON(github.server_url) }}\n"),
    'rn-ghactor': top("run-name: ${{ fromJSON(github.actor) }}\n"),
    'rn-ghtoken': top("run-name: x${{ github.token }}y\n"),
    'control': top(),
}

LOAD3 = {
    'wn-null': "name: ~\n" + top(),
    'rn-yamlnull': top("run-name: ~\n"),
    'rn-emptystr': top("run-name: ''\n"),
    'rn-block': top("run-name: |\n  a ${{ github.event_name }}\n  b\n"),
    'we-null': top("env: ~\n"),
    'we-list': top("env: [A]\n"),
    'je-null': job("    env: ~\n"),
    'jn-null': job("    name: ~\n"),
    'st-null': job("    strategy: ~\n"),
    'steps-empty': 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps: []\n  k:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n',
    'steps-null': 'on: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps: ~\n  k:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n',
    'job-null': 'on: push\njobs:\n  j: ~\n  k:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n',
    'perm-null': top("permissions: ~\n"),
    'defaults-run-null': top("defaults:\n  run: ~\n"),
    'control': top(),
}

LOAD4 = {
    'perm-unkscope': top("permissions:\n  foo: read\n"),
    'perm-badlevel': top("permissions:\n  contents: admin\n"),
    'perm-caselevel': top("permissions:\n  contents: Read\n"),
    'perm-casescope': top("permissions:\n  Contents: read\n"),
    'perm-numlevel': top("permissions:\n  contents: 1\n"),
    'perm-readall': top("permissions: read-all\n"),
    'perm-writeall': top("permissions: write-all\n"),
    'perm-strnone': top("permissions: none\n"),
    'perm-strbad': top("permissions: read\n"),
    'perm-empty': top("permissions: {}\n"),
    'perm-list': top("permissions: [contents]\n"),
    'perm-expr': top("permissions: ${{ 'read-all' }}\n"),
    'perm-exprlevel': top("permissions:\n  contents: ${{ 'read' }}\n"),
    'perm-models': top("permissions:\n  models: read\n"),
    'perm-idtokenread': top("permissions:\n  id-token: read\n"),
    'perm-jobunk': job("    permissions:\n      foo: read\n"),
    'perm-jobbad': job("    permissions:\n      contents: admin\n"),
    'perm-jobexpr': job("    permissions: ${{ 'read-all' }}\n"),
    'id-under': job(jid='_x'),
    'id-upper': job(jid='X'),
    'id-dashmid': job(jid='a-b'),
    'id-len100': job(jid='a' * 100),
    'id-len101': job(jid='a' * 101),
    'id-unicode': job(jid='\u00e9x'),
    'id-dupcase': 'on: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::a=ok"\n'
                  '  A:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::A=ok"\n',
    'control': top(),
}

CALLEE = {
    'call-rn': 'on: push\njobs:\n  c:\n    uses: ./.github/workflows/_rncallee.yml\n',
}
CALLEE_EXTRA = {
    '_rncallee.yml': "on: workflow_call\nrun-name: ${{ fromJSON('[1]') }}\njobs:\n  inner:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo \"DIFF::c=ok\"\n",
}

EXTRA = {
    '_dunder.yml': 'on: workflow_call\njobs:\n  __x:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::c=ok"\n',
}


def write(fx, cases, extra=None):
    d = os.path.join(ROOT, 'fixtures', fx, '.github', 'workflows')
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.remove(os.path.join(d, f))
    for k, v in cases.items():
        open(os.path.join(d, k + '.yml'), 'w', newline='\n', encoding='utf-8').write(v)
    for k, v in (extra or {}).items():
        open(os.path.join(d, k), 'w', newline='\n').write(v)
    open(os.path.join(ROOT, 'fixtures', fx, 'README.md'), 'w', newline='\n').write(
        f'# {fx}\n\nSX difftest fixture: one workflow file per case (generated by findings/sx_gen.py).\n')
    print(fx, len(cases), 'files')


if __name__ == '__main__':
    if sys.argv[1] == 'load':
        write('sx-load', LOAD, EXTRA)
    if sys.argv[1] == 'load2':
        write('sx-load2', LOAD2)
    if sys.argv[1] == 'load3':
        write('sx-load3', LOAD3)
        write('sx-callee', CALLEE, CALLEE_EXTRA)
    if sys.argv[1] == 'load4':
        write('sx-load4', LOAD4)
    if sys.argv[1] == 'ro':
        write('sx-ro', RO)
