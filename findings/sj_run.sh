#!/bin/sh
# SJ driver: sh findings/sj_run.sh <fixture>...  (from D:\Coding\lci-difftest)
# publish, then per fixture: lci Windows, leftover check, lci WSL, leftover check; then GitHub + compare.
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
SCR=$(cd "$(dirname "$0")" && pwd -W | sed "s|^\([A-Za-z]\):|/\L\1|")
python harness/difftest.py publish "$@" || exit 1
mem() { powershell.exe -NoProfile -Command '$o=Get-CimInstance Win32_OperatingSystem; [int]($o.FreeVirtualMemory/1024)'; }
for fx in "$@"; do
  echo "== $fx free commit MB: $(mem)"
  python harness/difftest.py win "$fx"
  echo "== $fx Windows leftovers (sjbg_):"
  powershell.exe -NoProfile -Command 'Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -match "sjbg\.py|sleep(\.exe)?.? 120" -and $_.Name -notin @("powershell.exe","bash.exe","grep.exe") } | ForEach-Object { "{0} {1} {2}" -f $_.ProcessId, $_.Name, ($_.CommandLine -replace ".*(sjbg_\w+).*", "$1") }'
  echo "== $fx free commit MB: $(mem)"
  python harness/difftest.py linux "$fx"
  echo "== $fx WSL leftovers (sjbg_):"
  MSYS_NO_PATHCONV=1 wsl -d Ubuntu-26.04 bash "$(echo "$SCR" | sed 's#^/\([a-z]\)/#/mnt/\1/#')/sj_wslleft.sh"
done
python harness/difftest.py gh "$@"
python harness/difftest.py compare "$@"
for fx in "$@"; do cat "out/$fx/report.md"; done
