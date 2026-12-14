"""se-conc: job concurrency values from expressions (neighbours of #524/#291). One workflow file per case."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from se_gen import write  # noqa: E402

LONG = 'a' * 110
CASES = {
    'c01': "    needs: gen\n    concurrency:\n      group: ${{ needs.gen.outputs.sp }}\n",
    'c02': "    strategy:\n      matrix:\n        x: [1]\n    concurrency:\n      group: ${{ matrix.none }}\n",
    'c03': "    needs: gen\n    concurrency: ${{ needs.gen.outputs.blank }}\n",
    'c04': "    needs: gen\n    concurrency:\n      group: g04-@P@\n      cancel-in-progress: ${{ needs.gen.outputs.t }}\n",
    'c05': "    concurrency:\n      group: g05-@P@\n      cancel-in-progress: ${{ 1 }}\n",
    'c06': "    concurrency:\n      group: ${{ fromJSON('{\"a\":1}') }}\n",
    'c07': "    concurrency:\n      group: ${{ format('{0}{0}{0}{0}', 'LONG') }}\n".replace('LONG', LONG),
    'c08': "    concurrency:\n      group: ${{ format('{0}{0}{0}', 'LONG') }}\n".replace('LONG', LONG),
    'c09': "    concurrency:\n      group: ${{ 3 }}\n",
    'c10': "    concurrency:\n      group: ${{ null }}\n",
    'c11': "    needs: gen\n    concurrency: ${{ needs.gen.outputs.sp }}\n",
    'c12': "    concurrency:\n      group: g12-@P@\n      cancel-in-progress: ${{ 'false' }}\n",
    'c13': "    needs: gen\n    concurrency:\n      group: ${{ needs.gen.outputs.long }}\n",
    'c14': "    needs: gen\n    concurrency:\n      group: g14-@P@\n      cancel-in-progress: ${{ needs.gen.outputs.blank }}\n",
}

HEAD = r'''name: NAME-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  gen:
    runs-on: @OS@
    outputs:
      blank: ${{ steps.s.outputs.blank }}
      sp: ${{ steps.s.outputs.sp }}
      t: ${{ steps.s.outputs.t }}
      long: ${{ steps.s.outputs.long }}
    steps:
      - id: s
        run: |
          echo "blank=" >> "$GITHUB_OUTPUT"
          echo "sp=   " >> "$GITHUB_OUTPUT"
          echo "t=true" >> "$GITHUB_OUTPUT"
          echo "long=$(printf 'b%.0s' $(seq 1 401))" >> "$GITHUB_OUTPUT"
  c:
    runs-on: @OS@
BODY    steps:
      - run: echo "DIFF::NAME=ran"
  report:
    needs: c
    if: always()
    runs-on: @OS@
    steps:
      - run: echo "DIFF::NAME.r=${{ needs.c.result }}"
'''

write('se-conc', {k: HEAD.replace('NAME', k).replace('BODY', v) for k, v in CASES.items()})
print('ok')
