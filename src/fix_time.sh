set -eu
for rep in 1 2; do
 arms='weighted corrected'
 if [ "$rep" = 2 ];then arms='corrected weighted';fi
 for mode in $arms;do
   tree="$G"
   if [ "$mode" = corrected ];then tree="$GC";fi
   test -e cost/"$mode"-"$rep".json || G="$tree" PYTHONPATH="$tree" "$P" src/fix_time.py "$mode" "$rep"
 done
done
