#!/bin/bash
# Full sweeps through run_fresh. Usage: T=<dir holding exports m36, m36_trim, m36_decline, m36_both> bash run_sweeps.sh ring|spiral|control
# m36 = git archive 36cbcfe tools/GHOST; the others are m36 plus the patch(es) in this folder.
set -u
W=../../claude-2026-12-02/admission-review/sweep.py
run() { # name tree geo freqs budget factorization workers
  [ -s results/$1.json ] && return
  python $W --root $T/$2 --geo results/$3 --freqs $4 --budget $5 --factorization $6 --workers $7 --no-interactive --out results/$1 2>&1 | tail -1
}
case $1 in
ring)
  run ring_main      m36         ring.geo 3.0,3.06 9 compressed auto
  run ring_trim      m36_trim    ring.geo 3.0,3.06 9 compressed auto
  run ring_decline   m36_decline ring.geo 3.0,3.06 9 compressed auto
  run ring_both      m36_both    ring.geo 3.0,3.06 9 compressed auto
  run ring_serial    m36         ring.geo 3.0,3.06 9 compressed 1
  run ring_dense     m36         ring.geo 3.0,3.06 9 automatic  1 ;;
spiral)
  run spiral_main    m36         spiral.geo 9.0,9.18 9 compressed auto
  run spiral_both    m36_both    spiral.geo 9.0,9.18 9 compressed auto
  run spiral_serial  m36         spiral.geo 9.0,9.18 9 compressed 1
  run spiral_dense   m36         spiral.geo 9.0,9.18 9 automatic  1 ;;
control)
  run control_main   m36         thin1500.geo 9.0,9.5 3 compressed auto
  run control_both   m36_both    thin1500.geo 9.0,9.5 3 compressed auto
  run control_main2  m36         thin1500.geo 9.0,9.5 3 compressed auto
  run control_dense  m36         thin1500.geo 9.0,9.5 3 dense      1 ;;
control2)   # the pool is only used here when two workers are requested (Automatic width judges the job too small)
  run control_main_w2  m36       thin1500.geo 9.0,9.5 3 compressed 2
  run control_both_w2  m36_both  thin1500.geo 9.0,9.5 3 compressed 2
  run control_trim_w2  m36_trim  thin1500.geo 9.0,9.5 3 compressed 2
  run control_main_w2b m36       thin1500.geo 9.0,9.5 3 compressed 2 ;;
esac
echo finished $1
