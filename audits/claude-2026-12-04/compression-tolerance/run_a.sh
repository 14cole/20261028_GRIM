# R=<repo root>  bash run_a.sh     Part A matrix; one line per run in results/run_a.log
set -u
one() { # name geo freq
  for v in "dense --factorization dense" "stock" "t1e-9 --tol 1e-9" "t1e-6 --tol 1e-6" "t1e-4 --tol 1e-4" "t1e-6L --tol 1e-6 --solve loose" "t1e-4L --tol 1e-4 --solve loose"; do
    set -- $1 $2 $3 $v; name=$1; geo=$2; f=$3; tag=$4; shift 4
    python tol.py --root $R --geo results/$geo.geo --freq $f --budget 13 --out results/a_${name}_$tag "$@" 2>&1 | tail -1 | cut -c1-400
    set -- $name $geo $f
  done
}
one pec4k pec4000 125; one diel6k diel3000 47; one pec8k pec8000 250; one pec8k_low pec8000 62.5; one diel12k diel6000 94; one pec16k pec16000 500
