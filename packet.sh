set -eu
key=$1;ref=$2;shift 2
for t in "$@";do
   tag=${t%:*};seed=${t#*:}
   "$P" trial57.py "$key" "$tag" "$tag$seed" "$seed"
done
"$P" trial57.py "$key" dense "$ref"
"$P" tab.py "work/$key/$ref.json"
"$P" release.py "$key" "$ref"
