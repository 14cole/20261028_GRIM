cd $S/r52
run() { env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 python3 -B $S/r50/s/one.py $S/r48/t/$1 $S/r52/src $2 time $3 $S/r52/o; }
for r in 3 4 5 6 7 8; do for c in starmid starlong; do
  [ $c = starlong ] && [ $r -gt 6 ] && continue
  if [ $(( r % 2 )) -eq 0 ]; then order="base far"; else order="far base"; fi
  for tr in $order; do run $tr $c $r >> o/more.jsonl 2>> o/more.err; done
done; done
echo ok > o/more.done
