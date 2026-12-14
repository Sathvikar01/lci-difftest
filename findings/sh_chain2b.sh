cd /d/Coding/lci-difftest || exit 1
export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576
SH_FORCE=1 SH_SHA=93282fb92e2814ca3bb35834a19f229099e345c0 python findings/sh_tool.py win ti-disp--ws-opt ti-disp--ws-bool \
  ti-disp--ws-choice ti-disp--ws-num ti-disp--ws-req-tab ti-disp--ws-req-nbsp ti-disp--ws-req-zwsp ti-disp--ws-req-bool \
  ti-disp--ws-req-choice ti-disp--req-ws ti-disp--g2 ti-disp--def
echo CHAIN2B DONE
