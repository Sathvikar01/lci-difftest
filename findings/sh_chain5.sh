#!/bin/sh
# SH chain 5: more #99 sub-items (matcher warnings, timeout errors, setup-java warning, um-opts) on main 138b83f2.
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
python findings/sh_tool.py both va-match ym-matchcmd ye-steptm2 zm-min-setupjava-v4-warn um-opts
MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*' wsl -d Ubuntu-26.04 bash /mnt/d/Coding/lci-difftest/findings/sh_chain4w.sh \
  "$(cygpath -m "$TEMP")/sh-bin/lci-linux"
echo CHAIN5 DONE
