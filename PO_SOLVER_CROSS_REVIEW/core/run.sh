#!/bin/bash
set -euo pipefail
root=$(git -C "$1" rev-parse --show-toplevel)
test "$(git -C "$root" rev-parse HEAD)" = 91c53fe8c1774ec8b623cfed70f16566618f332d
export PYTHONPATH="$root:$root/tools/GHOST${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cd "$(dirname "$0")"
g++ -O3 -std=c++17 -fPIC -shared kernel.cpp -o kernel.so
g++ -O3 -std=c++17 -fPIC -shared orbit.cpp -o orbit.so
python -u independent.py >mie.log
python models.py >geometry.log
python -u runref.py four/1/{1,2,2q,3} plain/1/{1,2,3} {wing,fore,aft,cup,combined}/1/{1,2} four/3/{1,2,3} wing/3/{1,2} {fore,aft}/3/{2,3} >ref.log
python -u cyclic.py four/1/1 four/3/2 four/3/4 cup/1/3 wing/1/1 wing/3/3 straight/1/{1,2} straight/3/{2,3,4} cup/3/{2,3,4} >cyc.log
python -u quadrature.py >quad.log
python -u runpo.py {four,plain,wing,fore,aft,cup,combined,straight}/1/1/{all,hyb} {four,wing,straight,cup,fore,aft}/3/1/{all,hyb} >po.log
python -u modes.py {four,wing,cup}/1 four/2 >modes.log
python -u components.py >components.log
python -u translate.py >translate.log
python -u translate12.py >translate12.log
python -u sym_speed.py >sym_speed.log
python -u headtohead.py >headtohead.log
python post.py
python study.py
python paired_check.py
python viewer.py
python audit.py >audit.log
