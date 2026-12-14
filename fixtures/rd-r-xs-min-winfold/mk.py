import os
WIN = os.name == 'nt'
def w(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p, 'wb').write((p + '\n').encode())
for n in ['K.txt', 'İ.txt', 'ẞ.txt']:
    w('f/' + n)
for n in ['ß.txt', 'ss.txt']:
    w('g/' + n)
for n in ['z.txt', 'ı.txt', '😀.txt', '.txt']:
    w('o/' + n)
w('t/a.txt')
