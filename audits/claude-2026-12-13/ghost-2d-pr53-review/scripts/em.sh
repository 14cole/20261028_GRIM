#!/bin/bash
# EM breadth: em.sh R SRC "case[:degree[:bistatic]] ..." -> scale each geometry to about TARGET unknowns, audit against dense in four modes
R=$1; SRC=$2; cd $R/s; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1; T=${TARGET:-3600}; F=${FREQ:-3}
for item in $3; do
  IFS=: read c deg bi <<< "$item"; deg=${deg:-1}; tag=${c}_p$deg${bi:+_bi}
  python hx.py $R/t/p53/tools/GHOST $SRC/$c.geo $F meters dense $R/out/emprobe_$tag.json step=180 degree=$deg > /dev/null 2>&1
  fac=$(python -c "import json;d=json.load(open('$R/out/emprobe_$tag.json'))['dofs'];print(max(1.,$T/d) if d else 0)")
  [ "$fac" = 0 ] && { echo "PROBE FAIL $tag"; continue; }
  python scale.py $SRC/$c.geo $R/geo/em_$tag.geo $fac
  for e in standard contact weighted both; do
    python hx.py $R/t/p53/tools/GHOST $R/geo/em_$tag.geo $F meters audit $R/out/em_${tag}_$e.json exp=$e step=30 degree=$deg ${bi:+bistatic=$bi} > /dev/null 2>&1
  done
done
