set -eu
for a in "$@";do
 for i in 1 2 3 4;do
  mode='direct spectral'
  if [ "$i" -eq 2 ] || [ "$i" -eq 4 ];then mode='spectral direct';fi
  for k in $mode;do
   if [ -e timing/"$a"-"$k"-"$i".json ];then continue;fi
   threads=1
   if [ "$a" = parallel ];then threads=4;fi
   OPENBLAS_NUM_THREADS=$threads OMP_NUM_THREADS=$threads MKL_NUM_THREADS=$threads "$P" src/time_run.py "$a" "$k" "$i"
  done
 done
done
