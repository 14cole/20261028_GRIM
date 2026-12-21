cd $S/r50; mkdir -p o/big
C="star6k star10k mix9k skew12k"
for r in 0 1 2; do i=0; for c in $C; do
  if [ $(( (i + r) % 2 )) -eq 0 ]; then order="base trial"; else order="trial base"; fi
  for tr in $order; do s=$(date +%s.%N); bash s/run.sh $tr $c time $r > o/tmp.json 2>> o/time.err; e=$(date +%s.%N); python3 -I -c "import json,sys; d=json.load(open('o/tmp.json')); d['launch']=$e-$s; print(json.dumps(d))" >> o/time.jsonl; done
  i=$((i+1)); done; done
echo ok > o/time.done
for c in $C; do for tr in base trial; do OUT=$S/r50/o/big bash s/run.sh $tr $c capture 0 >> o/audit.jsonl 2>> o/audit.err; done; TH=4 OUT=$S/r50/o/big bash s/run.sh base $c direct 0 >> o/audit.jsonl 2>> o/audit.err; done
echo ok > o/audit.done
