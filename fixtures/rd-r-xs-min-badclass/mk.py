import os
WIN = os.name == 'nt'
def w(p):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    open(p, 'wb').write((p + '\n').encode())
for n in ['!.txt', '^.txt', 'a.txt', ']x.txt', 'q.txt', '_.txt', '-.txt']:
    w('r/' + n)
if not WIN:
    w('w/tr\\')
