#!/usr/bin/env python3
"""Generate fixtures/sc-typed1: plain YAML scalars in many placements, printed as DIFF markers."""
import json, os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'sc-typed1')

VALS = ['0x10', '1.50', 'True', '-0', '0o10', '1e3', '.inf', '-.Inf', '.NaN', '0x1p4', '1_0', '0b10', '+1',
        '010', '1.0e+3', '0X10', '0x1P4', 'yes', 'TRUE', '-0.0', '0x1p-2', '1e-7',
        '123456789012345678', '0.1e1', '.5', '5.', '+.5', '-0x10', '0o17', '0O17', '+0x10', '0x_10', '1__0',
        '1e400', '-1e400', '1E+2', '00', '0.0', '+0', 'False', 'FALSE', 'off', '0x1.8p1', '1e', '0x',
        '-.5', '+.inf', '.Inf', '.INF', '.NAN', '.nan', '0xFFFFFFFFFFFFFFFFF', '1e+400', '4294967296']
RISKY = ['0X10', '-0x10', '+0x10', '0O17', '0xFFFFFFFFFFFFFFFFF', '0b10', '1e400', '-1e400', '1e+400', '0x_10', '1__0', '0x1P4', '0x1.8p1', '0x1p-2', '0x', '1e']
VALS = [v for v in VALS if v not in RISKY]
KEYS = [f'v{i:02d}' for i in range(len(VALS))]
PRINT = ("for k in {keys}; do n={p}_$k; v=${{!n-UNSET}}; v=${{v//$'\\r'/\\\\r}}; v=${{v//$'\\n'/\\\\n}}; "
         "printf 'DIFF::%s_%s=%s\\n' {m} \"$k\" \"$v\"; done")


def printer(prefix, marker, indent):
    sp = ' ' * indent
    return f'{sp}run: |\n{sp}  ' + PRINT.format(keys=' '.join(KEYS), p=prefix, m=marker) + '\n'


def env_block(indent, prefix, src):
    sp = ' ' * indent
    return ''.join(f'{sp}{prefix}_{k}: {src(k, v)}\n' for k, v in zip(KEYS, VALS))


def main():
    if os.path.exists(FX):
        shutil.rmtree(FX)
    os.makedirs(os.path.join(FX, '.github', 'workflows'))
    os.makedirs(os.path.join(FX, '.github', 'actions', 'typed'))
    plain = lambda k, v: v  # noqa: E731
    expr = lambda e: (lambda k, v: '${{ ' + e.format(k=k) + ' }}')  # noqa: E731

    # composite action: input defaults, outputs with plain values
    a = ['name: typed', 'description: typed scalars', 'inputs:', '  pfx:', '    description: p']
    for k, v in zip(KEYS, VALS):
        a += [f'  {k}:', '    description: d', f'    default: {v}']
    a += ['outputs:']
    for k, v in zip(KEYS, VALS):
        a += [f'  {k}:', '    description: d', f'    value: {v}']
    a += ['runs:', '  using: composite', '  steps:', '    - shell: bash', '      env:']
    txt = '\n'.join(a) + '\n' + env_block(8, 'I', expr('inputs.{k}'))
    txt += '        PFX: ${{ inputs.pfx }}\n'
    txt += '      ' + PRINT.format(keys=' '.join(KEYS), p='I', m='"$PFX"').join(['run: |\n        ', '\n'])
    open(os.path.join(FX, '.github', 'actions', 'typed', 'action.yml'), 'w', newline='\n').write(txt)

    # called workflow: input defaults (type string), job outputs plain, workflow_call outputs
    c = ['name: callee', 'on:', '  workflow_call:', '    inputs:']
    for k, v in zip(KEYS, VALS):
        c += [f'      {k}:', '        type: string', '        required: false', f'        default: {v}']
    c += ['    outputs:']
    for k in KEYS:
        c += [f'      {k}:', f'        value: ${{{{ jobs.cj.outputs.{k} }}}}']
    c += ['jobs:', '  cj:', '    runs-on: ${{ inputs.os }}', '    outputs:']
    c += [f'      {k}: {v}' for k, v in zip(KEYS, VALS)]
    c += ['    steps:', '      - shell: bash', '        env:']
    txt = '\n'.join(c).replace("    inputs:\n", "    inputs:\n      os:\n        type: string\n        required: true\n", 1)
    txt += '\n' + env_block(10, 'C', expr('inputs.{k}')) + printer('C', 'cdef', 8)
    open(os.path.join(FX, '.github', 'workflows', 'callee.yml'), 'w', newline='\n').write(txt)

    # main workflow
    m = 'name: typed\non: push\nenv:\n' + env_block(2, 'W', plain)
    m += 'jobs:\n'
    m += '  t:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
    m += '    runs-on: ${{ matrix.os }}\n    outputs:\n'
    m += ''.join(f'      {k}: {v}\n' for k, v in zip(KEYS, VALS))
    m += '    steps:\n      - uses: actions/checkout@v4\n'
    m += '      - shell: bash\n' + printer('W', 'wenv', 8)
    m += '      - id: a\n        uses: ./.github/actions/typed\n        with:\n          pfx: with\n'
    m += ''.join(f'          {k}: {v}\n' for k, v in zip(KEYS, VALS))
    m += '      - id: b\n        uses: ./.github/actions/typed\n        with:\n          pfx: adef\n'
    m += '      - shell: bash\n        env:\n' + env_block(10, 'O', expr('steps.a.outputs.{k}')) + printer('O', 'aout', 8)
    m += '      - shell: bash\n        env:\n' + env_block(10, 'S', plain) + printer('S', 'senv', 8)
    # working-directory
    m += "      - shell: bash\n        run: mkdir -p 1.50 1.5 0x10 16 1e3 1000 True true '~' 0.5 .5\n"
    for i, wd in enumerate(['1.50', '0x10', '1e3', 'True', '.5']):
        m += (f'      - shell: bash\n        working-directory: {wd}\n'
              f'        run: echo "DIFF::wd{i}=$(basename "$PWD")"\n')
    # matrix values + typed matrix keys
    m += '  mx:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
    m += ''.join(f'        {k}: [{v}]\n' for k, v in zip(KEYS, VALS))
    m += '        0x10: [a]\n        1.50: [b]\n        True: [c]\n        1e3: [d]\n        ~x: [e]\n'
    m += "    name: mx-${{ matrix.os }}\n    runs-on: ${{ matrix.os }}\n    steps:\n      - shell: bash\n        env:\n"
    m += env_block(10, 'M', expr('toJSON(matrix.{k})'))
    for i, kk in enumerate(['16', '0x10', '1.5', '1.50', 'true', 'True', '1000', '1e3', '~x']):
        m += f"          K_{i}: ${{{{ matrix['{kk}'] }}}}\n"
    m += printer('M', 'mx', 8)
    m += ('      - shell: bash\n        run: |\n          for k in $(compgen -e | grep \'^K_\'); do '
          'printf \'DIFF::mk_%s=%s\\n\' "$k" "${!k}"; done\n')
    # needs outputs
    m += '  n:\n    needs: t\n    runs-on: ubuntu-latest\n    steps:\n      - shell: bash\n        env:\n'
    m += env_block(10, 'N', expr('needs.t.outputs.{k}')) + printer('N', 'jout', 8)
    # callee
    for os_ in ('ubuntu-latest', 'windows-latest'):
        tag = os_.split('-')[0]
        m += f'  c{tag}:\n    uses: ./.github/workflows/callee.yml\n    with:\n      os: {os_}\n'
        m += (f'  cn{tag}:\n    needs: c{tag}\n    runs-on: {os_}\n    steps:\n      - shell: bash\n        env:\n'
              + env_block(10, 'D', expr(f'needs.c{tag}.outputs.{{k}}')) + printer('D', 'cout', 8))
    # typed job names
    for i, nm in enumerate(['0x10', '1.50', 'True', '1e3', '-0', '0o10', '.inf', 'Null']):
        m += f'  jn{i}:\n    name: {nm}\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n'
    open(os.path.join(FX, '.github', 'workflows', 'typed.yml'), 'w', newline='\n').write(m)
    open(os.path.join(FX, 'README.md'), 'w', newline='\n').write('SC typed scalars.\n')
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(FX, 'difftest.json'), 'w'))
    json.dump(dict(zip(KEYS, VALS)), open(os.path.join(FX, 'vals.json'), 'w'), indent=0)
    # null forms, one placement per file
    nulls = ['~', 'Null', 'NULL', 'null', '']
    nk = [f'z{i}' for i in range(len(nulls))]
    def nwf(name, body):
        open(os.path.join(FX, '.github', 'workflows', name), 'w', newline='\n').write(
            f'name: {name[:-4]}\non: push\n' + body)
    pr = ("        run: for k in " + ' '.join(nk) + "; do n=Z_$k; v=${!n-UNSET}; printf 'DIFF::%s_%s=%s\\n' {m} $k \"$v\"; done\n")
    zs = ''.join(f'          Z_{k}: {v}\n' for k, v in zip(nk, nulls))
    job = '  j:\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n    runs-on: ${{ matrix.os }}\n'
    nwf('n-senv.yml', 'jobs:\n' + job + '    steps:\n      - shell: bash\n        env:\n' + zs + pr.replace('{m}', 'senv'))
    nwf('n-wenv.yml', 'env:\n' + zs.replace('        ', '', 1).replace('\n          ', '\n  ').replace('          Z_', '  Z_')
        + 'jobs:\n' + job + '    steps:\n      - shell: bash\n' + pr.replace('{m}', 'wenv'))
    nwf('n-with.yml', 'jobs:\n' + job + '    steps:\n      - uses: actions/checkout@v4\n      - uses: ./.github/actions/typed\n'
        '        with:\n          pfx: nwith\n' + ''.join(f'          {k}: {v}\n' for k, v in zip(KEYS[:5], nulls)))
    nwf('n-mx.yml', 'jobs:\n  j:\n    name: j-${{ matrix.os }}\n    strategy:\n      matrix:\n        os: [ubuntu-latest, windows-latest]\n'
        + ''.join(f'        {k}: [{v}]\n' for k, v in zip(nk, nulls)) + '    runs-on: ${{ matrix.os }}\n    steps:\n'
        '      - shell: bash\n        env:\n' + ''.join(f'          Z_{k}: ${{{{ toJSON(matrix.{k}) }}}}\n' for k in nk) + pr.replace('{m}', 'mx'))
    nwf('n-out.yml', 'jobs:\n  j:\n    runs-on: ubuntu-latest\n    outputs:\n' + ''.join(f'      {k}: {v}\n' for k, v in zip(nk, nulls))
        + '    steps:\n      - run: echo ok\n  k:\n    needs: j\n    runs-on: ubuntu-latest\n    steps:\n      - shell: bash\n        env:\n'
        + ''.join(f'          Z_{k}: ${{{{ toJSON(needs.j.outputs.{k}) }}}}\n' for k in nk) + pr.replace('{m}', 'out'))
    # risky values: one workflow file each (env placement), so a refused file hides nothing else
    for i, v in enumerate(RISKY):
        nwf(f'q{i:02d}.yml', f'env:\n  Q: {v}\njobs:\n' + job + '    steps:\n      - shell: bash\n'
            f'        run: echo "DIFF::q{i:02d}=${{Q-UNSET}}"\n')
    print(len(VALS), 'values', len(RISKY), 'risky')


if __name__ == '__main__':
    main()
