cd $S/r37; mkdir -p out/mat
for c in wedge_1550_300 wedgem_1550_300 sliver_1550_300 graded_1550_300 dart_1550_400 ferrite_850_400 petal_850_400 trio_1000_400 knot_1000_400 coatrot_1550_600 pair_1450_260 magnet_1560_500 gap_970_400 grain400_1130_260; do
  python3 -B s/mat.py $S/r37/t/base $S/r37/sx $c plain out/mat/$c-base 2>&1 | tail -1
  python3 -B s/mat.py $S/r37/t/nat $S/r37/sx $c plain out/mat/$c-nat 2>&1 | tail -1
  python3 -B s/mat.py $S/r37/t/nat $S/r37/sx $c disabled out/mat/$c-off 2>&1 | tail -1
done
