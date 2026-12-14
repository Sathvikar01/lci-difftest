# Shape of a path value in bash: only its form, no host data.
shape() {
  local n="$1"
  if [ -z "${!n+x}" ]; then echo unset; return; fi
  local p="${!n}"
  if [ -z "$p" ]; then echo empty; return; fi
  local f
  case "$p" in
    [A-Z]:\\*) f=winU ;;
    [a-z]:\\*) f=winL ;;
    [A-Za-z]:/*) f=mixed ;;
    /[a-zA-Z]/*) f=posixdrv ;;
    /*) f=posix ;;
    *) f=rel ;;
  esac
  local tr=0; case "$p" in */|*\\) tr=1 ;; esac
  local tl=0; case "$p" in *~[0-9]*) tl=1 ;; esac
  local ex=n; if [ -d "$p" ]; then ex=d; elif [ -f "$p" ]; then ex=f; fi
  echo "form=$f trail=$tr tilde=$tl ex=$ex"
}
mark() { echo "DIFF::$1=$2"; }
