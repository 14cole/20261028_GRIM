# PR #77's own benchmark (scripts/benchmark_twod_compact_sampling.py at the PR head), run on Linux after the other lists finish
R=$1; cd "$(dirname "$0")"; until [ -f lp1.txt.done ] && [ -f lpol.txt.done ]; do sleep 30; done
mkdir -p $R/out/bench; cd $R/t/p77/tools/GHOST
for spec in "separate --reverse" "separate" "disk" "disk --reverse"; do tag=$(echo $spec | tr -d ' -'); [ -s $R/out/bench/$tag.json ] || timeout 3000 python scripts/benchmark_twod_compact_sampling.py $spec --threads 4 --out $R/out/bench/$tag.json > $R/out/bench/$tag.log 2>&1; done
echo done > $R/out/bench/done
