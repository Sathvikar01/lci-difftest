#!/usr/bin/env python3
"""Generate the SC minimal fixtures (fixtures/sc-min-*). Each file holds one case."""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOTH = '    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n'
UBU = '    runs-on: ubuntu-latest\n'


def wf(name, body):
    return f'name: {name}\non: push\n' + body


def job(jid='j', head=BOTH, extra='', steps='      - shell: bash\n        run: echo "DIFF::ran=yes"\n'):
    return f'  {jid}:\n{head}{extra}    steps:\n{steps}'


def pr(var, key):
    return f'      - shell: bash\n        run: echo "DIFF::{key}=${{{var}-UNSET}}"\n'


def CALLEE(typ, extra=''):
    return ('name: callee\non:\n  workflow_call:\n    inputs:\n      n:\n        type: ' + typ + extra +
            '\njobs:\n  cj:\n    runs-on: ubuntu-latest\n    steps:\n      - shell: bash\n'
            '        env:\n          N: ${{ toJSON(inputs.n) }}\n        run: echo "DIFF::n=$N"\n')


FIX = {
    'sc-min-hexfloat': {
        'h1.yml': wf('h1', 'jobs:\n' + job(extra='    timeout-minutes: 0x1P4\n    env:\n      X_A: 0x1P4\n      X_B: 0X1p4\n'
                                         '      X_C: +0x1p4\n      X_D: 0x.8p1\n      X_E: 0x1p+4\n      X_F: 0x1.p1\n',
                                         steps='      - shell: bash\n        run: echo "DIFF::hexf=$X_A,$X_B,$X_C,$X_D,$X_E,$X_F"\n')),
        'h2.yml': wf('h2', 'jobs:\n' + job(steps='      - shell: bash\n        timeout-minutes: 0X1p4\n        run: echo "DIFF::h2=ran"\n')),
        'h3.yml': wf('h3', 'jobs:\n' + job(extra='    timeout-minutes: +0x1p4\n')),
        'h4.yml': wf('h4', 'jobs:\n' + job(head='    strategy:\n      max-parallel: 0x.8p1\n      matrix:\n'
                                                '        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n')),
        'h5.yml': wf('h5', 'jobs:\n' + job(extra='    env:\n      X: -0x1p4\n', steps=pr('X', 'negx'))),
    },
    'sc-min-nan': {
        'n1.yml': wf('n1', 'jobs:\n' + job(extra='    timeout-minutes: .NaN\n')),
        'n2.yml': wf('n2', 'jobs:\n' + job(steps='      - shell: bash\n        timeout-minutes: .nan\n        run: echo "DIFF::n2=ran"\n')),
        'n3.yml': wf('n3', 'jobs:\n' + job(extra='    cancel-timeout-minutes: .NAN\n')),
    },
    'sc-min-litbool': {
        'c1.yml': wf('c1', 'jobs:\n' + job(extra='    continue-on-error: ${{ 1 }}\n') + job('other')),
        'c2.yml': wf('c2', 'jobs:\n' + job(extra='    concurrency:\n      group: sc-c2-${{ github.sha }}-${{ matrix.os }}\n'
                                                '      cancel-in-progress: ${{ 1 }}\n') + job('other')),
        'c3.yml': wf('c3', 'jobs:\n' + job(head='    strategy:\n      fail-fast: ${{ 1 }}\n      matrix:\n'
                                                '        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n')),
        'c4.yml': wf('c4', 'jobs:\n' + job(steps='      - shell: bash\n        continue-on-error: ${{ 1 }}\n        run: exit 3\n'
                                                '      - shell: bash\n        run: echo "DIFF::c4=after"\n')),
        'c5.yml': wf('c5', 'jobs:\n' + job(extra='    continue-on-error: ${{ 0.0 }}\n')),
        'c6.yml': wf('c6', 'jobs:\n' + job(extra='    timeout-minutes: ${{ true }}\n')),
        'c7.yml': wf('c7', 'jobs:\n' + job(steps='      - shell: bash\n        timeout-minutes: ${{ false }}\n        run: echo "DIFF::c7=ran"\n')),
        'c8.yml': wf('c8', 'jobs:\n' + job(head='    strategy:\n      max-parallel: ${{ true }}\n      matrix:\n'
                                                '        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n')),
        'c9.yml': wf('c9', 'jobs:\n' + job(extra='    continue-on-error: ${{ null }}\n')),
        'c10.yml': wf('c10', 'jobs:\n' + job(extra='    cancel-timeout-minutes: ${{ true }}\n')),
    },
    'sc-min-merge2': {
        'g1.yml': wf('g1', 'jobs:\n' + job(head='    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
                                                '        include:\n          - <<: x\n            os: ubuntu-latest\n'
                                                '    runs-on: ${{ matrix.os }}\n',
                                           steps='      - shell: bash\n        run: echo "DIFF::lt=${{ matrix[\'<<\'] }}"\n')),
        'g2.yml': wf('g2', 'jobs:\n' + job(head=UBU, extra='    services:\n      <<:\n        image: alpine\n')),
        'g3.yml': 'name: g3\non:\n  push:\n  workflow_dispatch:\n    inputs:\n      <<:\n        type: string\n        default: d\n'
                  'jobs:\n' + job(steps='      - shell: bash\n        run: echo "DIFF::in=${{ inputs[\'<<\'] }}"\n'),
        'g4.yml': wf('g4', 'jobs:\n  c:\n    uses: ./.github/workflows/g4-callee.yml\n    secrets:\n      <<: x\n'),
        'g4-callee.yml': 'name: g4c\non:\n  workflow_call:\n    secrets:\n      <<:\n        required: false\n'
                         'jobs:\n' + job(head=UBU),
        'g5.yml': wf('g5', 'jobs:\n' + job(head='    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
                                                '        exclude:\n          - <<: x\n    runs-on: ${{ matrix.os }}\n')),
        'g6.yml': wf('g6', 'jobs:\n' + job(head=UBU, extra='    services:\n      s:\n        image: alpine\n        env:\n          <<: x\n')),
    },
    'sc-min-tagint': {
        'g1.yml': wf('g1', 'jobs:\n' + job(extra='    env:\n      X: !!int 1_0\n', steps=pr('X', 'int1_0'))),
        'g2.yml': wf('g2', 'jobs:\n' + job(extra='    env:\n      X: !!float 1_0.5\n', steps=pr('X', 'flt1_0'))),
        'g3.yml': wf('g3', 'jobs:\n' + job(extra='    env:\n      X: !!int 0x_1F\n', steps=pr('X', 'int0x_1F'))),
        'g4.yml': wf('g4', 'jobs:\n' + job(extra='    env:\n      X: !!int +0x10\n', steps=pr('X', 'intp0x10'))),
        'g5.yml': wf('g5', 'jobs:\n' + job(extra='    timeout-minutes: !!int 1_0\n')),
        'g6.yml': wf('g6', 'jobs:\n' + job(extra='    env:\n      X: !!int 0b10\n', steps=pr('X', 'int0b10'))),
        'g7.yml': wf('g7', 'jobs:\n' + job(extra='    env:\n      X: !!int 1:30\n', steps=pr('X', 'int1_30'))),
    },
    'sc-min-neginf': {
        'f1.yml': wf('f1', 'jobs:\n' + job(extra='    env:\n      X: ${{ -Infinity }}\n      Y: ${{ format(\'{0}\', -Infinity) }}\n',
                                           steps='      - shell: bash\n        run: echo "DIFF::neginf=$X,$Y"\n')),
        'f2.yml': wf('f2', 'jobs:\n' + job(head='    name: f2 ${{ -Infinity }}\n' + BOTH)),
        'f3.yml': wf('f3', 'jobs:\n' + job(extra='    env:\n      X: ${{ -NaN }}\n', steps=pr('X', 'negnan'))),
        'f4.yml': wf('f4', 'jobs:\n' + job(extra='    if: -Infinity < 0\n')),
    },
    'sc-min-bighex': {
        'b1.yml': wf('b1', 'jobs:\n' + job(head='    if: 0x100000000 > 0\n' + BOTH)),
        'b2.yml': wf('b2', 'jobs:\n' + job(head='    name: b2 ${{ 0x100000000 }}\n' + BOTH)),
        'b3.yml': wf('b3', 'jobs:\n' + job(head='    name: b3 ${{ 0x7FFFFFFFFFFFFFFF }}\n' + BOTH)),
        'b4.yml': wf('b4', 'jobs:\n' + job(extra='    env:\n      X: ${{ 0x100000000 }}\n', steps=pr('X', 'stephex'))),
    },
    'sc-min-srvfold': {
        'k1.yml': wf('k1', 'jobs:\n' + job(head="    if: \"'\u212a' == 'k'\"\n" + BOTH)
                     + job('n', head="    name: \"n ${{ '\u212a' == 'k' }} ${{ '\u1e9e' == '\u00df' }} ${{ '\u212b' == '\u00e5' }} "
                                     "${{ '\u2126' == '\u03c9' }} ${{ '\u017f' == 's' }} ${{ '\u0130' == 'i' }} ${{ 'k' < '\u212a' }}\"\n" + BOTH,
                           steps="      - shell: bash\n        run: echo \"DIFF::step=${{ '\u212a' == 'k' }},${{ '\u1e9e' == '\u00df' }},"
                                 "${{ '\u212b' == '\u00e5' }},${{ '\u2126' == '\u03c9' }},${{ '\u017f' == 's' }},${{ '\u0130' == 'i' }},${{ 'k' < '\u212a' }}\"\n")),
    },
    'sc-min-negstr': {
        'ok.yml': wf('ok', 'jobs:\n' + job(head=UBU)),
        'u1.yml': wf('u1', 'jobs:\n' + job(head=UBU, extra="    env:\n      X: ${{ -'1' }}\n")),
        'u2.yml': wf('u2', 'jobs:\n' + job(head=UBU, extra="    env:\n      X: ${{ -true }}\n")),
        'u3.yml': wf('u3', 'jobs:\n' + job(head=UBU, extra="    env:\n      X: ${{ -github.sha }}\n")),
    },
    # C9: a server-side expression error at load stops the whole lci run
    'sc-min-srverr': {
        'ok.yml': wf('ok', 'jobs:\n' + job(head=UBU)),
        'e1.yml': wf('e1', 'jobs:\n' + job(head="    strategy:\n      matrix:\n        v: [\"${{ format('{1}', 'a') }}\"]\n    runs-on: ubuntu-latest\n")),
        'e2.yml': wf('e2', 'jobs:\n' + job(head="    strategy:\n      matrix:\n        v: [\"${{ case(1, 'a', 'b') }}\"]\n    runs-on: ubuntu-latest\n")),
    },
    # reusable workflow number inputs: quoted / 1_0 values, capitalised types
    'sc-min-callin': {
        'ok.yml': wf('ok', 'jobs:\n' + job(head=UBU)),
        'c1.yml': wf('c1', 'jobs:\n  c:\n    uses: ./.github/workflows/c1-callee.yml\n'),
        'c1-callee.yml': CALLEE('number', "\n        default: '5'"),
        'c2.yml': wf('c2', "jobs:\n  c:\n    uses: ./.github/workflows/c2-callee.yml\n    with:\n      n: '5'\n"),
        'c2-callee.yml': CALLEE('number'),
        'c3.yml': wf('c3', 'jobs:\n  c:\n    uses: ./.github/workflows/c3-callee.yml\n    with:\n      n: 1_0\n'),
        'c3-callee.yml': CALLEE('number'),
        'c4.yml': wf('c4', 'jobs:\n  c:\n    uses: ./.github/workflows/c4-callee.yml\n    with:\n      n: 5\n'),
        'c4-callee.yml': CALLEE('Number'),
        'c5.yml': wf('c5', 'jobs:\n  c:\n    uses: ./.github/workflows/c5-callee.yml\n    with:\n      n: 5\n'),
        'c5-callee.yml': CALLEE('STRING'),
    },
    # finding 2: capitalised input type and a call with no value
    'sc-min-calltype': {
        'ok.yml': wf('ok', 'jobs:\n' + job(head=UBU)),
        't1.yml': wf('t1', 'jobs:\n  c:\n    uses: ./.github/workflows/t1-callee.yml\n'),
        't1-callee.yml': CALLEE('Number'),
        't2.yml': wf('t2', 'jobs:\n  c:\n    uses: ./.github/workflows/t2-callee.yml\n'),
        't2-callee.yml': CALLEE('STRING'),
    },
    # C11: server-side fromJSON is strict JSON on GitHub
    'sc-min-srvjson': {
        'ok.yml': wf('ok', 'jobs:\n' + job(head=UBU)),
        's1.yml': wf('s1', 'jobs:\n' + job(head="    strategy:\n      matrix:\n        v: [\"${{ fromJSON('NaN') }}\"]\n    runs-on: ubuntu-latest\n",
                                             steps=pr('V', 'v') ) .replace('    steps:', '    env:\n      V: ${{ matrix.v }}\n    steps:')),
        's2.yml': wf('s2', 'jobs:\n' + job(head="    if: fromJSON('Infinity') > 0\n    runs-on: ubuntu-latest\n")),
        's3.yml': wf('s3', 'jobs:\n' + job(head="    name: n-${{ fromJSON('0x10') }}\n    runs-on: ubuntu-latest\n")),
        's4.yml': wf('s4', 'jobs:\n' + job(head="    strategy:\n      matrix:\n        v: [\"${{ fromJSON('undefined') }}\"]\n    runs-on: ubuntu-latest\n")),
        'r1.yml': wf('r1', 'jobs:\n' + job(head=UBU, extra="    env:\n      V: ${{ fromJSON('NaN') }}\n", steps=pr('V', 'v'))),
    },
}


def main(only=None):
    for fx, files in FIX.items():
        if only and fx not in only:
            continue
        d = os.path.join(ROOT, 'fixtures', fx)
        if os.path.exists(d):
            shutil.rmtree(d)
        os.makedirs(os.path.join(d, '.github', 'workflows'))
        for n, t in files.items():
            open(os.path.join(d, '.github', 'workflows', n), 'w', newline='\n', encoding='utf-8').write(t)
        open(os.path.join(d, 'README.md'), 'w', newline='\n').write(fx + '\n')
        json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
        print(fx, len(files))


if __name__ == '__main__':
    import sys
    main(sys.argv[1:])
