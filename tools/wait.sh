# wait.sh <flag>: wait up to 10 s for <flag> to exist.
for i in $(seq 1 50); do
  [ -e "$1" ] && { echo "DIFF::ready_$(basename "$1")=yes"; exit 0; }
  sleep 0.2
done
echo "DIFF::ready_$(basename "$1")=no"
