import os
WIN = os.name == 'nt'
def w(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p, 'wb').write((p + '\n').encode())
w('t/a.txt')
w('t/b.txt')
