"""RB driver: publish fixtures with extra commits/tags/branches, then run difftest win/linux/gh/compare.

Usage: python rb_pub.py all|publish|run <fixture>...
fixtures/<name>/rb.json: {"commits": N, "tags": {"fxtag-rb-...": "head"|"root"|"root-annotated"|"head-annotated"},
                          "branches": {"fx/rb-...": "root"|"head"}}
Only fxtag-rb-* tags and fx/rb-* branches are pushed.
"""
import json, os, shutil, subprocess, sys, tempfile, time

HARNESS = r'D:\Coding\lci-difftest\harness'
sys.path.insert(0, HARNESS)
import difftest as dt  # noqa: E402

ENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
           GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid',
           GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def sh(args, **kw):
    return subprocess.run(args, check=True, capture_output=True, text=True, env=ENV, **kw).stdout


def publish(name):
    src = os.path.join(dt.ROOT, 'fixtures', name)
    rb = json.load(open(os.path.join(src, 'rb.json')))
    tmp = tempfile.mkdtemp(prefix='rbfx-')
    g = ['git', '-C', tmp]
    sh(g + ['init', '-q', '-b', 'fx/' + name])
    sh(g + ['config', 'core.autocrlf', 'false'])
    shas = []
    for i in range(1, rb.get('commits', 1)):
        open(os.path.join(tmp, f'hist{i}.txt'), 'w').write(f'hist {i}\n')
        sh(g + ['add', '-A'])
        sh(g + ['commit', '-qm', f'rb hist {i}'])
        shas.append(sh(g + ['rev-parse', 'HEAD']).strip())
    shutil.copytree(src, tmp, dirs_exist_ok=True, ignore=shutil.ignore_patterns('rb.json', 'difftest.json'))
    if not os.path.exists(os.path.join(tmp, '.gitattributes')):
        shutil.copy(os.path.join(dt.ROOT, '.gitattributes'), tmp)
    sh(g + ['add', '-A'])
    for f in rb.get('exec', []):
        sh(g + ['update-index', '--chmod=+x', f])
    sh(g + ['commit', '-qm', 'fixture ' + name])
    head = sh(g + ['rev-parse', 'HEAD']).strip()
    root = shas[0] if shas else head
    refs = ['refs/heads/fx/' + name]
    for t, where in rb.get('tags', {}).items():
        assert t.startswith('fxtag-rb-'), t
        target = head if where.startswith('head') else root
        if where.endswith('annotated'):
            sh(g + ['tag', '-a', '-m', 'rb ' + t, t, target])
        else:
            sh(g + ['tag', t, target])
        refs.append('refs/tags/' + t)
    for b, where in rb.get('branches', {}).items():
        assert b.startswith('fx/rb-'), b
        sh(g + ['branch', '-f', b, head if where == 'head' else root])
        refs.append('refs/heads/' + b)
    # Side refs first (tags, extra branches), then the fixture branch: its run starts after they exist.
    side = [r for r in refs[1:]]
    if side:
        sh(g + ['push', '-q', '--force', dt.URL] + [f'+{r}:{r}' for r in side])
    sh(g + ['push', '-q', '--force', dt.URL, f'+{refs[0]}:{refs[0]}'])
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
            if waited:
                print(f'memory: waited {waited}s, free {m} MB')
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
    if cmd in ('all', 'publish'):
        for n in names:
            publish(n)
    if cmd in ('all', 'run'):
        run(names)


main()
