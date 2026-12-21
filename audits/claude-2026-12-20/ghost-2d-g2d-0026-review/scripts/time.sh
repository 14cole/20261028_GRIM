t(){ lab=$1; arm=$2; c=$3; shift 3; OUTF=time NODENSE=1 s/one.sh $lab $arm 0 $c "$@"; }
for rep in 1 2; do
 for c in "oval_1000_760" "fill_1130_260 FILL=900_0_1_0" "fill_1900_600"; do
  if [ $rep = 1 ]; then order="I S M A AZ"; else order="AZ A M S I"; fi
  for l in $order; do case $l in I) t I I $c;; S) t S F $c CUTOFF=1e-14;; M) t M F $c CUTOFF=1e-14 FITTOL=1e-13;; A) t A A $c;; AZ) t AZ A $c FITTOL=1e-13;; esac; done
 done
done
echo T_DONE >> o/log.txt
