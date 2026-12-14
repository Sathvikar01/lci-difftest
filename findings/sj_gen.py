"""Generate SJ fixtures (job/step life cycle). Usage: python findings/sj_gen.py <fixture>...
Each fixture has one job chain per OS (_l ubuntu, _w windows) so lci runs a full chain on each host."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OSES = (('l', 'ubuntu-latest'), ('w', 'windows-latest'))


def write(fx, rel, text):
    p = os.path.join(ROOT, 'fixtures', fx, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def tmo():
    out = ['name: sj-tmo', 'on: push', 'defaults:', '  run:', '    shell: bash', 'jobs:']
    for s, os_ in OSES:
        out.append(f'''  jt_{s}:
    runs-on: {os_}
    timeout-minutes: 1
    outputs:
      early: ${{{{ steps.out.outputs.early }}}}
      late: ${{{{ steps.late.outputs.v }}}}
      after: ${{{{ steps.always_out.outputs.v }}}}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/np
        with:
          id: jt_{s}
          status: ${{{{ job.status }}}}
      - id: out
        run: |
          echo "early=e1" >> "$GITHUB_OUTPUT"
          echo "SJ_X=x1" >> "$GITHUB_ENV"
      - id: long
        run: |
          echo "DIFF::jt_{s}_long_start=1"
          sleep 100
          echo "DIFF::jt_{s}_long_end=1"
      - id: late
        run: echo "v=l1" >> "$GITHUB_OUTPUT"
      - if: always()
        run: echo "DIFF::jt_{s}_always=${{{{ job.status }}}}/${{{{ steps.long.outcome }}}}/${{{{ steps.long.conclusion }}}}/${{{{ steps.late.outcome }}}}/$SJ_X"
      - if: cancelled()
        run: echo "DIFF::jt_{s}_cancelled=1"
      - if: failure()
        run: echo "DIFF::jt_{s}_failure=1"
      - if: "!cancelled()"
        run: echo "DIFF::jt_{s}_notcancelled=1"
      - if: always()
        uses: ./.github/actions/comp
        with:
          id: jt_{s}
      - if: always()
        id: always_out
        run: echo "v=a1" >> "$GITHUB_OUTPUT"
  jt_{s}_after:
    runs-on: {os_}
    needs: jt_{s}
    if: always()
    steps:
      - run: echo "DIFF::jt_{s}_after=${{{{ needs.jt_{s}.result }}}}/${{{{ needs.jt_{s}.outputs.early }}}}/${{{{ needs.jt_{s}.outputs.late }}}}/${{{{ needs.jt_{s}.outputs.after }}}}"
  jt_{s}_def:
    runs-on: {os_}
    needs: jt_{s}
    steps:
      - run: echo "DIFF::jt_{s}_def=1"
  jt_{s}_fail:
    runs-on: {os_}
    needs: jt_{s}
    if: failure()
    steps:
      - run: echo "DIFF::jt_{s}_fail=1"
  jt_{s}_canc:
    runs-on: {os_}
    needs: jt_{s}
    if: cancelled()
    steps:
      - run: echo "DIFF::jt_{s}_canc=1"
  st_{s}:
    runs-on: {os_}
    timeout-minutes: 4
    outputs:
      s1v: ${{{{ steps.s1.outputs.v }}}}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/np
        with:
          id: st_{s}
          status: ${{{{ job.status }}}}
      - id: s1
        timeout-minutes: 1
        continue-on-error: true
        run: |
          echo "v=s1" >> "$GITHUB_OUTPUT"
          sleep 100
      - if: failure()
        run: echo "DIFF::st_{s}_fail_after_coe=1"
      - if: always()
        run: echo "DIFF::st_{s}_s1=${{{{ job.status }}}}/${{{{ steps.s1.outcome }}}}/${{{{ steps.s1.conclusion }}}}/${{{{ steps.s1.outputs.v }}}}"
      - id: s2
        timeout-minutes: ${{{{ fromJSON('1') }}}}
        run: sleep 100
      - if: failure()
        run: echo "DIFF::st_{s}_fail_after_s2=1"
      - if: cancelled()
        run: echo "DIFF::st_{s}_canc_after_s2=1"
      - if: always()
        run: echo "DIFF::st_{s}_s2=${{{{ job.status }}}}/${{{{ steps.s2.outcome }}}}/${{{{ steps.s2.conclusion }}}}"
      - if: failure()
        uses: ./.github/actions/comp
        with:
          id: st_{s}
  st_{s}_after:
    runs-on: {os_}
    needs: st_{s}
    if: always()
    steps:
      - run: echo "DIFF::st_{s}_after=${{{{ needs.st_{s}.result }}}}/${{{{ needs.st_{s}.outputs.s1v }}}}"
  fr_{s}:
    runs-on: {os_}
    timeout-minutes: 0.05
    steps:
      - id: a
        timeout-minutes: 0.9
        run: sleep 8
      - if: always()
        run: echo "DIFF::fr_{s}=${{{{ job.status }}}}/${{{{ steps.a.outcome }}}}"''')
    write('sj-tmo', '.github/workflows/tmo.yml', '\n'.join(out) + '\n')


TMX = [('null', 'null'), ('true', 'true'), ('false', 'false'), ('neg', '-1'), ('zero', '0'), ('half', '0.5'),
       ('str1', '"1"'), ('strx', '"x"'), ('obj', '{}'), ('arr', '[]'), ('tiny', '1e-9'), ('n19', '1.9')]


def tmx():
    env = '\n'.join(f"      T_{c}: '{v}'" for c, v in TMX)
    steps = '\n'.join(f'''      - id: c_{c}
        continue-on-error: true
        timeout-minutes: ${{{{ fromJSON(env.T_{c}) }}}}
        run: sleep 2''' for c, _ in TMX)
    rep = '\n'.join(f'          echo "DIFF::stm_{c}_${{{{ runner.os }}}}=${{{{ steps.c_{c}.outcome }}}}/${{{{ steps.c_{c}.conclusion }}}}"'
                    for c, _ in TMX)
    jobs = []
    for c, v in TMX:
        jobs.append(f'''  jtm_{c}:
    needs: mk
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    timeout-minutes: ${{{{ fromJSON(needs.mk.outputs.o_{c}) }}}}
    steps:
      - run: echo "DIFF::jtm_{c}_${{{{ runner.os }}}}=${{{{ job.status }}}}"''')
    mk_out = '\n'.join(f'      o_{c}: ${{{{ steps.m.outputs.{c} }}}}' for c, _ in TMX)
    mk_run = '\n'.join(f"          echo '{c}={v}' >> \"$GITHUB_OUTPUT\"" for c, v in TMX)
    calls = []
    for c, w in (('s1', "t: '1'"), ('sx', "t: 'x'"), ('n05', 'n: 0.5'), ('nneg', 'n: -2'), ('n1', 'n: 1')):
        calls.append(f'''  call_{c}:
    uses: ./.github/workflows/sj-callee.yml
    with:
      id: {c}
      {w}''')
    wf = f'''name: sj-tmx2
on: push
defaults:
  run:
    shell: bash
jobs:
  steps_tm:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    timeout-minutes: 5
    env:
{env}
    steps:
{steps}
      - if: always()
        run: |
{rep}
  mk:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    outputs:
{mk_out}
    steps:
      - id: m
        run: |
{mk_run}
''' + '\n'.join(jobs) + '\n' + '\n'.join(calls) + '\n'
    write('sj-tmx2', '.github/workflows/tmx.yml', wf)
    write('sj-tmx2', '.github/workflows/sj-callee.yml', '''name: sj-callee
on:
  workflow_call:
    inputs:
      id:
        type: string
        required: true
      t:
        type: string
        required: false
      n:
        type: number
        required: false
jobs:
  inner:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: a
        continue-on-error: true
        timeout-minutes: ${{ inputs.t || inputs.n }}
        shell: bash
        run: sleep 2
      - if: always()
        shell: bash
        run: echo "DIFF::call_${{ inputs.id }}_${{ runner.os }}=${{ job.status }}/${{ steps.a.outcome }}/${{ steps.a.conclusion }}"
''')


def ff():
    out = ['name: sj-ff', 'on: push', 'defaults:', '  run:', '    shell: bash', 'jobs:']
    for s, os_ in OSES:
        out.append(f'''  ff_{s}:
    runs-on: {os_}
    strategy:
      fail-fast: true
      matrix:
        v: [bad, s1, s2]
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/np
        with:
          id: ff_{s}_${{{{ matrix.v }}}}
          status: ${{{{ job.status }}}}
      - id: s
        run: |
          if [ "${{{{ matrix.v }}}}" = bad ]; then sleep 3; exit 3; fi
          sleep 40
          echo "DIFF::ff_{s}_end_${{{{ matrix.v }}}}=1"
      - if: cancelled()
        run: echo "DIFF::ff_{s}_canc_${{{{ matrix.v }}}}=1"
      - if: failure()
        run: echo "DIFF::ff_{s}_fail_${{{{ matrix.v }}}}=1"
      - if: always()
        run: echo "DIFF::ff_{s}_status_${{{{ matrix.v }}}}=${{{{ job.status }}}}/${{{{ steps.s.outcome }}}}/${{{{ steps.s.conclusion }}}}"
      - if: always()
        uses: ./.github/actions/comp
        with:
          id: ff_{s}_${{{{ matrix.v }}}}
  ff_{s}_after:
    runs-on: {os_}
    needs: ff_{s}
    if: always()
    steps:
      - run: echo "DIFF::ff_{s}_after=${{{{ needs.ff_{s}.result }}}}"
  ff_{s}_canc:
    runs-on: {os_}
    needs: ff_{s}
    if: cancelled()
    steps:
      - run: echo "DIFF::ff_{s}_canc_job=1"
  ff_{s}_fail:
    runs-on: {os_}
    needs: ff_{s}
    if: failure()
    steps:
      - run: echo "DIFF::ff_{s}_fail_job=1"
  ffc_{s}:
    runs-on: {os_}
    needs: ff_{s}
    if: always()
    continue-on-error: ${{{{ matrix.v == 'bad' }}}}
    strategy:
      fail-fast: true
      matrix:
        v: [bad, s1]
    steps:
      - run: |
          if [ "${{{{ matrix.v }}}}" = bad ]; then exit 3; fi
          sleep 10
          echo "DIFF::ffc_{s}_end_${{{{ matrix.v }}}}=1"
      - if: always()
        run: echo "DIFF::ffc_{s}_status_${{{{ matrix.v }}}}=${{{{ job.status }}}}"
  ffc_{s}_after:
    runs-on: {os_}
    needs: ffc_{s}
    if: always()
    steps:
      - run: echo "DIFF::ffc_{s}_after=${{{{ needs.ffc_{s}.result }}}}"
  ffl_{s}:
    runs-on: {os_}
    needs: ffc_{s}
    if: always()
    strategy:
      fail-fast: true
      matrix:
        v: [bad, s1]
    steps:
      - id: s
        run: |
          if [ "${{{{ matrix.v }}}}" = bad ]; then exit 3; fi
          sleep 10
          echo "DIFF::ffl_{s}_end_${{{{ matrix.v }}}}=1"
      - if: always()
        run: |
          if [ "${{{{ matrix.v }}}}" = bad ]; then sleep 45; fi
          echo "DIFF::ffl_{s}_status_${{{{ matrix.v }}}}=${{{{ job.status }}}}/${{{{ steps.s.outcome }}}}"
  ffl_{s}_after:
    runs-on: {os_}
    needs: ffl_{s}
    if: always()
    steps:
      - run: echo "DIFF::ffl_{s}_after=${{{{ needs.ffl_{s}.result }}}}"
  ffto_{s}:
    runs-on: {os_}
    needs: ffl_{s}
    if: always()
    timeout-minutes: ${{{{ matrix.t }}}}
    strategy:
      fail-fast: true
      matrix:
        include:
          - v: to
            t: 1
          - v: s1
            t: 5
    steps:
      - id: s
        run: |
          if [ "${{{{ matrix.v }}}}" = to ]; then sleep 100; fi
          sleep 80
          echo "DIFF::ffto_{s}_end_${{{{ matrix.v }}}}=1"
      - if: always()
        run: echo "DIFF::ffto_{s}_status_${{{{ matrix.v }}}}=${{{{ job.status }}}}/${{{{ steps.s.outcome }}}}"
  ffto_{s}_after:
    runs-on: {os_}
    needs: ffto_{s}
    if: always()
    steps:
      - run: echo "DIFF::ffto_{s}_after=${{{{ needs.ffto_{s}.result }}}}"''')
    write('sj-ff', '.github/workflows/ff.yml', '\n'.join(out) + '\n')
    write('sj-ff', 'difftest.json', '{"lci_args": ["--parallel", "3"]}\n')
    for rel in ('.github/actions/np/action.yml', '.github/actions/np/main.js', '.github/actions/np/post.js',
                '.github/actions/comp/action.yml'):
        with open(os.path.join(ROOT, 'fixtures', 'sj-tmo', rel), encoding='utf-8') as f:
            write('sj-ff', rel, f.read())


def conc():
    out = ['name: sj-conc2', 'on: push', 'defaults:', '  run:', '    shell: bash', 'jobs:']
    for s, os_ in OSES:
        out.append(f'''  d_{s}:
    runs-on: {os_}
    steps:
      - run: sleep 12
  c1_{s}:
    runs-on: {os_}
    concurrency:
      group: sj-g-{s}
    outputs:
      o: ${{{{ steps.o.outputs.v }}}}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/np
        with:
          id: c1_{s}
          status: ${{{{ job.status }}}}
      - id: o
        run: echo "v=c1" >> "$GITHUB_OUTPUT"
      - id: s
        run: |
          sleep 45
          echo "DIFF::c1_{s}_end=1"
      - if: cancelled()
        run: echo "DIFF::c1_{s}_canc=1"
      - if: always()
        run: echo "DIFF::c1_{s}_status=${{{{ job.status }}}}/${{{{ steps.s.outcome }}}}/${{{{ steps.s.conclusion }}}}"
      - if: always()
        uses: ./.github/actions/comp
        with:
          id: c1_{s}
  c2_{s}:
    runs-on: {os_}
    needs: d_{s}
    concurrency:
      group: sj-g-{s}
      cancel-in-progress: true
    steps:
      - run: echo "DIFF::c2_{s}_ran=${{{{ job.status }}}}"
  c_{s}_after:
    runs-on: {os_}
    needs: [c1_{s}, c2_{s}]
    if: always()
    steps:
      - run: echo "DIFF::c_{s}_after=${{{{ needs.c1_{s}.result }}}}/${{{{ needs.c2_{s}.result }}}}/${{{{ needs.c1_{s}.outputs.o }}}}"
  c_{s}_canc:
    runs-on: {os_}
    needs: c1_{s}
    if: cancelled()
    steps:
      - run: echo "DIFF::c_{s}_canc_job=1"
  c_{s}_fail:
    runs-on: {os_}
    needs: c1_{s}
    if: failure()
    steps:
      - run: echo "DIFF::c_{s}_fail_job=1"
  c_{s}_def:
    runs-on: {os_}
    needs: c1_{s}
    steps:
      - run: echo "DIFF::c_{s}_def_job=1"''')
    write('sj-conc2', '.github/workflows/conc.yml', '\n'.join(out) + '\n')
    write('sj-conc2', 'difftest.json', '{"lci_args": ["--parallel", "3"]}\n')
    for rel in ('.github/actions/np/action.yml', '.github/actions/np/main.js', '.github/actions/np/post.js',
                '.github/actions/comp/action.yml'):
        with open(os.path.join(ROOT, 'fixtures', 'sj-tmo', rel), encoding='utf-8') as f:
            write('sj-conc2', rel, f.read())


def tmc():
    out = ['name: sj-tmc', 'on: push', 'defaults:', '  run:', '    shell: bash', 'jobs:']
    for s, os_ in OSES:
        out.append(f'''  tc_{s}:
    runs-on: {os_}
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@v4
      - id: c
        timeout-minutes: 1
        continue-on-error: true
        uses: ./.github/actions/slow
        with:
          id: tc_{s}
      - if: always()
        run: echo "DIFF::tc_{s}_c=${{{{ job.status }}}}/${{{{ steps.c.outcome }}}}/${{{{ steps.c.conclusion }}}}/${{{{ steps.c.outputs.o }}}}"
      - id: n
        timeout-minutes: 1
        continue-on-error: true
        uses: ./.github/actions/nslow
        with:
          id: tc_{s}
      - if: always()
        run: echo "DIFF::tc_{s}_n=${{{{ job.status }}}}/${{{{ steps.n.outcome }}}}/${{{{ steps.n.conclusion }}}}"''')
    write('sj-tmc', '.github/workflows/tmc.yml', '\n'.join(out) + '\n')
    write('sj-tmc', 'difftest.json', '{"lci_args": ["--parallel", "1"]}\n')
    write('sj-tmc', '.github/actions/slow/action.yml', '''name: sj slow composite
description: one inner step sleeps past the outer step timeout
inputs:
  id:
    description: case id
    required: true
outputs:
  o:
    description: written before the sleep
    value: ${{ steps.first.outputs.o }}
runs:
  using: composite
  steps:
    - id: first
      shell: bash
      run: |
        echo "o=before" >> "$GITHUB_OUTPUT"
        echo "DIFF::slow_${{ inputs.id }}_first=${{ job.status }}"
    - id: sleeper
      shell: bash
      run: |
        sleep 100
        echo "DIFF::slow_${{ inputs.id }}_sleep_end=1"
    - shell: bash
      run: echo "DIFF::slow_${{ inputs.id }}_default=1"
    - if: always()
      shell: bash
      run: echo "DIFF::slow_${{ inputs.id }}_always=${{ job.status }}/${{ steps.sleeper.outcome }}"
    - if: failure()
      shell: bash
      run: echo "DIFF::slow_${{ inputs.id }}_failure=${{ job.status }}"
    - if: cancelled()
      shell: bash
      run: echo "DIFF::slow_${{ inputs.id }}_cancelled=${{ job.status }}"
''')
    write('sj-tmc', '.github/actions/nslow/action.yml', '''name: sj slow node
description: main sleeps past the step timeout
inputs:
  id:
    description: case id
    required: true
runs:
  using: node20
  main: main.js
  post: post.js
''')
    write('sj-tmc', '.github/actions/nslow/main.js', '''const fs = require('fs');
const id = process.env.INPUT_ID;
fs.appendFileSync(process.env.GITHUB_STATE, `k=${id}\\n`);
console.log(`DIFF::nslow_${id}_main=1`);
process.on('SIGINT', () => { console.log(`DIFF::nslow_${id}_sigint=1`); process.exit(5); });
setTimeout(() => console.log(`DIFF::nslow_${id}_main_end=1`), 100000);
''')
    write('sj-tmc', '.github/actions/nslow/post.js', '''const id = process.env.INPUT_ID;
console.log(`DIFF::nslow_${id}_post=${process.env.STATE_k}`);
''')


PYKBI = '''import time
try:
    time.sleep(100)
except KeyboardInterrupt:
    print("DIFF::{k}_kbi=1", flush=True)
    time.sleep(3)
    print("DIFF::{k}_after=1", flush=True)'''


def wto():
    def py(k):
        return '\n'.join('          ' + ln for ln in PYKBI.format(k=k).split('\n'))
    wf = f'''name: sj-wto
on: push
jobs:
  wa_w:
    runs-on: windows-latest
    steps:
      - id: cmdto
        timeout-minutes: 1
        continue-on-error: true
        shell: cmd
        run: |
          echo start
          ping -n 100 127.0.0.1 > nul
          echo DIFF::wa_w_cmd_after=1
      - id: pyto
        timeout-minutes: 1
        continue-on-error: true
        shell: python
        run: |
{py('wa_w_py')}
      - if: always()
        shell: bash
        run: echo "DIFF::wa_w=${{{{ steps.cmdto.outcome }}}}/${{{{ steps.pyto.outcome }}}}/${{{{ job.status }}}}"
  wb_w:
    runs-on: windows-latest
    steps:
      - id: pwto
        timeout-minutes: 1
        continue-on-error: true
        shell: pwsh
        run: |
          try {{ Start-Sleep -Seconds 100 }} finally {{ Write-Output "DIFF::wb_w_finally=1" }}
          Write-Output "DIFF::wb_w_after=1"
      - id: psto
        timeout-minutes: 1
        continue-on-error: true
        shell: powershell
        run: |
          try {{ Start-Sleep -Seconds 100 }} finally {{ Write-Output "DIFF::wb_w_ps_finally=1" }}
      - if: always()
        shell: bash
        run: echo "DIFF::wb_w=${{{{ steps.pwto.outcome }}}}/${{{{ steps.psto.outcome }}}}/${{{{ job.status }}}}"
  wa_l:
    runs-on: ubuntu-latest
    steps:
      - id: bto
        timeout-minutes: 1
        continue-on-error: true
        shell: bash
        run: |
          trap 'echo "DIFF::wa_l_int=1"' INT
          trap 'echo "DIFF::wa_l_term=1"; exit 7' TERM
          sleep 100 &
          wait $!
          echo "DIFF::wa_l_after_wait=1"
          sleep 30
      - id: pyto
        timeout-minutes: 1
        continue-on-error: true
        shell: python
        run: |
{py('wa_l_py')}
      - if: always()
        run: echo "DIFF::wa_l=${{{{ steps.bto.outcome }}}}/${{{{ steps.pyto.outcome }}}}/${{{{ job.status }}}}"
  wb_l:
    runs-on: ubuntu-latest
    steps:
      - id: shto
        timeout-minutes: 1
        continue-on-error: true
        shell: sh
        run: |
          trap 'echo "DIFF::wb_l_int=1"' INT
          sleep 100 &
          wait $!
          echo "DIFF::wb_l_after_wait=1"
      - id: pwto
        timeout-minutes: 1
        continue-on-error: true
        shell: pwsh
        run: |
          try {{ Start-Sleep -Seconds 100 }} finally {{ Write-Output "DIFF::wb_l_finally=1" }}
      - if: always()
        run: echo "DIFF::wb_l=${{{{ steps.shto.outcome }}}}/${{{{ steps.pwto.outcome }}}}/${{{{ job.status }}}}"
'''
    write('sj-wto', '.github/workflows/wto.yml', wf)
    write('sj-wto', 'difftest.json', '{"lci_args": ["--parallel", "1"]}\n')


GENS = {'sj-tmo': tmo, 'sj-tmx2': tmx, 'sj-ff': ff, 'sj-conc2': conc, 'sj-tmc': tmc, 'sj-wto': wto}

if __name__ == '__main__':
    for name in sys.argv[1:]:
        GENS[name]()
        print('wrote', name)
