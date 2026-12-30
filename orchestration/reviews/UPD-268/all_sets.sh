#!/bin/bash
# all_sets.sh CHECKOUT OUT: every set of vehicles on this page, one line each at the end. PYTHON names the Python to take.
here=$(cd "$(dirname "$0")" && pwd); tree=$1; out=$2; mkdir -p "$out"; python=${PYTHON:-python}
run() { name=$1; script=$2; shift 2; "$python" -W ignore "$here/$script" "$tree" "$@" show > "$out/$name.txt" 2>&1; }
run missiles_along cruise_missiles.py 1 20 aligned
run missiles_turned cruise_missiles.py 1 20
run missiles_irregular cruise_missiles.py 4 20 SHAKEN=0.3
run missiles_curved cruise_missiles.py 5 20 curved
run missiles_coarse cruise_missiles.py 6 20 SIDES=12
run pods_small_wings cruise_missiles.py 2 20 PODS=3 aligned WIDE=1.5,4
run pods cruise_missiles.py 7 30 PODS=3
run large_plates cruise_missiles.py 8 20 CHORD=.4,.8 flat WIDE=4,10 aligned
run large_plates_pods cruise_missiles.py 9 20 CHORD=.4,.8 flat WIDE=4,10 PODS=2
run fine_wings cruise_missiles.py 10 12 CHORD=.2,.7 WIDE=3,10 FINE=16
run fine_plates_pods cruise_missiles.py 11 12 FINE=12 flat aligned PODS=2
run fins_1 odd_fins.py 1 40
run fins_2 odd_fins.py 2 30
run fins_high odd_fins.py 3 30 SIDES=48 ROWS=60 MOST=7
for name in missiles_along missiles_turned missiles_irregular missiles_curved missiles_coarse pods_small_wings pods large_plates large_plates_pods fine_wings fine_plates_pods; do
    printf '%-20s %s\n' $name "$(grep ' missiles, ' "$out/$name.txt" | sed 's/^[^:]*s: //')"
done
for name in fins_1 fins_2 fins_high; do
    printf '%-20s %s\n' $name "$(grep -v '^ *[0-9]*, ' "$out/$name.txt" | grep -o '[0-9]* sides: [0-9]* right, [0-9]* off, [0-9]* none' | awk '{gsub(",",""); r[$1]+=$3; o[$1]+=$5; n[$1]+=$7} END {for (s in r) printf "%s sides: %d right, %d off, %d none; ", s, r[s], o[s], n[s]}')"
done
