"""A toy linter: every line with TODO is an error, FIXME a warning, NOTE a notice.

Planted: the lint files have more than 50 hits; exit 1 when there is an error.
"""
import sys

bad = 0
for path in sys.argv[1:]:
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            for word, level in (("TODO", "error"), ("FIXME", "warning"), ("NOTE", "notice")):
                if word in line:
                    print("::%s file=%s,line=%d,col=%d,title=lint %s::%s at %d" % (level, path, n, line.index(word) + 1, word, word, n), flush=True)
                    bad += level == "error"
sys.exit(1 if bad else 0)
