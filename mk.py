import os
WIN = os.name == 'nt'
def w(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p, 'wb').write((p + '\n').encode())
for n in ['😀.txt', 'a.txt', 'ab.txt', '😀😀.txt']:
    w('u/' + n)
