"""Generate se-* fixtures: each template gives one workflow per OS (@OS@, @P@)."""
import json, os, sys

ROOT = 'D:/Coding/lci-difftest/fixtures'
OSES = [('ubuntu-latest', 'u'), ('windows-latest', 'w')]


def write(fx, files, extra=None, both=True):
    d = os.path.join(ROOT, fx)
    os.makedirs(os.path.join(d, '.github', 'workflows'), exist_ok=True)
    json.dump({'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'))
    open(os.path.join(d, 'README.md'), 'w').write('difftest fixture ' + fx + '\n')
    for name, tpl in files.items():
        if '@OS@' in tpl:
            for os_, p in OSES:
                t = tpl.replace('@OS@', os_).replace('@P@', p)
                open(os.path.join(d, '.github', 'workflows', name + '-' + p + '.yml'), 'w', newline='\n').write(t)
        else:
            open(os.path.join(d, '.github', 'workflows', name + '.yml'), 'w', newline='\n').write(tpl)
    for path, text in (extra or {}).items():
        full = os.path.join(d, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        open(full, 'w', newline='\n').write(text)


GRAPH = r'''name: graph-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  ok:
    runs-on: @OS@
    outputs:
      o: ${{ steps.s.outputs.o }}
    steps:
      - id: s
        run: echo "o=1" >> "$GITHUB_OUTPUT"
  bad:
    runs-on: @OS@
    outputs:
      b: ${{ steps.s.outputs.b }}
      never: ${{ steps.n.outputs.n }}
      st: ${{ job.status }}
    steps:
      - id: s
        run: |
          echo "b=x" >> "$GITHUB_OUTPUT"
          exit 3
      - id: n
        run: echo "n=1" >> "$GITHUB_OUTPUT"
  coe:
    runs-on: @OS@
    continue-on-error: true
    outputs:
      c: ${{ steps.s.outputs.c }}
    steps:
      - id: s
        run: |
          echo "c=y" >> "$GITHUB_OUTPUT"
          exit 4
  skipme:
    if: false
    runs-on: @OS@
    outputs:
      k: kv
    steps:
      - run: echo never
  d01:
    needs: bad
    if: contains(needs.*.result, 'failure')
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d01=ran"
  d02:
    needs: bad
    if: ${{ always() && needs.bad.outputs.b == 'x' }}
    runs-on: @OS@
    outputs:
      r: ${{ steps.s.outputs.r }}
    steps:
      - id: s
        run: |
          echo "DIFF::d02=ran:${{ needs.bad.result }}:[${{ needs.bad.outputs.never }}]:[${{ needs.bad.outputs.st }}]"
          echo "r=d02" >> "$GITHUB_OUTPUT"
  d03:
    needs: coe
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d03=ran:${{ needs.coe.result }}:${{ needs.coe.outputs.c }}"
  d04:
    needs: skipme
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d04=ran:${{ needs.skipme.result }}:[${{ needs.skipme.outputs.k }}]"
  d05:
    needs: d01
    if: failure()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d05=ran:${{ needs.d01.result }}"
  d06:
    needs: d01
    if: success()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d06=ran"
  d07:
    needs: [ok, skipme]
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d07=ran"
  d08:
    needs: [ok, d04]
    if: ${{ !failure() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d08=ran:${{ needs.ok.outputs.o }}"
  d09:
    needs: bad
    if: ${{ cancelled() || failure() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d09=ran"
  d10:
    needs: coe
    if: failure()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d10=ran"
  d11:
    needs: d02
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d11=ran:${{ needs.d02.result }}:${{ needs.d02.outputs.r }}"
  d12:
    needs: bad
    if: ${{ !success() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d12=ran"
  d13:
    needs: bad
    if: ${{ success() == false }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d13=ran"
  d14:
    needs: bad
    if: ${{ !(success() && true) }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d14=ran"
  d15:
    needs: bad
    if: ${{ (success() || failure()) && needs.bad.result == 'failure' }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d15=ran"
  d16:
    needs: bad
    if: ${{ format('{0}', success()) == 'false' }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d16=ran"
  d17:
    needs: skipme
    if: success()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d17=ran"
  d18:
    needs: d17
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d18=ran:${{ needs.d17.result }}"
  d19:
    if: failure()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d19=ran"
  d20:
    needs: ok
    if: ${{ github.event_name == 'push' && failure() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d20=ran"
  d21:
    needs: d01
    if: ${{ !cancelled() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d21=ran:${{ needs.d01.result }}"
  d22:
    needs: [ok, coe]
    if: ${{ success() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d22=ran"
  d23:
    needs: bad
    if: ${{ toJSON(success()) == 'false' }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d23=ran"
  d24:
    needs: bad
    if: ${{ success() != 'true' }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d24=ran"
  d25:
    needs: bad
    if: ${{ !success() && github.ref_name != '' }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d25=ran"
  d26:
    needs: bad
    if: ${{ success() < 1 }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d26=ran"
  d27:
    needs: bad
    if: ${{ startsWith(success(), 'f') }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d27=ran"
  d28:
    needs: [d05, d06]
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d28=ran:${{ join(needs.*.result, ',') }}"
'''

MOUT = r'''name: mout-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  m:
    runs-on: @OS@
    strategy:
      max-parallel: 1
      matrix:
        x: [1, 2, 3]
    outputs:
      o1: ${{ steps.s.outputs.o1 }}
      o2: ${{ steps.s.outputs.o2 }}
      o3: ${{ steps.s.outputs.o3 }}
      last: ${{ steps.s.outputs.last }}
      e: ${{ steps.s.outputs.e }}
      mx: ${{ matrix.x }}
      lit: lit-${{ matrix.x }}
    steps:
      - id: s
        run: |
          echo "o${{ matrix.x }}=v${{ matrix.x }}" >> "$GITHUB_OUTPUT"
          echo "last=${{ matrix.x }}" >> "$GITHUB_OUTPUT"
          if [ "${{ matrix.x }}" = 1 ]; then echo "e=first" >> "$GITHUB_OUTPUT"; fi
          if [ "${{ matrix.x }}" = 3 ]; then echo "e=" >> "$GITHUB_OUTPUT"; fi
  mf:
    runs-on: @OS@
    strategy:
      max-parallel: 1
      fail-fast: false
      matrix:
        x: [1, 2, 3]
    outputs:
      v: ${{ steps.s.outputs.v }}
      w: ${{ steps.t.outputs.w }}
    steps:
      - id: s
        run: |
          echo "v=${{ matrix.x }}" >> "$GITHUB_OUTPUT"
          if [ "${{ matrix.x }}" = 3 ]; then exit 1; fi
      - id: t
        run: echo "w=${{ matrix.x }}" >> "$GITHUB_OUTPUT"
  ff:
    runs-on: @OS@
    strategy:
      max-parallel: 1
      matrix:
        x: [1, 2, 3, 4]
    continue-on-error: ${{ matrix.x == 2 }}
    outputs:
      v: ${{ steps.s.outputs.v }}
    steps:
      - id: s
        run: |
          echo "v=${{ matrix.x }}" >> "$GITHUB_OUTPUT"
          if [ "${{ matrix.x }}" = 2 ] || [ "${{ matrix.x }}" = 3 ]; then exit 1; fi
  dyn:
    runs-on: @OS@
    outputs:
      mat: ${{ steps.s.outputs.mat }}
    steps:
      - id: s
        run: echo 'mat={"include":[{"k":"a","n":1},{"k":"b","n":2},{"k":"c","n":3}],"exclude":[{"n":2}]}' >> "$GITHUB_OUTPUT"
  dm:
    needs: dyn
    runs-on: @OS@
    name: dm-${{ matrix.k }}-${{ matrix.n }}
    strategy:
      matrix: ${{ fromJSON(needs.dyn.outputs.mat) }}
    steps:
      - run: echo "DIFF::dm.${{ matrix.k }}=${{ matrix.n }}:${{ strategy.job-total }}:${{ strategy.job-index }}"
  report:
    needs: [m, mf, ff, dm]
    if: always()
    runs-on: @OS@
    steps:
      - run: |
          echo "DIFF::m=${{ needs.m.result }}:${{ needs.m.outputs.o1 }}:${{ needs.m.outputs.o2 }}:${{ needs.m.outputs.o3 }}:${{ needs.m.outputs.last }}:[${{ needs.m.outputs.e }}]:${{ needs.m.outputs.mx }}:${{ needs.m.outputs.lit }}"
          echo "DIFF::mf=${{ needs.mf.result }}:${{ needs.mf.outputs.v }}:${{ needs.mf.outputs.w }}"
          echo "DIFF::ff=${{ needs.ff.result }}:${{ needs.ff.outputs.v }}"
          echo "DIFF::dm=${{ needs.dm.result }}"
  after_ff:
    needs: ff
    runs-on: @OS@
    steps:
      - run: echo "DIFF::after_ff=ran"
'''

CALLED = r'''name: called
on:
  workflow_call:
    inputs:
      n:
        type: number
        default: 3
      b:
        type: boolean
        default: false
      s:
        type: string
        default: dflt
      fail:
        type: boolean
        default: false
      os:
        type: string
        required: true
    outputs:
      x:
        value: ${{ jobs.j2.outputs.x }}
      y:
        value: ${{ jobs.j1.outputs.y }}
      typ:
        value: ${{ jobs.j1.outputs.typ }}
defaults:
  run:
    shell: bash
jobs:
  j1:
    runs-on: ${{ inputs.os }}
    outputs:
      y: ${{ steps.s.outputs.y }}
      typ: ${{ steps.s.outputs.typ }}
    steps:
      - id: s
        run: |
          echo "DIFF::j1=${{ inputs.n }}:${{ inputs.b }}:${{ inputs.s }}:${{ inputs.n == 3 }}:${{ inputs.b == false }}"
          echo "y=y-${{ inputs.s }}" >> "$GITHUB_OUTPUT"
          echo "typ=${{ inputs.n > 2 }}" >> "$GITHUB_OUTPUT"
          if [ "${{ inputs.fail }}" = true ]; then exit 1; fi
  j2:
    needs: j1
    if: always()
    runs-on: ${{ inputs.os }}
    outputs:
      x: ${{ steps.s.outputs.x }}
    steps:
      - id: s
        run: |
          echo "DIFF::j2=${{ needs.j1.result }}"
          echo "x=x-${{ needs.j1.result }}" >> "$GITHUB_OUTPUT"
  j3:
    needs: j1
    runs-on: ${{ inputs.os }}
    steps:
      - run: echo "DIFF::j3=ran"
'''

CALLED2 = r'''name: called2
on:
  workflow_call:
    inputs:
      os:
        type: string
        required: true
      fail:
        type: boolean
        default: false
    outputs:
      z:
        value: ${{ jobs.inner.outputs.x }}
jobs:
  inner:
    uses: ./.github/workflows/called.yml
    with:
      os: ${{ inputs.os }}
      fail: ${{ inputs.fail }}
      s: nested
  after:
    needs: inner
    if: always()
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: echo "DIFF::c2after=${{ needs.inner.result }}:${{ needs.inner.outputs.x }}:${{ needs.inner.outputs.y }}"
'''

CALLER = r'''name: caller-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  pre:
    runs-on: @OS@
    steps:
      - run: exit 1
  c1:
    uses: ./.github/workflows/called.yml
    with:
      os: @OS@
      b: true
      n: 7
  c2:
    uses: ./.github/workflows/called.yml
    with:
      os: @OS@
      fail: true
  c3:
    needs: pre
    if: always()
    uses: ./.github/workflows/called.yml
    with:
      os: @OS@
      s: ${{ needs.pre.result }}
  c4:
    needs: pre
    uses: ./.github/workflows/called.yml
    with:
      os: @OS@
  c5:
    uses: ./.github/workflows/called2.yml
    with:
      os: @OS@
      fail: true
  c6:
    strategy:
      max-parallel: 1
      matrix:
        s: [m1, m2]
    uses: ./.github/workflows/called.yml
    with:
      os: @OS@
      s: ${{ matrix.s }}
  r:
    needs: [c1, c2, c3, c4, c5, c6]
    if: always()
    runs-on: @OS@
    steps:
      - run: |
          echo "DIFF::c1=${{ needs.c1.result }}:${{ needs.c1.outputs.x }}:${{ needs.c1.outputs.y }}:${{ needs.c1.outputs.typ }}"
          echo "DIFF::c2=${{ needs.c2.result }}:${{ needs.c2.outputs.x }}:${{ needs.c2.outputs.y }}"
          echo "DIFF::c3=${{ needs.c3.result }}:${{ needs.c3.outputs.x }}:${{ needs.c3.outputs.y }}"
          echo "DIFF::c4=${{ needs.c4.result }}:[${{ needs.c4.outputs.x }}]"
          echo "DIFF::c5=${{ needs.c5.result }}:${{ needs.c5.outputs.z }}"
          echo "DIFF::c6=${{ needs.c6.result }}:${{ needs.c6.outputs.y }}"
  prep:
    runs-on: @OS@
    outputs:
      list: ${{ steps.s.outputs.list }}
    steps:
      - id: s
        run: echo 'list=["p","q"]' >> "$GITHUB_OUTPUT"
  cm:
    needs: prep
    strategy:
      max-parallel: 1
      matrix:
        v: ${{ fromJSON(needs.prep.outputs.list) }}
    uses: ./.github/workflows/called3.yml
    with:
      os: @OS@
      v: ${{ matrix.v }}
      idx: ${{ strategy.job-index }}
  rm:
    needs: cm
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::rm=${{ needs.cm.result }}:${{ needs.cm.outputs.k }}"
  r2:
    needs: c2
    runs-on: @OS@
    steps:
      - run: echo "DIFF::r2=ran"
  r3:
    needs: c2
    if: failure()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::r3=ran"
  r4:
    needs: c5
    if: ${{ !success() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::r4=ran"
'''

CALLED3 = r'''name: called3
on:
  workflow_call:
    inputs:
      os:
        type: string
        required: true
      v:
        type: string
        required: true
      idx:
        type: number
        required: true
    outputs:
      k:
        value: ${{ jobs.k.outputs.k }}
defaults:
  run:
    shell: bash
jobs:
  k:
    name: k-${{ matrix.z }}-${{ inputs.v }}
    runs-on: ${{ inputs.os }}
    strategy:
      fail-fast: false
      max-parallel: 1
      matrix:
        z: ${{ fromJSON('[1, 2]') }}
    outputs:
      k: ${{ steps.s.outputs.k }}
    steps:
      - id: s
        run: |
          echo "DIFF::k=${{ inputs.v }}:${{ inputs.idx }}:${{ matrix.z }}:${{ strategy.job-index }}:${{ strategy.job-total }}:${{ strategy.max-parallel }}:${{ strategy.fail-fast }}"
          echo "k=${{ inputs.v }}${{ matrix.z }}" >> "$GITHUB_OUTPUT"
          if [ "${{ inputs.v }}${{ matrix.z }}" = p2 ]; then exit 1; fi
  k2:
    needs: k
    if: failure()
    runs-on: ${{ inputs.os }}
    steps:
      - run: echo "DIFF::k2=${{ inputs.v }}:${{ needs.k.result }}"
'''

if __name__ == '__main__':
    pass  # write('se-graph', {'graph': GRAPH})
    pass  # write('se-mout', {'mout': MOUT})
    write('se-callb', {'caller': CALLER, 'called': CALLED, 'called2': CALLED2, 'called3': CALLED3})
    print('ok')
