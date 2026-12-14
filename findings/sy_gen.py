"""Generate SY fixtures (event selection and event context).
Usage: python findings/sy_gen.py <fixture> (from D:\\Coding\\lci-difftest)."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# key -> expression; printed as DIFF::<key>=<value> by a bash step.
CTX = [
    ('EV', 'github.event_name'), ('REF', 'github.ref'), ('REFN', 'github.ref_name'), ('REFT', 'github.ref_type'),
    ('REFP', 'github.ref_protected'), ('BASE', 'github.base_ref'), ('HEAD', 'github.head_ref'),
    ('SHA_AFTER', 'github.sha == github.event.after'), ('SHA_HC', 'github.sha == github.event.head_commit.id'),
    ('E_REF', 'github.event.ref'), ('E_REFT', 'toJSON(github.event.ref_type)'),
    ('E_MB', 'toJSON(github.event.master_branch)'), ('E_DESC', 'toJSON(github.event.description)'),
    ('E_PT', 'toJSON(github.event.pusher_type)'), ('E_ACTION', 'toJSON(github.event.action)'),
    ('E_BEFORE', "toJSON(github.event.before)"), ('E_AFTER_SHA', 'github.event.after == github.sha'),
    ('E_CREATED', 'toJSON(github.event.created)'), ('E_DELETED', 'toJSON(github.event.deleted)'),
    ('E_FORCED', 'toJSON(github.event.forced)'), ('E_BASEREF', 'toJSON(github.event.base_ref)'),
    ('E_CMP', 'github.event.compare'), ('E_CIDS', "join(github.event.commits.*.id, ',')"),
    ('E_CMSG', "join(github.event.commits.*.message, '|')"), ('E_CDIST', "join(github.event.commits.*.distinct, ',')"),
    ('E_HCMSG', 'github.event.head_commit.message'), ('E_HCAN', 'github.event.head_commit.author.name'),
    ('E_HCAE_SET', "github.event.head_commit.author.email != ''"),
    ('E_HCAU', 'toJSON(github.event.head_commit.author.username)'),
    ('E_HCCN', 'github.event.head_commit.committer.name'), ('E_HCDIST', 'toJSON(github.event.head_commit.distinct)'),
    ('E_HCURL', "contains(github.event.head_commit.url, '/commit/')"),
    ('E_HCTREE_SET', "github.event.head_commit.tree_id != ''"),
    ('PUSHER_ACTOR', 'github.event.pusher.name == github.actor'),
    ('PUSHER_EMAIL_SET', "github.event.pusher.email != null && github.event.pusher.email != ''"),
    ('SENDER_ACTOR', 'github.event.sender.login == github.actor'), ('SENDER_TYPE', 'toJSON(github.event.sender.type)'),
    ('E_INPUTS', 'toJSON(github.event.inputs)'), ('INPUTS', 'toJSON(inputs)'), ('E_WF', 'toJSON(github.event.workflow)'),
    ('E_REPO_FULL', 'github.event.repository.full_name'), ('E_REPO_DEF', 'toJSON(github.event.repository.default_branch)'),
    ('E_REPO_MB', 'toJSON(github.event.repository.master_branch)'),
    ('TRIG_ACTOR', 'github.triggering_actor == github.actor'), ('WF_REF', 'github.workflow_ref'),
]
ENVV = ['GITHUB_EVENT_NAME', 'GITHUB_REF', 'GITHUB_REF_NAME', 'GITHUB_REF_TYPE', 'GITHUB_REF_PROTECTED',
        'GITHUB_BASE_REF', 'GITHUB_HEAD_REF']


def ctx_step(extra=()):
    lines = ['      - name: ctx', '        shell: bash', '        env:']
    keys = []
    for k, e in list(CTX) + list(extra):
        lines.append(f"          X_{k}: ${{{{ {e} }}}}")
        keys.append(k)
    body = ['        run: |',
            '          sha="$GITHUB_SHA"',
            f"          for k in {' '.join(keys)}; do v=\"X_$k\"; v=\"${{!v}}\"; v=\"${{v//$sha/<SHA>}}\"; v=\"${{v//${{sha:0:12}}/<SHA12>}}\"; v=\"${{v//$'\\n'/\\\\n}}\"; echo \"DIFF::$k=$v\"; done",
            f"          for k in {' '.join(ENVV)}; do if [ -n \"${{!k+x}}\" ]; then echo \"DIFF::ENV_$k=${{!k}}\"; else echo \"DIFF::ENV_$k=<unset>\"; fi; done"]
    return '\n'.join(lines + body)


def wf(on_yaml, name='j', fail=False, extra=(), job_if=None):
    jif = f"\n    if: {job_if}" if job_if else ''
    s = f"""on:{on_yaml}
jobs:
  {name}:
    name: {name}-${{{{ github.event_name }}}}-${{{{ matrix.os }}}}{jif}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
{ctx_step(extra)}
"""
    if fail:
        s += """  fail:
    runs-on: ubuntu-latest
    steps:
      - run: echo planted; exit 3
"""
    return s


def write(fx, files, cfg=None):
    d = os.path.join(ROOT, 'fixtures', fx)
    os.makedirs(os.path.join(d, '.github', 'workflows'), exist_ok=True)
    for n, c in files.items():
        p = os.path.join(d, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'w', encoding='utf-8', newline='\n').write(c)
    json.dump(cfg or {'lci_args': ['--parallel', '1']}, open(os.path.join(d, 'difftest.json'), 'w'), indent=1)


def ev1(fx):
    W = '.github/workflows/'
    files = {
        W + 'a-str.yml': wf(' push', fail=True),
        W + 'b-list.yml': wf(' [push, workflow_dispatch]'),
        W + 'c-mapnull.yml': wf('\n  push:\n  workflow_dispatch:'),
        W + 'd-create.yml': wf(' create'),
        W + 'e-createmap.yml': wf('\n  create:\n  push:\n    branches: [nomatch-sy]'),
        W + 'f-createtags.yml': wf("\n  create:\n  push:\n    tags: ['fxtag-sy-*']"),
        W + 'g-pc.yml': wf(' [push, create]'),
        W + 'h-disp.yml': wf(' workflow_dispatch'),
        W + 'i-createlist.yml': wf(' [create]'),
        W + 'k-delete.yml': wf(' delete'),
        W + 'm-createbr.yml': wf('\n  create:\n    branches: [nomatch-sy]'),
        W + 'n-ghpaths.yml': wf("\n  push:\n    paths: ['.github/**']"),
        'README.md': 'sy-ev1 fixture\n',
    }
    write(fx, files)


DISP_IN = """
    inputs:
      case: {type: string}
      s: {type: string, default: dflt}
      b: {type: boolean, default: true}
      bq: {type: boolean, default: 'false'}
      n: {type: number, default: 1.50}
      nq: {type: number, default: '1.50'}
      c: {type: choice, options: [red, green, '1.50', 'true'], default: green}
      e: {type: environment, required: false}
      r: {type: string, required: true, default: rdef}"""

DISP_X = [
    ('I_S', 'toJSON(inputs.s)'), ('I_B', 'toJSON(inputs.b)'), ('I_BQ', 'toJSON(inputs.bq)'), ('I_N', 'toJSON(inputs.n)'),
    ('I_NQ', 'toJSON(inputs.nq)'), ('I_C', 'toJSON(inputs.c)'), ('I_E', 'toJSON(inputs.e)'), ('I_R', 'toJSON(inputs.r)'),
    ('G_S', 'toJSON(github.event.inputs.s)'), ('G_B', 'toJSON(github.event.inputs.b)'),
    ('G_BQ', 'toJSON(github.event.inputs.bq)'), ('G_N', 'toJSON(github.event.inputs.n)'),
    ('G_NQ', 'toJSON(github.event.inputs.nq)'), ('G_C', 'toJSON(github.event.inputs.c)'),
    ('G_E', 'toJSON(github.event.inputs.e)'), ('G_R', 'toJSON(github.event.inputs.r)'),
    ('B_EQ_T', 'inputs.b == true'), ('B_EQ_ST', "inputs.b == 'true'"), ('GB_EQ_T', 'github.event.inputs.b == true'),
    ('GB_EQ_ST', "github.event.inputs.b == 'true'"), ('NOT_GBQ', '!github.event.inputs.bq'), ('NOT_BQ', '!inputs.bq'),
    ('N_EQ', 'inputs.n == 1.5'), ('N_EQS', "inputs.n == '1.50'"), ('GN_EQ', 'github.event.inputs.n == 1.5'),
    ('C_EQ_T', 'inputs.c == true'), ('IN_KEYS', "join(inputs.*, ',')"),
]


def disp(fx):
    W = '.github/workflows/'
    body = wf('\n  push:\n  workflow_dispatch:' + DISP_IN, extra=DISP_X, job_if="github.event_name == 'workflow_dispatch'")
    files = {W + 'd.yml': "run-name: q ${{ inputs.case || github.event_name }}\n" + body,
             W + 'ctl.yml': "on: push\njobs:\n  ctl:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo DIFF::ctl=ok\n",
             'README.md': 'sy-disp fixture\n'}
    write(fx, files)


def upd(fx):
    W = '.github/workflows/'
    files = {
        W + 'ctl.yml': wf(' push', fail=True),
        W + 'p-src.yml': wf("\n  push:\n    paths: ['src/**']"),
        W + 'p-gh.yml': wf("\n  push:\n    paths: ['.github/**']"),
        W + 'p-ign.yml': wf("\n  push:\n    paths-ignore: ['.github/**']"),
        W + 'p-wf.yml': wf("\n  push:\n    paths: ['.github/workflows/**']"),
        W + 'p-file.yml': wf("\n  push:\n    paths: ['.github/notes.md']"),
        W + 'p-neg.yml': wf("\n  push:\n    paths: ['**', '!.github/**']"),
        W + 'p-ghstar.yml': wf("\n  push:\n    paths: ['.github/*']"),
        W + 'c-create.yml': wf(' create'),
        'src/a.txt': 'a\n',
    }
    write(fx, files)


def simple(on_yaml, top=''):
    return f"""{top}on:{on_yaml}
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::ran=${{{{ github.event_name }}}}"
"""


def onforms(fx):
    W = '.github/workflows/'
    forms = {
        'a-dup-list': ' [push, push]',
        'b-empty-map': ' {}',
        'c-empty-list': ' []',
        'd-empty-str': " ''",
        'e-unknown-ev': ' [push, nosuchevent]',
        'f-scalar-br': "\n  push:\n    branches: 'fx/**'",
        'g-scalar-paths': "\n  push:\n    paths: '**'",
        'h-dupkey': "\n  push:\n    branches: ['nomatch-sy']\n    branches: ['fx/**']",
        'i-br-tags': "\n  push:\n    branches: ['fx/**']\n    tags: ['nomatch-sy']",
        'j-ign-all-tags': "\n  push:\n    branches-ignore: ['**']\n    tags: ['**']",
        'k-null-list': ' [push, ~]',
        'l-nested-list': ' [[push]]',
        'm-map-list-val': "\n  push: [branches]",
        'n-onkey-dup': " push\n'on': workflow_dispatch",
        'o-true-key': '',  # written below with a quoted true key
        'p-push-str-null': "\n  push: ''",
        'q-wd-str': "\n  push:\n  workflow_dispatch: ''",
        'r-create-push': " [create, push]",
        's-ev-num': ' [push, 1]',
        't-push-emptymap': "\n  push: {}",
    }
    files = {W + k + '.yml': simple(v) for k, v in forms.items()}
    files[W + 'o-true-key.yml'] = "true: push\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo DIFF::ran=x\n"
    files[W + 'ctl.yml'] = simple(' push')
    write(fx, files)


def min_create(fx):
    W = '.github/workflows/'
    files = {
        W + 'create.yml': """on: create
jobs:
  show:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::event=${{ github.event_name }}"
          echo "DIFF::description=${{ toJSON(github.event.description) }}"
          echo "DIFF::has_description=${{ github.event.description != null }}"
""",
        W + 'ctl.yml': simple(' push'),
    }
    write(fx, files)


def min_username(fx):
    W = '.github/workflows/'
    files = {
        W + 'user.yml': """on: push
jobs:
  show:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::author_username=${{ toJSON(github.event.head_commit.author.username) }}"
          echo "DIFF::committer_username=${{ toJSON(github.event.commits[0].committer.username) }}"
          echo "DIFF::username_is_null=${{ github.event.head_commit.author.username == null }}"
""",
    }
    write(fx, files)


def tagc(fx):
    W = '.github/workflows/'
    files = {
        W + 'create.yml': wf(' create'),
        W + 'pt.yml': wf("\n  push:\n    tags: ['fxtag-sy-*']", fail=True),
        W + 'ptc.yml': wf("\n  create:\n  push:\n    branches: ['**']"),
        W + 'pti.yml': wf("\n  create:\n  push:\n    tags-ignore: ['fxtag-sy-*']"),
        W + 'ptv.yml': wf("\n  push:\n    tags: ['fxtag-sy-c*']"),
        W + 'ptvv.yml': wf("\n  push:\n    tags: ['fxtag-sy-c**']"),
    }
    write(fx, files)


if __name__ == '__main__':
    globals()[sys.argv[1].replace('sy-', '').replace('-', '_')](sys.argv[1])
