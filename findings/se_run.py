"""Run difftest fixtures with one lci run at a time: publish, win, linux (sequential), gh, compare.
Usage: python se_run.py [--skip-publish] [--only win|linux] fx..."""
import os, subprocess, sys, time

sys.path.insert(0, 'D:/Coding/lci-difftest/harness')
os.chdir('D:/Coding/lci-difftest')
os.environ.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
import difftest as d  # noqa: E402


def free_mb():
    out = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
                          '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'],
                         capture_output=True, text=True).stdout.strip()
    try:
        return int(out)
    except ValueError:
        return 99999


def wait_mem():
    waited = 0
    while free_mb() < 1500:
        if waited == 0:
            print('LOW MEMORY: waiting', flush=True)
        time.sleep(30)
        waited += 30
    if waited:
        print('waited', waited, 's for memory', flush=True)


args = sys.argv[1:]
skip_pub = '--skip-publish' in args
only = None
if '--only' in args:
    i = args.index('--only')
    only = args[i + 1]
    del args[i:i + 2]
names = [a for a in args if not a.startswith('--')]
if not skip_pub:
    for n in names:
        d.publish(n)
for n in names:
    for side in ('win', 'linux'):
        if only and side != only:
            continue
        wait_mem()
        try:
            getattr(d, side)(n)
        except Exception as e:
            print('ERROR', side, n, e, flush=True)
for n in names:
    try:
        d.gh(n)
    except Exception as e:
        print('ERROR gh', n, e, flush=True)
    d.compare(n)
