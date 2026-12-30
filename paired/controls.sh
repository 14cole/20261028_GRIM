set -eu
cd "$(dirname "$0")"
for name in A E; do
    python pair.py "$name" 3 study --unit inches --directory controls
    python lips.py "$name" 3 --unit inches --directory controls
done
for name in A D E; do
    python lips.py "$name" 3 --sub 128
done
python pair.py D 3.02 study --unit inches --directory controls
python lips.py D 3.02 --unit inches --directory controls
python lips.py D 3.02 --sub 128
python lips.py E 3 --cap 4 --directory controls
