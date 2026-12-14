#!/usr/bin/env python3
"""SH: print job name, conclusion, reason and error of one lci run (result.json).
usage: python3 sh_wres.py <runs-dir> <run-id>"""
import json, os, sys

r = json.load(open(os.path.join(sys.argv[1], sys.argv[2], 'result.json'), encoding='utf-8'))
res = r.get('result', r)
for j in res.get('jobs', []):
    print(j.get('name') or j.get('id'), '|', j.get('conclusion'), '|', j.get('reason'), '|', str(j.get('error'))[:240])
for f in res.get('failures', []):
    print('failure:', str(f)[:400])
for a in res.get('annotations', []):
    print('annotation:', str(a)[:300])
