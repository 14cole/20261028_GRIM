set -eu
while read -r k; do
  d=work/check/$k
  mkdir -p "$d"
  for mode in stock dense;do
    "$P" -B trial.py "$k" "$mode" 0 "$d" "$mode"0 >"$d/$mode.log" 2>&1 || { tail -5 "$d/$mode.log";exit 1; }
    tail -1 "$d/$mode.log"
  done
done < <(awk -v lane="$1" 'NR%3==lane' plan)
