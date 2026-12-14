"""RT: rerun a published fixture with another lci build (e.g. main 138b83f2) and compare with its GitHub run.

Usage: python rt_main.py <fixture> <win_lci_exe> <linux_lci_path> [lci args...]
Writes out/<fixture>-main/{meta,gh,windows,linux}.json and report.md (needs out/<fixture>/gh.json).
"""
import json, os, shutil, subprocess, sys

HARNESS = r'D:\Coding\lci-difftest\harness'
sys.path.insert(0, HARNESS)
import difftest as dt  # noqa: E402


def main():
    name, wexe, lexe = sys.argv[1:4]
    extra = sys.argv[4:]
    new = name + '-main'
    src, dst = dt.out_dir(name), dt.out_dir(new)
    for f in os.listdir(src):
        if f == 'meta.json' or f.startswith('gh'):
            shutil.copy(os.path.join(src, f), dst)
    m = dt.meta(name)
    local = os.path.join(dt.ROOT, 'harness', 'local.py')
    env = dict(os.environ, LCI=wexe, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer',
               GIT_CONFIG_VALUE_0='1048576')
    subprocess.run([sys.executable, local, dt.URL, m['branch'], m['sha'], os.path.join(dst, 'windows.json')] + extra,
                   check=True, env=env)
    print('win done', flush=True)
    args = ' '.join("'" + a + "'" for a in extra)
    out = dt.wsl_path(os.path.join(dst, 'linux.json'))
    cmd = (f'export PATH={dt.LINUX_PATH}; export DIFFTEST_WORK=$HOME/difftest-work; export LCI={lexe}; cd ~; '
           f"python3 '{dt.wsl_path(local)}' '{dt.URL}' '{m['branch']}' '{m['sha']}' '{out}' {args}")
    subprocess.run(['wsl', '-d', dt.DISTRO, '--cd', '~', '-e', 'bash', '-c', cmd], check=True,
                   env=dict(os.environ, MSYS_NO_PATHCONV='1'))
    print('linux done', flush=True)
    fdir = os.path.join(dt.ROOT, 'fixtures', new)
    os.makedirs(fdir, exist_ok=True)
    cfg = dt.cfg(name)
    json.dump(cfg, open(os.path.join(fdir, 'difftest.json'), 'w'))
    dt.compare(new)
    shutil.rmtree(fdir)
    print(open(os.path.join(dst, 'report.md'), encoding='utf-8').read())


main()
