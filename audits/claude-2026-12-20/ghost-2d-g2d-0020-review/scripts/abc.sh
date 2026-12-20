cd $S/r36; mkdir -p out/abc
for rep in 1 2 3; do
  case $rep in 1) order="A B C";; 2) order="C B A";; 3) order="B A C";; esac
  for c in wedgem_1550_1200 dart_1550_600 ferrite_850_400 metal_2150_1080 petal_850_400 coat_1550_928 pair_1550_1024; do
    for arm in $order; do python3 -B $S/r36/s/w.py $S/r36/t/$arm $S/r35/sx $c automatic 1 $S/r36/out/abc/$c-$rep-$arm.json 2>&1 | tail -1 | cut -c1-200; done
  done
done
