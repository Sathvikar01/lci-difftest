# usage: t key pattern cmd...   prints exit code and number of output lines matching pattern
t() {
  local k=$1 pat=$2; shift 2
  local out rc=0
  out=$("$@" 2>&1) || rc=$?
  echo "DIFF::$k.rc=$rc"
  echo "DIFF::$k.match=$(printf '%s\n' "$out" | grep -c -E -- "$pat" || true)"
}
