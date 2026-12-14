d=$(ls -d /var/tmp/sm-dry/$1/.git/lci/runs/* | tail -1)
grep -rhoa 'DIFF::.*\|INFO .*' "$d" | sed "s#$HOME#~#g; s#$(id -un)#USR#g" | sort | uniq -c | awk '{$1=($1>1?$1"x ":""); print}' | cut -c1-200
