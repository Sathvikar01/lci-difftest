#!/bin/sh
# SO driver: publish, then lci on Windows, then lci in WSL (one lci run at a time), then GitHub, then compare.
# Waits while free commit memory is under 1500 MB (checked every 30 s, noted in the log).
# usage (from D:\Coding\lci-difftest): sh findings/so_run.sh <fixture>...
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
mem() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)' | tr -d '\r'; }
waitmem() {
  m=$(mem)
  while [ "$m" -lt 1500 ]; do
    echo "free commit MB $m < 1500: waiting"
    sleep 30
    m=$(mem)
  done
  echo "free commit MB before $1: $m"
}
python harness/difftest.py publish "$@" || exit 1
for f in "$@"; do
  waitmem "win $f"
  python harness/difftest.py win "$f"
done
for f in "$@"; do
  waitmem "linux $f"
  python harness/difftest.py linux "$f"
done
python harness/difftest.py gh "$@"
python harness/difftest.py compare "$@"
