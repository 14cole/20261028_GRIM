set -eu
unit() {
  set -eu
  label=$1
  shift
  ref=$(mktemp -d)
  for spec in dense-none-ok "$@";do
    read -r policy mode fault <<< "${spec//-/ }"
    out=$OUT/$label-$spec.json
    "$P" -B "$D/scripts/transaction.py" "$label" "$policy" "$mode" "$fault" audit "$ref" "$OUT" > "$ref/out" 2> "$ref/log" || {
      echo "$label $spec failed"
      tail -12 "$ref/log"
      continue
    }
    cp "$ref/out" "$out"
    "$P" -B -c "import json;x=json.load(open('$out'));print('$label $spec', x[0].get('denied') if type(x)==list else (x['gates'],x['backend'],x['over'],x['field']))"
  done
}
export -f unit
{
 echo lobes0 repair-none-ok repair-local-ok fallback-local-ok stock-local-ok repair-stockhit-ok stock-stockhit-ok repair-away-ok repair-gap-ok repair-tiny-ok repair-conflict-ok
 echo skew0 repair-local-ok repair-away-ok repair-hidden-ok
 echo sister0 repair-local-ok fallback-local-ok repair-away-ok repair-hidden-ok
 echo lens0 repair-local-ok repair-away-ok
 echo skew2 repair-local-ok repair-away-ok
 echo pinch1 repair-local-ok
 echo ring288 repair-local-ok
 echo ring416 repair-local-ok
 echo ring576 repair-local-ok
 echo mild0 repair-local-cap repair-local-storage repair-local-crc repair-local-cancel repair-local-probe repair-conflict-two
} | xargs -P3 -L1 bash -c 'unit "$@"' bash
