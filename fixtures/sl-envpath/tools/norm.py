"""Read key=value files from RUNNER_TEMP/slv and print them as DIFF markers.

Paths that differ between GitHub and lci (temp dir, workspace, user dir, script
file names, program dirs) are replaced with tokens first.
"""
import json
import os
import re
import sys


def variants(p):
    p = p.rstrip("\\/")
    out = {p, p.replace("\\", "/")}
    if len(p) > 2 and p[1] == ":":
        posix = "/" + p[0].lower() + p[2:].replace("\\", "/")
        out.add(posix)
        out.add("/" + p[0].upper() + p[2:].replace("\\", "/"))
    return sorted(out, key=len, reverse=True)


def norm(s):
    reps = []
    for name, tok in (("RUNNER_TEMP", "<RT>"), ("GITHUB_WORKSPACE", "<WS>"), ("TEMP", "<TMP>"),
                      ("USERPROFILE", "<UP>"), ("RUNNER_TOOL_CACHE", "<TC>")):
        v = os.environ.get(name)
        if v:
            for x in variants(v):
                reps.append((x, tok))
    reps.sort(key=lambda r: len(r[0]), reverse=True)
    for x, tok in reps:
        s = re.sub(re.escape(x), tok, s, flags=re.I)
    # script file names: GUID on GitHub, step-<n> in lci
    s = re.sub(r"(<RT>[\\/])[^\\/\"' ]+?(\.(cmd|ps1|py|sh))?(?=[\"' ]|$)", r"\1S\2", s)
    # program paths: keep the lower-case base name
    s = re.sub(r"[A-Za-z]:\\[^\"]*\\([A-Za-z0-9_.]+\.exe)", lambda m: m.group(1).lower(), s)
    s = s.replace(",", ";").replace(":", "<c>").replace("\r", "<CR>")
    return s


def main():
    d = os.path.join(os.environ["RUNNER_TEMP"], "slv")
    if os.path.isdir(d):
        for f in sorted(os.listdir(d)):
            case = f.rsplit(".", 1)[0]
            raw = open(os.path.join(d, f), "rb").read()
            if raw.startswith(b"\xff\xfe"):
                text = raw.decode("utf-16")
            else:
                text = raw.decode("utf-8", "replace")
            for line in text.splitlines():
                k, sep, v = line.partition("=")
                if not sep:
                    k, v = "line", line
                print(f"DIFF::{case}_{k.strip()}={norm(v.strip())}")
    st = os.environ.get("STEPS_JSON")
    if st:
        for k, v in sorted(json.loads(st).items()):
            print(f"DIFF::o_{k}={v.get('outcome')}")


if __name__ == "__main__":
    sys.exit(main())
