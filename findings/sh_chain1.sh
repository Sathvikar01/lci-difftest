#!/bin/sh
# SH chain 1: main 138b83f2 legs for the issues of PR #651/#652 (one lci run at a time).
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
T=sh-main
for fx in tc-min-slotdot tc-min-slotmode; do
  python findings/sh_tool.py win $fx
  cp out/$T/$fx/windows.json out/$T/$fx/windows1.json
  python findings/sh_tool.py win $fx
done
python findings/sh_tool.py win tc-min-hashnames wz-min-runnum tg-min-drivewd
python findings/sh_tool.py wsl tc-min-rtmode
python findings/sh_tool.py both tl-min-sparsedash wx-v7-native zi-min-toolkit-cache td-min-trail td-min-long2 td-min-esc2 \
  ys-life2 ys-rem1 tb-min-stopesc th-min-held o-min-cmd-annot tk-min-dunder yb-min-reqdef tf-min-envname tf-min-envurl \
  xa-min-stepname ti-min-wsinput--min-d ti-min-wsinput--min-r
echo CHAIN1 DONE
