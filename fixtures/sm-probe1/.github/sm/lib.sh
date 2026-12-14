# POSIX helpers for the sm probes (sourced by bash and dash).
m() { printf 'DIFF::%s=%s\n' "$1" "$2"; }
nrm() {
  sed -e "s#${GITHUB_WORKSPACE}#WS#g" -e "s#${RUNNER_TEMP}#RT#g" -e "s#${HOME}#HOME#g" | sed -E "s#/$(id -un)(/|\$)#/USR\1#g"
}
yn() { if "$@"; then echo y; else echo n; fi; }
info() {
  t=$1
  sc=$0
  m "$t.argv" "$(tr '\0' ' ' < /proc/$$/cmdline | sed "s#$sc#SCRIPT#g" | nrm)"
  m "$t.flags" "$-"
  m "$t.exe" "$(readlink /proc/$$/exe)"
  case "$sc" in "$RUNNER_TEMP"/*) d=RT ;; *) d=other ;; esac
  m "$t.sdir" "$d"
  m "$t.sext" "${sc##*.}"
  m "$t.smode" "$(stat -c %a "$sc" 2>/dev/null)"
  m "$t.ssize" "$(wc -c < "$sc" 2>/dev/null)"
  m "$t.ssum" "$(md5sum < "$sc" 2>/dev/null | cut -c1-8)"
  if [ -n "$BASH_VERSION" ]; then
    m "$t.pipefail" "$(set -o | awk '$1=="pipefail"{print $2}')"
    m "$t.login" "$(shopt -q login_shell && echo y || echo n)"
  fi
}
