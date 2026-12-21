set -eu
run_case() {
  label=$1
  ref=$(mktemp -d)
  for arm in dense stock;do
    "$P" -B "$D/scripts/screen36.py" "$label" "$arm" "$ref" "$OUT/$label-list.json" > "$ref/$arm" 2> "$ref/warnings" || {
      echo "FAILED $label $arm"
      tail -15 "$ref/warnings"
      return 1
    }
    cp "$ref/$arm" "$OUT/$label-$arm.json"
    if test -s "$ref/warnings";then tail -2 "$ref/warnings";fi
  done
  "$P" -B -c "import json;d=json.load(open('$ref/stock'));print('$label',d['backend'],d['gates'],d['over'],d['field'])"
}
export -f run_case
"$P" -B -c "from cases import cases;print(*(k for k in cases if not k.startswith('test')),sep=chr(10))" | xargs -P3 -n1 bash -c 'run_case "$1"' bash
