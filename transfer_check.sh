set -eu
for k in "$@";do
    "$P" normrun.py "$k" verify
    "$P" trial57.py "$k" dense normref
    "$P" tab.py "work/$k/normref.json"
    "$P" release.py "$k" normref
done
