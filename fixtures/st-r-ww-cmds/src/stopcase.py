"""Write a stop-commands case to stdout, one line per write.

usage: stopcase.py <mode> [token]
  stop   <token>: ::stop-commands::<token>, a, resume ::<token>::, b
  empty        : ::stop-commands:: (empty token), a, b
  unreg  <name>: ::stop-commands::<name>, resume with ::<name>::, then the same
                 command again (set-output / warning)
  mask   <tok> : ::add-mask::<tok>, then stop/resume with it
"""
import sys


def w(s):
    sys.stdout.write(s + "\n")
    sys.stdout.flush()


mode = sys.argv[1]
tok = sys.argv[2] if len(sys.argv) > 2 else ""
if mode == "mask":
    w("::add-mask::" + tok)
    mode = "stop"
if mode == "stop":
    w("::stop-commands::" + tok)
    w("::set-output name=a::1")
    w("::" + tok + "::")
    w("::set-output name=b::1")
elif mode == "empty":
    w("::stop-commands::")
    w("::set-output name=a::1")
    w("::warning::ww-empty-after")
    w("::set-output name=b::1")
elif mode == "unreg":
    w("::stop-commands::" + tok)
    w("::set-output name=a::1")
    w("::" + tok + "::ww-resume-" + tok)
    w("::set-output name=b::1")
    w("::warning::ww-unreg-after-" + tok)
elif mode == "plain":
    w("::set-output name=c::1")
    w("::warning::ww-plain-" + tok)
