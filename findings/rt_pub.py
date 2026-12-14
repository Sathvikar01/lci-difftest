"""RT driver: publish fixtures with history, tags and submodule gitlinks, then run the harness.

Usage: python rt_pub.py subtgt                 push the submodule targets fx/rt-subtgt2, fx/rt-subtgt (once)
       python rt_pub.py all|publish|run <fixture>...
fixtures/<name>/rt.json: {"hist": N, "tags": {"c1": [k, "lw"|"ann"]},  k = 1..N (history commit) or "head"
                          "submodules": {"lib": {"url": "../lci-difftest.git", "extra": {"update": "none"}}}}
Tags are named fxtag-<fixture>-<suffix>; only fxtag-rt-* tags and fx/rt-* branches are pushed.
Gitlinks point at the tip of fx/rt-subtgt.
"""
import json, os, shutil, subprocess, sys, tempfile, time

HARNESS = r'D:\Coding\lci-difftest\harness'
sys.path.insert(0, HARNESS)
import difftest as dt  # noqa: E402

ENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
           GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid',
           GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
SCRATCH = os.path.join(os.environ['TEMP'], 'rt-scratch')
os.makedirs(SCRATCH, exist_ok=True)


def sh(args, **kw):
    return subprocess.run(args, check=True, capture_output=True, text=True, env=ENV, **kw).stdout


def push(g, refs):
    for attempt in range(3):
        try:
            sh(g + ['push', '-q', '--force', dt.URL] + refs)
            return
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(10)


def subtgt():
    tmp = tempfile.mkdtemp(prefix='rtsub-', dir=SCRATCH)
    g = ['git', '-C', tmp]
    sh(g + ['init', '-q', '-b', 'fx/rt-subtgt2'])
    sh(g + ['config', 'core.autocrlf', 'false'])
    open(os.path.join(tmp, 'inner.txt'), 'w').write('inner v1\n')
    sh(g + ['add', '-A'])
    sh(g + ['commit', '-qm', 'rt subtgt2'])
    inner = sh(g + ['rev-parse', 'HEAD']).strip()
    push(g, ['+refs/heads/fx/rt-subtgt2:refs/heads/fx/rt-subtgt2'])
    sh(g + ['checkout', '-q', '--orphan', 'fx/rt-subtgt'])
    sh(g + ['rm', '-rfq', '.'])
    for i in (1, 2, 3):
        open(os.path.join(tmp, 'sub.txt'), 'w').write(f'sub v{i}\n')
        if i == 3:
            open(os.path.join(tmp, '.gitmodules'), 'w').write(
                '[submodule "inner"]\n\tpath = inner\n\turl = ../lci-difftest\n')
            sh(g + ['update-index', '--add', '--cacheinfo', f'160000,{inner},inner'])
        sh(g + ['add', 'sub.txt'] + (['.gitmodules'] if i == 3 else []))
        sh(g + ['commit', '-qm', f'rt subtgt {i}'])
    tip = sh(g + ['rev-parse', 'HEAD']).strip()
    push(g, ['+refs/heads/fx/rt-subtgt:refs/heads/fx/rt-subtgt'])
    dt.rmtree_rw(tmp)
    print('subtgt', tip, 'inner', inner)


def remote_sha(ref):
    out = sh(['git', 'ls-remote', dt.URL, ref]).split()
    return out[0]


def publish(name):
    src = os.path.join(dt.ROOT, 'fixtures', name)
    rt = json.load(open(os.path.join(src, 'rt.json')))
    tmp = tempfile.mkdtemp(prefix='rtfx-', dir=SCRATCH)
    g = ['git', '-C', tmp]
    sh(g + ['init', '-q', '-b', 'fx/' + name])
    sh(g + ['config', 'core.autocrlf', 'false'])
    hist = []
    for i in range(1, rt.get('hist', 0) + 1):
        open(os.path.join(tmp, 'hist.txt'), 'w').write(f'hist v{i}\n')
        open(os.path.join(tmp, f'hist{i}.txt'), 'w').write(f'hist {i}\n')
        sh(g + ['add', '-A'])
        sh(g + ['commit', '-qm', f'rt hist {i}'])
        hist.append(sh(g + ['rev-parse', 'HEAD']).strip())
    shutil.copytree(src, tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns('rt.json', 'difftest.json'))
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(dt.ROOT, '.gitattributes'), tmp)
    subs = rt.get('submodules', {})
    if subs:
        tip = remote_sha('refs/heads/fx/rt-subtgt')
        text = ''
        for path, s in subs.items():
            text += f'[submodule "{path}"]\n\tpath = {path}\n\turl = {s["url"]}\n'
            for k, v in s.get('extra', {}).items():
                text += f'\t{k} = {v}\n'
        open(os.path.join(tmp, '.gitmodules'), 'w', newline='\n').write(text)
    sh(g + ['add', '-A'])
    # The gitlinks go in after the last add -A, which would drop them (no directory on disk).
    for path in subs:
        sh(g + ['update-index', '--add', '--cacheinfo', f'160000,{tip},{path}'])
    for f in rt.get('exec', []):
        sh(g + ['update-index', '--chmod=+x', f])
    sh(g + ['commit', '-qm', 'fixture ' + name])
    head = sh(g + ['rev-parse', 'HEAD']).strip()
    refs = ['refs/heads/fx/' + name]
    for suffix, (where, kind) in rt.get('tags', {}).items():
        t = f'fxtag-{name}-{suffix}'
        assert t.startswith('fxtag-rt-'), t
        target = head if where == 'head' else hist[int(where) - 1]
        if kind == 'ann':
            sh(g + ['tag', '-a', '-m', 'rt ' + t, t, target])
        else:
            sh(g + ['tag', t, target])
        refs.append('refs/tags/' + t)
    side = refs[1:]
    if side:
        push(g, [f'+{r}:{r}' for r in side])
    push(g, [f'+{refs[0]}:{refs[0]}'])
    dt.rmtree_rw(tmp)
    json.dump({'name': name, 'branch': 'fx/' + name, 'sha': head, 'pushed': time.time(), 'refs': refs},
              open(os.path.join(dt.out_dir(name), 'meta.json'), 'w'), indent=1)
    print('published', name, head[:10], refs)


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    return int(out or 0)


def wait_mem():
    waited = 0
    while True:
        m = free_mb()
        if m >= 1500:
            print(f'memory: free {m} MB' + (f' (waited {waited}s)' if waited else ''), flush=True)
            return
        time.sleep(30)
        waited += 30


def run(names):
    for n in names:
        wait_mem()
        dt.win(n)
    for n in names:
        wait_mem()
        dt.linux(n)
    for n in names:
        dt.gh(n)
        dt.compare(n)
        print(open(os.path.join(dt.out_dir(n), 'report.md'), encoding='utf-8').read())


def main():
    cmd, names = sys.argv[1], sys.argv[2:]
    if cmd == 'subtgt':
        subtgt()
        return
    if cmd in ('all', 'publish'):
        for n in names:
            publish(n)
    if cmd in ('all', 'run'):
        run(names)


main()
