import hashlib, os, time
t0 = time.time()
os.makedirs('big', exist_ok=True)
blk = b''.join(hashlib.sha256(i.to_bytes(4, 'little')).digest() for i in range(32768))  # 1 MiB
with open('big/f.bin', 'wb') as f:
    for i in range(100):
        f.write(i.to_bytes(4, 'little') + blk[4:])
os.makedirs('k5/sub', exist_ok=True)
names = []
for i in range(5000):
    n = ['f%04d.txt', 'F%04d_x.txt', '_%04d.txt', 'f%04d-y.txt', 'g%04d.TXT'][i % 5] % i
    p = ('k5/sub/' if i % 11 == 0 else 'k5/') + n
    with open(p, 'wb') as f:
        f.write((p + '\n').encode())
print('mk big done', round(time.time() - t0) // 30)
