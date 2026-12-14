"""Write deterministic files for the hashFiles cases (same bytes on every OS)."""
import hashlib, os, sys

def data(seed, n):
    return hashlib.shake_256(seed.encode()).digest(n)

def put(path, b):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'wb') as f:
        f.write(b)

what = sys.argv[1] if len(sys.argv) > 1 else 'all'
if what in ('all', 'sizes'):
    # sizes around the 64-byte block, the 56-byte padding edge and the 64 KiB asm chunk
    for n in [0, 1, 55, 56, 57, 63, 64, 65, 119, 120, 127, 128, 4095, 65535, 65536, 65537, 65600, (1 << 20) + 13]:
        put('sizes/s%07d.bin' % n, data('s%d' % n, n))
if what in ('all', 'big'):
    put('big/b.bin', data('big', 12 * (1 << 20) + 7))
if what in ('all', 'many'):
    for a in range(10):
        for b in range(10):
            for c in range(8):
                put('many/d%d/s%d/f%d.txt' % (a, b, c), ('%d-%d-%d\n' % (a, b, c)).encode() * (a + b + c + 1))
    put('many/d3/skip.log', b'log\n')
if what in ('all', 'odd'):
    put('odd/crlf.txt', b'line1\r\nline2\r\n\r\nend\r\n')
    put('odd/mixed.txt', b'a\r\nb\nc\rd')
    put('odd/allbytes.bin', bytes(range(256)) * 3)
    put('odd/dir with space/ü 文件.txt', 'unicode ü\n'.encode())
    put('odd/.hidden/.env', b'X=1\n')
    put('odd/.dotfile', b'dot\n')
    put('odd/emptydir/.keep', b'')
print('generated', what)
