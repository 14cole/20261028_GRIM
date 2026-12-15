#!/bin/bash
until [ -f SCRATCH/out/chain3done ] && [ -f SCRATCH/out/chain4done ]; do sleep 5; done
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for t in main comb; do cd SCRATCH/t/$t/tools/GHOST; python scripts/benchmark_twod_direct_flux.py apart260 dense --save SCRATCH/out/nat/$t-lu.npz > SCRATCH/out/nat/$t-dense.log 2>&1; python scripts/benchmark_twod_direct_flux.py apart260 compressed --direct --reference SCRATCH/out/nat/$t-lu.npz --check-native > SCRATCH/out/nat/$t-direct.log 2>&1; echo "$t $?" >> SCRATCH/out/nat/done.txt; done
cd SCRATCH/t/comb/tools/GHOST; python scripts/benchmark_twod_asymmetric.py foil2 audit > SCRATCH/out/nat/comb-foil2-audit.log 2>&1; echo "foil2 audit $?" >> SCRATCH/out/nat/done.txt
touch SCRATCH/out/chain5done
