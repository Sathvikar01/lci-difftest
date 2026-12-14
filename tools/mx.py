"""Print DIFF markers for setup-java Maven files in a directory.

usage: python tools/mx.py <tag> <dir>
Markers: <tag>_tc (toolchain ids in file order, or none), <tag>_tcn (count),
<tag>_tcv (versions), <tag>_tcvend (vendors), <tag>_srv (server id/user/pass env names),
<tag>_mir (mirror ids), <tag>_repo (repository ids), <tag>_gpg (gpg server passphrase).
Paths are never printed. The file text goes to the log (not a marker) for manual compare.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

tag, d = sys.argv[1], sys.argv[2]


def strip(t):
    return t.split('}', 1)[-1]


def kids(e, name):
    return [c for c in e if strip(c.tag) == name]


def text(e, name):
    for c in e:
        if strip(c.tag) == name:
            return (c.text or '').strip()
    return ''


def show(p):
    with open(p, encoding='utf-8') as f:
        t = f.read()
    home = os.environ.get('JAVA_HOME', '')
    t = re.sub(r'<jdkHome>.*?</jdkHome>', '<jdkHome>X</jdkHome>', t)
    print('---- ' + os.path.basename(p))
    print(t.replace('\r\n', '\n'))
    print('----')
    return t


tp = os.path.join(d, 'toolchains.xml')
if os.path.exists(tp):
    show(tp)
    r = ET.parse(tp).getroot()
    tcs = kids(r, 'toolchain')
    ids = [text(kids(t, 'provides')[0], 'id') if kids(t, 'provides') else '?' for t in tcs]
    vs = [text(kids(t, 'provides')[0], 'version') if kids(t, 'provides') else '?' for t in tcs]
    vend = [text(kids(t, 'provides')[0], 'vendor') if kids(t, 'provides') else '?' for t in tcs]
    print(f'DIFF::{tag}_tc=' + ('/'.join(ids) or 'none'))
    print(f'DIFF::{tag}_tcn={len(tcs)}')
    print(f'DIFF::{tag}_tcv=' + '/'.join(vs))
    print(f'DIFF::{tag}_tcvend=' + '/'.join(vend))
else:
    print(f'DIFF::{tag}_tc=nofile')
sp = os.path.join(d, 'settings.xml')
if os.path.exists(sp):
    show(sp)
    r = ET.parse(sp).getroot()
    srv, gpg = [], 'none'
    for s in r.iter():
        if strip(s.tag) != 'server':
            continue
        i = text(s, 'id')
        if i == 'gpg.passphrase':
            gpg = text(s, 'passphrase')
        else:
            srv.append(f"{i}+{text(s, 'username')}+{text(s, 'password')}")
    mir = [text(m, 'id') for m in r.iter() if strip(m.tag) == 'mirror']
    rep = [text(m, 'id') for m in r.iter() if strip(m.tag) in ('repository', 'pluginRepository')]
    print(f'DIFF::{tag}_srv=' + ('/'.join(srv) or 'none'))
    print(f'DIFF::{tag}_gpg={gpg}')
    print(f'DIFF::{tag}_mir=' + ('/'.join(mir) or 'none'))
    print(f'DIFF::{tag}_repo=' + ('/'.join(rep) or 'none'))
    inter = [(m.text or '').strip() for m in r.iter() if strip(m.tag) == 'interactiveMode']
    print(f'DIFF::{tag}_inter=' + ('/'.join(inter) or 'none'))
    pen = [(m.text or '').strip() for m in r.iter() if strip(m.tag) == 'gpg.passphraseEnvName']
    print(f'DIFF::{tag}_gpgenv=' + ('/'.join(pen) or 'none'))
else:
    print(f'DIFF::{tag}_srv=nofile')
