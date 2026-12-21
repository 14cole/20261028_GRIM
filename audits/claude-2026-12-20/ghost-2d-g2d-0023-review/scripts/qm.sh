cd $S/r40; K=$S/r40/kit/src; B=$S/r38/t/base; F=$S/r38/fx
run(){ # tag geo cap freqs tmp [VAR=VAL...]
  tag=$1; geo=$2; cap=$3; fr=$4; tmp=$5; shift 5
  env TMPDIR=$tmp SW_KIT=$K "$@" python3 -B s/sw2.py $B $F/$geo.geo $cap $tag om $fr >> om/log.txt 2>&1 || echo "FAIL $tag" >> om/log.txt; }
A=1,2,3,4,5,6,7,8,9,10; P=1,3,5,7,8
run m6-ctl-1 magnet 6 $A /dev/shm SW_TRACE=1; run m6-pad-1 magnet 6 $A /dev/shm SW_TRACE=1 SW_PAD=1; run m6-trim-1 magnet 6 $A /dev/shm SW_TRACE=1 SW_TRIM=1; run m6-plain-1 magnet 6 $A /dev/shm; run m6-disk-1 magnet 6 $A /tmp SW_TRACE=1
run m6-disk-2 magnet 6 $A /tmp SW_TRACE=1; run m6-trim-2 magnet 6 $A /dev/shm SW_TRACE=1 SW_TRIM=1; run m6-pad-2 magnet 6 $A /dev/shm SW_TRACE=1 SW_PAD=1; run m6-ctl-2 magnet 6 $A /dev/shm SW_TRACE=1; run m6-plain-2 magnet 6 $A /dev/shm
run m6-two-1 magnet 6 $A /dev/shm SW_WORKERS=2; run m6-two-2 magnet 6 $A /dev/shm SW_WORKERS=2
run m43-ctl-1 magnet 4.3 $A /dev/shm SW_TRACE=1; run m43-trim-1 magnet 4.3 $A /dev/shm SW_TRACE=1 SW_TRIM=1; run m43-pad-1 magnet 4.3 $A /dev/shm SW_TRACE=1 SW_PAD=1; run m43-trim-2 magnet 4.3 $A /dev/shm SW_TRACE=1 SW_TRIM=1; run m43-ctl-2 magnet 4.3 $A /dev/shm SW_TRACE=1
run p6-ctl-1 pair 6 $P /dev/shm SW_TRACE=1; run p6-pad-1 pair 6 $P /dev/shm SW_TRACE=1 SW_PAD=1; run p6-pad-2 pair 6 $P /dev/shm SW_TRACE=1 SW_PAD=1; run p6-ctl-2 pair 6 $P /dev/shm SW_TRACE=1; run p6-disk-1 pair 6 $P /tmp SW_TRACE=1
run d6-ctl-1 duo 6 $A /dev/shm SW_TRACE=1; run d6-pad-1 duo 6 $A /dev/shm SW_TRACE=1 SW_PAD=1; run d6-trim-1 duo 6 $A /dev/shm SW_TRACE=1 SW_TRIM=1; run d6-ctl-2 duo 6 $A /dev/shm SW_TRACE=1; run d6-pad-2 duo 6 $A /dev/shm SW_TRACE=1 SW_PAD=1
echo QM_DONE >> om/log.txt
