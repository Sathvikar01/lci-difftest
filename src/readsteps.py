"""Print DIFF:: markers for steps (WW_STEPS = toJSON(steps)), WW_* env and ww PATH entries."""
import json
import os

steps = json.loads(os.environ.get("WW_STEPS", "{}"))
for sid in sorted(steps):
    s = steps[sid]
    outs = json.dumps(s.get("outputs", {}), sort_keys=True, separators=(",", "="))
    outs = outs.replace(":", "=").replace(",", ";")
    print("DIFF::st_%s=%s|%s" % (sid, s.get("outcome"), outs), flush=True)
for k in sorted(os.environ):
    if k.startswith("WW_") and k not in ("WW_STEPS",):
        print("DIFF::env_%s=%s" % (k, json.dumps(os.environ[k])), flush=True)
for k in ("ACTIONS_ALLOW_UNSECURE_COMMANDS", "ACTIONS_ALLOW_UNSECURE_STOPCOMMAND_TOKENS"):
    print("DIFF::env_%s=%s" % (k, json.dumps(os.environ.get(k))), flush=True)
ents = [p for p in os.environ.get("PATH", "").split(os.pathsep) if "wwp" in p]
print("DIFF::path_ww=%s" % json.dumps(ents).replace(":", "_").replace(",", ";"), flush=True)
