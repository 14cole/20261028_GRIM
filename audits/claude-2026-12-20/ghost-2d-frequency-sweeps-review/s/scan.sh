#!/bin/bash
# usage: scan.sh OUTDIR   plan-only budget scans (base against draft #79) on the native grant and with two physical cores emulated; also explicit worker limits
R=$(cd "$(dirname "$0")/.." && pwd); . $R/s/cases.sh; O=$1; mkdir -p $O; export PYTHONDONTWRITEBYTECODE=1
for c in pair-tail trap-tail blob-tail foil-tail pair trap blob foil control pairlong traplong; do
 for b in 0.6 0.8 1.0 1.3 1.6 1.9 2.2 2.5 2.8 3.1 3.4 3.7 4.0 4.5 5.0 6.0 8.0; do for g in c4p4 c4p2emu; do for t in base p79; do
  tag=$c.b$b.$g.$t; [ -s $O/$tag.json ] && continue; extra=""; [ $g = c4p2emu ] && extra="phys=2"
  python3 $R/s/fsw.py $R/t/$t $tag $O ${CASE[$c]} budget=$b plan=1 $extra > $O/$tag.log 2>&1
 done; done; done
 for w in 1 2 3 4; do for t in base p79; do tag=$c.w$w.c4p4.$t; [ -s $O/$tag.json ] && continue
  python3 $R/s/fsw.py $R/t/$t $tag $O ${CASE[$c]} workers=$w plan=1 > $O/$tag.log 2>&1; done; done
done; echo done > $O/scan.done
