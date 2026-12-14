#!/usr/bin/env python3
"""RG helper (copy of uw_home.py): home-write check. Runs on Windows (python) and in WSL (python3).

usage: uw_home.py stamp <stampfile>     record now
       uw_home.py check <stampfile>     list paths under the watched home dirs newer than the stamp
Prints at most 15 paths per dir plus a count. The shared lci tool cache is watched too.
"""
import os, sys, time

H = os.path.expanduser('~')
if os.name == 'nt':
    LA, RA = os.environ['LOCALAPPDATA'], os.environ['APPDATA']
    DIRS = [os.path.join(LA, d) for d in ('npm-cache', 'pnpm', 'pnpm-cache', 'pnpm-state', 'go-build', 'golangci-lint', 'lci\\toolcache')]
    DIRS += [os.path.join(RA, d) for d in ('go', 'npm', 'npm-cache', 'uv')] + [os.path.join(LA, 'uv'), os.path.join(LA, 'pip'), os.path.join(LA, 'pypa'), os.path.join(LA, 'pnpm'), os.path.join(RA, 'Python'), os.path.join(H, '.local')]
    DIRS += [os.path.join(H, d) for d in ('go', '.npmrc', '.gitconfig', 'setup-pnpm', '.gnupg', '.pnpm-store', '.cache')]
else:
    DIRS = [os.path.join(H, d) for d in ('.npm', '.pnpm-store', '.cache/golangci-lint', '.cache/go-build', '.config/go', 'go',
                                         '.gnupg', 'setup-pnpm', '.local/share/pnpm', '.gitconfig', '.npmrc', '.cache/lci/toolcache',
                                         'golangci-lint', '.cache/uv', '.local/share/uv', '.local/bin', '.cache/pre-commit', '.cache/pip', '.deno', '.cache/deno', '.local/share/virtualenv', '.config/markdownlint', '.cache/node')]
    DIRS += [os.path.join(H, d) for d in os.listdir(H) if d.startswith('golangci-lint')]


def main():
    cmd, stamp = sys.argv[1], sys.argv[2]
    if cmd == 'stamp':
        open(stamp, 'w').write(str(time.time()))
        print('stamp', time.strftime('%Y-%m-%d %H:%M:%S'))
        return
    t0 = float(open(stamp).read())
    print('since', time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(t0)))
    for d in DIRS:
        if not os.path.exists(d):
            continue
        hits = []
        if os.path.isfile(d):
            if os.path.getmtime(d) > t0:
                hits.append(d)
        else:
            for root, dirs, files in os.walk(d):
                for n in dirs + files:
                    p = os.path.join(root, n)
                    try:
                        if os.lstat(p).st_mtime > t0:
                            hits.append(p)
                    except OSError:
                        pass
        if hits:
            print(f'CHANGED {d}: {len(hits)}')
            for p in hits[:15]:
                print('   ', p, time.strftime('%H:%M:%S', time.localtime(os.lstat(p).st_mtime)))
    print('check done')


if __name__ == '__main__':
    main()
