set -eu
for key in "$@";do
    "$P" normrun.py "$key" base
    "$P" normrun.py "$key" verify
    "$P" trial57.py "$key" dense ref
    "$P" tab.py "work/$key/ref.json"
    "$P" release.py "$key" ref
done
