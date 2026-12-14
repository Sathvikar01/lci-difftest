"""se-perm: permissions of reusable workflow calls (one caller file per case, ubuntu only)."""
import json, os

D = 'D:/Coding/lci-difftest/fixtures/se-perm2'
W = D + '/.github/workflows'
os.makedirs(W, exist_ok=True)
json.dump({'lci_args': ['--parallel', '1']}, open(D + '/difftest.json', 'w'))
open(D + '/README.md', 'w').write('call permissions fixture\n')


def callee(name, perm_job=None, perm_wf=None):
    s = f'name: {name}\non:\n  workflow_call:\n'
    if perm_wf:
        s += f'permissions:\n  {perm_wf}\n' if ':' in perm_wf else f'permissions: {perm_wf}\n'
    s += 'jobs:\n  inner:\n    runs-on: ubuntu-latest\n'
    if perm_job:
        s += f'    permissions:\n      {perm_job}\n' if ':' in perm_job else f'    permissions: {perm_job}\n'
    s += f'    steps:\n      - run: echo "DIFF::{name}=ran"\n'
    open(f'{W}/{name}.yml', 'w', newline='\n').write(s)


def caller(key, uses, perm_wf=None, perm_job=None):
    s = f'name: perm-{key}\non: push\n'
    if perm_wf:
        s += f'permissions:\n  {perm_wf}\n' if ':' in perm_wf else f'permissions: {perm_wf}\n'
    s += 'jobs:\n  call:\n'
    if perm_job:
        s += f'    permissions:\n      {perm_job}\n' if ':' in perm_job else f'    permissions: {perm_job}\n'
    s += f'    uses: ./.github/workflows/{uses}.yml\n'
    s += f'  after:\n    needs: call\n    if: always()\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::{key}=${{{{ needs.call.result }}}}"\n'
    open(f'{W}/{key}.yml', 'w', newline='\n').write(s)


callee('ce_cw', perm_job='contents: write')
callee('ce_iw', perm_job='issues: write')
callee('ce_cr', perm_job='contents: read')
callee('ce_ra', perm_job='read-all')
callee('ce_wa', perm_job='write-all')
callee('ce_idw', perm_job='id-token: write')
callee('ce_cupw', perm_job='contents: WRITE')
callee('ce_wfcw', perm_wf='contents: write')
callee('ce_none')
callee('ce_empty', perm_job='{}')
callee('ce_models', perm_job='models: read')
# middle: a workflow that calls ce_cw, with no permissions of its own
open(f'{W}/mid_plain.yml', 'w', newline='\n').write(
    'name: mid_plain\non:\n  workflow_call:\njobs:\n  in:\n    uses: ./.github/workflows/ce_cw.yml\n')
open(f'{W}/mid_grant.yml', 'w', newline='\n').write(
    'name: mid_grant\non:\n  workflow_call:\njobs:\n  in:\n    permissions:\n      contents: write\n'
    '    uses: ./.github/workflows/ce_cr.yml\n')

caller('p01_nocaller_cw', 'ce_cw')                                   # repo default read
caller('p02_nocaller_iw', 'ce_iw')
caller('p03_wfread_cw', 'ce_cw', perm_wf='contents: read')
caller('p04_readall_iw', 'ce_iw', perm_job='read-all')
caller('p05_writeall_idw', 'ce_idw', perm_job='write-all')
caller('p06_cr_ra', 'ce_ra', perm_job='contents: read')
caller('p07_cw_cr', 'ce_cr', perm_job='contents: write')
caller('p08_cr_cupw', 'ce_cupw', perm_job='contents: read')
caller('p09_cr_wfcw', 'ce_wfcw', perm_job='contents: read')
caller('p10_empty_none', 'ce_none', perm_job='{}')
caller('p11_empty_empty', 'ce_empty', perm_job='{}')
caller('p12_cr_mid_plain', 'mid_plain', perm_job='contents: read')
caller('p13_cr_mid_grant', 'mid_grant', perm_job='contents: read')
caller('p14_readall_models', 'ce_models', perm_wf='read-all')
caller('p15_cR_cr', 'ce_cr', perm_job='contents: Read')
caller('p16_nocaller_wa', 'ce_wa')
caller('p17_nocaller_idw', 'ce_idw')
print('ok')
