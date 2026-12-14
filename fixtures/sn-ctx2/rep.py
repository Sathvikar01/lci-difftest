"""SN reporter: print DIFF:: markers for context fields and default env vars.

Usage: python rep.py <label> [<values-file>]
The values file has blocks: a line '@@<name>' then the toJSON text of one field (may span lines).
Without a values file only the env vars are printed (node actions, post steps).
Never prints secret values: ACTIONS_* and token-like vars give only set/empty/length, actor values only
length and equality.
"""
import json, os, re, sys

LABEL = sys.argv[1]
WIN = os.name == 'nt'
E = os.environ

SHA = re.compile(r'\b[0-9a-f]{40}\b')
UUID = re.compile(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')
OWNER = 'sankalphs'

ROOTS = []
for var, ph in (('GITHUB_WORKSPACE', '<ws>'), ('RUNNER_WORKSPACE', '<rws>'), ('RUNNER_TEMP', '<tmp>'),
                ('RUNNER_TOOL_CACHE', '<tc>'), ('HOME', '<home>'), ('USERPROFILE', '<home>'),
                ('TEMP', '<ostmp>'), ('TMPDIR', '<ostmp>')):
    v = E.get(var)
    if v and len(v) > 3:
        ROOTS.append((v, ph))
        ROOTS.append((v.replace('\\', '/'), ph))
ROOTS.sort(key=lambda x: -len(x[0]))


def norm(s):
    if not isinstance(s, str):
        return s
    for v, ph in ROOTS:
        if WIN:
            s = re.sub(re.escape(v), lambda m: ph, s, flags=re.I)
        else:
            s = s.replace(v, ph)
    rid = E.get('GITHUB_RUN_ID')
    if rid:
        s = s.replace(rid, '<run_id>')
    s = SHA.sub('<sha>', s)
    s = UUID.sub('<uuid>', s)
    s = re.sub(OWNER, '<owner>', s, flags=re.I)
    s = re.sub(r'(?i)[A-Z]:\\Users\\[^\\/]+', '%USERPROFILE%', s)
    s = re.sub(r'(?i)[A-Z]:/Users/[^\\/]+', '%USERPROFILE%', s)
    s = re.sub(r'/home/[^/]+', '~', s)
    s = s.replace('\r', '\\r').replace('\n', '\\n')
    return s


def form(s):
    if s == '':
        return 'empty'
    if SHA.fullmatch(s):
        return 'sha40'
    if s.isdigit():
        return 'digits' + str(len(s))
    if re.match(r'^[A-Za-z]:[\\/]', s) or s.startswith('/'):
        return 'abspath'
    return 'str'


def typ(v):
    if v is None:
        return 'null'
    if isinstance(v, bool):
        return 'bool'
    if isinstance(v, (int, float)):
        return 'num'
    if isinstance(v, list):
        return 'arr'
    if isinstance(v, dict):
        return 'obj'
    return 'str'


def out(k, v):
    print(f'DIFF::{LABEL}.{k}={v}', flush=True)


# Fields printed only in form (values differ between GitHub and lci by design).
FORM_ONLY = re.compile(r'(\.run_id|\.run_number|\.sha|_sha|\.actor_id|\.repository_id|\.repository_owner_id|'
                       r'\.check_run_id|runner\.name)$')

ctx = {}
for n in sorted(E):
    if n.startswith('SNJ_') and '|' in E[n]:
        k, _, txt = E[n].partition('|')
        ctx['_' + k] = txt
if len(sys.argv) > 2:
    raw = open(sys.argv[2], encoding='utf-8').read()
    cur, buf = None, []
    for line in raw.split('\n'):
        if line.startswith('@@'):
            if cur:
                ctx[cur] = '\n'.join(buf).strip()
            cur, buf = line[2:].strip(), []
        else:
            buf.append(line)
    if cur:
        ctx[cur] = '\n'.join(buf).strip()
if ctx:
    for k, txt in list(ctx.items()):
        k = k.lstrip('_')
        try:
            v = json.loads(txt)
        except ValueError:
            out(k, 'badjson:' + norm(txt)[:80])
            continue
        t = typ(v)
        if FORM_ONLY.search(k):
            out(k, t + ':' + (form(v) if isinstance(v, str) else ('num' if t == 'num' else json.dumps(v))))
        elif isinstance(v, (dict, list)):
            out(k, t + ':' + norm(json.dumps(v, sort_keys=True)))
        elif isinstance(v, str):
            out(k, t + ':' + norm(v))
        else:
            out(k, t + ':' + json.dumps(v))
        ctx[k] = v
# Default env vars.
DOC = ['CI', 'GITHUB_ACTION', 'GITHUB_ACTION_PATH', 'GITHUB_ACTION_REPOSITORY', 'GITHUB_ACTION_REF', 'GITHUB_ACTIONS',
       'GITHUB_ACTOR', 'GITHUB_ACTOR_ID', 'GITHUB_API_URL', 'GITHUB_BASE_REF', 'GITHUB_ENV', 'GITHUB_EVENT_NAME',
       'GITHUB_EVENT_PATH', 'GITHUB_GRAPHQL_URL', 'GITHUB_HEAD_REF', 'GITHUB_JOB', 'GITHUB_OUTPUT', 'GITHUB_PATH',
       'GITHUB_REF', 'GITHUB_REF_NAME', 'GITHUB_REF_PROTECTED', 'GITHUB_REF_TYPE', 'GITHUB_REPOSITORY',
       'GITHUB_REPOSITORY_ID', 'GITHUB_REPOSITORY_OWNER', 'GITHUB_REPOSITORY_OWNER_ID', 'GITHUB_RETENTION_DAYS',
       'GITHUB_RUN_ATTEMPT', 'GITHUB_RUN_ID', 'GITHUB_RUN_NUMBER', 'GITHUB_SERVER_URL', 'GITHUB_SHA',
       'GITHUB_STATE', 'GITHUB_STEP_SUMMARY', 'GITHUB_TRIGGERING_ACTOR', 'GITHUB_WORKFLOW', 'GITHUB_WORKFLOW_REF',
       'GITHUB_WORKFLOW_SHA', 'GITHUB_WORKSPACE', 'RUNNER_ARCH', 'RUNNER_DEBUG', 'RUNNER_ENVIRONMENT', 'RUNNER_NAME',
       'RUNNER_OS', 'RUNNER_TEMP', 'RUNNER_TOOL_CACHE', 'RUNNER_WORKSPACE', 'ImageOS', 'ImageVersion']
SECRETISH = re.compile(r'^(ACTIONS_|GITHUB_TOKEN$|.*TOKEN.*)')
names = set(DOC)
for n in E:
    if re.match(r'^(CI$|GITHUB_|RUNNER_|ACTIONS_|ImageOS$|ImageVersion$|STATE_|INPUT_)', n):
        names.add(n)
for n in sorted(names):
    if n not in E:
        out('env.' + n, 'unset')
        continue
    v = E[n]
    if n in ('GITHUB_ACTOR', 'GITHUB_TRIGGERING_ACTOR'):
        out('env.' + n, 'len%d' % len(v))
    elif SECRETISH.match(n) or not (n in DOC or n.startswith(('INPUT_', 'STATE_'))):
        out('env.' + n, 'set' if v else 'empty')
    elif FORM_ONLY.search('.' + n.lower().replace('github_', '').replace('runner_', 'runner.')) or n in (
            'GITHUB_RUN_ID', 'GITHUB_RUN_NUMBER', 'GITHUB_SHA', 'GITHUB_WORKFLOW_SHA', 'GITHUB_ACTOR_ID',
            'GITHUB_REPOSITORY_ID', 'GITHUB_REPOSITORY_OWNER_ID', 'RUNNER_NAME', 'ImageVersion'):
        out('env.' + n, form(v))
    else:
        out('env.' + n, norm(v) if v != '' else '<empty>')

a, t = E.get('GITHUB_ACTOR'), E.get('GITHUB_TRIGGERING_ACTOR')
out('envx.actor_eq_triggering', str(a == t).lower() if a is not None and t is not None else 'n/a')

# Context vs env.
for k, en in (('github.workspace', 'GITHUB_WORKSPACE'), ('github.event_path', 'GITHUB_EVENT_PATH'),
              ('github.env', 'GITHUB_ENV'), ('github.path', 'GITHUB_PATH'), ('github.output', 'GITHUB_OUTPUT'),
              ('github.state', 'GITHUB_STATE'), ('github.step_summary', 'GITHUB_STEP_SUMMARY'),
              ('github.sha', 'GITHUB_SHA'), ('github.workflow_sha', 'GITHUB_WORKFLOW_SHA'),
              ('github.run_id', 'GITHUB_RUN_ID'), ('github.run_number', 'GITHUB_RUN_NUMBER'),
              ('github.actor_id', 'GITHUB_ACTOR_ID'), ('github.repository_id', 'GITHUB_REPOSITORY_ID'),
              ('runner.temp', 'RUNNER_TEMP'), ('runner.tool_cache', 'RUNNER_TOOL_CACHE'),
              ('runner.name', 'RUNNER_NAME'), ('runner.workspace', 'RUNNER_WORKSPACE')):
    if k in ctx:
        cv, ev = ctx[k], E.get(en)
        out('eq.' + k, 'envunset' if ev is None else str(str(cv) == ev).lower())

# Event file (keys and shapes only).
ep = E.get('GITHUB_EVENT_PATH')
if ep and os.path.isfile(ep) and len(sys.argv) > 2:
    ev = json.load(open(ep, encoding='utf-8'))
    out('event.keys', ','.join(sorted(ev)))
    for k in sorted(ev):
        if k in ('repository', 'sender', 'organization', 'enterprise'):
            continue
        v = ev[k]
        if isinstance(v, dict):
            out('event.' + k, 'obj{' + ','.join(sorted(v)) + '}')
            if k == 'head_commit':
                for k2 in sorted(v):
                    if k2 in ('author', 'committer'):
                        out(f'event.{k}.{k2}', 'obj{' + ','.join(sorted(v[k2])) + '}')
                    elif k2 in ('message', 'tree_id', 'id', 'timestamp', 'url'):
                        out(f'event.{k}.{k2}', typ(v[k2]))
                    else:
                        out(f'event.{k}.{k2}', typ(v[k2]) + ':' + norm(json.dumps(v[k2])))
            if k == 'inputs':
                for k2 in sorted(v):
                    out(f'event.inputs.{k2}', typ(v[k2]) + ':' + json.dumps(v[k2]))
        elif isinstance(v, list):
            out('event.' + k, 'arr' + str(len(v)))
        elif k in ('before', 'after'):
            out('event.' + k, typ(v) + ':' + ('zeros' if v == '0' * 40 else form(v) if isinstance(v, str) else ''))
        else:
            out('event.' + k, typ(v) + ':' + norm(json.dumps(v)))
    r = ev.get('repository')
    if isinstance(r, dict):
        for k2 in ('full_name', 'name', 'default_branch', 'private', 'fork', 'html_url', 'master_branch'):
            out('event.repository.' + k2, typ(r.get(k2)) + ':' + norm(json.dumps(r.get(k2))) if k2 in r else 'missing')
        out('event.repository.nkeys_ge_40', str(len(r) >= 40).lower())
    out('event.sender', 'present' if 'sender' in ev else 'missing')
