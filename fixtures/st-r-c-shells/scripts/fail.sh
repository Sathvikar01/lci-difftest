#!/usr/bin/env bash
# Planted bug: always exits with the code given as $1.
echo "DIFF::fail_sh_arg_$1=1"
exit "$1"
