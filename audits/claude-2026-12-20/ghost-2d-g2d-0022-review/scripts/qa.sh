cd $S/r38
run(){ # tree geo cap tag freqs [workers]
  SW_WORKERS=${6:-} python3 -B s/sw.py t/$1 fx/$2.geo $3 $4 o $5 >> o/qa.log 2>&1 || echo "FAIL $4" >> o/qa.log; }
I=1,2,3,4,42; M=2,4,6,8,47,48; P=2,4,6,8,39,40; L=1,2,3,4,5,6,7,8,9,10,11,12,42
run base ibc 6.2 ibc-base-1 $I; run mix ibc 6.2 ibc-mix-1 $I; run nopad ibc 6.2 ibc-nopad-1 $I; run base ibc 6.2 ibc-two-1 $I 2; run mix ibc 6.2 ibc-mix-2 $I; run base ibc 6.2 ibc-base-2 $I
run base magnet 8.5 mag-base-1 $M; run mix magnet 8.5 mag-mix-1 $M; run nopad magnet 8.5 mag-nopad-1 $M; run base magnet 8.5 mag-two-1 $M 2
run base ibc 6.2 long-base-1 $L; run mix ibc 6.2 long-mix-1 $L; run base ibc 6.2 long-two-1 $L 2
run mix pair 6.4 pair-mix-1 $P; run base pair 6.4 pair-two-1 $P 2; run base pair 6.4 pair-base-1 $P
echo QA_DONE >> o/qa.log
