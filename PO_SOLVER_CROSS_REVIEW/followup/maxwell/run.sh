#!/bin/bash
# All computed outputs go into a NEW folder. It must not exist yet.
set -euo pipefail
root=$(git -C "$1" rev-parse --show-toplevel)
test "$(git -C "$root" rev-parse HEAD)" = 91c53fe8c1774ec8b623cfed70f16566618f332d
src=$(cd "$(dirname "$0")" && pwd)
mkdir "$2"
cp "$src"/*.py "$src"/*.cpp "$src"/prior.npz "$src"/template.html "$2"/
cd "$2"
export PYTHONPATH="$root:$root/tools/GHOST${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
python partial.py
for module in kernel orbit magnetic part; do
 g++ -O3 -march=native -std=c++17 -shared -fPIC "$module.cpp" -o "$module.so"
done
python -u independent.py >sphere_efie.log
python -u combined.py sphere >check.log
python -u resonance.py >resonance.log
python -u combined.py four/1/1/{dense,both} four/1/2/both four/1/3/both four/3/2/both four/3/3/both >mf.log
python -u cyclic.py four/5/{3,4} cup/5/{3,4} >efie5.log
python -u combined.py four/5/{2,3,4}/both >four-5.log
python -u combined.py cup/5/{2,3,4}/both >cup-5.log
python -u runpo.py {four,cup}/5/1/{all,hyb} plain/3/1/{all,hyb} >po5.log
python -u inspect_surface.py >rocket_geometry.log
python -u rocket.py check >shape.log
python -u symmetry_check.py >symmetry.log
python -u rocket.py po >rpo.log
python -u rocket.py 1/0/both 1/0/fine 3/0/fine >r0.log
python -u rocket.py 1/48/e 1/30/e >rocket1.log
python -u rocket.py 3/0/e 3/48/e 3/30/e >rocket3.log
python -u rocket.py 3/48+35/e >rocket3b.log
python -u family.py 1 >family1.log
python -u family.py 2 >family2.log
python -u rocket.py 1/48/both 1/30/both >r1check.log
python -u rocket.py 3/30/fine >r3check.log
python -u water.py 0 48 30 >water_ref.log
python -u water.py po >water_grim.log
python fields.py
python metrics.py
python diagnostic.py
python agreement.py
python water_tables.py
python deep_checks.py
python precise.py
python pair_check.py
python viewer.py
python validate.py
