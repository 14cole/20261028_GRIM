set -eu
mkdir -p inject
for issue in mask changed source stop refusal rebuild decline alloc clean;do
 "$P" q/inject.py shared "$issue" inject/"$issue".json
done
