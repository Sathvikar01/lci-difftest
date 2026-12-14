#!/bin/sh
# SH chain 2: PR #652 issue fixtures (sd/sb), broad sd fixtures, #635 dispatch cases (main 138b83f2).
cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
python findings/sh_tool.py both sd-min-nodein sd-min-nodever sd-min-nodefile sd-min-pydef sd-min-pyold sd-min-pytoml \
  sd-min-javaold sd-min-goarch sb-min-rxover sb-rx sb-rx2 sd-nodeold sd-pyold sd-javaold sd-archold sd-pyenv
python findings/sh_tool.py win ti-disp--ws-opt ti-disp--ws-bool ti-disp--ws-choice ti-disp--ws-num ti-disp--ws-req-tab \
  ti-disp--ws-req-nbsp ti-disp--ws-req-zwsp ti-disp--ws-req-bool ti-disp--ws-req-choice ti-disp--wsdef ti-disp--wsreq \
  ti-disp--req-ws ti-disp--g2 ti-disp--def
# #99 pieces: missing shell annotation, summary read errors, fail-fast cancel annotation
python findings/sh_tool.py wsl th-min-flock
python findings/sh_tool.py both vd-shell va-min-sumread
SH_PARALLEL=2 python findings/sh_tool.py both o-ff
echo CHAIN2 DONE
