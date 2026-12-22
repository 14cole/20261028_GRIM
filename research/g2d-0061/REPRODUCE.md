# Reproducing the G2D-0061 Linux screen

[Source freeze](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061) · [pinned base](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) · [Windows boundaries](WINDOWS.md)

Use a clean disposable checkout of the source freeze with raw file endings preserved. Its tools/GHOST tree is identical to the base. Inspect the code before use. No dependency or service installation is required by the kit. The measurements used Linux x86-64 on Xeon Platinum 8573C with a shared four-core quota and 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1 and GCC 14.2.0. Scratch and neighboring work also occupied memory. All campaign processes ran with one CPU affinity, one solver thread and one BLAS thread. Use assertions. In this directory, choose an unused scratch path for OUT with sufficient capacity. The runner never reuses a case folder. On interruption keep the failed record and restart just that case under a fresh parent.

```bash
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1
base=$(realpath ../../tools/GHOST)
far="$OUT/proxy"
sha256sum -c SOURCE.sha256
sh native/build.sh
python build.py "$base" "$far"
python suite.py "$base" stock
python suite.py "$far" stock
python suite.py "$far" both
```

The driver expects no other GHOST or X experiment variables. The baseline uses its distributed far library. Only the near and combined arms load the two private prototypes in native/. The isolated proxy path contains the checked G2D-0055 patch and source. No G2D-0060 revision is included. No changes are needed in a normal product checkout.

## Four-way numerical audit

Each case uses one fresh process per arm followed by a fresh dense direct-RHS reference, with full all-row matrix products on all returned columns. The runner compares shape, scene, mesh, excitation and solution digests before discarding temporary current arrays. Keep one arm set per folder. The first 16 names form the primary screen. The next 12 are additional controls. The indicated case count is per arm. The 361 integer azimuths include both 0 and 360. The channels use 256 and 105 column batches.

```bash
python batch.py "$base" "$far" "$OUT/raw" notch fin shield lip ramp strips prism magnet foil backed offset insert gap islands bridge loose
python batch.py "$base" "$far" "$OUT/raw" offsetP2 finP3 talon pebbles sails loss ecc stack cyl192 cyl384 cyl768 extreme
python batch.py "$base" "$far" "$OUT/auto" fin lip strips magnet backed insert islands loose --arms stock both --method automatic
python batch.py "$base" "$far" "$OUT/seed1" ecc loss stack --seed 1 --arms stock both
python batch.py "$base" "$far" "$OUT/seed2" ecc loss stack --seed 2 --arms stock both
```

Controlled draws begin at 4100500 + 100 times the seed offset. Nonzero offsets also change the stock fit seed from 20261017. Proxy skeletons are deterministic. Changing the draws tests sampling sensitivity, never independence from algorithm design. The three cylinder sizes are evaluated against a two-interface series with relative permittivities 3.4−0.08i and 100. The separate extreme case uses 400. The reference checks converge at modal truncations 24 and 32.

## Timing and transfer

Only fresh processes without the dense audit hooks contribute timings. Use sequential runs on a quiet host for replication. The original portfolio ran multiple independent cases concurrently, each on a fixed CPU under a shared quota. The process clock spans child creation to exit and excludes the local wait for memory. The solver clock includes all solver stages. Peak is process RSS. These are relative Linux development measurements, not desktop estimates. The two lines per timing panel reproduce the pair order within each case. The repeat order alternates, so one arm runs first twice. The two larger cases each have a single pair, in opposite orders. They compare against stock at the same inputs, with no same-mesh dense references in this run.

```bash
python batch.py "$base" "$far" "$OUT/timing" notch shield ramp prism foil offset gap bridge --time-only --times 3 --arms stock both
python batch.py "$base" "$far" "$OUT/timing" lip fin magnet strips insert backed loose islands --time-only --times 3 --arms stock both
python batch.py "$base" "$far" "$OUT/incremental" notch shield ramp prism foil offset gap bridge --time-only --times 3 --arms near both
python batch.py "$base" "$far" "$OUT/scaling" wideinsert_16_2.5 wideember_8.2_2 --time-only --times 1 --method automatic --arms stock both
```

The source tables report relative percentage changes. Each case uses the median of its three paired changes. Average the two case medians within each family and take the median across families. Compare the second members alone and omit each family and the airfoil separately. In the incremental panel take the median of the eight case medians. Shared operator counters are divided by the number of sharing targets to avoid double counting. Timings are never taken from the four-way audit.

## Bistatic, nulls, guards and calibration

```bash
mkdir "$OUT/phy" "$OUT/nulls"
keys="notch shield ramp magnet backed insert islands loose"
python physics.py "$base" ref "$OUT/phy" $keys
python physics.py "$base" stock "$OUT/phy" $keys
python physics.py "$far" both "$OUT/phy" $keys
for k in metal magnet pair coat; do
  python nulls.py "$base" "$k" stock dense "$OUT/nulls"
  python nulls.py "$base" "$k" stock compressed "$OUT/nulls"
  python nulls.py "$far" "$k" both compressed "$OUT/nulls"
done
for mode in plan reserve cancel; do
  python guard.py "$far" "$mode" "$OUT/raw/insert/ref.npy"
done
for sides in 2400 3200; do
  python circle_scan.py "$base" "$sides"
  python circle_scan.py "$far" "$sides"
done
python collect.py "$OUT" "$OUT/summary"
```

The 24-by-360 test uses reversed pairs and a scatter-to-extinction ratio. For passive materials absorbed power is allowed. The separate deep-null test uses previously frozen angles and slopes at four physical geometries, measuring absolute discrepancies below −80 dB. Per-sample phase is undefined at zero. The proposed 0.00001 dB and 0.00001 degree investigation has no production role. Guard probes lower the allocation or retained cap or raise an interrupt at a real checkpoint. They do not simulate actual OS exhaustion. The circle instrumentation stops at the first failed check or at the first check including both boundary equations. It never completes a solve. The initial exploratory counts 4800 and 6400 produced twice the intended unknown counts. They are outside the required matrix.

## Additional Automatic panel and checks

The source freeze above identifies every numerical input. The reporting-only finish.py in the completed evidence adds cross-checks and the supplementary small Automatic timing comparison. Run from the final evidence checkout after verifying that all entries in SOURCE.sha256 are identical to the freeze. For an independent clean replay, re-extract the frozen kit to another directory, validate the hashes, rebuild the proxy and both libraries, and run the first two four-way controls (notch and insert) under OUT/replay. Then run the following.

```bash
python batch.py "$base" "$far" "$OUT/normal" fin magnet --method automatic --time-only --arms stock both --times 3
python batch.py "$base" "$far" "$OUT/normal" lip loose --method automatic --time-only --arms stock both --times 3
python batch.py "$base" "$far" "$OUT/normal" strips insert --method automatic --time-only --arms stock both --times 3
python batch.py "$base" "$far" "$OUT/normal" backed islands --method automatic --time-only --arms stock both --times 3
python finish.py "$OUT" "$OUT/summary"
```

In this run the small Automatic panel dispatched to dense CPU. The assembly measurement there is the operators stage. On the hierarchical runs it is compressed_assembly. The clocks are nested and should never be added together. The evidence includes compact values and hashes. Dense matrices, raw per-angle currents, intermediate executables and local identifiers are excluded.

An early launch of the large pair rejected decimal scale labels in the test runner before any solver call. The label check was corrected to permit the decimal point and both requests ran afresh. The guard recovery was repeated to capture the dense field comparison. Neither wrapper correction changed solver math. Timing on this host overlaps with other experiments, including an exploratory large stock calibration. The tests do not measure desktop or frequency-worker throughput.

For an offline arithmetic and inventory check in the final evidence directory, run `python -I verify.py` with Python 3.11 or later. This reads the published evidence only. It cannot replace independent solver trials. The 27-item source manifest covers the frozen numerical kit and angle fixtures. The final evidence manifest additionally covers the completed reports, compact results and subsequent reporting and verification code.
