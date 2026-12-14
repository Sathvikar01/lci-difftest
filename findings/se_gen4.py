"""se-dyn: run-time include-only matrices (one case per workflow file)."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from se_gen import write  # noqa: E402


def wf(name, mat, extra=''):
    return r'''name: NAME-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  gen:
    runs-on: @OS@
    outputs:
      mat: ${{ steps.s.outputs.mat }}
    steps:
      - id: s
        run: echo 'mat=MAT' >> "$GITHUB_OUTPUT"
  dm:
    needs: gen
    runs-on: @OS@
    name: dm-${{ matrix.k }}-${{ matrix.n }}
    strategy:
      matrix: ${{ fromJSON(needs.gen.outputs.mat) }}
    steps:
      - run: echo "DIFF::dm.${{ matrix.k }}=${{ matrix.n }}:${{ strategy.job-total }}:${{ strategy.job-index }}:${{ toJSON(matrix) }}"
  report:
    needs: dm
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::report=${{ needs.dm.result }}"
'''.replace('NAME', name).replace('MAT', mat)


write('se-dyn', {
    'dyn1': wf('dyn1', '{"include":[{"k":"a","n":1},{"k":"b","n":2},{"k":"c","n":3}]}'),
    'dyn2': wf('dyn2', '{"include":[{"k":"a","n":1},{"k":"b","n":2}],"exclude":[{"n":2}]}'),
    'dyn3': wf('dyn3', '{"k":["a","b"],"include":[{"k":"a","n":5},{"k":"z","n":9}],"exclude":[{"k":"b"}]}'),
    'dyn4': wf('dyn4', '{"include":[{"k":"a","n":1},{"k":"a","n":1}]}'),
    'dyn5': wf('dyn5', '{"k":[],"include":[{"k":"x","n":1}]}'),
})
print('ok')
