#!/usr/bin/env python3
"""Generate fixtures/sc-load1: one workflow file per load case (ubuntu-only jobs)."""
import os, shutil, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'sc-load1')

HEAD = 'name: {n}\non: push\n'


def job(extra='', steps='      - run: echo ok\n', jid='j'):
    return f'jobs:\n  {jid}:\n    runs-on: ubuntu-latest\n{extra}    steps:\n{steps}'


def step(extra):
    return job(steps=f'      - run: echo ok\n{extra}')


CASES = {
    # number fields (neighbours of #605/#606)
    'n01': job('    timeout-minutes: 0x1P4\n'),
    'n02': job('    timeout-minutes: 0X1p4\n'),
    'n03': job('    timeout-minutes: +0x1p4\n'),
    'n04': job('    timeout-minutes: 0x1p+4\n'),
    'n05': job('    timeout-minutes: 0x.8p1\n'),
    'n06': job('    strategy:\n      max-parallel: 0x1p1\n      matrix:\n        a: [1]\n'),
    'n07': job("    timeout-minutes: '10'\n"),
    'n08': job('    timeout-minutes: !!int 10\n'),
    'n09': job('    timeout-minutes: !!str 10\n'),
    'n10': job('    timeout-minutes: .NaN\n'),
    'n11': job('    timeout-minutes: 1e1\n'),
    'n12': job('    timeout-minutes: 0o12\n'),
    'n13': job('    timeout-minutes: 0b1010\n'),
    'n14': job('    cancel-timeout-minutes: 0x1p2\n'),
    'n15': job('    timeout-minutes: ${{ 5 }}\n'),
    'n16': job('    timeout-minutes: ${{ 0x1p4 }}\n'),
    'n17': step('        timeout-minutes: 010\n'),
    'n18': step('        timeout-minutes: 0x1p4\n'),
    'n19': job('    timeout-minutes: 1.5e1\n'),
    'n20': job('    timeout-minutes: !!float 10\n'),
    # booleans
    'b01': job("    continue-on-error: 'true'\n"),
    'b02': step('        continue-on-error: TRUE\n'),
    'b03': step('        continue-on-error: !!bool true\n'),
    'b04': job('    strategy:\n      fail-fast: yes\n      matrix:\n        a: [1]\n'),
    'b05': job("    concurrency:\n      group: sc-b05-${{ github.sha }}\n      cancel-in-progress: 'false'\n"),
    'b06': 'name: b06\non:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        required: yes\n'
           + job(),
    'b07': job('    continue-on-error: ${{ 1 }}\n'),
    'b08': job("    continue-on-error: ${{ 'yes' }}\n"),
    'b09': job("    strategy:\n      fail-fast: ${{ 'false' }}\n      matrix:\n        a: [1]\n"),
    'b10': job("    concurrency:\n      group: sc-b10-${{ github.sha }}\n      cancel-in-progress: ${{ 1 }}\n"),
    'b11': step("        continue-on-error: ${{ 'true' }}\n"),
    'b12': step('        continue-on-error: ${{ 0 }}\n'),
    # empty / null
    'e01': 'name: e01\non: push\nenv: ~\n' + job(),
    'e02': step('        env: ~\n'),
    'e03': job('    defaults: ~\n'),
    'e04': job('    strategy: ~\n'),
    'e05': job('    needs: []\n'),
    'e06': job('    needs: ~\n'),
    'e07': job("    name: ''\n"),
    'e08': step("        name: ''\n"),
    'e09': job('    outputs: ~\n'),
    'e10': job("    timeout-minutes: ''\n"),
    'e11': job("    environment: ''\n"),
    'e12': job(steps='      []\n').replace('    steps:\n      []\n', '    steps: []\n'),
    'e13': job('    container: ~\n'),
    'e14': job('    services: ~\n'),
    'e15': "name: e15\nrun-name: ''\non: push\n" + job(),
    'e16': job("    concurrency: ${{ '' }}\n"),
    'e17': "name: e17\non: push\njobs:\n  j:\n    runs-on: ${{ '' }}\n    steps:\n      - run: echo ok\n",
    'e18': step("        shell: ${{ '' }}\n"),
    'e19': job('    env: {}\n    defaults: {}\n    permissions: {}\n'),
    'e20': job('    permissions: ~\n'),
    'e21': step('        with: ~\n'),
    'e22': job("    environment:\n      name: ''\n"),
    'e23': step('        id: ~\n'),
    'e24': job('    if: ${{ }}\n'),
    # tags
    't01': job('    env:\n      !!str 0x10: v\n'),
    't02': job('    env: !!map\n      X: a\n'),
    't03': job(steps='      - !!map\n        run: echo ok\n'),
    't04': job("    env:\n      X: !!int '10'\n"),
    't05': job('    env:\n      X: !!str "x"\n'),
    't06': job('    env:\n      X: ! "x"\n'),
    't07': 'name: t07\non: push\njobs:\n  !!str j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n',
    't08': job('    env:\n      X: !!str\n        a: 1\n'),
    't09': job('    env:\n      X: !<tag:yaml.org,2002:str> x\n'),
    't10': job('    if: !!str true\n'),
    't11': job('    env:\n      X: !!int |\n        10\n'),
    't12': job('    env: !!seq\n      - a\n'),
    't13': job('    env:\n      X: !!null\n'),
    't14': job('    env:\n      X: !!bool yes\n'),
    't15': job('    env:\n      X: !!int 1_0\n'),
    't16': job('    env:\n      X: !!float abc\n'),
    # merge key << (neighbours of #286/#551)
    'm01': 'name: m01\non:\n  push:\n  workflow_dispatch:\n    inputs:\n      "<<":\n        type: string\n' + job(),
    'm02': job('    env:\n      <<: {A: 1}\n'),
    'm03': job('    strategy:\n      matrix:\n        include:\n          - <<: x\n            a: 1\n'),
    'm04': job('    permissions:\n      <<: read\n'),
    'm05': job('    concurrency:\n      <<: x\n      group: sc-m05-${{ github.sha }}\n'),
    'm06': job('    services:\n      <<:\n        image: alpine\n').replace('runs-on: ubuntu-latest', 'runs-on: ubuntu-latest'),
    'm07': 'name: m07\non: push\nenv:\n  <<: v\n' + job(),
    'm08': job("    environment:\n      name: sc-m08\n      <<: x\n"),
    # duplicate keys
    'd01': job('    env:\n      A: 1\n      a: 2\n'),
    'd02': job('    env:\n      0x10: a\n      16: b\n'),
    'd03': 'name: d03\non: push\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo 1\n'
           '  Build:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo 2\n',
    'd04': job(steps='      - id: s1\n        run: echo 1\n      - id: S1\n        run: echo 2\n'),
    'd05': job('    outputs:\n      o: a\n      O: b\n'),
    'd06': job("    strategy:\n      matrix:\n        os: [1]\n        \"${{ 'OS' }}\": [2]\n"),
    'd07': job("    outputs:\n      o: a\n      \"${{ 'O' }}\": b\n"),
    'd08': 'name: d08\non:\n  push:\n  workflow_dispatch:\n    inputs:\n      x:\n        type: string\n      X:\n        type: string\n' + job(),
    'd09': 'name: d09\non: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo a\n'
           '  j:\n    runs-on: ubuntu-latest\n    needs: [a, A]\n    steps:\n      - run: echo ok\n',
    'd10': 'name: d10\non: push\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo a\n'
           '  j:\n    runs-on: ubuntu-latest\n    needs: [a, a]\n    steps:\n      - run: echo ok\n',
    'd11': job('    env:\n      1.0: a\n      1: b\n'),
    'd12': job('    env:\n      TRUE: a\n      true: b\n'),
    'd13': job(steps="      - run: echo ok\n        env:\n          K: 1\n          \"${{ 'k' }}\": 2\n"),
    # anchors / aliases
    'a01': 'name: a01\non: push\njobs:\n  j1: &j\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n  j2: *j\n',
    'a02': job('    env:\n      *nope: v\n'),
    'a03': 'name: a03\non: push\nenv:\n  A: &k K\njobs:\n  j:\n    runs-on: ubuntu-latest\n    env:\n      *k : v\n    steps:\n      - run: echo ok\n',
    'a04': job('    if: &c true\n    env:\n      C: *c\n'),
    'a05': 'name: a05\non: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps: &s\n      - run: echo ok\n  k:\n    runs-on: ubuntu-latest\n    steps: *s\n',
    # if: forms
    'i01': job('    if: ${{ true }} && ${{ false }}\n'),
    'i02': step('        if: ${{ false }} || ${{ false }}\n'),
    'i03': job('    if: [a]\n'),
    'i04': job('    if: {a: b}\n'),
    'i05': job('    if: success() &&\n'),
    'i06': job('    if: 0x0\n'),
    'i07': step('        if: 0\n'),
    'i08': job('    if: .nan\n'),
    'i09': step("        if: \"${{ 'a' }}\"\n"),
    'i10': job('    if: x\n'),
    'i11': step('        if: x\n'),
    'i12': job("    if: format('{0', 1)\n"),
    'i13': job("    if: fromJSON('{')\n"),
    # expression literals at load
    'x01': step('        env:\n          X: ${{ 1e309 }}\n'),
    'x02': step('        env:\n          X: ${{ -1e400 }}\n'),
    'x03': step('        env:\n          X: ${{ 1e-400 }}\n'),
    'x04': step('        env:\n          X: ${{ 0x100000000 }}\n'),
    'x05': step('        env:\n          X: ${{ 0o40000000000 }}\n'),
    'x06': step('        env:\n          X: ${{ 0xFFFFFFFF }}\n'),
    'x07': job('    if: ${{ 1e309 }}\n'),
    'x08': job('    name: n-${{ 0x100000000 }}\n'),
    'x09': step('        env:\n          X: ${{ 0b101 }}\n'),
    'x10': step('        env:\n          X: ${{ 1.e5 }}\n'),
    'x11': step("        env:\n          X: ${{ \"dq\" }}\n"),
    'x12': step('        env:\n          X: ${{ Infinity }}\n'),
    'x13': step('        env:\n          X: ${{ -Infinity }}\n'),
    'x14': step('        env:\n          X: ${{ NaN }}\n'),
    'x15': step('        env:\n          X: ${{ 9007199254740993 }}\n'),
    'x16': step("        env:\n          X: ${{ 'a\\'b' }}\n"),
    'x17': step('        env:\n          X: ${{ nosuchfn(1) }}\n'),
    'x18': step('        env:\n          X: ${{ format() }}\n'),
    'x19': step('        env:\n          X: ${{ case(true) }}\n'),
    'x20': step("        env:\n          X: ${{ case(true, 'a') }}\n"),
    'x21': step("        env:\n          X: ${{ case(true, 'a', false, 'b') }}\n"),
    'x22': step("        env:\n          X: ${{ join() }}\n"),
    'x23': step("        env:\n          X: ${{ toJSON(1, 2) }}\n"),
    'x24': step("        env:\n          X: ${{ hashFiles() }}\n"),
    'x25': step("        env:\n          X: ${{ contains('a') }}\n"),
    'x26': step("        env:\n          X: ${{ github.*.x[*] }}\n"),
    'x27': step("        env:\n          X: ${{ 1 == }}\n"),
    'x28': step("        env:\n          X: ${{ (1 }}\n"),
    'x29': step("        env:\n          X: ${{ github['a' }}\n"),
    'x30': step("        env:\n          X: ${{ !! true }}\n"),
    'x31': step("        env:\n          X: ${{ github..ref }}\n"),
    'x32': step("        env:\n          X: ${{ 1.2.3 }}\n"),
    'x33': step("        env:\n          X: ${{ 'a' 'b' }}\n"),
    'x34': step("        env:\n          X: ${{ TRUE }}\n"),
    'x35': step("        env:\n          X: ${{ Null }}\n"),
    'x36': step("        env:\n          X: ${{ github.ref == null && true || false }}\n"),
    'x37': step("        env:\n          X: ${{ fromjson('1') }}\n"),
    'x38': step("        env:\n          X: ${{ GITHUB.ref }}\n"),
    'x39': step("        env:\n          X: ${{ env.1a }}\n"),
    'x40': step("        env:\n          X: ${{ env.a-b }}\n"),
    'x41': step("        env:\n          X: ${{ env._a }}\n"),
    'x42': step("        env:\n          X: ${{ 1 <> 2 }}\n"),
    'x43': step("        env:\n          X: ${{ 1 = 2 }}\n"),
    'x44': step("        env:\n          X: ${{ 1 & 2 }}\n"),
    'x45': step("        env:\n          X: ${{ -'1' }}\n"),
    'x46': step("        env:\n          X: ${{ - 1 }}\n"),
    'x47': step("        env:\n          X: ${{ github[0] }}\n"),
    'x48': step("        env:\n          X: ${{ 1e1000000 }}\n"),
    'x49': step("        env:\n          X: ${{ 0x }}\n"),
    'x50': step("        env:\n          X: ${{ 00 }}\n"),
}


GROUPS = {'sc-load1': 'nbe', 'sc-load2': 'tmdai', 'sc-load3': 'x'}


def main():
    CASES['ok'] = job()
    for fx, prefixes in GROUPS.items():
        d = os.path.join(ROOT, 'fixtures', fx)
        if os.path.exists(d):
            shutil.rmtree(d)
        wd = os.path.join(d, '.github', 'workflows')
        os.makedirs(wd)
        n = 0
        for k, body in CASES.items():
            if k != 'ok' and k[0] not in prefixes:
                continue
            txt = body if body.startswith('name:') else HEAD.format(n=k) + body
            open(os.path.join(wd, k + '.yml'), 'w', newline='\n', encoding='utf-8').write(txt)
            n += 1
        open(os.path.join(d, 'README.md'), 'w').write('SC load cases: one workflow file per case.\n')
        json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
        print(fx, n, 'files')


if __name__ == '__main__':
    main()
