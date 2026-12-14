"""Generate SN fixtures (contexts and default env vars sweep).

python findings/sn_gen.py   -> fixtures/sn-ctx
"""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GITHUB = ['action', 'action_path', 'action_ref', 'action_repository', 'action_status', 'actor_id', 'api_url',
          'base_ref', 'env', 'event_name', 'event_path', 'graphql_url', 'head_ref', 'job', 'path', 'ref',
          'ref_name', 'ref_protected', 'ref_type', 'repository', 'repository_id', 'repository_owner',
          'repository_owner_id', 'repositoryUrl', 'repository_visibility', 'retention_days', 'run_attempt',
          'run_id', 'run_number', 'secret_source', 'server_url', 'sha', 'workflow', 'workflow_ref',
          'workflow_sha', 'workspace', 'output', 'state', 'step_summary', 'artifact_cache_size_limit']
SPECIAL = [
    ('github.actor.eq_triggering', "github.actor == github.triggering_actor"),
    ('github.actor.empty', "github.actor == ''"),
    ('github.actor.isstr', "startsWith(toJSON(github.actor), '\"')"),
    ('github.triggering_actor.empty', "github.triggering_actor == ''"),
    ('github.triggering_actor.isstr', "startsWith(toJSON(github.triggering_actor), '\"')"),
    ('github.token.set', "github.token != ''"),
    ('github.token.isstr', "startsWith(toJSON(github.token), '\"')"),
    ('github.event_inputs_null', "github.event.inputs == null"),
]
RUNNER = ['arch', 'debug', 'environment', 'name', 'os', 'temp', 'tool_cache', 'workspace']
JOB = ['status', 'check_run_id', 'container', 'services', 'workflow_ref', 'workflow_sha', 'workflow_repository',
       'workflow_file_path']
STRATEGY = ['fail-fast', 'job-index', 'job-total', 'max-parallel']
INPUTS = ['s', 'b', 'c', 'n', 'nope']
VARS = ['SN_V', 'SN_N', 'SN_B', 'SN_NOPE']
ENVS = ['W_NUM', 'W_BOOL', 'W_FLT', 'W_STR', 'J_OVR', 'S_OVR', 'NOPE']


def fields(extra=(), inputs=True, event_inputs=True, matrix=True, vars_=True):
    f = [(f'github.{k}', f'toJSON(github.{k})') for k in GITHUB]
    f += [(k, f'toJSON({e})') for k, e in SPECIAL]
    f += [(f'runner.{k}', f'toJSON(runner.{k})') for k in RUNNER]
    f += [(f'job.{k}', f'toJSON(job.{k})') for k in JOB]
    f += [(f'strategy.{k}', f"toJSON(strategy['{k}'])") for k in STRATEGY]
    if matrix:
        f += [('matrix.os', 'toJSON(matrix.os)'), ('matrix.nope', 'toJSON(matrix.nope)')]
    if inputs:
        f += [(f'inputs.{k}', f'toJSON(inputs.{k})') for k in INPUTS]
    if event_inputs:
        f += [(f'github.event.inputs.{k}', f'toJSON(github.event.inputs.{k})') for k in INPUTS]
    if vars_:
        f += [(f'vars.{k}', f'toJSON(vars.{k})') for k in VARS]
    f += [(f'env.{k}', f'toJSON(env.{k})') for k in ENVS]
    f += list(extra)
    return f


def report_step(label, flds, indent='      ', name=None, comp=False):
    i = indent
    lines = [f'{i}- name: {name or "report " + label}']
    lines += [f'{i}  shell: bash']
    lines += [f'{i}  run: |']
    lines += [f"{i}    cat > \"$RUNNER_TEMP/sn_{label}.txt\" <<'SNEOF'"]
    for k, e in flds:
        lines += [f'{i}    @@{k}', f'{i}    ${{{{ {e} }}}}']
    lines += [f'{i}    SNEOF']
    rep = '"$GITHUB_WORKSPACE/rep.py"' if comp else 'rep.py'
    lines += [f'{i}    if [ "$RUNNER_OS" = Windows ]; then PY=python; else PY=python3; fi']
    lines += [f'{i}    "$PY" {rep} {label} "$RUNNER_TEMP/sn_{label}.txt"']
    return lines


STEPS_EXTRA = [(f'steps.{s}.{p}', f'toJSON(steps.{s}.{p})') for s in ('ok', 'bad', 'sk', 'nope')
               for p in ('outcome', 'conclusion', 'outputs', 'outputs.x')]


def main_wf():
    L = ['name: sn ctx',
         'run-name: q ${{ inputs.case || github.event_name }}',
         'on:',
         '  push:',
         '  workflow_dispatch:',
         '    inputs:',
         '      case: {type: string, default: push}',
         '      s: {type: string, default: dflt}',
         '      b: {type: boolean, default: false}',
         '      c: {type: choice, options: [a, b], default: a}',
         '      n: {type: number, default: 1}',
         'env:',
         '  W_NUM: 1',
         '  W_BOOL: true',
         '  W_FLT: 1.50',
         '  W_STR: hi',
         '  J_OVR: wf',
         '  S_OVR: wf',
         'jobs:',
         '  ctx:',
         '    strategy:',
         '      matrix:',
         '        os: [ubuntu-latest, windows-latest]',
         '    runs-on: ${{ matrix.os }}',
         '    env:',
         '      J_OVR: job',
         '      S_OVR: job',
         '    steps:',
         '      - uses: actions/checkout@v4',
         '      - id: ok',
         '        shell: bash',
         '        run: echo "x=1" >> "$GITHUB_OUTPUT"']
    L += report_step('m1', fields(), name='report m1')
    L += ['        env:', '          S_OVR: step']
    L += ['      - id: bad',
          '        continue-on-error: true',
          '        shell: bash',
          '        run: |',
          '          echo "x=2" >> "$GITHUB_OUTPUT"',
          '          exit 3',
          '      - id: sk',
          "        if: github.run_id == 'never'",
          '        shell: bash',
          '        run: echo "x=3" >> "$GITHUB_OUTPUT"']
    L += report_step('m2', fields(STEPS_EXTRA))
    L += ['      - id: comp',
          '        uses: ./.github/actions/sncomp',
          '        with:',
          '          ci: from-caller',
          '      - id: compv',
          '        continue-on-error: true',
          '        uses: ./.github/actions/sncompv',
          '      - id: js',
          '        continue-on-error: true',
          '        uses: ./.github/actions/snjs',
          '        with:',
          '          ji: j1',
          '      - if: always()',
          '        shell: bash',
          '        run: |',
          '          if [ "$RUNNER_OS" = Windows ]; then PY=python; else PY=python3; fi',
          '          "$PY" rep.py m3']
    L += ['  solo:',
          '    runs-on: ubuntu-latest',
          '    steps:',
          '      - uses: actions/checkout@v4']
    L += report_step('so', fields())
    L += ['  call:',
          '    strategy:',
          '      matrix:',
          '        os: [ubuntu-latest, windows-latest]',
          '    uses: ./.github/workflows/sn-callee.yml',
          '    with:',
          '      os: ${{ matrix.os }}',
          '      s: from-caller',
          '      n: 7',
          '      b: true']
    return '\n'.join(L) + '\n'


def callee_wf():
    L = ['name: sn callee',
         'on:',
         '  workflow_call:',
         '    inputs:',
         '      os: {type: string, required: true}',
         '      s: {type: string, default: cdflt}',
         '      n: {type: number, default: 2}',
         '      b: {type: boolean, default: false}',
         '      c: {type: string}',
         'env:',
         '  W_STR: callee',
         'jobs:',
         '  inner:',
         '    runs-on: ${{ inputs.os }}',
         '    steps:',
         '      - uses: actions/checkout@v4']
    L += report_step('cl', fields())
    return '\n'.join(L) + '\n'


def comp_action():
    L = ['name: sncomp',
         'description: sn composite',
         'inputs:',
         '  ci:',
         '    description: x',
         '    default: d',
         '  cd:',
         '    description: y',
         '    default: comp-default',
         'runs:',
         '  using: composite',
         '  steps:',
         '    - id: inok',
         '      shell: bash',
         '      run: echo "x=5" >> "$GITHUB_OUTPUT"']
    extra = [('inputs.ci', 'toJSON(inputs.ci)'), ('inputs.cd', 'toJSON(inputs.cd)'),
             ('steps.inok.outcome', 'toJSON(steps.inok.outcome)'),
             ('steps.inok.outputs.x', 'toJSON(steps.inok.outputs.x)'),
             ('steps.ok.outcome', 'toJSON(steps.ok.outcome)')]
    L += report_step('cp', fields(extra, inputs=False, vars_=False), indent='    ', comp=True)
    return '\n'.join(L) + '\n'


def compv_action():
    L = ['name: sncompv', 'description: sn composite vars', 'runs:', '  using: composite', '  steps:']
    L += report_step('cpv', [(f'vars.{k}', f'toJSON(vars.{k})') for k in VARS], indent='    ', comp=True)
    return '\n'.join(L) + '\n'


def js_action():
    yml = '\n'.join(['name: snjs', 'description: sn js', 'inputs:', '  ji:', '    description: x',
                     '    default: d', 'runs:', '  using: node20', '  main: main.js', '  post: post.js']) + '\n'
    common = ("const cp = require('child_process'); const path = require('path');\n"
              "const py = process.platform === 'win32' ? 'python' : 'python3';\n"
              "function rep(label) {\n"
              "  const r = cp.spawnSync(py, [path.join(__dirname, '..', '..', '..', 'rep.py'), label], "
              "{stdio: 'inherit'});\n"
              "  if (r.error) console.log('DIFF::' + label + '.spawn=' + r.error.code);\n}\n")
    main = common + ("const fs = require('fs');\n"
                     "fs.appendFileSync(process.env.GITHUB_STATE, 'k=v1\\n');\n"
                     "rep('js');\n")
    post = common + "rep('jspost');\n"
    return yml, main, post


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', newline='\n', encoding='utf-8') as f:
        f.write(text)


def gen():
    d = os.path.join(ROOT, 'fixtures', 'sn-ctx')
    if os.path.isdir(d):
        shutil.rmtree(d)
    write(os.path.join(d, '.github', 'workflows', 'sn.yml'), main_wf())
    write(os.path.join(d, '.github', 'workflows', 'sn-callee.yml'), callee_wf())
    write(os.path.join(d, '.github', 'actions', 'sncomp', 'action.yml'), comp_action())
    write(os.path.join(d, '.github', 'actions', 'sncompv', 'action.yml'), compv_action())
    yml, main, post = js_action()
    write(os.path.join(d, '.github', 'actions', 'snjs', 'action.yml'), yml)
    write(os.path.join(d, '.github', 'actions', 'snjs', 'main.js'), main)
    write(os.path.join(d, '.github', 'actions', 'snjs', 'post.js'), post)
    shutil.copy(os.path.join(ROOT, 'findings', 'sn_rep.py'), os.path.join(d, 'rep.py'))
    write(os.path.join(d, '.lci.yml'), 'vars:\n  SN_V: hello\n  SN_N: 007\n  SN_B: true\n')
    write(os.path.join(d, 'difftest.json'), '{"lci_args": ["--parallel", "1"]}\n')
    write(os.path.join(d, 'README.md'), 'SN: contexts and default env vars sweep.\n')


if __name__ == "__main__" and len(__import__("sys").argv) == 1:
    gen()


# ---- sn-ctx2: the same fields read from workflow env:, job env:, step env:, job outputs: and composite with:
GH2 = [k for k in GITHUB]


def snj(prefix, items, indent):
    out = []
    for i, (k, e) in enumerate(items):
        out.append(f'{indent}SNJ_{prefix}_{i:03d}: "{k}|${{{{ {e} }}}}"')
    return out


def gen2():
    d = os.path.join(ROOT, 'fixtures', 'sn-ctx2')
    if os.path.isdir(d):
        shutil.rmtree(d)
    gh = [(f'github.{k}', f'toJSON(github.{k})') for k in GH2]
    strat = [(f'strategy.{k}', f"toJSON(strategy['{k}'])") for k in STRATEGY] + [('matrix.os', 'toJSON(matrix.os)')]
    run = [(f'runner.{k}', f'toJSON(runner.{k})') for k in RUNNER]
    job = [(f'job.{k}', f'toJSON(job.{k})') for k in JOB]
    stp = [('steps.ok.outcome', 'toJSON(steps.ok.outcome)'), ('steps.ok.outputs.x', 'toJSON(steps.ok.outputs.x)')]
    L = ['name: sn ctx2', 'on: push', 'env:']
    L += snj('W', [('wf.' + k, e) for k, e in gh], '  ')
    L += ['jobs:']
    for jid, os_ in (('lv', None), ('ou', 'ubuntu-latest'), ('ow', 'windows-latest')):
        L += [f'  {jid}:']
        if os_ is None:
            L += ['    strategy:', '      matrix:', '        os: [ubuntu-latest, windows-latest]',
                  '    runs-on: ${{ matrix.os }}']
        else:
            L += [f'    runs-on: {os_}', '    outputs:']
            for i, (k, e) in enumerate(gh + strat + run + job + stp):
                L += [f'      o{i:03d}: ${{{{ {e} }}}}']
        L += ['    env:']
        L += snj('J', [('job.' + k, e) for k, e in gh + strat], '      ')
        L += ['    steps:', '      - uses: actions/checkout@v4',
              '      - id: ok', '        shell: bash', '        run: echo "x=1" >> "$GITHUB_OUTPUT"',
              '      - name: report', '        shell: bash', '        env:']
        L += snj('S', [('st.' + k, e) for k, e in gh + strat + run + job + stp], '          ')
        L += ['        run: |',
              '          if [ "$RUNNER_OS" = Windows ]; then PY=python; else PY=python3; fi',
              f'          "$PY" rep.py {jid}']
        L += ['      - uses: ./.github/actions/sncw', '        with:']
        wl = gh + run + job + stp + strat
        for i, (k, e) in enumerate(wl):
            L += [f'          a{i:03d}: ${{{{ {e} }}}}']
    names = gh + strat + run + job + stp
    for cid, need, os_ in (('cu', 'ou', 'ubuntu-latest'), ('cw', 'ow', 'windows-latest')):
        L += [f'  {cid}:', f'    needs: {need}', f'    runs-on: {os_}', '    steps:',
              '      - uses: actions/checkout@v4', '      - shell: bash', '        env:']
        L += snj('O', [('out.' + k, f'needs.{need}.outputs.o{i:03d}') for i, (k, e) in enumerate(names)], '          ')
        L += ['        run: |', '          if [ "$RUNNER_OS" = Windows ]; then PY=python; else PY=python3; fi',
              f'          "$PY" rep.py {cid}']
    write(os.path.join(d, '.github', 'workflows', 'sn2.yml'), '\n'.join(L) + '\n')
    wl = gh + run + job + stp + strat
    A = ['name: sncw', 'description: with values', 'inputs:']
    for i, _ in enumerate(wl):
        A += [f'  a{i:03d}:', '    description: x']
    A += ['runs:', '  using: composite', '  steps:']
    A += report_step('cw', [('with.' + k, f'inputs.a{i:03d}') for i, (k, e) in enumerate(wl)], indent='    ',
                     comp=True)
    write(os.path.join(d, '.github', 'actions', 'sncw', 'action.yml'), '\n'.join(A) + '\n')
    shutil.copy(os.path.join(ROOT, 'findings', 'sn_rep.py'), os.path.join(d, 'rep.py'))
    write(os.path.join(d, 'difftest.json'), '{"lci_args": ["--parallel", "1"]}\n')
    write(os.path.join(d, 'README.md'), 'SN: context fields in env:, outputs: and with:.\n')


if __name__ == '__main__' and len(__import__('sys').argv) > 1 and __import__('sys').argv[1] == '2':
    gen2()
