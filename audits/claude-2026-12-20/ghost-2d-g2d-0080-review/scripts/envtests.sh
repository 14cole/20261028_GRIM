#!/bin/bash
# Compiler, library, storage, budget and cancellation-interval behaviour. Each compiler or library test uses its own empty temporary folder.
. "$(dirname "$0")/common.sh"
fresh() { rm -f $S/tmp-$1/ghost_fmm_study/* 2>/dev/null; mkdir -p $S/tmp-$1; export TMPDIR=$S/tmp-$1; }
fresh nocc;   run 1 env.jsonl CC=/nonexistent/cc -- notch fmm nocc;  run 1 env.jsonl CC=/nonexistent/cc AUTO=dense -- notch fmm nocc-auto
fresh badcc;  run 1 env.jsonl CC=/bin/false -- notch fmm badcc;      run 1 env.jsonl CC=/bin/false AUTO=dense -- notch fmm badcc-auto
fresh empty;  p=$(python3 -B $S/s/libpath.py $F $M); mkdir -p $(dirname $p); : > $p; run 1 env.jsonl -- notch fmm emptylib; run 1 env.jsonl AUTO=dense -- notch fmm emptylib-auto
fresh plant;  p=$(python3 -B $S/s/libpath.py $F $M); mkdir -p $(dirname $p); cc -shared -fPIC -O1 $S/s/stub.c -o $p
THREADS=1 OMP_NUM_THREADS=1 python3 -B $S/s/fmm1.py $M $F $CH notch fmm planted $O 2>$O/planted.stderr | tail -1 >> $O/env.jsonl
export TMPDIR=$S/tmp
run 4 env.jsonl STORAGE_MIB=1 -- wedge80 fmm fmm-store1;   run 4 env.jsonl STORAGE_MIB=1 -- wedge80 stock stock-store1
run 4 env.jsonl RAM_GIB=0.5 -- wedge80 fmm fmm-ram05;      run 4 env.jsonl RAM_GIB=0.5 -- wedge80 stock stock-ram05
run 4 env.jsonl RAM_GIB=0.5 AUTO=dense -- wedge80 fmm fmm-ram05-auto
run 4 env.jsonl CKLOG=1 -- wedge80 fmm fmm-ck;             run 4 env.jsonl CKLOG=1 -- wedge80 stock stock-ck
run 4 env.jsonl CKLOG=1 -- twins80 fmm fmm-ck;             run 4 env.jsonl CKLOG=1 -- twins80 stock stock-ck
rm -f $O/x-wedge80-*.npy $O/x-twins80-*.npy $O/x-notch-nocc* $O/x-notch-badcc* $O/x-notch-emptylib* $O/x-notch-planted*
echo done > $O/envtests.done
