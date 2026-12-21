set -eu
act(){
  set -eu
  label=$1
  shift
  dir=$(mktemp -d)
  for spec in dense-none "$@";do
    mode=${spec%-*}
    kind=${spec#*-}
    target=$DEST/$label-$spec.json
    "$P" -B "$D/scripts/transaction.py" "$label" "$mode" "$kind" ok audit "$dir" "$OUT" > "$dir/out" 2>"$dir/err" || {
      echo "FAILED $label $spec";tail -12 "$dir/err"
      continue
    }
    cp "$dir/out" "$target"
    "$P" -B -c "import json;x=json.load(open('$target'));print(x['case'],x['gates'], x['backend'],x['over'],x['field'])"
  done
}
export -f act
{
 echo lobes0 columns-none columns-local columns-away columns-hidden columns-tiny columns-gap columns-needle
 echo sister0 columns-none columns-local columns-away columns-needle repair-none stock-stockhit repair-stockhit
 echo skew2 columns-away columns-local
 echo lens0 columns-away
 echo test22 columns-none columns-away columns-hidden repair-away
 echo test24 columns-none columns-away repair-away
} | xargs -P2 -L1 bash -c 'act "$@"' bash
