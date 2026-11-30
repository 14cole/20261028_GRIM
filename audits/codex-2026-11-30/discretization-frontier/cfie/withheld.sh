set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
repo=$1
for shape in notch gap; do
  for mesh in 16 24 40; do
    python withheld.py "$shape" cfie "$mesh"
    python withheld.py "$shape" cfie "$mesh" --laplace
  done
  python withheld.py "$shape" cfie 24 --laplace --cross 8
  python withheld.py "$shape" standard 0 --repo "$repo"
  for elements in 16 32; do python withheld.py "$shape" ghost "$elements" --repo "$repo"; done
done
