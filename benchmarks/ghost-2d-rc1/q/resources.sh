set -eu
for c in plan reserve cancel; do
 PYTHONPATH=challenge "$P" q/guard.py rc "$c" data/audit/insert/ref.npy
done
