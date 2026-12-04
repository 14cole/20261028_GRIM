#!/bin/bash
# Funded Dense on the recovered job's mesh family, then the per-mesh overlay on a job stock already completes (13 GiB).
S=${S:?}
python measure.py results/m_pent500_ref_dense.json python cert.py $S/main5d results/pentagon.geo 500 results/pent500_ref_dense --budget 13 --mode dense --start-coarsening 4 > results/log_pent500_ref_dense.txt 2>&1
python measure.py results/m_pent500_13_inner.json python cert.py $S/ov_inner results/pentagon.geo 500 results/pent500_13_inner --budget 13 --recovery > results/log_pent500_13_inner.txt 2>&1
echo finished
