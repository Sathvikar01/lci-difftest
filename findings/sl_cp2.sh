#!/bin/sh
# SL repro: two lci runs that share one console (Windows). Run A starts first and ends
# while run B still runs; B's later steps get the old OEM code page (437), not 65001.
# Usage (Git Bash, from a console with code page 437): sh findings/sl_cp2.sh
S="$TEMP/sl-cp2"
rm -rf "$S"; mkdir -p "$S/a/.github/workflows" "$S/b/.github/workflows" || exit 1
cat > "$S/a/.github/workflows/a.yml" <<'EOF'
name: a
on: push
jobs:
  a:
    runs-on: windows-latest
    steps:
      - shell: cmd
        run: ping -n 4 127.0.0.1 >nul
      - shell: cmd
        run: for /f "tokens=2 delims=:." %%a in ('chcp') do echo DIFF::a_chcp=%%a
EOF
cat > "$S/b/.github/workflows/b.yml" <<'EOF'
name: b
on: push
jobs:
  b:
    runs-on: windows-latest
    steps:
      - shell: cmd
        run: for /f "tokens=2 delims=:." %%a in ('chcp') do echo DIFF::b1_chcp=%%a
      - shell: cmd
        run: ping -n 9 127.0.0.1 >nul
      - shell: cmd
        run: for /f "tokens=2 delims=:." %%a in ('chcp') do echo DIFF::b3_chcp=%%a
EOF
for r in a b; do (cd "$S/$r" && git init -q -b main && git add -A && git -c user.name=x -c user.email=x@x commit -qm i) || exit 1; done
echo "console before: $(chcp.com)"
(cd "$S/a" && lci run --json --no-cache > out.json) &
(ping -n 2 127.0.0.1 >/dev/null; cd "$S/b" && lci run --json --no-cache > out.json)
wait
echo "console after: $(chcp.com)"
for r in a b; do
  d=$(python -c "import json,sys;print(json.load(open(sys.argv[1]))['result']['log_dir'])" "$S/$r/out.json")
  grep -rh "DIFF::" "$d" | grep -v '"name"' | sed 's/.*DIFF::/DIFF::/' | sort -u
done
rm -rf "$S"
