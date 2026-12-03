# S=<dir holding m5d (main 5d39208 export) and m5d_fix (main + resident-accounting.patch)>  bash run_material.sh
set -u; G=results/nested_auto.geo; R="python polyrun.py --geo $G --freq 3"
$R --root $S/m5d --budget 9 --factorization dense --out results/f3_dense_ref
for t in m5d m5d_fix; do
  $R --root $S/$t --budget 9 --pair off  --out results/f3_${t}_off_9
  for b in 9 4.5 2.25 1.125 0.5625 0.28125 0.140625; do $R --root $S/$t --budget $b --pair auto --out results/f3_${t}_auto_$b; done
  for b in 0.5625 0.28125; do $R --root $S/$t --budget $b --pair off --out results/f3_${t}_off_$b; done
done
