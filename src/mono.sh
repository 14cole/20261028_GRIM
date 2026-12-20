set -eu
for trial in locate coarse mid s w d lu;do
 name=$trial
 if [ "$trial" = locate ];then name=points;fi
 test -f mono/"$1"-"$name".json || "$P" src/mono.py "$1" "$trial"
done
