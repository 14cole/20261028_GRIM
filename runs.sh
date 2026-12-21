set -eu
key=$1
shift
where="data/$key"
mkdir -p "$where"
for tag in "$@";do
    arm=${tag%?}
    rep=${tag: -1}
    if [ -f "$where/$tag.json" ]; then continue; fi
    "$P" -B trial.py "$key" "$arm" "$rep" "$where" "$tag" >"$where/$tag.log" 2>&1 || { echo "abnormal $key $tag"; tail -4 "$where/$tag.log"; exit 1; }
    tail -1 "$where/$tag.log"
done
