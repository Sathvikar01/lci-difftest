"""se-iso: actions/checkout inputs under lci run --isolate."""
import json, os, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from se_gen import write  # noqa: E402

ISO = r'''name: iso-@P@
on: push
defaults:
  run:
    shell: bash
jobs:
  clean:
    runs-on: @OS@
    strategy:
      fail-fast: false
      matrix:
        c: ['yes', 'no', 'False', 'TRUE', ' true ', '0']
    steps:
      - uses: actions/checkout@v4
      - run: |
          echo u > untracked.txt
          echo changed >> root.txt
      - uses: actions/checkout@v4
        with:
          clean: ${{ matrix.c }}
      - run: |
          echo "DIFF::clean.${{ strategy.job-index }}=$( [ -f untracked.txt ] && echo kept || echo gone ):$(git status --porcelain | wc -l | tr -d ' ')"
  persist:
    runs-on: @OS@
    strategy:
      fail-fast: false
      matrix:
        p: ['yes', 'True', 'false ', '']
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: ${{ matrix.p }}
      - run: |
          n=$(git config --local --get-regexp 'extraheader' | wc -l | tr -d ' ')
          echo "DIFF::persist.${{ strategy.job-index }}=$n"
  sparse:
    name: sparse-${{ strategy.job-index }}
    runs-on: @OS@
    strategy:
      fail-fast: false
      matrix:
        include:
          - s: "src\n\n  docs  \n"
            cone: 'true'
          - s: "src/*.txt\n!src/b.txt"
            cone: 'false'
          - s: "#comment\nsrc"
            cone: 'true'
          - s: "/src/"
            cone: 'true'
    steps:
      - uses: actions/checkout@v4
        with:
          sparse-checkout: ${{ matrix.s }}
          sparse-checkout-cone-mode: ${{ matrix.cone }}
      - run: |
          echo "DIFF::sparse.${{ strategy.job-index }}=$(find . -path ./.git -prune -o -type f -print | sed 's#^\./##' | sort | tr '\n' ',')"
          echo "DIFF::sparsecfg.${{ strategy.job-index }}=$(git config --get core.sparseCheckout):$(git config --get core.sparseCheckoutCone)"
  refs:
    runs-on: @OS@
    strategy:
      fail-fast: false
      matrix:
        r: ['refs/heads/fx/se-iso', 'fx/se-iso', 'SHA', 'heads/fx/se-iso', 'refs/remotes/origin/fx/se-iso']
    steps:
      - id: co
        uses: actions/checkout@v4
        with:
          ref: ${{ matrix.r == 'SHA' && github.sha || matrix.r }}
      - if: always()
        run: |
          echo "DIFF::ref.${{ strategy.job-index }}=${{ steps.co.outcome }}:${{ steps.co.outputs.ref }}:${{ steps.co.outputs.commit == github.sha }}:$(git rev-parse --abbrev-ref HEAD)"
  lfs:
    runs-on: @OS@
    strategy:
      fail-fast: false
      matrix:
        l: ['yes', 'False']
    steps:
      - uses: actions/checkout@v4
        with:
          lfs: ${{ matrix.l }}
          set-safe-directory: 'no'
          show-progress: 'maybe'
      - run: echo "DIFF::lfs.${{ strategy.job-index }}=$(git config --local --get-regexp '^filter\.lfs' | wc -l | tr -d ' '):$(cat root.txt)"
'''

write('se-iso', {'iso': ISO}, extra={
    'root.txt': 'root\n',
    'src/a.txt': 'a\n',
    'src/b.txt': 'b\n',
    'src/deep/c.txt': 'c\n',
    'docs/d.txt': 'd\n',
    'other/e.txt': 'e\n',
})
p = 'D:/Coding/lci-difftest/fixtures/se-iso/difftest.json'
json.dump({'lci_args': ['--parallel', '1', '--isolate']}, open(p, 'w'))
print('ok')
