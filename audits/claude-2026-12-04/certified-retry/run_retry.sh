#!/bin/bash
# Pentagon, 500 GHz, certified Automatic, 6 GiB: Codex's request-level overlay, then the per-mesh overlay.
S=${S:?scratchpad with ov_codex and ov_inner}
python measure.py results/m_pent500_6_codex.json python cert.py $S/ov_codex results/pentagon.geo 500 results/pent500_6_codex --budget 6 --recovery > results/log_pent500_6_codex.txt 2>&1
python measure.py results/m_pent500_6_inner.json python cert.py $S/ov_inner results/pentagon.geo 500 results/pent500_6_inner --budget 6 --recovery > results/log_pent500_6_inner.txt 2>&1
echo finished
