set -eu
export PYTHONPATH="$G:$PWD/src:$A/src"
tag=$1
shift
mkdir -p correction
here=$PWD
tmp=$(mktemp -d)
mkdir -p "$tmp/native"
(cd "$tmp"; "$P" "$here/src/native_ref.py" "$tag" "$tmp")
for i in "$@";do
    for k in 0 12;do
        "$P" "src/${MODE:-correct}.py" "$tag" "$tmp" "$i" "$k"
    done
done
