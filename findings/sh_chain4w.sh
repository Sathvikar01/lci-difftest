#!/bin/bash
# SH chain 4, WSL part: #45 and #209 with the main build (/tmp/sh-bin/lci).
# usage: bash sh_chain4w.sh <path of lci-linux under /mnt>
cd /mnt/d/Coding/lci-difftest || exit 1
[ -x /tmp/sh-bin/lci ] || { mkdir -p /tmp/sh-bin && cp "$(wslpath "$1")" /tmp/sh-bin/lci && chmod +x /tmp/sh-bin/lci; } || exit 1
/tmp/sh-bin/lci version || exit 1
echo "== 45 wsl"; bash findings/sh_45.sh /tmp/sh-bin/lci /var/tmp/sh-45
echo "== 209 wsl"; bash findings/sh_209.sh /tmp/sh-bin/lci /var/tmp/sh-209 fixtures/zx-min-gitglobal
