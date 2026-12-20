set -eu
for mode in base half sample sample75 narrow;do
  if ! test -f "raw/grain$1-$mode.json";then "$P" src/probe.py "$1" "$mode";fi
done
if [ "$1" = 736 ];then
 for mode in row source mixed discard;do
  test -f raw/grain736-"$mode".json || "$P" src/probe.py "$1" "$mode"
 done
fi
