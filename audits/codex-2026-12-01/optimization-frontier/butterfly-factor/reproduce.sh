#!/usr/bin/env bash
set -eu
if [ "$#" -ne 2 ]; then
  echo 'Usage: bash reproduce.sh /path/to/3087561-checkout /path/to/new-output-directory' >&2
  exit 2
fi
source_root=$(realpath "$1")
out_dir=$(realpath -m "$2")
cd "$(dirname "$0")"
mkdir -p "$out_dir"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python build_dense.py --root "$source_root" --samples 1536 --out "$out_dir/raw1536.json"
for pol in TE TM; do
  python factor.py "$out_dir/raw1536" "$pol" "$out_dir/target_$pol.json" --balance --depth 4 --local-fraction .2
  python factor.py "$out_dir/raw1536" "$pol" "$out_dir/combined_$pol.json" --depth 4 --local-fraction .2
  python factor.py "$out_dir/raw1536" "$pol" "$out_dir/shallow_$pol.json" --balance --depth 2 --local-fraction .4
  python factor.py "$out_dir/raw1536" "$pol" "$out_dir/shallow_tuned_$pol.json" --balance --depth 2 --local-fraction .3
  python trace_factors.py "$out_dir/raw1536" "$pol" "$out_dir/trace_$pol.json" --local-fraction .3
  python trace_factors.py "$out_dir/raw1536" "$pol" "$out_dir/trace_loose_$pol.json" --local-fraction .65
  python trace_factors.py "$out_dir/raw1536" "$pol" "$out_dir/trace_edge_$pol.json" --local-fraction .7
done
