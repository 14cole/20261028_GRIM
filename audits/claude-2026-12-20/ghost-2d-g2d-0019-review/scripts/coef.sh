cd $S/r51
for c in skew12k star10k; do env -u PYTHONPATH OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 python3 -B s/one2.py $S/r48/t/base $S/r50/s $c direct 0 $S/r51/o/coef >> o/coef.jsonl 2>> o/coef.err; done; echo ok > o/coef.done
