cd $S/r52; mkdir -p o/cap
run() { env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 python3 -B $S/r50/s/one.py $S/r48/t/$1 $S/r52/src $2 $3 $4 $5; }
C="star6k starlong star10k starmid mix9k skew12k"
for r in 0 1 2; do i=0; for c in $C; do
  if [ $(( (i + r) % 2 )) -eq 0 ]; then order="base far"; else order="far base"; fi
  for tr in $order; do s=$(date +%s.%N); run $tr $c time $r $S/r52/o > o/tmp.json 2>> o/time.err; e=$(date +%s.%N); python3 -I -c "import json; d=json.load(open('o/tmp.json')); d['launch']=$e-$s; print(json.dumps(d))" >> o/time.jsonl; done
  i=$((i+1)); done; done
echo ok > o/time.done
for c in star10k starmid skew12k; do for tr in base far; do run $tr $c capture 0 $S/r52/o/cap >> o/cap.jsonl 2>> o/cap.err; done; done
echo ok > o/cap.done
