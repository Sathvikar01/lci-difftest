#!/bin/sh
# SH chain 4: #99 sub-items, #215, #127, #45, #209 (main 138b83f2).
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
python findings/sh_tool.py wsl uq-min-go
python findings/sh_tool.py --base wsl uq-min-go
python findings/sh_tool.py both vq-fc3 tf-env zp-min-mask-warnings wx-inputs xf-min-cancel-signal
python findings/sh_wr.py win; python findings/sh_wr.py wsl; python findings/sh_wr.py compare
echo "== 45 win"; bash findings/sh_45.sh "$TEMP/sh-bin/lci.exe" "$TEMP/sh-45"
echo "== 209 win"; bash findings/sh_209.sh "$TEMP/sh-bin/lci.exe" "$TEMP/sh-209" fixtures/zx-min-gitglobal
MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/sh_chain4w.sh
echo CHAIN4 DONE
