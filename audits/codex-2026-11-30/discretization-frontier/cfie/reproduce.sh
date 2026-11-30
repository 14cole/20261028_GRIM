set -eu
repo=$1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for c in round-core round-outer round-loss thin square-core square-outer vac-square circle-rect; do python job.py "$c" 64 2; done
for c in square-core square-outer vac-square circle-rect; do
    for n in 96 160 256; do for g in 1 2 3; do python job.py "$c" "$n" "$g"; done; done
done
for q in 4 12 24 48; do python job.py thin 64 2 --cross-upsample "$q"; done
for c in round-core round-outer round-loss square-core square-outer; do
    for r in .98 1.02; do python job.py "$c" 64 2 "$r"; done
done
for c in square-core square-outer; do
    for q in 3 5; do python job.py "$c" 64 2 --self-upsample "$q"; done
done
for c in square-core square-outer vac-square; do
    for n in 96 160; do python job.py "$c" "$n" 2 --self-upsample 3; done
    python job.py "$c" 96 3 --self-upsample 3
    for n in 64 96 160; do python job.py "$c" "$n" 2 --laplace; done
    for r in .98 1.02; do python job.py "$c" 160 2 "$r" --laplace; done
    python ship.py "$repo" "$c"
done
bash thin_sweep.sh
for n in 32 48 64 96 128; do python asymmetric.py smooth "$n"; done
for n in 48 96; do
    for q in 1 2 4; do python asymmetric.py literal "$n" "$q"; python asymmetric.py literal "$n" "$q" --laplace; done
    python asymmetric.py ship "$n" 3 --repo "$repo" --subdivide 2
done
for n in 48 96 192 384; do python asymmetric.py ship "$n" 3 --repo "$repo"; done
python asymmetric.py standard 96 1 --repo "$repo"
bash withheld.sh "$repo"
for c in notch gap; do python withheld.py "$c" ghost 48 --repo "$repo"; done
for combo in "24 32" "24 96" "40 32" "40 56"; do
  set -- $combo; python withheld.py gap cfie "$1" --cross "$2" --laplace
done
python benchmark.py "$repo"
python pair.py
python pair_peak.py
python pair_peak.py --stock "$repo"
# Set CPU to an allowed logical core on your host; the archived Linux run used core 3.
python matched.py "$repo" --cpu "${CPU:-3}"
python summarize.py
