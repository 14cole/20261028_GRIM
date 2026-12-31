#!/bin/sh
set -eu
cd "$(dirname "$0")"
case "$1" in D1|D3) exec sh desktop_run.sh "$1" ;; esac
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MPLBACKEND=Agg
g++ -O3 -fopenmp -fPIC -shared kernel.cpp -o kernel.so
case "$1" in
  B1) python b1.py && python band.py ;;
  B2) python b2.py && python b2.py B2 ;;
  B2csv) sh dielectric_run.sh ;;
  B2check|B2window) sh dielectric_run.sh "$@" ;;
  B2coupled)
    mkdir -p data/coupled
    g++ -O3 -fopenmp -fPIC -shared tracks.cpp -o tracks.so
    g++ -O3 -fopenmp -fPIC -shared paired.cpp -o paired.so
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python hull_ref.py
    for test in disk5_16 fast5_16 fast7_20 hull6_17 hull7_18 coarse middle fine
    do
      python trial3d.py "$test"
    done
    python flanks3d.py
    python refine3d.py
    python comparison3d.py .61 .30 .24 .20
    python boundary3d.py
    python report3d.py
    python verify3d.py ;;
  B2exterior)
    mkdir -p data/exterior
    g++ -O3 -fopenmp -fPIC -shared rings.cpp -o rings.so
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python exterior_refs.py
    OPENBLAS_NUM_THREADS=1 python exterior_cases.py
    OPENBLAS_NUM_THREADS=1 python validate_exterior.py
    python components.py
    OPENBLAS_NUM_THREADS=1 python disk_scan.py
    python exterior_poles.py
    python exterior_report.py
    python verify_exterior.py ;;
  B2deep)
    mkdir -p data/deep
    python ghost_check.py
    python probes.py
    python mode.py > data/deep/mode.txt
    python deep_report.py
    python check_deep.py ;;
  B2all)
    mkdir -p data/deep
    python ghost_check.py
    python cases_deep.py
    python mode.py > data/deep/mode.txt
    python poles.py
    python sweep.py
    python quad_control.py
    python power.py
    python neutral.py
    python probes.py
    python probe_test.py > data/deep/probe_test.txt
    python fixed.py > data/deep/fixed.txt
    python deep_report.py
    python check_deep.py ;;
  B3) python b2.py B3 ;;
  A2) python quarter.py && python A2.py --fresh && python counts.py ;;
  roots) python roots.py --fresh ;;
  D2) OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python physical.py && python D2.py ;;
  refs) python refs.py ;;
  *) python "$1.py" ;;
esac
