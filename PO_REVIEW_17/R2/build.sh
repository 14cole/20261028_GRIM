#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work="$1"
source_path=../../PO_REVIEW_16/R2
mkdir -p "$work"
bash ../../PO_REVIEW_3/R1/prepare.sh "$work"
for case in A B; do
    mkdir -p "$case"
    python -B extract.py "$work" "$case"
done
cp "$source_path"/{edges.py,diagonal.py,samples.py,edges.cpp,pairs.cpp} "$work/"
for case in A B; do
    cp "$case/mesh.npz" "$work/"
    python -B "$work/samples.py" "$work"
    python -B "$work/diagonal.py" "$work" build
    python -B "$work/edges.py" "$work"
    cp "$work"/{self_blocks,edge_blocks,base_edges,samples}.npz "$case/"
done
