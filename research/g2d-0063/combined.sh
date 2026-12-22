set -eu
mkdir -p completed
for m in plan cancel tear auto_dual bad nan auto_dense auto_bad projection clean fix fit reserve auto_tear;do
 key=insert
 if [ "$m" = clean ];then key=extreme;fi
 "$P" q/recovery.py checked "$m" "$key" completed/"$m".json
done
