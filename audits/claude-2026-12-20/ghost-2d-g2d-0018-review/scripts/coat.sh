cd $S/r35
for c in coat_1550_928 coat_1550_704 coatlo_1550_928 coathi_1550_928 coatrot_1550_928 coat_1200_928 coatrot_2100_928; do
  python3 -B $S/r35/s/go3.py $S/r35/sx $S/r35/out/$c $S/r35/tr $c $c std=$S/r35/t/base=standard,stdoff=$S/r35/t/base=standard=rhs:off,wt=$S/r34/focused=weighted
  AUDIT_ONLY=1 python3 -B $S/r35/s/blk.py $S/r35/t/base $S/r35/sx $S/r35/out/${c}_audit $c 1 $c-std=$S/r35/tr/$c-std $c-stdoff=$S/r35/tr/$c-stdoff $c-wt=$S/r35/tr/$c-wt
done
