#!/bin/sh
# SH chain 3: regression sweep in the areas PR #651/#652 changed (main 138b83f2). Base runs only for diffs.
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
python findings/sh_tool.py both sb-echo sb-comp sb-node sb-jout sb-anncap sb-ws sb-echo2 vl-min-rx vj-min-pwdmask \
  uq-min-node uq-min-py uq-min-go uq-min-co wy-min-pipmajor \
  ys-life1 ys-min-prepost ys-min-nestpost wp-min-comppost vs-min-outctx \
  wc-legenv wc-legs vv-min-hang td-mut td-min-long3 \
  te-steps2 te-jobs wd-fc2 th-fc1 tb-stop tk-min-misc tk-ids xa-min-jobname-expr xa-min-stepname-fail xs-ctx wz-gs ta-min-rev xa-min-longname xa-names
echo CHAIN3 DONE
