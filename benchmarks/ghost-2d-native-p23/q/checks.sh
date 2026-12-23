set -eu
bash q/safety.sh > logs/safety 2>&1
bash q/resources.sh > logs/resources 2>&1
mkdir -p data/fallback
for k in p3_magnet p2_offset;do
 "$P" q/fallback.py rc "$k" 0 data/fallback "$k" compressed 1 3 global
done
