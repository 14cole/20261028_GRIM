set -eu
for m in base together;do "$P" -B compare.py cards "$m" "$m";done
"$P" -B timings.py large cards
