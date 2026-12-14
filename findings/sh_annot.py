#!/usr/bin/env python3
"""SH (copy of ts_annot.py): print the annotations of the newest lci run (result.json under <state>/runs) of a workflow file.

  python findings/ts_annot.py <runs-dir> <workflow-file-name>
"""
import glob, json, os, sys

runs, wf = sys.argv[1], sys.argv[2]
cands = sorted(d for d in glob.glob(os.path.join(runs, '*')) if os.path.isdir(os.path.join(d, wf)))
if not cands:
    sys.exit('no run of ' + wf)
d = cands[-1]
print('run', os.path.basename(d))
r = json.load(open(os.path.join(d, 'result.json'), encoding='utf-8'))


def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'annotations' and isinstance(v, list):
                for a in v:
                    print(' ', a.get('level'), '|', a.get('title', ''), '|', (a.get('message') or '')[:160], '| step', a.get('step'))
            else:
                walk(v)
    elif isinstance(o, list):
        for x in o:
            walk(x)


walk(r)
