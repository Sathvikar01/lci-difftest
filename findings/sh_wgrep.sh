#!/bin/bash
# usage: sh_wgrep.sh <runs-dir> <word-in-result.json> [lines]: setup/error/warning lines of the step logs of the newest run that mentions the word
R="$1"; d=$(grep -l "$2" "$R"/*/result.json 2>/dev/null | tail -1 | xargs -r dirname); echo "run ${d##*/}"
grep -rh -E 'actions/setup|##\[error\]|##\[warning\]|##\[notice\]|not found|DIFF::' "$d" --include=*.log | cut -c1-240 | head -"${3:-30}"
