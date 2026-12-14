import os, sys
WIN = os.name == 'nt'
made = []
def w(p, data=None):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    try:
        with open(p, 'wb') as f:
            f.write((p + '\n').encode() if data is None else data)
        made.append(p)
    except OSError as e:
        print('mk skip', ascii(p), e)
# plain tree
for p in ['t/a.txt', 't/b.txt', 't/c.log', 't/A2.TXT', 't/.hid.txt', 't/.hd/f.txt', 't/sub/c.txt',
          't/sub/d/e.txt', 't/sub/.git/g.txt', 't/z.md']:
    w(p)
w('t/empty.txt', b'')
os.makedirs('t/emptydir', exist_ok=True)
# odd names (valid on both OSes)
for n in ['sp ace.txt', 'ünï.txt', '#h.txt', '{a,b}.txt', 'a,b.txt', '[x].txt', 'x.txt', 'a[b.txt', '!b.txt',
          '!.txt', '@(x).txt', '(p).txt', '~t.txt', '$d.txt', '_.txt', '[z-a].txt', '[]', 'z.txt', 'a]b.txt']:
    w('n/' + n)
# astral (non-BMP) names
for n in ['\U0001F600.txt', 'a.txt', 'ab.txt', '\u00e9.txt', '\U0001F600\U0001F600.txt']:
    w('u/' + n)
# case folding (no ASCII twin, so NTFS has no collision)
for n in ['\u212a.txt', '\u0130.txt', '\u03c2.txt', '\u00b5.txt', '\u1e9e.txt']:
    w('f/' + n)
for n in ['\u00df.txt', 'ss.txt']:
    w('g/' + n)
# order: names that sort differently by bytes, NTFS upcase and UTF-16 units
for n in ['z.txt', '\ue000.txt', '\U0001F600.txt', '\uff41.txt', '\u00ff.txt', 'B.txt', 'a_.txt', 'aB.txt',
          '\u0131.txt', '\u017f.txt', '\u01c5.txt', '\u00b5x.txt', '\u0101.txt', 'Y.txt']:
    w('o/' + n)
print('DIFF::ls.o=' + ascii(os.listdir('o')))
# ranges
for n in ['_.txt', '^.txt', 'q.txt', '-.txt', ']x.txt', '!.txt']:
    w('r/' + n)
# links: l/ld -> real (dir link; junction on Windows), l/lf -> real/c.txt (Linux)
for p in ['real/c.txt', 'real/sub/d.txt']:
    w(p)
os.makedirs('l', exist_ok=True)
w('l/plain.txt')
if WIN:
    import _winapi
    _winapi.CreateJunction(os.path.abspath('real'), os.path.abspath('l/ld'))
else:
    os.symlink('../real', 'l/ld')
    os.symlink('../real/c.txt', 'l/lf')
# Linux-only names
if not WIN:
    for n in ['bs\\n.txt', 'nl\nx.txt', 'tr\\', 'st*r.txt', 'q?.txt', 'a.txt']:
        w('w/' + n)
    w('c/x.txt')
    w('c/X.txt')
# a real directory named ~ in the workspace
w('~/a.txt')
# a file outside the workspace (RUNNER_TEMP)
rt = os.environ.get('RUNNER_TEMP')
if rt:
    os.makedirs(os.path.join(rt, 't'), exist_ok=True)
    open(os.path.join(rt, 't', 'a.txt'), 'wb').write(b't/a.txt\n')
print('mk done', len(made))
