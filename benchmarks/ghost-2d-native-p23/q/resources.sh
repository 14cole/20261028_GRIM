set -eu
for c in plan reserve cancel; do
 PYTHONPATH=challenge "$P" q/guard.py rc "$c" data/audit/p3_insert/ref.npy
done
