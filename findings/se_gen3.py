"""se-callc: status functions inside called workflows under a failed caller need; run-time caller matrix."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from se_gen import write  # noqa: E402

CALLER = r'''name: callc-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  a:
    runs-on: @OS@
    steps:
      - run: exit 1
  k:
    needs: a
    if: always()
    uses: ./.github/workflows/statf.yml
    with:
      os: @OS@
      v: k
  kk:
    needs: a
    if: always()
    uses: ./.github/workflows/statf2.yml
    with:
      os: @OS@
  d:
    needs: kk
    if: failure()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::d=ran:${{ needs.kk.result }}"
  e:
    needs: kk
    runs-on: @OS@
    steps:
      - run: echo "DIFF::e=ran"
  f:
    needs: k
    if: ${{ !success() }}
    runs-on: @OS@
    steps:
      - run: echo "DIFF::f=ran:${{ needs.k.result }}:${{ needs.k.outputs.o }}"
  prep:
    runs-on: @OS@
    outputs:
      list: ${{ steps.s.outputs.list }}
    steps:
      - id: s
        run: echo 'list=["p","q","r"]' >> "$GITHUB_OUTPUT"
  cm:
    needs: prep
    strategy:
      max-parallel: 1
      fail-fast: false
      matrix:
        v: ${{ fromJSON(needs.prep.outputs.list) }}
    uses: ./.github/workflows/statf.yml
    with:
      os: @OS@
      v: ${{ matrix.v }}
      idx: ${{ strategy.job-index }}
  rm:
    needs: cm
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::rm=${{ needs.cm.result }}:${{ needs.cm.outputs.o }}"
'''

STATF = r'''name: statf
on:
  workflow_call:
    inputs:
      os:
        type: string
        required: true
      v:
        type: string
        default: none
      idx:
        type: number
        default: -1
    outputs:
      o:
        value: ${{ jobs.s3.outputs.o }}
defaults:
  run:
    shell: bash
jobs:
  s1:
    if: failure()
    runs-on: ${{ inputs.os }}
    steps:
      - run: echo "DIFF::s1=ran:${{ inputs.v }}"
  s2:
    if: ${{ !success() }}
    runs-on: ${{ inputs.os }}
    steps:
      - run: echo "DIFF::s2=ran:${{ inputs.v }}"
  s3:
    runs-on: ${{ inputs.os }}
    outputs:
      o: ${{ steps.s.outputs.o }}
    steps:
      - id: s
        run: |
          echo "DIFF::s3=ran:${{ inputs.v }}:${{ inputs.idx }}:${{ strategy.job-index }}:${{ strategy.job-total }}:${{ toJSON(matrix) }}"
          echo "o=o-${{ inputs.v }}-${{ inputs.idx }}" >> "$GITHUB_OUTPUT"
          if [ "${{ inputs.v }}" = q ]; then exit 1; fi
  s4:
    needs: s3
    if: failure()
    runs-on: ${{ inputs.os }}
    steps:
      - run: echo "DIFF::s4=ran:${{ inputs.v }}"
  s5:
    needs: s3
    if: ${{ !cancelled() }}
    runs-on: ${{ inputs.os }}
    steps:
      - run: echo "DIFF::s5=ran:${{ inputs.v }}:${{ needs.s3.result }}"
  s6:
    if: ${{ !failure() }}
    runs-on: ${{ inputs.os }}
    steps:
      - run: echo "DIFF::s6=ran:${{ inputs.v }}"
'''

STATF2 = r'''name: statf2
on:
  workflow_call:
    inputs:
      os:
        type: string
        required: true
jobs:
  in:
    uses: ./.github/workflows/statf.yml
    with:
      os: ${{ inputs.os }}
      v: kk
  t:
    needs: in
    if: failure()
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: echo "DIFF::t=ran:${{ needs.in.result }}"
  t2:
    if: failure()
    runs-on: ${{ inputs.os }}
    steps:
      - shell: bash
        run: echo "DIFF::t2=ran"
'''

write('se-callc', {'callc': CALLER, 'statf': STATF, 'statf2': STATF2})
print('ok')
