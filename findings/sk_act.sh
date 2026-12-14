#!/bin/bash
# SK: remote action whose branch ref moves between two lci runs at the same commit (task cache declared,
# remote_actions: true). Windows (Git Bash). State: %TEMP%\sk-state\act. Pushes fx/sk-act (action) and
# fx/sk-actuse (the fixture, after the move, for the GitHub run).
set -u
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
export GIT_AUTHOR_NAME=difftest GIT_AUTHOR_EMAIL=difftest@example.invalid GIT_COMMITTER_NAME=difftest GIT_COMMITTER_EMAIL=difftest@example.invalid
URL=https://github.com/sankalphs/lci-difftest.git
FX=/d/Coding/lci-difftest/fixtures/sk-act
W="$TEMP/sk-work"
ST="$TEMP/sk-state/act"
OUT=/d/Coding/lci-difftest/out/sk/sk-act
mkdir -p "$W" "$OUT"
rm -rf "$W/act-pub" "$W/act-use" "$ST"
mkdir -p "$ST"
# Action A1
git init -q -b fx/sk-act "$W/act-pub" || exit 1
cp "$FX/act/action.yml" "$W/act-pub/"
git -C "$W/act-pub" add -A && git -C "$W/act-pub" commit -q -m "sk-act A1" || exit 1
git -C "$W/act-pub" push -q --force "$URL" HEAD:refs/heads/fx/sk-act || exit 1
echo "A1 $(git -C "$W/act-pub" rev-parse HEAD)"
# Fixture repo
git init -q -b fx/sk-actuse "$W/act-use" || exit 1
cp -r "$FX/c1/." "$W/act-use/"
git -C "$W/act-use" config core.autocrlf false
git -C "$W/act-use" add -A && git -C "$W/act-use" commit -q -m "fixture sk-act c1" || exit 1
git -C "$W/act-use" remote add origin "$URL"
echo "C1 $(git -C "$W/act-use" rev-parse HEAD)"
cd "$W/act-use" || exit 1
LCI_STATE_DIR="$ST" lci run --json --parallel 1 > "$OUT/run1.json"; echo "run1 exit $?"
# Move the branch: A2 prints v2 and fails
sed -i 's/SK_ACT_V: v1/SK_ACT_V: v2/' "$W/act-pub/action.yml"
git -C "$W/act-pub" commit -q -am "sk-act A2" || exit 1
git -C "$W/act-pub" push -q "$URL" HEAD:refs/heads/fx/sk-act || exit 1
echo "A2 $(git -C "$W/act-pub" rev-parse HEAD)"
LCI_STATE_DIR="$ST" lci run --json --parallel 1 > "$OUT/run2.json"; echo "run2 exit $?"
# GitHub run of the same fixture commit after the move
git -C "$W/act-use" push -q --force "$URL" HEAD:refs/heads/fx/sk-actuse || exit 1
echo pushed fixture
cd "$TEMP" || exit 1
rm -rf "$W/act-pub" "$W/act-use"
