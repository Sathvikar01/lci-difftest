# rl difftest: a step process that records the signals it gets.
# argv: tag mode [seconds]   (mode deaf: log and go on; mode clean: the first INT runs a 12 s cleanup)
import os
import signal
import sys
import time

tag, mode = sys.argv[1], sys.argv[2]
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 100
f = os.path.join(os.environ["RUNNER_TEMP"], "rl_sigs")
first = [None]


def log(s):
    with open(f, "a") as fh:
        fh.write(tag + ":" + s + ",")


def bucket(d):
    return str(round(d / 2.5) * 2.5)


def handler(name):
    def fn(signum, frame):
        now = time.time()
        if first[0] is None:
            first[0] = now
            log("first=%.3f" % now)
        log("%s@%s" % (name, bucket(now - first[0])))
        print("DIFF::%s_got_%s=1" % (tag, name), flush=True)
        if mode == "clean" and name == "int":
            for i in range(1, 13):
                time.sleep(1)
                log("p%d" % i)
            log("cleandone")
            sys.exit(0)
    return fn


signal.signal(signal.SIGINT, handler("int"))
signal.signal(signal.SIGTERM, handler("term"))
if hasattr(signal, "SIGBREAK"):
    signal.signal(signal.SIGBREAK, handler("break"))
log("t0=%.3f" % time.time())
log("start")
end = time.time() + secs
while time.time() < end:
    time.sleep(1)
log("end")
