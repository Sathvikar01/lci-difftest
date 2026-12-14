#!/bin/bash
for d in /proc/[0-9]*; do
  c=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null)
  case "$c" in *sjbg_*) echo "${d#/proc/} $(echo "$c" | grep -o 'sjbg_[a-z0-9_]*')";; esac
done
echo "(end of WSL list)"
