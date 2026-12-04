# R=<repo root> M=<scratch dir for matrix dumps>  bash run_b.sh
set -u
python tol.py --root $R --geo results/pec16000.geo --freq 500 --budget 13 --factorization automatic --out results/a_pec16k_automatic 2>&1 | tail -1 | cut -c1-400
python tol.py --root $R --geo results/pec4000.geo --freq 31.25 --budget 13 --factorization dense --out results/a_pec4k_low_dense | tail -1 | cut -c1-200
for v in "pec4k pec4000 125" "pec4k_low pec4000 31.25" "diel6k diel3000 47" "pec8k pec8000 250"; do set -- $v
  python tol.py --root $R --geo results/$2.geo --freq $3 --budget 13 --tol 1e-6 --dump-matrix --out $M/$1 2>&1 | tail -1 | cut -c1-200
  cp $M/$1.json results/b_$1_ghost_1e-6.json
  python formats.py $M/$1.matrix.npz $3 results/b_$1_formats.json 2>&1 | tail -7
done
