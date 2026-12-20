cd $S/r35
for c in metal_1550_4096 pair_1550_1024 coat_1550_1024; do
  for rep in 1 2 3; do
    if [ $((rep % 2)) = 1 ]; then o="b$rep=$S/r35/t/base=standard,f$rep=$S/r35/t/fast=standard"; else o="f$rep=$S/r35/t/fast=standard,b$rep=$S/r35/t/base=standard"; fi
    python3 -B $S/r35/s/go3.py $S/r35/sx $S/r35/out/time $S/r35/trt $c $c $o
  done
done
