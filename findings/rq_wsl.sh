#!/bin/bash
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
cd /tmp || exit 1
python3 /mnt/d/Coding/lci-difftest/findings/rq_tool.py local "$1" linux "$2" "$3"
