#!/bin/sh
# SN driver: publish, then lci on Windows, then lci in WSL (one lci run at a time), then GitHub, then compare.
# usage (from D:\Coding\lci-difftest): sh findings/sn_run.sh <fixture>...
# Stops (exit 3) when free commit memory is under 1500 MB before an lci run.
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
mem() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)' | tr -d '\r'; }
check() { m=$(mem); echo "free commit MB before $1: $m"; [ "$m" -ge 1500 ] || { echo "LOW MEMORY, stop"; exit 3; }; }
python harness/difftest.py publish "$@" || exit 1
for f in "$@"; do check "win $f"; python harness/difftest.py win "$f"; done
for f in "$@"; do check "linux $f"; python harness/difftest.py linux "$f"; done
python harness/difftest.py gh "$@"
python harness/difftest.py compare "$@"
