"""Helper for sj-bg. Every long mode ends by itself (<= the given seconds)."""
import os
import sys
import time

cmd = sys.argv[1]
if cmd == 'run':  # run <secs> <counter file or -> <marker>
    n, p = int(sys.argv[2]), sys.argv[3]
    for i in range(n):
        if p != '-':
            with open(p, 'w') as f:
                f.write(str(i))
        time.sleep(1)
elif cmd == 'ign':  # ign <secs> <marker>: ignore INT/TERM/HUP/BREAK
    import signal
    for s in ('SIGINT', 'SIGTERM', 'SIGHUP', 'SIGBREAK'):
        if hasattr(signal, s):
            signal.signal(getattr(signal, s), signal.SIG_IGN)
    end = time.time() + int(sys.argv[2])
    while time.time() < end:
        time.sleep(1)
elif cmd == 't0':
    with open(sys.argv[2], 'w') as f:
        f.write(str(time.time()))
elif cmd == 'el':  # el <t0 file> <key>
    with open(sys.argv[2]) as f:
        e = time.time() - float(f.read())
    print('elapsed %.1f' % e)
    print('DIFF::%s=%s' % (sys.argv[3], 'fast' if e < 3 else 'wait' if e < 20 else 'long'))
elif cmd == 'alive':  # alive <key prefix> <marker suffix>... (Linux /proc)
    pre = sys.argv[2]
    lines = []
    for d in os.listdir('/proc'):
        if d.isdigit() and int(d) != os.getpid():
            try:
                with open('/proc/%s/cmdline' % d, 'rb') as f:
                    lines.append(f.read().split(b'\0'))
            except OSError:
                pass
    for m in sys.argv[3:]:
        tok = ('sjbg_' + m).encode()
        print('DIFF::%s_%s=%d' % (pre, m, any(tok in c for c in lines)))
elif cmd == 'grows':  # grows <counter file> <key>
    def rd():
        try:
            with open(sys.argv[2]) as f:
                return int(f.read() or 0)
        except (OSError, ValueError):
            return -1
    a = rd()
    time.sleep(3)
    print('DIFF::%s=%d' % (sys.argv[3], int(rd() > a >= 0)))
