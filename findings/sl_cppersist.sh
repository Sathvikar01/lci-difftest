#!/bin/sh
# SL repro: a step that runs `chcp 437` changes the code page of every later step of the run
# (lci steps share lci's console); GitHub gives each step 65001 (fixture sl-min-cpstep).
# Usage (Git Bash on Windows): sh findings/sl_cppersist.sh
S="$TEMP/sl-cpp"
rm -rf "$S"; mkdir -p "$S/.github/workflows" || exit 1
cp "$(dirname "$0")/../fixtures/sl-min-cpstep/.github/workflows/"*.yml "$S/.github/workflows/" || exit 1
(cd "$S" && git init -q -b main && git add -A && git -c user.name=x -c user.email=x@x commit -qm i) || exit 1
echo "console before: $(chcp.com)"
(cd "$S" && lci run --json --no-cache --os-policy strict --parallel 1 > out.json)
echo "lci exit: $?"
echo "console after: $(chcp.com)"
d=$(python -c "import json,sys;print(json.load(open(sys.argv[1]))['result']['log_dir'])" "$S/out.json")
grep -rh "DIFF::" "$d" | grep -v '"name"' | sed 's/.*DIFF::/DIFF::/' | sort -u
rm -rf "$S"
