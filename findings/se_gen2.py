"""se-rts: run-time strategy/job keys from needs outputs."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from se_gen import write  # noqa: E402

RTS = r'''name: rts-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  gen:
    runs-on: @OS@
    outputs:
      exall: ${{ steps.s.outputs.exall }}
      ff: ${{ steps.s.outputs.ff }}
      coe: ${{ steps.s.outputs.coe }}
      mp: ${{ steps.s.outputs.mp }}
      mp0: ${{ steps.s.outputs.mp0 }}
      tmo: ${{ steps.s.outputs.tmo }}
      os: ${{ steps.s.outputs.os }}
      incl: ${{ steps.s.outputs.incl }}
      nested: ${{ steps.s.outputs.nested }}
    steps:
      - id: s
        run: |
          echo 'exall={"x":[1,2],"exclude":[{"x":1},{"x":2}]}' >> "$GITHUB_OUTPUT"
          echo 'ff=false' >> "$GITHUB_OUTPUT"
          echo 'coe=true' >> "$GITHUB_OUTPUT"
          echo 'mp=1' >> "$GITHUB_OUTPUT"
          echo 'mp0=0' >> "$GITHUB_OUTPUT"
          echo 'tmo=2' >> "$GITHUB_OUTPUT"
          echo 'os=@OS@' >> "$GITHUB_OUTPUT"
          echo 'incl=[{"a":"p","b":{"c":1}},{"a":"q","b":[1,2]}]' >> "$GITHUB_OUTPUT"
          echo 'nested={"x":[[1,2],[3]],"y":[{"k":"v"}]}' >> "$GITHUB_OUTPUT"
  exall:
    needs: gen
    runs-on: @OS@
    strategy:
      matrix: ${{ fromJSON(needs.gen.outputs.exall) }}
    steps:
      - run: echo "DIFF::exall=ran:[${{ matrix.x }}]:${{ toJSON(matrix) == '{}' }}:${{ strategy.job-total }}"
  ffstr:
    needs: gen
    runs-on: @OS@
    strategy:
      fail-fast: ${{ needs.gen.outputs.ff }}
      max-parallel: 1
      matrix:
        x: [1, 2]
    steps:
      - run: |
          echo "DIFF::ffstr.${{ matrix.x }}=ran:${{ strategy.fail-fast }}"
          if [ "${{ matrix.x }}" = 1 ]; then exit 1; fi
  coestr:
    needs: gen
    runs-on: @OS@
    continue-on-error: ${{ needs.gen.outputs.coe }}
    steps:
      - run: |
          echo "DIFF::coestr=ran"
          exit 1
  aftercoe:
    needs: coestr
    runs-on: @OS@
    steps:
      - run: echo "DIFF::aftercoe=ran:${{ needs.coestr.result }}"
  mpstr:
    needs: gen
    runs-on: @OS@
    strategy:
      max-parallel: ${{ needs.gen.outputs.mp }}
      matrix:
        x: [1, 2]
    steps:
      - run: echo "DIFF::mpstr.${{ matrix.x }}=ran:${{ strategy.max-parallel }}"
  mpzero:
    needs: gen
    runs-on: @OS@
    strategy:
      max-parallel: ${{ fromJSON(needs.gen.outputs.mp0) }}
      matrix:
        x: [1, 2]
    steps:
      - run: echo "DIFF::mpzero.${{ matrix.x }}=ran:${{ strategy.max-parallel }}"
  tmostr:
    needs: gen
    runs-on: @OS@
    timeout-minutes: ${{ needs.gen.outputs.tmo }}
    steps:
      - run: echo "DIFF::tmostr=ran"
  oslist:
    needs: gen
    runs-on: ${{ needs.gen.outputs.os }}
    strategy:
      matrix:
        include: ${{ fromJSON(needs.gen.outputs.incl) }}
    name: ol-${{ matrix.a }}-${{ matrix.b }}
    steps:
      - run: echo "DIFF::ol.${{ matrix.a }}=${{ toJSON(matrix.b) == '' }}:${{ strategy.job-total }}:${{ matrix.b.c }}:${{ matrix.b[1] }}"
  nest:
    needs: gen
    runs-on: @OS@
    strategy:
      matrix: ${{ fromJSON(needs.gen.outputs.nested) }}
    steps:
      - run: echo "DIFF::nest.${{ strategy.job-index }}=${{ join(matrix.x, '+') }}:${{ matrix.y.k }}"
  report:
    needs: [exall, ffstr, coestr, mpstr, mpzero, tmostr, oslist, nest]
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::report=${{ needs.exall.result }}:${{ needs.ffstr.result }}:${{ needs.coestr.result }}:${{ needs.mpstr.result }}:${{ needs.mpzero.result }}:${{ needs.tmostr.result }}:${{ needs.oslist.result }}:${{ needs.nest.result }}"
'''

write('se-rts', {'rts': RTS})
print('ok')
