# Reproducing the retained-tile study

Run these blocks in order in one Bash session from a Git clone of 14cole/20261028_GRIM with this handoff checked out. Use the repository's numerical Python environment with NumPy, SciPy, threadpoolctl and psutil. The archived sweep and allocator scripts use Linux /proc. To reproduce the full two-worker study, give the process four available CPU cores, at least 9 GiB of usable solve capacity and enough additional RAM for the operating system. Match Claude's four-CPU grant when comparing timings. Retain the temporary directory printed below for the raw fields, logs and product trees.

## Pinned inputs and fresh directories

The baseline is 36cbcfe, Claude's study is b179bce, the original witness script is 653e7ef, and the separate public product candidate is 2540a9e. The setup exports the archived evidence separately from the fresh test inputs. Check that the starting results directory contains exactly the three geometry files. Claude's original runner skips a case if it finds previous run JSON there.

~~~bash
set -euo pipefail
repo=$(git rev-parse --show-toplevel)
handoff="$repo/audits/codex-2026-12-03/issue27-reproduction"
test -f "$handoff/rescore_archive.py"

base=36cbcfe7c8429722e7329578eae655de9ba6d451
claude=b179bce88e5c62dcc87416a71153e74e3cdb9ccb
witness=653e7efc45351081a6333690a0ca38c0982c0351
ring_source=969d6aff8ecb84ecd3b9b616faf88ab5a4f75860
original_product=6d6ad0ddf33d416d808e7c9b3e58319e139fe9bc
candidate=2540a9eaf023eae65d836095adf3f17640255e56
git -C "$repo" fetch --no-tags origin main claude/stoic-johnson-3i6k4f \
  codex/ghost-compressed-retained-tile-witness-2026-12-03 \
  codex/ghost-compressed-tile-heap-release-2026-12-03
for rev in "$base" "$claude" "$witness" "$ring_source" "$original_product" "$candidate"; do
  git -C "$repo" cat-file -e "$rev^{commit}" || git -C "$repo" fetch --no-tags origin "$rev"
done

work=$(mktemp -d -t ghost-issue27.XXXXXX)
printf 'Study directory: %s\n' "$work"
study=audits/claude-2026-12-03/issue27-retained-tile
sweep_rel=audits/claude-2026-12-02/admission-review/sweep.py
archived="$work/archive/$study"
fresh="$work/fresh/$study"
sweep="$work/fresh/$sweep_rel"
mkdir -p "$work/archive" "$fresh/results" "$work/products" "$work/witness"
git -C "$repo" archive "$claude" "$study" | tar -x -C "$work/archive"
git -C "$repo" archive "$claude" "$sweep_rel" | tar -x -C "$work/fresh"
cp "$archived"/*.py "$archived"/*.patch "$archived/run_sweeps.sh" "$fresh/"
cp "$archived/results/"*.geo "$fresh/results/"
test "$(ls -A "$fresh/results" | wc -l)" -eq 3
ls -1 "$fresh/results"
git -C "$repo" show "$witness:audits/codex-2026-12-03/retained-tile-worker/witness.py" > "$work/witness/witness.py"
~~~

## Rescore the archived arrays

The script reads the recovery completion records and archived complex fields, then checks both channels at all 180 angles per frequency. The saved Boolean comes from the callback's result argument. In recovery mode a worker has already written its result and returns None. A parent solve supplies the result to the callback. The field arrays follow the requested frequency order even when workers finish out of order.

~~~bash
python "$handoff/rescore_archive.py" "$archived/results" > "$work/rescored-claude.json"
cmp "$work/rescored-claude.json" "$handoff/results/rescored-claude.json"
sha256sum "$work/rescored-claude.json"
~~~

Expected SHA-256 is 7dc95737308da16bb5d82ac3d45b04a0ed2202ddd8c778c94335649635137e4c.

## Build the comparison trees

The original witness exports its product by Git commit. Create a private local commit for Claude's literal trim patch. Its commit ID depends on local commit metadata. The tools/GHOST tree ID below checks the resulting contents. The scratch clone's shared object store also gives the witness access to the original ring fixture. For the separate reviewed implementation, use the public product commit directly.

~~~bash
products="$work/products"
scratch_repo="$work/trim-repo"
git clone --quiet --local --shared --no-checkout "$repo" "$scratch_repo"
git -C "$scratch_repo" config core.autocrlf false
git -C "$scratch_repo" checkout --quiet --detach "$base"
git -C "$scratch_repo" -c core.whitespace=cr-at-eol apply --index "$fresh/trim-before-admission.patch"
git -C "$scratch_repo" -c user.name='Local reproduction' -c user.email='reproduction@localhost' \
  -c commit.gpgsign=false commit --quiet -m 'Apply literal Claude trim patch to 36cbcfe for replay'
literal=$(git -C "$scratch_repo" rev-parse HEAD)
test "$(git -C "$scratch_repo" rev-parse "$literal:tools/GHOST")" = e853aa6a5d647e14e6786bf16418c03f1557c2e7

export_product() {
  mkdir -p "$products/$3"
  git -C "$1" archive "$2" tools/GHOST | tar -x -C "$products/$3"
}
export_product "$repo" "$base" m36
export_product "$scratch_repo" "$literal" m36_trim
export_product "$repo" "$base" m36_decline
export_product "$scratch_repo" "$literal" m36_both
export_product "$repo" "$candidate" release
for tree in m36_decline m36_both; do
  git -C "$products/$tree" -c core.whitespace=cr-at-eol apply "$fresh/decline-before-assembly.patch"
done
~~~

## Heap demonstration and isolated workers

The heap demonstration temporarily allocates about 1.6 GiB. Its RSS depends on the host allocator. The following four worker invocations reproduce Claude's diagnostics on the unmodified baseline. The last uses the instrumentation harness to trim memory. The next section exercises the actual patches in complete jobs.

~~~bash
cd "$fresh"
python heap_demo.py | tee "$work/heap-demo.txt"
ring=(--root "$products/m36" --geo results/ring.geo --freqs 3.0,3.06)
python worker.py "${ring[@]}" --replay 3.0 --out results/ring_w30
python worker.py "${ring[@]}" --replay 3.06 --out results/ring_w306
python worker.py "${ring[@]}" --probe --replay 3.0 --out results/ring_w30_probe
python worker.py "${ring[@]}" --trim --replay 3.06 --out results/ring_w306_trim
~~~

## Fresh complete sweeps

Run the jobs serially at the shell level so independent sweeps do not compete for resources. The solver uses its real frequency worker pool when requested. The options below use both polarizations, 180 monostatic angles, fixed P1 meshes and the unattended CPU allowance. All wall times charge failed worker attempts and subsequent parent completion. Runtime for the complete grid can extend to hours.

~~~bash
cd "$fresh"
job() {
  local name=$1 tree=$2 geo=$3 freqs=$4 budget=$5 mode=$6 workers=$7
  python "$sweep" --root "$products/$tree" --geo "results/$geo.geo" --freqs "$freqs" \
    --budget "$budget" --factorization "$mode" --workers "$workers" --no-interactive --out "results/$name"
  python -c 'import json,sys; r=json.load(open(sys.argv[1])); assert r["outcome"]=="returned" and r["recovery_state"]=="completed" and r["quality_gate"]["passed"], r' "results/$name.json"
}

job ring_main m36 ring 3.0,3.06 9 compressed auto
job ring_trim m36_trim ring 3.0,3.06 9 compressed auto
job ring_decline m36_decline ring 3.0,3.06 9 compressed auto
job ring_both m36_both ring 3.0,3.06 9 compressed auto
job ring_serial m36 ring 3.0,3.06 9 compressed 1
job ring_dense m36 ring 3.0,3.06 9 automatic 1

job spiral_main m36 spiral 9.0,9.18 9 compressed auto
job spiral_both m36_both spiral 9.0,9.18 9 compressed auto
job spiral_serial m36 spiral 9.0,9.18 9 compressed 1
job spiral_dense m36 spiral 9.0,9.18 9 automatic 1
# Additional single-patch held-out run, absent from Claude's archive.
job spiral_trim m36_trim spiral 9.0,9.18 9 compressed auto

job control_main m36 thin1500 9.0,9.5 3 compressed auto
job control_both m36_both thin1500 9.0,9.5 3 compressed auto
job control_main2 m36 thin1500 9.0,9.5 3 compressed auto
# Fresh same-mesh Dense reference for every control comparison.
job control_dense m36 thin1500 9.0,9.5 3 dense 1
job control_main_w2 m36 thin1500 9.0,9.5 3 compressed 2
job control_both_w2 m36_both thin1500 9.0,9.5 3 compressed 2
job control_trim_w2 m36_trim thin1500 9.0,9.5 3 compressed 2
job control_main_w2b m36 thin1500 9.0,9.5 3 compressed 2

# Separate complete sweep measurements of the public implementation.
job ring_release release ring 3.0,3.06 9 compressed auto
job spiral_release release spiral 9.0,9.18 9 compressed auto
job control_release_w2 release thin1500 9.0,9.5 3 compressed 2
python "$handoff/rescore_archive.py" "$fresh/results" > "$work/rescored-fresh.json"
~~~

For comparison with the archive, check that the ring and spiral reference runs report Dense and the control's Automatic-width Compressed run reports sequential. Hardware and available memory can change those choices. Each fresh case writes an NPZ, JSON, and recovery folder with the two published frequency artifacts.

## Original public witness

The original witness enforces four usable physical cores within the process's CPU grant and a full 9 GiB of usable solve memory. Its calls give the replayed frequency two CPUs. A VM exposing four logical CPUs on only two physical cores fails that prerequisite. Claude's worker.py has different CPU admission and can run there with a smaller grant. The original witness reports one frequency's scalar outcome. Full-sweep evidence above distinguishes which process published each frequency and measures the angular fields.

~~~bash
python "$work/witness/witness.py" --repo "$repo" --product "$original_product" > "$work/witness/original.json"
python "$work/witness/witness.py" --repo "$scratch_repo" --product "$literal" > "$work/witness/claude-literal.json"
python "$work/witness/witness.py" --repo "$repo" --product "$candidate" > "$work/witness/release.json"
python - "$work/witness" <<'PY'
import json, sys
from pathlib import Path
for path in sorted(Path(sys.argv[1]).glob("*.json")):
    data = json.loads(path.read_text())
    grants = [(r["frequency"], r["memory_gib"]) for r in data.get("worker_plans", [])]
    print(path.stem, data["outcome"], grants, data.get("angles_per_channel"))
PY
~~~

On the measured glibc hosts the original product reports retained_tile_refusal and the two patched products report published. A recognized refusal exits successfully. Read the outcome in the JSON to distinguish it from publication.

## Storage and allocator controls

Run the sampled-storage counterexample against the pinned baseline and record the allocator behavior in fresh processes. The allocator probe uses Linux smaps. The optional jemalloc control requires an installed shared library.

~~~bash
cp "$handoff/sample_cap_counterexample.py" "$work/"
PYTHONPATH="$products/m36/tools/GHOST" OPENBLAS_NUM_THREADS=1 python "$work/sample_cap_counterexample.py" > "$work/sample-cap.json"
for pattern in none prefix interleaved; do
  OPENBLAS_NUM_THREADS=1 python "$handoff/allocator_probe.py" "$pattern" gc
done > "$work/allocator-local.jsonl"
jemalloc=$(ldconfig -p | awk '/libjemalloc[.]so/ {if (!lib) lib=$NF} END {print lib}')
if [ -n "$jemalloc" ]; then
  LD_PRELOAD="$jemalloc" MALLOC_CONF='dirty_decay_ms:60000,muzzy_decay_ms:60000' OPENBLAS_NUM_THREADS=1 \
    python "$handoff/allocator_probe.py" interleaved gc > "$work/allocator-jemalloc-local.jsonl"
fi
~~~
