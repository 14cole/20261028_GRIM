set -eu
for k in duet mantle; do
  for arm in stock shared; do
    "$P" q/endpoint.py "$arm" "$k" "$arm"
  done
done
