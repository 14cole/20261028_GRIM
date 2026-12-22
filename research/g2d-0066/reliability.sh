set -eu
test -d prior
mkdir -p faults
for m in plan cancel tear auto_dual auto_bad reserve fix fit auto_tear nan bad auto_dense projection clean
do
  key=insert
  if test "$m" = clean; then key=extreme;fi
  "$P" prior/recovery.py lean "$m" "$key" faults/"$m".json
done
