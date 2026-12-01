set -eu
test "$#" = 1 || { echo "Usage: bash run.sh /path/to/main-checkout-at-3087561"; exit 1; }
MAIN=$(realpath "$1")
here=$(cd "$(dirname "$0")" && pwd)
cd "$here"
mkdir -p results
trees=$(mktemp -d)
trap 'rm -rf "$trees"' EXIT
for name in candidate revised; do
  mkdir "$trees/$name"
  cp -a "$MAIN/tools" "$trees/$name/"
  case "$name" in
    candidate) patch="$here/centered-incident-original.patch";;
    revised) patch="$here/centered-incident-empty-safe.patch";;
  esac
  (cd "$trees/$name" && git -c core.whitespace=cr-at-eol apply "$patch")
done
for name in stock candidate revised; do
  if test "$name" = stock; then src="$MAIN"; else src="$trees/$name"; fi
  if OPENBLAS_NUM_THREADS=1 python regression.py "$src" > "results/regression_${name}.txt" 2>&1; then
    test "$name" != candidate || { echo "Original candidate unexpectedly passed empty regression"; exit 1; }
  else
    test "$name" = candidate || { cat "results/regression_${name}.txt"; exit 1; }
  fi
  for mode in edges fixed automatic; do
    OPENBLAS_NUM_THREADS=1 python control.py "$src" "$mode" moved "results/${mode}_${name}_moved"
    if test "$mode" != edges && test "$name" != revised; then
      OPENBLAS_NUM_THREADS=1 python control.py "$src" "$mode" origin "results/${mode}_${name}_origin"
    fi
  done
done
python score.py
