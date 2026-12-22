set -u
mkdir -p faults
c=0
for m in tear auto_dual plan cancel bad nan fix auto_dense auto_bad projection fit reserve auto_tear clean; do
  key=insert
  if [ "$m" = clean ]; then key=extreme;fi
  "$P" q/recovery.py final/candidate "$m" "$key" faults/"$m".json || c=1
done
exit "$c"
