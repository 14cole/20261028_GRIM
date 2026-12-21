cd $S/r38
run(){ # tree geo cap tag freqs [workers]
  SW_WORKERS=${6:-} python3 -B s/sw.py t/$1 fx/$2.geo $3 $4 o $5 >> o/qa.log 2>&1 || echo "FAIL $4" >> o/qa.log; }
M=2,4,6,8,47,48; B=26,29,32,42
run base magnet 8.5 mag-two-2 $M 2; run mix magnet 8.5 mag-mix-2 $M; run nopad magnet 8.5 mag-nopad-2 $M; run base magnet 8.5 mag-base-2 $M; run mix magnet 8.5 mag-mix-3 $M; run base magnet 8.5 mag-two-3 $M 2
run base ibc 13.68 bigd-base-1 $B; run mix ibc 13.68 bigd-mix-1 $B; run base ibc 13.68 bigd-two-1 $B 2
echo QB_DONE >> o/qa.log
