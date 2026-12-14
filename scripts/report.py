# rl difftest: print what the signal file holds for one tag as DIFF markers.
# argv: tag   env: OC (outcome/conclusion), JS (job.status), DUR=1 to print the time since t0
import os
import re
import sys
import time

tag = sys.argv[1]
f = os.path.join(os.environ["RUNNER_TEMP"], "rl_sigs")
try:
    raw = open(f).read()
except FileNotFoundError:
    raw = ""
seq, maxp, t0, first = [], 0, None, None
for e in raw.split(","):
    if not e.startswith(tag + ":"):
        continue
    v = e[len(tag) + 1:]
    if v.startswith("t0="):
        t0 = float(v[3:])
    elif v.startswith("first="):
        first = float(v[6:])
    elif re.fullmatch(r"p\d+", v):
        maxp = max(maxp, int(v[1:]))
    else:
        seq.append(v)


def pb(n):
    if n == 0:
        return "0"
    if n <= 5:
        return "1-5"
    if n <= 8:
        return "6-8"
    if n <= 11:
        return "9-11"
    return "12"


def db(d):
    for lim, name in ((5, "lt5"), (9, "5-9"), (13, "9-13"), (17, "13-17"), (22, "17-22")):
        if d < lim:
            return name
    return "gt22"


now = time.time()
print("RAW::%s %s now=%.3f" % (tag, ",".join(e for e in raw.split(",") if e.startswith(tag + ":")), now))
print("DIFF::%s_seq=%s" % (tag, "|".join(seq)))
print("DIFF::%s_progress=%s" % (tag, pb(maxp)))
print("DIFF::%s_sincesig=%s" % (tag, db(now - first) if first else "none"))
if os.environ.get("DUR") and t0:
    d = now - t0
    print("DIFF::%s_dur=%s" % (tag, "lt58" if d < 58 else ("gt90" if d > 90 else str(int((d - 58) // 4) * 4 + 58) + "+")))
for k in ("OC", "JS", "X1", "X2"):
    if k in os.environ:
        print("DIFF::%s_%s=%s" % (tag, k.lower(), os.environ[k]))
