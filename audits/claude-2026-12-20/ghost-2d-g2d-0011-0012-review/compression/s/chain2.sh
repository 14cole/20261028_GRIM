while pgrep -f "s/chain.sh" > /dev/null; do sleep 5; done
python3 s/ecc.py t/base e case=lo sides=2304 inner=0.07 threads=1
python3 s/rep2.py $S/r32/c $S/r32/t/trial $S/r32/out/j07 $S/r32/tr 100 2304 j07 o28:C:28:0:1,r28:C:28:2:.25,r29:C:29:2:.25,o29:C:29:0:1,a28:A:28:0:1 inner=0.07
