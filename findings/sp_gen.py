"""SP: generate fixtures/sp-perm (permission scopes and call grants, one case per file)."""
import os, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.join(ROOT, 'fixtures', 'sp-perm')
WD = os.path.join(FX, '.github', 'workflows')

CLASSIC = ['actions', 'checks', 'contents', 'deployments', 'discussions', 'issues', 'packages', 'pages',
           'pull-requests', 'repository-projects', 'security-events', 'statuses']


def ymap(d, ind):
    return ''.join(f'\n{" " * ind}{k}: {v}' for k, v in d.items())


def callee(name, wf_perm=None, job_perm=None):
    s = f'name: {name}\non:\n  workflow_call:\n'
    if wf_perm is not None:
        s += f'permissions:{wf_perm}\n'
    s += 'jobs:\n  inner:\n    runs-on: ubuntu-latest\n'
    if job_perm is not None:
        s += f'    permissions:{job_perm}\n'
    s += f'    steps:\n      - run: echo "DIFF::{name}=ran"\n'
    return s


def caller(name, uses, wf_perm=None, job_perm=None):
    s = f'name: {name}\non: push\n'
    if wf_perm is not None:
        s += f'permissions:{wf_perm}\n'
    s += 'jobs:\n  call:\n'
    if job_perm is not None:
        s += f'    permissions:{job_perm}\n'
    s += f'    uses: ./.github/workflows/{uses}\n'
    s += f'  plain:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "DIFF::{name}=plain"\n'
    return s


def plain(name, wf_perm=None, job_perm=None):
    s = f'name: {name}\non: push\n'
    if wf_perm is not None:
        s += f'permissions:{wf_perm}\n'
    s += 'jobs:\n  j:\n    runs-on: ubuntu-latest\n'
    if job_perm is not None:
        s += f'    permissions:{job_perm}\n'
    s += f'    steps:\n      - run: echo "DIFF::{name}=ran"\n'
    return s


files = {}
# called workflows
files['_c_cw.yml'] = callee('c_cw', job_perm=ymap({'contents': 'write'}, 6))
files['_c_cwexpr.yml'] = callee('c_cwexpr', job_perm=ymap({'contents': "${{ 'write' }}"}, 6))
files['_c_wa.yml'] = callee('c_wa', job_perm=' write-all')
files['_c_ra.yml'] = callee('c_ra', job_perm=' read-all')
files['_c_cpw.yml'] = callee('c_cpw', job_perm=ymap({'copilot-requests': 'write'}, 6))
files['_c_wfexpr.yml'] = callee('c_wfexpr', wf_perm=" ${{ 'write-all' }}")
files['_c_jexpr.yml'] = callee('c_jexpr', job_perm=" ${{ 'write-all' }}")
files['_c_vaw.yml'] = callee('c_vaw', job_perm=ymap({'vulnerability-alerts': 'read'}, 6))
files['_c_mr.yml'] = callee('c_mr', job_perm=ymap({'models': 'read'}, 6))

# calls
files['k01-grantexpr.yml'] = caller('k01', '_c_cw.yml', job_perm=ymap({'contents': "${{ 'write' }}"}, 6))
files['k02-wantexpr.yml'] = caller('k02', '_c_cwexpr.yml', job_perm=ymap({'contents': 'read'}, 6))
files['k03-wantexpr-wa.yml'] = caller('k03', '_c_cwexpr.yml', job_perm=' write-all')
files['k04-wfexprra.yml'] = caller('k04', '_c_cw.yml', wf_perm=" ${{ 'read-all' }}")
files['k05-jobexprwa.yml'] = caller('k05', '_c_cw.yml', wf_perm=ymap({'contents': 'read'}, 2), job_perm=" ${{ 'write-all' }}")
files['k06-classicw-wa.yml'] = caller('k06', '_c_wa.yml', job_perm=ymap({**{k: 'write' for k in CLASSIC}, 'id-token': 'write'}, 6))
files['k07-classicr-ra.yml'] = caller('k07', '_c_ra.yml', job_perm=ymap({k: 'read' for k in CLASSIC}, 6))
files['k08-ra-cpw.yml'] = caller('k08', '_c_cpw.yml', job_perm=' read-all')
files['k09-cw-wfexpr.yml'] = caller('k09', '_c_wfexpr.yml', job_perm=ymap({'contents': 'write'}, 6))
files['k10-cw-jexpr.yml'] = caller('k10', '_c_jexpr.yml', job_perm=ymap({'contents': 'write'}, 6))
files['k11-wa-vaw.yml'] = caller('k11', '_c_vaw.yml', job_perm=' write-all')
files['k12-ra-vaw.yml'] = caller('k12', '_c_vaw.yml', job_perm=' read-all')
files['k13-wa-mr.yml'] = caller('k13', '_c_mr.yml', job_perm=' write-all')
files['k14-cr-mr.yml'] = caller('k14', '_c_mr.yml', job_perm=ymap({'contents': 'read'}, 6))
files['k15-grantexprread.yml'] = caller('k15', '_c_cwexpr.yml', job_perm=ymap({'contents': "${{ 'read' }}"}, 6))

# scopes and levels (workflow level)
for i, (k, v) in enumerate([('vulnerability-alerts', 'read'), ('vulnerability-alerts', 'write'),
                            ('copilot-requests', 'write'), ('copilot-requests', 'read'),
                            ('code-quality', 'read'), ('code-quality', 'write'),
                            ('artifact-metadata', 'write'), ('attestations', 'write'),
                            ('models', 'read'), ('drives', 'write'), ('merge-queues', 'write'),
                            ('administration', 'read'), ('secrets', 'read'), ('environments', 'read'),
                            ('codespaces', 'read'), ('copilot', 'read'), ('id-token', 'none')], start=1):
    files[f's{i:02d}-{k}-{v}.yml'] = plain(f's{i:02d}', wf_perm=ymap({k: v}, 2))
# job level forms
files['j01-jobexprwa.yml'] = plain('j01', job_perm=" ${{ 'write-all' }}")
files['j02-jobexprbad.yml'] = plain('j02', job_perm=" ${{ 'bogus-all' }}")
files['j03-wfexprbad.yml'] = plain('j03', wf_perm=" ${{ 'read' }}")
files['j04-jobexprcase.yml'] = plain('j04', job_perm=" ${{ 'Write-All' }}")

if os.path.isdir(FX):
    shutil.rmtree(FX)
os.makedirs(WD)
for f, s in files.items():
    with open(os.path.join(WD, f), 'w', newline='\n') as fh:
        fh.write(s)
print(len(files), 'files')
