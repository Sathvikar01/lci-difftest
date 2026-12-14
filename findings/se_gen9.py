"""se-sec: secrets of reusable workflow calls without real secrets (one caller file per case, ubuntu only)."""
import json, os

D = 'D:/Coding/lci-difftest/fixtures/se-sec'
W = D + '/.github/workflows'
os.makedirs(W, exist_ok=True)
json.dump({'lci_args': ['--parallel', '1']}, open(D + '/difftest.json', 'w'))
open(D + '/README.md', 'w').write('call secrets fixture\n')


def wr(name, text):
    open(f'{W}/{name}.yml', 'w', newline='\n').write(text)


wr('sc_req', '''name: sc_req
on:
  workflow_call:
    secrets:
      REQ:
        required: true
      OPT:
        required: false
jobs:
  inner:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::inner=${{ secrets.REQ == '' }}:${{ secrets.OPT == '' }}:${{ secrets.req == secrets.REQ }}"
''')
wr('sc_opt', '''name: sc_opt
on:
  workflow_call:
    secrets:
      OPT:
        required: false
jobs:
  inner:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::inner=${{ secrets.OPT == '' }}:${{ secrets.UNDECL == '' }}"
''')
wr('sc_mid', '''name: sc_mid
on:
  workflow_call:
jobs:
  in:
    uses: ./.github/workflows/sc_req.yml
    secrets: inherit
''')
wr('sc_mid_map', '''name: sc_mid_map
on:
  workflow_call:
    secrets:
      REQ:
        required: false
jobs:
  in:
    uses: ./.github/workflows/sc_req.yml
    secrets:
      REQ: ${{ secrets.REQ }}
''')


def caller(key, uses, sec):
    wr(key, f'''name: sec-{key}
on: push
jobs:
  call:
    uses: ./.github/workflows/{uses}.yml
{sec}  after:
    needs: call
    if: always()
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::{key}=${{{{ needs.call.result }}}}"
''')


caller('s01_inherit_req', 'sc_req', '    secrets: inherit\n')
caller('s02_nested_inherit', 'sc_mid', '    secrets: inherit\n')
caller('s03_map_empty', 'sc_req', '    secrets:\n      REQ: ${{ secrets.NOPE }}\n')
caller('s04_map_literal', 'sc_req', '    secrets:\n      REQ: literal-value\n')
caller('s05_opt_absent', 'sc_opt', '')
caller('s06_opt_inherit', 'sc_opt', '    secrets: inherit\n')
caller('s07_mid_map_none', 'sc_mid_map', '')
caller('s08_map_lower', 'sc_req', '    secrets:\n      req: ${{ secrets.NOPE }}\n')
caller('s09_map_blank_expr', 'sc_req', "    secrets:\n      REQ: ${{ '' }}\n")
caller('s10_map_github_token', 'sc_req', '    secrets:\n      REQ: ${{ github.token }}\n')
print('ok')
