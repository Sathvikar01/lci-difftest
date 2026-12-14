"""Make the test tree at run time (fixed bytes, no autocrlf effects)."""
import os, sys
WIN = os.name == 'nt'
sha = os.environ.get('GITHUB_SHA', 'nosha')


def w(p, data=None):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(p, 'wb') as f:
        f.write((p + '\n').encode() if data is None else data)


for p in ['t/a.txt', 't/b.txt', 't/sub/c.txt', 't/sub/d/e.txt', 't/x.dat', 'fil.txt', '.hidden/x.txt', '.dotfile',
          'sp/a b.txt', 'uni/é.txt', 'br/[x].txt', 'act/in.txt']:
    w(p)
w('t/empty.txt', b'')
# classes and ranges
for n in ['x1.txt', 'xa.txt', 'xd].txt', 'x_.txt', 'xZ.txt', 'x^.txt', 'x[z-a].txt', '[a-Z].txt', 'b.txt',
          'x-.txt', 'x[.txt', 'xé.txt']:
    w('cls/' + n)
# stars
for p in ['star/a1b.txt', 'star/ab.txt', 'star/x/ab.txt', 'star/x/y/ab.txt']:
    w(p)
# walk order: names that sort differently by bytes and by NTFS upper case
for n in ['a/f', 'a.b', 'a-b', 'a_b', 'aB1', 'B', 'b0', '_x', '-x', '.x', '~x', 'a b', 'Z', '[x', 'é', 'Äz',
          '0', '9z', 'a0/f', 'A1/f', 'a~', 'a+']:
    w('o/' + n)
# absolute pattern above the workspace: a name unique to this commit
w('abs-' + sha + '.txt')
w('t/abs-' + sha + '.txt')
# outside the workspace
rt = os.environ.get('RUNNER_TEMP')
if rt:
    w(os.path.join(rt, 'rdtmp', 'a.txt'), b'tmp\n')
print('mk done')
