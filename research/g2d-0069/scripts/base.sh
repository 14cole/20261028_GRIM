# untimed: the engines without the overlay on every replayed shape, to compare digests and estimates with the overlay
cd "$(dirname "$0")"; export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
for e in stock shared; do for c in notch:0 fin:0 shield:0 lip:0 ramp:0 strips:0 prism:0 magnet:0 foil:0 backed:0 offset:0 insert:0 gap:0 islands:0 bridge:0 loose:0 stack:0 ecc:0 extreme:0 skew400:.9 pecnear:.9 mantle:5 widestrips_12_3:0 wideinsert_8_2:0 duet:10; do echo $e ${c/:/ } compressed; done; done | xargs -P3 -L1 bash -c 'timeout 900 ../venv/bin/python acc.py $0 $1 $2 $3 > acc-log-$0-$1-$3.txt 2>&1 || echo "FAIL $0 $1 $3" >> base-fail.txt'
for e in stock shared; do OPENBLAS_NUM_THREADS=4 timeout 900 ../venv/bin/python - $e <<'P' >> base-4t.txt 2>&1
import sys;e=sys.argv[1];sys.argv=['q/drive.py',e,'airfoil','4','acc',e+'-airfoil4-4t','automatic','4','7','global'];sys.path[:0]=['extra','q']
exec(compile(open('q/drive.py').read(),'q/drive.py','exec'));print(e,doc['n'],doc['fields'],doc['condition'])
P
done
