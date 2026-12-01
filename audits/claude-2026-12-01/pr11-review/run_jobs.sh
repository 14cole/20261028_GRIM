#!/bin/bash
# MAIN, PR11 = exports of 394f782 and 31b5c37.  One job at a time, each in a fresh process under tree.py.  Pass "timing" for the cost repeats.
R=results
run() { t=$1; root=$2; shift 2; [ -f $R/$t.json ] || GRIM_ROOT=$root python tree.py $R/$t.tree.json python "$@" $R/$t 2>&1 | cut -c1-300; }
if [ "$1" = timing ]; then
  for i in 1 2 3; do run t_main_$i $MAIN wj.py fixed gapped O 8 12; run t_pr11_$i $PR11 wj.py fixed gapped O 8 12; done
  [ -f $R/count_gapped_O_8_12.json ] || GRIM_ROOT=$PR11 python ../guard-review/count.py $R/count_gapped_O_8_12.json wj.py fixed gapped O 8 12 $R/count_tmp | tail -1
  [ -f $R/count_gapped_O_5_8.json ] || GRIM_ROOT=$PR11 python ../guard-review/count.py $R/count_gapped_O_5_8.json wj.py fixed gapped O 5 8 $R/count_tmp | tail -1
  rm -f $R/count_tmp.*; exit
fi
for p in O A B; do run plain_main_${p} $MAIN wj.py fixed plain $p 8 12; run plain_pr11_${p} $PR11 wj.py fixed plain $p 8 12; done
for m in "5 8" "8 12"; do for p in O A B; do for v in pr11 main; do root=$PR11; [ $v = main ] && root=$MAIN
  run gapped_${v}_${p}_${m/ /_} $root wj.py fixed gapped $p $m; done; done; done
for p in O A; do run auto_pr11_$p $PR11 wj.py auto gapped $p; run auto_main_$p $MAIN wj.py auto gapped $p; done
run ref_gapped $MAIN wj.py ref gapped
