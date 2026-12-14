import os
WIN = os.name == 'nt'
def w(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p, 'wb').write((p + '\n').encode())
w('real/c.txt')
w('real/sub/d.txt')
os.makedirs('l', exist_ok=True)
if WIN:
    import _winapi
    _winapi.CreateJunction(os.path.abspath('real'), os.path.abspath('l/ld'))
else:
    os.symlink('../real', 'l/ld')
