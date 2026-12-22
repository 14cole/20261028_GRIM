set -eu
mkdir -p pressure
for pair in insert:355 prism:365 stack:395 extreme:510 insert:410 insert:25;do
 k=${pair%:*}
 cap=${pair#*:}
 for width in 256 128;do
   out=pressure/"$k"${cap}shared${width}.json
   if test ! -f "$out";then "$P" q/pressure.py shared "$k" "$cap" "$width" "$out";fi
 done
done
