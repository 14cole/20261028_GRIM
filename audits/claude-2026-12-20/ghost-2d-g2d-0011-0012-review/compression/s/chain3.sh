while pgrep -f "s/chain.sh|s/chain2.sh" > /dev/null; do sleep 5; done
R="python3 s/rep2.py $S/r32/c $S/r32/t/trial"
$R $S/r32/out/x2208 $S/r32/tr 400 2208 x2208 r33:C:33:2:.25,r34:C:34:2:.25,r35:C:35:2:.25,r36:C:36:2:.25,r37:C:37:2:.25
$R $S/r32/out/x2304 $S/r32/tr 400 2304 x2304 r34:C:34:2:.25,r35:C:35:2:.25,r36:C:36:2:.25,r37:C:37:2:.25
$R $S/r32/out/x2400 $S/r32/tr 400 2400 x2400 r33:C:33:2:.25,r34:C:34:2:.25,r35:C:35:2:.25
