"""xq_tag.py with `--parallel 1` added to the lci args.
Usage (from D:\\Coding\\lci-difftest): python findings/sy_tagpush.py <fixture> <tag>"""
import concurrent.futures as cf, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import xq_tag as x  # noqa: E402

d = x.d


def win(name, tag):
    m = d.meta(name)
    out = os.path.join(d.out_dir(name), 'windows.json')
    subprocess.run([sys.executable, os.path.join(HERE, 'xq_local.py'), d.URL, tag, m['sha'], out, '--tag', tag,
                    '--parallel', '1'], check=True,
                   env=dict(os.environ, XQ_TAG=tag, PATH=os.path.expanduser('~/.cargo/bin') + os.pathsep + os.environ['PATH']))
    print('win done', flush=True)


def linux(name, tag):
    m = d.meta(name)
    out = d.wsl_path(os.path.join(d.out_dir(name), 'linux.json'))
    script = d.wsl_path(os.path.join(HERE, 'xq_local.py'))
    cmd = (f'export PATH={d.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; export XQ_TAG={tag}; cd ~; '
           f"python3 '{script}' '{d.URL}' '{tag}' '{m['sha']}' '{out}' --tag '{tag}' --parallel 1")
    subprocess.run(['wsl', '-d', d.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux done', flush=True)


if __name__ == '__main__':
    name, tag = sys.argv[1], sys.argv[2]
    x.publish_tag(name, tag, 'fresh')
    with cf.ThreadPoolExecutor(2) as ex:
        futs = [ex.submit(d.gh, name)]
        for fn in (win, linux):  # one lci run at a time
            try:
                fn(name, tag)
            except Exception as e:
                print('ERROR', e, flush=True)
        for f in futs:
            f.result()
    d.compare(name)
