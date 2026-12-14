"""SK: same-commit pair for a file outside the repository (Windows screen). Uses sk_tool.build_local."""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sk_tool as t
fx = 'sk-off2'
base = os.path.join(tempfile.gettempdir(), 'sk-work'); work = os.path.join(base, fx + '-out')
state = os.path.join(tempfile.gettempdir(), 'sk-state', 'out-' + fx)
t.rmtree_rw(work); t.rmtree_rw(state); os.makedirs(work); os.makedirs(state)
meta = t.build_local(fx, work)
t.run(['git', '-C', work, 'checkout', '-q', '-B', 'fx/' + fx, meta['shas']['c1']])
t.run(['git', '-C', work, 'remote', 'add', 'origin', t.URL])
outf = os.path.join(base, 'sk-outside.txt')
res = []
for content, flags in (('o1', []), ('o2', []), ('o2', ['--no-cache'])):
    open(outf, 'w').write(content + '\n')
    t.mem_gate()
    p = subprocess.run(['lci', 'run', '--json', '--parallel', '1'] + flags, cwd=work, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', env=dict(os.environ, LCI_STATE_DIR=state, **t.GITENV))
    r = t.parse(p.stdout)
    line = f'outside file {content} {flags} exit {p.returncode}: ' + '; '.join(w for w in r['warnings'] if 'outside' in w) + ' | ' + \
        ', '.join(f'{k}={v["conclusion"]} {v["reason"]}' for k, v in sorted(r['jobs'].items()))
    print(line, flush=True); res.append(line)
open(os.path.join(t.odir(fx), 'outside.txt'), 'w').write('\n'.join(res) + '\n')
t.rmtree_rw(work)
