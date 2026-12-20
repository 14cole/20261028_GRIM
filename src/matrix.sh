#!/usr/bin/env bash
# Numerical passes. Jobs use fresh processes. Run in a disposable evidence directory.
set -eu
for n in 688 736 800;do
    for mode in base half narrow sample sample75;do "$P" src/probe.py "$n" "$mode";done
    if [ "$n" = 736 ];then
        for mode in discard mixed row source;do "$P" src/probe.py "$n" "$mode";done
    fi
    "$P" src/probe.py "$n" lu
done
for name in loss hot shell;do
    for mode in locate base narrow sample half lu;do "$P" src/transfer.py "$name" "$mode";done
done
"$P" src/mesh.py
for n in 688 736 800;do
    if [ "$n" = 736 ];then
        for mode in leaf pure mixte;do "$P" src/refine.py grain 736 0 "$mode";done
    fi
    for mode in coarse te lu;do "$P" src/refine.py grain "$n" 0 "$mode";done
done
for seed in 1 3 7;do
    for mode in base coarse te half lu;do "$P" src/refine.py grain 736 "$seed" "$mode";done
done
for mode in base interface half lu;do "$P" src/refine.py dual 736 0 "$mode";done
for entry in 'hot 608' 'loss 512' 'shell 432';do
    for mode in interface lu;do "$P" src/refine.py $entry 0 "$mode";done
done
bash src/target.sh
