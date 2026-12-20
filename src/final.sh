set -eu
export G="$S/final" PYTHONPATH="$S/final:$PWD/src"
for rep in 1 2;do
 "$P" -B src/run.py type4_pec_backed_coating "coat-final$rep" 9,1,3,2,1.5,5,7 3.45 auto 4
done
