# Reproduction and hardware coverage

Use a clone of `14cole/20261028_GRIM` and the runtime packages listed in requirements.txt. These examples use Linux with the packaged native libraries. The Windows comparison uses the Python driver and workflow in the magnetic-film evidence branch. The intermediate ladder reads Linux sysfs topology and expects an x86 Linux machine for the eight-core replay.

```bash
git fetch origin main claude/stoic-johnson-3i6k4f codex/ghost-conductor-crossover-points-2026-12-02 codex/ghost-routing-response-2026-12-02 codex/ghost-magnetic-film-shape-evidence-2026-12-02 codex/research-in-memory-nonlocal-layer-routing-2026-12-02 codex/ghost-batch-dense-forecast-fix-2026-12-02
R=$(mktemp -d)
git worktree add --detach "$R/product" 043e9c8
git worktree add --detach "$R/crossover" 6f42f6d
git worktree add --detach "$R/response" origin/codex/ghost-routing-response-2026-12-02
mkdir "$R/claude"
git archive 969d6af audits/claude-2026-12-02/improvement-study | tar -x --strip-components=3 -C "$R/claude"
LADDER="$R/crossover/audits/codex-2026-12-02/conductor-crossover-points"
REPLY="$R/response/audits/codex-2026-12-02/routing-response"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python "$LADDER/measure.py" "$R/product" "$R/claude/prof.py" "$R/one" --cpus 1
python "$LADDER/measure.py" "$R/product" "$R/claude/prof.py" "$R/four" --cpus 4
python "$REPLY/electrical_size.py" "$R/product" "$R/claude" "$R/electrical-6000" --size 6000 --ppw 20
PYTHONPATH="$R/product/tools/GHOST" python "$REPLY/verify_batch.py" "$R/claude/results"
```

The physical eight-core run remains open. On a host with eight distinct physical cores available to the process, run the same `measure.py` command with a new output directory and `--cpus 8`. Record the actual assembly and BLAS teams, VM topology, affinity, cgroup CPU quota, available RAM and whether either backend falls back. A physical CPU model name, logical CPU count, or an eight-thread request cannot establish an eight-core measurement. The Linux and Windows cross-platform film commands and fixture construction are recorded at `e1b7b6c`, `audits/codex-2026-12-02/windows-thin-layer/MULTISHAPE_REPORT.md`.

The private download accompanying this report includes the generated comb inputs, raw complex fields and reproduction scripts. The public GitHub workflow scores raw fields on the runner and records scalar comparisons. The old strip and legacy-pairing checks can be reproduced from `audits/claude-2026-12-02/cross-exam-response/results` at `6d9007f`.

Generate the independent PEC counterexample with the following commands. The generated files for all three counts are byte-identical to the inputs in the local evidence archive. The public prof.py reproducer below captures complete angle arrays. The private archive also includes the original launcher with explicit four-core Linux CPU affinity and whole-process timers.

```bash
for n in 6000 7000 8000; do
    python "$REPLY/comb_fixture.py" "$n" "$R/comb$n.geo"
    for attempt in 1-dense 2-compressed 3-compressed 4-dense; do
        mode=${attempt#*-}
        python "$R/claude/prof.py" --noprofile --root "$R/product" \
          --geo "$R/comb$n.geo" --freq 12 --angles 180 --cpus 4 \
          --factorization "$mode" --out "$R/comb$n-$attempt"
    done
done
```

To examine the corrected batch forecasts, run verify_batch.py in the same way with PYTHONPATH pointing to tools/GHOST in a checkout at 71038f0. Compare the reported phase peak, final booked peak and model for both polarizations. The field-control and complete pool replays are described in the private archive.

The final 9 GiB ring comparison and retained-tile failure can be reproduced from the private download, using desktop-throughput/reproduce.sh with the Git clone and an empty scratch directory. The full two-frequency arrays are in desktop-throughput/serial/fields.npz and desktop-throughput/compressed/fields.npz. The separate worker replay records its booked width, CPUs, memory, first rejected tile and original traceback. The public scalar copy is measurements/two-frequency-9gib.json.

The standalone worker reproduction is now public at 653e7ef in audits/codex-2026-12-03/retained-tile-worker. For the earlier private fixed-validation packaged Slurm replay, use the generated script after the plan step instead of the direct smoke.py worker invocation. This runs the exact source snapshot named by the manifest.

```sh
SLURM_ARRAY_TASK_ID=0 SLURM_CPUS_PER_TASK=1 SLURM_MEM_PER_NODE=3072 bash e2e-plan-dense/run_*/submit_job0.slurm
python controls.py
```
