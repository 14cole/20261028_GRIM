set -eu
for tag in "$@";do
 for i in 1 2;do
   order='guarded direct'
   if [ "$i" -eq 2 ];then order='direct guarded';fi
   t=1
   if [ "$tag" = parallel ];then t=4;fi
   for arm in $order;do
    test -e guarded/"$tag"-"$arm"-"$i".json || OPENBLAS_NUM_THREADS=$t OMP_NUM_THREADS=$t MKL_NUM_THREADS=$t "$P" src/guard_time.py "$tag" "$arm" "$i"
   done
 done
done
