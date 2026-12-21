cd $S/r50
for r in 0 1 2 3; do i=0; for c in star6k skew2k; do
  if [ $(( (i + r) % 2 )) -eq 0 ]; then order="base fallback"; else order="fallback base"; fi
  for tr in $order; do OUT=$S/r50/o/fb bash s/run.sh $tr $c time $r >> o/fb.jsonl 2>> o/fb.err; done
  i=$((i+1)); done; done
echo ok > o/fb.done
