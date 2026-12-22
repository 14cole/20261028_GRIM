# everything after the diagnosis, in order: two pinned timing lanes alone on the machine, then replays, then untimed checks
cd "$(dirname "$0")"; while pgrep -f "^bash diag.sh" >/dev/null; do sleep 3; done
bash pairs69.sh e2e 0 stock stockx 3 airfoil:4:automatic:7 airfoil:6:automatic:7 airfoil:8:automatic:7 & bash pairs69.sh e2e 2 shared sharedx 3 airfoil:4:automatic:7 airfoil:6:automatic:7 airfoil:8:automatic:7 & wait
export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
r(){ e=$1; core=$2; shift 2; for c in "$@"; do IFS=: read k g p t <<<"$c"; OPENBLAS_NUM_THREADS=1 taskset -c $core timeout 1500 ../venv/bin/python rep.py $e $k $g $p ${t:-1} 7 5 >> rep-$e.txt 2>&1 || echo "FAIL $e $c" >> rep-$e.txt; done; }
L="airfoil:4:automatic airfoil:6:automatic airfoil:8:automatic airfoil:10:automatic notch:0:compressed fin:0:compressed shield:0:compressed lip:0:compressed ramp:0:compressed strips:0:compressed prism:0:compressed magnet:0:compressed foil:0:compressed backed:0:compressed offset:0:compressed insert:0:compressed gap:0:compressed islands:0:compressed bridge:0:compressed loose:0:compressed stack:0:compressed ecc:0:compressed extreme:0:compressed skew400:.9:compressed pecnear:.9:compressed mantle:5:compressed duet:10:compressed widestrips_12_3:0:compressed wideinsert_8_2:0:compressed"
r stockx 0 $L & r sharedx 2 $L & wait
for e in stockx sharedx; do OPENBLAS_NUM_THREADS=1 timeout 900 ../venv/bin/python rep.py $e airfoil 4 automatic 4 7 5 >> rep-$e-4t.txt 2>&1; done
