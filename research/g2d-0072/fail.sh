set -eu
for case in plan reserve cancel; do
  "$P" jury/guard.py combined "$case" data/broad/insert/ref.npy >>logs/resource 2>&1
done
