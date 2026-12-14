#!/usr/bin/env python3
"""SZ: harness `gh` + `compare` with a 120 s limit per job-log download (a log that GitHub cannot serve,
such as the stack-overflow `rec` job of sz-comp1, is left empty). Usage: python findings/sz_gh.py <fixture>..."""
import os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'harness'))
import difftest  # noqa: E402

_sh = difftest.sh


def sh(cmd, **kw):
    if any(str(c).endswith('/logs') for c in cmd):
        try:
            return _sh(cmd, timeout=120, **kw)
        except subprocess.TimeoutExpired:
            print('log timeout:', cmd[-1])
            return ''
    return _sh(cmd, **kw)


difftest.sh = sh
for n in sys.argv[1:]:
    difftest.gh(n)
    difftest.compare(n)
