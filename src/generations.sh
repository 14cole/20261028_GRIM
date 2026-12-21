#!/usr/bin/env bash
set -eu
work=$(mktemp -d)
source src/env.sh "$Q"
"$P" -B src/version.py vcontrol "$work" 4 128 lu
for i in 0 2 10;do
   for c in old new;do
       if [ "$c" = old ]; then source src/env.sh "$Q"; suffix=base;else source src/env.sh "$X";suffix=fix;fi
       "$P" -B src/version.py v$i$suffix "$work" 4 27 auto "$i"
   done
done
