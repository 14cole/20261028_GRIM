set -eu
for k in contrast100 stack magnet;do
   rep=0
   if test "$k" = contrast100;then rep=2;fi
   "$P" multi.py "$k" wide pow "$rep"
   "$P" trial57.py "$k" dense audit4
   "$P" tab.py work/"$k"/audit4.json
   "$P" release.py "$k" audit4
done
