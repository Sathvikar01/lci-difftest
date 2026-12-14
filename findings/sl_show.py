"""Show GitHub vs lci (windows) markers of a fixture whose key matches a regex."""
import json, re, sys
fx, pat = sys.argv[1], sys.argv[2]
host = sys.argv[3] if len(sys.argv) > 3 else "windows"
g = json.load(open(f"out/{fx}/gh.json", encoding="utf-8"))["jobs"]
w = json.load(open(f"out/{fx}/{host}.json", encoding="utf-8"))["jobs"]
for name, gj in g.items():
    wj = w.get(name, {})
    gm, wm = gj.get("markers") or {}, (wj.get("markers") or {}) if isinstance(wj, dict) else {}
    for k in sorted(set(gm) | set(wm)):
        if re.search(pat, k):
            a, b = gm.get(k), wm.get(k)
            print(("  " if a == b else "* ") + f"{name} {k}: gh={a!r} lci={b!r}")
