set -eu
for k in extreme contrast100 ecc;do
    "$P" run.py "$k" standard clean
done
