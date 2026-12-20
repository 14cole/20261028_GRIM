cd $S/r35
F=$S/r34/focused; B=$S/r35/t/base
c=coathi_1550_928
python3 -B $S/r35/s/go3.py $S/r35/sx $S/r35/out/$c $S/r35/tr $c $c wtoff=$F=weighted=rhs:off
BALANCE=2 ALLOW=0.25 python3 -B $S/r35/s/go3.py $S/r35/sx $S/r35/out/$c $S/r35/tr $c $c wtg=$F=weighted
AUDIT_ONLY=1 python3 -B $S/r35/s/blk.py $B $S/r35/sx $S/r35/out/${c}_audit2 $c 1 $c-wtoff=$S/r35/tr/$c-wtoff $c-wtg=$S/r35/tr/$c-wtg
for c in coathi_1550_1056 coathi_2100_928 coathi_1550_800 coat_1550_1056; do
  python3 -B $S/r35/s/go3.py $S/r35/sx $S/r35/out/$c $S/r35/tr $c $c std=$B=standard,wt=$F=weighted
  AUDIT_ONLY=1 python3 -B $S/r35/s/blk.py $B $S/r35/sx $S/r35/out/${c}_audit $c 1 $c-std=$S/r35/tr/$c-std $c-wt=$S/r35/tr/$c-wt
done
