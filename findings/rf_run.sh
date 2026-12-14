#!/bin/sh
# rf driver: publish, then lci Windows and WSL one run at a time, then GitHub, then compare.
# Usage: sh rf_run.sh <fixture>...   (env SKIP_PUBLISH=1, SKIP_LINUX=1)
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
mem() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)' | tr -d '\r'; }
[ -n "$SKIP_PUBLISH" ] || python harness/difftest.py publish "$@" || exit 1
for f in "$@"; do
  m=$(mem); echo "free commit MB before win $f: $m"
  if [ "$m" -lt 1500 ]; then echo "LOW MEMORY, stop"; exit 3; fi
  python harness/difftest.py win "$f"
  if [ -z "$SKIP_LINUX" ]; then
    m=$(mem); echo "free commit MB before linux $f: $m"
    if [ "$m" -lt 1500 ]; then echo "LOW MEMORY, stop"; exit 3; fi
    python harness/difftest.py linux "$f"
  fi
done
python harness/difftest.py gh "$@"
python harness/difftest.py compare "$@"
