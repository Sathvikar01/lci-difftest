#!/usr/bin/env python3
"""Generate fixtures/sc-load4: load cases in composite action.yml and reusable workflows.

kNN.yml uses ./.github/actions/kNN (composite); rNN.yml calls ./.github/workflows/rNN-callee.yml.
"""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'sc-load4')

ACT_HEAD = 'name: a\ndescription: d\n'
STEP = '    - shell: bash\n      run: echo "DIFF::ran=yes"\n'


def comp(extra_step='', inputs='', outputs='', steps=None):
    s = ACT_HEAD + inputs + outputs + 'runs:\n  using: composite\n  steps:\n'
    return s + (steps if steps is not None else STEP.rstrip('\n') + '\n' + extra_step)


# composite action cases: action.yml text, with: block for the caller (or '')
KCASES = {
    'k01': (comp('      continue-on-error: ${{ 1 }}\n'), ''),
    'k02': (comp('      continue-on-error: yes\n'), ''),
    'k03': (comp("      continue-on-error: 'true'\n"), ''),
    'k04': (comp('      continue-on-error: TRUE\n'), ''),
    'k05': (comp("      working-directory: ''\n"), ''),
    'k06': (comp('      env: ~\n'), ''),
    'k07': (comp('      timeout-minutes: 5\n'), ''),
    'k08': (comp('      if: ${{ 1 }}\n'), ''),
    'k09': (comp('      if: 0x0\n'), ''),
    'k10': (comp('      if: .nan\n'), ''),
    'k11': (comp(inputs='inputs:\n  x:\n    description: d\n    default: ${{ 1 }}\n',
                 extra_step='      env:\n        X: ${{ inputs.x }}\n'), ''),
    'k12': (comp(inputs='inputs:\n  x:\n    description: d\n    required: yes\n'), ''),
    'k13': (comp(outputs='outputs:\n  o:\n    description: d\n    value: ${{ 1 }}\n'), ''),
    'k14': (comp('      if: ${{ true }} && ${{ false }}\n'), ''),
    'k15': (comp('      name: ${{ 1 }}\n'), ''),
    'k16': (comp('      id: ${{ 1 }}\n'), ''),
    'k17': (comp(steps='    - shell: ${{ 1 }}\n      run: echo "DIFF::ran=yes"\n'), ''),
    'k18': (comp("      env:\n        A: 1\n        a: 2\n"), ''),
    'k19': (comp("      env:\n        0x10: a\n        16: b\n"), ''),
    'k20': (comp(inputs='inputs:\n  x:\n    description: d\n  X:\n    description: d\n'), ''),
    'k21': (comp('      continue-on-error: ${{ 0 }}\n'), ''),
    'k22': (comp('      if: ${{ }}\n'), ''),
    'k23': (comp("      if: format('{0', 1)\n"), ''),
    'k24': (comp(steps='    - uses: actions/checkout@v4\n      with: ~\n' + STEP), ''),
    'k25': (comp('      with: {a: 1}\n'), ''),
}

# reusable cases: callee text, caller job extra
CALLEE_JOB = 'jobs:\n  cj:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::callee=yes"\n'


def callee(inputs='', extra_on='', job=CALLEE_JOB):
    return f'name: callee\non:\n  workflow_call:\n{inputs}{extra_on}{job}'


RCASES = {
    'r01': (callee('    inputs:\n      n:\n        type: number\n        default: 0x1p4\n'), ''),
    'r02': (callee("    inputs:\n      n:\n        type: number\n        default: '5'\n"), ''),
    'r03': (callee('    inputs:\n      n:\n        type: number\n        default: ${{ 1 }}\n'), ''),
    'r04': (callee("    inputs:\n      n:\n        type: string\n        required: 'true'\n"), ''),
    'r05': (callee('    inputs:\n      n:\n        type: Number\n'), ''),
    'r06': (callee('    inputs:\n      n:\n        type: choice\n        options: [a]\n'), ''),
    'r07': (callee(job=CALLEE_JOB.replace('    steps:', '    continue-on-error: ${{ 1 }}\n    steps:')), ''),
    'r08': (callee('    inputs:\n      b:\n        type: boolean\n'), '    with:\n      b: yes\n'),
    'r09': (callee('    inputs:\n      b:\n        type: boolean\n'), '    with:\n      b: ${{ 1 }}\n'),
    'r10': (callee('    inputs:\n      n:\n        type: number\n'), "    with:\n      n: '5'\n"),
    'r11': (callee('    inputs:\n      n:\n        type: number\n'), '    with:\n      n: 0x1p4\n'),
    'r12': (callee(), '    secrets: ~\n'),
    'r13': (callee(), '    with: ~\n'),
    'r14': (callee(), '    secrets: {}\n'),
    'r15': (callee(), '    strategy:\n      max-parallel: 0x1p1\n      matrix:\n        a: [1]\n'),
    'r16': (callee('    inputs:\n      n:\n        type: number\n'), "    with:\n      n: ${{ '5' }}\n"),
    'r17': (callee('    inputs:\n      s:\n        type: string\n'), '    with:\n      s: 0x10\n'),
    'r18': (callee('    inputs:\n      s:\n        type: string\n'), '    with:\n      s: ${{ 1 }}\n'),
    'r19': (callee('    inputs:\n      b:\n        type: boolean\n        default: yes\n'), ''),
    'r20': (callee('    inputs:\n      n:\n        type: number\n        default: .nan\n'), ''),
    'r21': (callee('    inputs:\n      n:\n        type: number\n'), '    with:\n      n: .inf\n'),
    'r22': (callee('    inputs:\n      b:\n        type: boolean\n'), '    with:\n      b: True\n'),
    'r23': (callee(job=CALLEE_JOB.replace('    steps:', '    timeout-minutes: 0x1P4\n    steps:')), ''),
    'r24': (callee(), '    continue-on-error: true\n'),
    'r25': (callee('    inputs:\n      n:\n        type: number\n'), '    with:\n      n: 1_0\n'),
}


def main():
    if os.path.exists(FX):
        shutil.rmtree(FX)
    wd = os.path.join(FX, '.github', 'workflows')
    os.makedirs(wd)
    w = lambda p, t: open(p, 'w', newline='\n', encoding='utf-8').write(t)  # noqa: E731
    w(os.path.join(wd, 'ok.yml'), 'name: ok\non: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n')
    for k, (act, withb) in KCASES.items():
        ad = os.path.join(FX, '.github', 'actions', k)
        os.makedirs(ad)
        w(os.path.join(ad, 'action.yml'), act)
        w(os.path.join(wd, k + '.yml'),
          f'name: {k}\non: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n'
          f'      - uses: ./.github/actions/{k}\n{withb}      - run: echo "DIFF::after=yes"\n')
    for k, (cal, extra) in RCASES.items():
        w(os.path.join(wd, k + '-callee.yml'), cal)
        w(os.path.join(wd, k + '.yml'),
          f'name: {k}\non: push\njobs:\n  c:\n    uses: ./.github/workflows/{k}-callee.yml\n{extra}')
    w(os.path.join(FX, 'README.md'), 'SC load cases in action.yml and called workflows.\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(FX, 'difftest.json'), 'w'))
    print(len(KCASES), len(RCASES))


if __name__ == '__main__':
    main()
