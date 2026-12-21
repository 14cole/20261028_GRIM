cd $S/r51; mkdir -p o/foil
for f in 4 7; do for m in capture direct; do FREQ=$f OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 python3 -B s/foil.py $S/r38/t/base $S/r40/kit/src $S/r51/o/foil $m >> o/foil.jsonl 2>> o/foil.err; done; done; echo ok > o/foil.done
