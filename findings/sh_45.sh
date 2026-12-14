#!/bin/bash
# SH: #45 repro (corepack enable leaks pnpm/yarn into the tool cache), private tool cache and state.
# usage: bash sh_45.sh <lci binary> <scratch dir>   (Git Bash on Windows, or WSL)
L="$1"; D="$2"
[ -n "$L" ] && [ -n "$D" ] || { echo "usage: sh_45.sh <lci> <dir>"; exit 2; }
rm -rf "$D"; mkdir -p "$D/repo/.github/workflows" || exit 1
export LCI_TOOL_CACHE="$D/tools" LCI_STATE_DIR="$D/state" LCI_ACTIONS_DIR="$D/actions"
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
cd "$D/repo" || exit 1
cat > .github/workflows/a.yml <<'EOF'
name: a
on: push
jobs:
  enable:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - shell: bash
        run: corepack enable && echo "DIFF::enabled=yes"
EOF
cat > .github/workflows/b.yml <<'EOF'
name: b
on: push
jobs:
  check:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - shell: bash
        run: |
          n=$(dirname "$(command -v node)")
          for t in pnpm yarn corepack; do
            if [ -e "$n/$t" ] || [ -e "$n/$t.cmd" ]; then echo "DIFF::${t}_beside_node=yes"; else echo "DIFF::${t}_beside_node=no"; fi
          done
          echo "DIFF::pnpm_on_path=$(command -v pnpm >/dev/null && echo yes || echo no)"
EOF
git init -q -b main . && git -c user.name=fx -c user.email=fx@example.invalid add -A && \
  git -c user.name=fx -c user.email=fx@example.invalid commit -qm sh45 || exit 1
marks() { grep -rhao "DIFF::[a-z_]*=[a-z]*" "$LCI_STATE_DIR"/runs/*/ 2>/dev/null | sort -u | tr '\n' ' '; echo; }
"$L" version
"$L" run --json --no-cache --parallel 1 --workflow b.yml > "$D/b1.json"; echo "b1: $(marks)"
rm -rf "$LCI_STATE_DIR/runs"
"$L" run --json --no-cache --parallel 1 --workflow a.yml > "$D/a.json"; echo "a: $(marks)"
rm -rf "$LCI_STATE_DIR/runs"
"$L" run --json --no-cache --parallel 1 --workflow b.yml > "$D/b2.json"; echo "b2: $(marks)"
echo "tool cache node bin entries named pnpm/yarn:"
find "$LCI_TOOL_CACHE/node" -maxdepth 4 \( -iname 'pnpm*' -o -iname 'yarn*' \) 2>/dev/null | sed "s#$D#<D>#"
echo SH45 DONE
