"""RQ: write fixtures/rq-perm (one case per file; callees start with '_')."""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
name = sys.argv[1] if len(sys.argv) > 1 else 'rq-perm'
FX = os.path.join(ROOT, 'fixtures', name)
WF = os.path.join(FX, '.github', 'workflows')


def oidc(key):
    return f'''      - name: oidc
        shell: bash
        run: |
          if [ -n "${{ACTIONS_ID_TOKEN_REQUEST_URL:-}}" ]; then u=set; else u=unset; fi
          if [ -n "${{ACTIONS_ID_TOKEN_REQUEST_TOKEN:-}}" ]; then t=set; else t=unset; fi
          echo "DIFF::{key}_${{{{ runner.os }}}}=$u/$t"
          echo "lengths url=${{#ACTIONS_ID_TOKEN_REQUEST_URL}} token=${{#ACTIONS_ID_TOKEN_REQUEST_TOKEN}}"
'''


MX = '''    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
'''


def job(jid, key, perms='', extra=''):
    return f'''  {jid}:
{perms}{extra}{MX}    steps:
{oidc(key)}'''


def plain(key):
    return f'''  plain:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::{key}=plain"
'''


files = {}

# ---- callees ----
files['_c_none.yml'] = 'name: c_none\non:\n  workflow_call:\njobs:\n' + job('inner', '${{ github.workflow }}_none_inner')
files['_c_idw.yml'] = ('name: c_idw\non:\n  workflow_call:\njobs:\n'
                      + job('inner', '${{ github.workflow }}_idw_inner', '    permissions:\n      id-token: write\n      contents: read\n'))
files['_c_wfidw.yml'] = ('name: c_wfidw\non:\n  workflow_call:\npermissions:\n  id-token: write\n  contents: read\njobs:\n'
                        + job('inner', '${{ github.workflow }}_wfidw_inner'))
files['_c_lower.yml'] = ('name: c_lower\non:\n  workflow_call:\njobs:\n'
                        + job('inner', '${{ github.workflow }}_lower_inner', '    permissions:\n      contents: read\n'))
# workflow-level asks more than the grant, every job lowers
files['_c_wfwa_lower.yml'] = ('name: c_wfwa_lower\non:\n  workflow_call:\npermissions: write-all\njobs:\n'
                             '  inner:\n    runs-on: ubuntu-latest\n    permissions:\n      contents: read\n'
                             '    steps:\n      - run: echo "DIFF::c_wfwa_lower=ran"\n')
files['_c_wfcw_jobempty.yml'] = ('name: c_wfcw_jobempty\non:\n  workflow_call:\npermissions:\n  contents: write\njobs:\n'
                                '  inner:\n    runs-on: ubuntu-latest\n    permissions: {}\n'
                                '    steps:\n      - run: echo "DIFF::c_wfcw_jobempty=ran"\n')
files['_c_drivesw.yml'] = ('name: c_drivesw\non:\n  workflow_call:\njobs:\n'
                          '  inner:\n    runs-on: ubuntu-latest\n    permissions:\n      drives: write\n'
                          '    steps:\n      - run: echo "DIFF::c_drivesw=ran"\n')
files['_c_cw.yml'] = ('name: c_cw\non:\n  workflow_call:\njobs:\n'
                     '  inner:\n    runs-on: ubuntu-latest\n    permissions:\n      contents: write\n'
                     '    steps:\n      - run: echo "DIFF::c_cw=ran"\n')
files['_c_jobnull.yml'] = ('name: c_jobnull\non:\n  workflow_call:\njobs:\n'
                          '  inner:\n    runs-on: ubuntu-latest\n    permissions:\n'
                          '    steps:\n      - run: echo "DIFF::c_jobnull=ran"\n')

# ---- OIDC cases (run mode) ----
files['o01-jobexpr.yml'] = ('name: o01\non: push\njobs:\n'
                           + job('j', 'o01_j', "    permissions:\n      id-token: ${{ 'write' }}\n"))
files['o02-allexpr.yml'] = ('name: o02\non: push\njobs:\n'
                           + job('j', 'o02_j', "    permissions: ${{ 'write-all' }}\n"))
files['o03-callgrant.yml'] = ('name: o03\non: push\njobs:\n  call:\n    permissions:\n      id-token: write\n'
                             '      contents: read\n    uses: ./.github/workflows/_c_none.yml\n')
files['o04-callwfgrant.yml'] = ('name: o04\non: push\npermissions:\n  id-token: write\n  contents: read\njobs:\n'
                               '  call:\n    uses: ./.github/workflows/_c_none.yml\n')
files['o05-calleeidw.yml'] = ('name: o05\non: push\njobs:\n  call:\n    permissions: write-all\n'
                             '    uses: ./.github/workflows/_c_idw.yml\n')
files['o06-calleewfidw.yml'] = ('name: o06\non: push\njobs:\n  call:\n    permissions: write-all\n'
                               '    uses: ./.github/workflows/_c_wfidw.yml\n')
files['o07-calleelower.yml'] = ('name: o07\non: push\njobs:\n  call:\n    permissions: write-all\n'
                               '    uses: ./.github/workflows/_c_lower.yml\n')
files['o08-jobempty.yml'] = ('name: o08\non: push\npermissions: write-all\njobs:\n'
                            + job('j', 'o08_j', '    permissions: {}\n'))
files['o09-anchor.yml'] = ('name: o09\non: push\njobs:\n'
                          + job('a', 'o09_a', '    permissions: &p\n      id-token: write\n      contents: read\n')
                          + job('b', 'o09_b', '    permissions: *p\n'))
files['o10-levelalias.yml'] = ('name: o10\non: push\nenv:\n  LV: &lv write\njobs:\n'
                              + job('j', 'o10_j', '    permissions:\n      id-token: *lv\n'))
files['o11-control.yml'] = ('name: o11\non: push\njobs:\n'
                           + job('j', 'o11_j', '    permissions:\n      id-token: write\n')
                           + job('n', 'o11_n'))
files['o12-wawf.yml'] = ('name: o12\non: push\npermissions: write-all\njobs:\n' + job('j', 'o12_j'))

# ---- validation cases (plan mode) ----
files['g01-wfwa-joblower.yml'] = ('name: g01\non: push\njobs:\n  call:\n    permissions:\n      contents: read\n'
                                 '    uses: ./.github/workflows/_c_wfwa_lower.yml\n' + plain('g01'))
files['g02-wfcw-jobempty.yml'] = ('name: g02\non: push\njobs:\n  call:\n    permissions:\n      contents: read\n'
                                 '    uses: ./.github/workflows/_c_wfcw_jobempty.yml\n' + plain('g02'))
files['g03-grantnew.yml'] = ('name: g03\non: push\njobs:\n  call:\n    permissions:\n      drives: write\n'
                            '      contents: read\n    uses: ./.github/workflows/_c_drivesw.yml\n' + plain('g03'))
files['g04-nograntnew.yml'] = ('name: g04\non: push\njobs:\n  call:\n    permissions:\n      contents: read\n'
                              '    uses: ./.github/workflows/_c_drivesw.yml\n' + plain('g04'))
files['g05-calljobnull.yml'] = ('name: g05\non: push\npermissions:\n  contents: read\njobs:\n  call:\n    permissions:\n'
                               '    uses: ./.github/workflows/_c_cw.yml\n' + plain('g05'))
files['g06-calleejobnull.yml'] = ('name: g06\non: push\njobs:\n  call:\n    permissions:\n      contents: read\n'
                                 '    uses: ./.github/workflows/_c_jobnull.yml\n' + plain('g06'))
files['g07-dupkey.yml'] = ('name: g07\non: push\npermissions:\n  contents: read\n  contents: write\njobs:\n' + plain('g07'))
files['g08-anchornew.yml'] = ('name: g08\non: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n'
                             '        include:\n          - p: &p\n              drives: write\n'
                             '    permissions: *p\n    steps:\n      - run: echo "DIFF::g08=ran"\n')
files['g09-ctxexpr.yml'] = ('name: g09\non: push\npermissions:\n  contents: ${{ github.ref_name }}\njobs:\n' + plain('g09'))
files['g10-ctxexprall.yml'] = ("name: g10\non: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n"
                              "    permissions: ${{ github.event_name == 'push' && 'read-all' || 'write-all' }}\n"
                              '    steps:\n      - run: echo "DIFF::g10=ran"\n')
files['g11-blockscalar.yml'] = ('name: g11\non: push\npermissions:\n  contents: |\n    read\njobs:\n' + plain('g11'))
files['g12-folded.yml'] = ('name: g12\non: push\npermissions:\n  contents: >-\n    read\njobs:\n' + plain('g12'))
files['g13-remote.yml'] = ('name: g13\non: push\njobs:\n  call:\n    permissions:\n      contents: read\n'
                          '    uses: sankalphs/lci-difftest/.github/workflows/_c_cw.yml@fx/' + name + '\n' + plain('g13'))
files['g14-envctx.yml'] = ('name: g14\non: push\nenv:\n  P: read\njobs:\n  j:\n    runs-on: ubuntu-latest\n'
                          '    permissions:\n      contents: ${{ env.P }}\n    steps:\n      - run: echo "DIFF::g14=ran"\n')
files['g15-calleewfidw-jobnone.yml'] = ('name: g15\non: push\njobs:\n  call:\n    permissions:\n      contents: read\n'
                                       '    uses: ./.github/workflows/_c_wfidw.yml\n' + plain('g15'))

if os.path.isdir(FX):
    shutil.rmtree(FX)
os.makedirs(WF)
for f, t in files.items():
    open(os.path.join(WF, f), 'w', newline='\n').write(t)
open(os.path.join(FX, '.lci.yml'), 'w', newline='\n').write('remote_actions: true\n')
open(os.path.join(FX, 'README.md'), 'w', newline='\n').write('RQ permissions fixture.\n')
open(os.path.join(FX, 'difftest.json'), 'w', newline='\n').write('{"lci_args": ["--parallel", "1"]}\n')
print(len(files), 'files')
