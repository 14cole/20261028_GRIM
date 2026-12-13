R=$1
for t in p49 p51 m49 m51; do (cd $R/t/$t/tools/GHOST && OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 python -m unittest discover -s tests 2>&1 | tail -4 | sed "s/^/$t: /"); done > $R/out/tests.log 2>&1
