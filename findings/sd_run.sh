#!/bin/sh
# SD driver: publish, then lci on Windows, then lci in WSL (one lci run at a time), then GitHub, then compare.
# usage (from D:\Coding\lci-difftest): sh findings/sd_run.sh <fixture>...
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
mem() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)' | tr -d '\r'; }
python harness/difftest.py publish "$@" || exit 1
for f in "$@"; do
  echo "free commit MB before win $f: $(mem)"
  python harness/difftest.py win "$f"
done
for f in "$@"; do
  echo "free commit MB before linux $f: $(mem)"
  python harness/difftest.py linux "$f"
done
python harness/difftest.py gh "$@"
python harness/difftest.py compare "$@"
