set -eu
study36(){
  set -eu
  k=$1
  ref=$(mktemp -d)
  if [[ $k == test* ]];then
    "$P" -B "$D/scripts/screen36.py" "$k" dense "$ref" - > "$OUT/$k-dense.json"
  fi
  "$P" -B "$D/scripts/column_study.py" "$k" "$OUT" "$COL" "$ref" > "$ref/output"
  if [[ $k == test* ]];then cp "$ref/output" "$OUT/$k-stock.json";fi
  echo "study $k"
}
export -f study36
"$P" -B -c "from cases import cases;print(*list(cases)[::-1],sep=chr(10))" | xargs -P3 -n1 bash -c 'study36 "$1"' bash
