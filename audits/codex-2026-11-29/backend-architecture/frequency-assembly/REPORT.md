# Can adjacent frequencies share matrix construction?

I tested polynomial interpolation of the entries of the physical Dense Galerkin operator before factorization on an identical mesh. The existing solver still constructs each target's illumination loads, factors its own matrix, solves and projects the complex fields at every requested angle. Only information from the current 17-frequency job is used.

The fixture is an irregular 40-edge polygon with one homogeneous dielectric, 180 monostatic incidences from −90° through 89°, and both polarizations. The moderate material has relative permittivity 2.6 − 0.18i and 240 unknowns per polarization. The high-index material has relative permittivity 16 − 0.024i and 400 unknowns per polarization. Each uses one fixed specified P1 mesh throughout its band. Captures verify the mesh layout and reconstruct the direct solver's complex public fields. Measurements use a single CPU, Dense and uncompressed RHS to isolate assembly savings. The two polarization assembly calls can share work within one exact frequency in the existing backend.

Five or nine uniformly spaced, requested frequencies supply exact operators. The table tests the eight odd-index frequencies, held out for both approximations. Each group passes only if every one of its 180 columns passes physical and equilibrated backward errors of 1e−12 and a relative original-equation residual of 1e−6. Independent residuals use the true target matrix, assembled specifically to check the experiment. Field error is maximum absolute complex error divided by the direct field peak for that frequency and polarization.

| Band and material | Exact anchors | Groups passing immediately, of 16 | Worst initial field error as a fraction of peak | Groups passing within three true-operator corrections |
|---|---:|---:|---:|---:|
| 2–2.25 GHz, moderate | 5 | 0 | 3.41e−6 | 16 |
| 2–2.25 GHz, moderate | 9 | 16 | 2.10e−12 | 16 |
| 2–2.5 GHz, moderate | 5 | 0 | 1.33e−4 | 16 |
| 2–2.5 GHz, moderate | 9 | 6 | 1.18e−9 | 16 |
| 2–4 GHz, moderate | 5 | 0 | 0.131 | 0 |
| 2–4 GHz, moderate | 9 | 0 | 3.25e−4 | 16 |
| 2–4 GHz, high index | 5 | 0 | 5.28 | 0 |
| 2–4 GHz, high index | 9 | 0 | 0.374 | 0 |

Fresh-process timings ran the public monostatic API once for each requested frequency in the same anchor-first order for both methods. The capture, true-matrix comparisons, and correction experiments run separately. The timing includes normal internal quality checks against whichever matrix the solver received. Output serialization to the experiment archive and Python startup are outside timing. Working RAM comes from process peak RSS. Resource contention and two measurements per route limit precision.

| 17 frequencies, 9 anchors | Exact wall time, s | Interpolated wall time, s | Median change | Exact/interpolated peak RSS, MiB |
|---|---|---|---:|---|
| 2–2.25 GHz | 5.36, 5.54 | 3.70, 3.60 | −33.0% | 102.7–102.8 / 114.9–116.7 |
| 2–2.5 GHz | 5.91, 6.75 | 3.96, 4.19 | −35.6% | 101.4–102.8 / 114.9–116.7 |

On the quarter-GHz band every held-out equation group passed the separate check without correction. Doubling the band left just six of sixteen passing. On the moderate 2–4 GHz band the timed implementation's own quality checks accepted every output although the separate original-equation check rejected every held-out group. A check against the matrix just interpolated cannot establish its accuracy. Adding exact target assembly for validation costs most of the time this proposal saves.

The prototype retains nine complex128 matrices per polarization at once. At 240 unknowns that is 15.82 MiB for both sets together. At 11,434 unknowns it would be 17.53 GiB for one polarization or 35.07 GiB for both, before LU, loads or runtime overhead. Interpolating only admissible far blocks with an independent error bound and exact near interactions is a possible follow-up if repeated dense frequencies are important. This experiment establishes neither its cost nor its validity. Production adoption of whole-matrix interpolation is unwarranted on a 32 GB desktop.

## Reproduction

Set CHECKOUT to a checkout of the baseline commit. Run from the frequency-assembly directory. Use a fresh output location before collecting new measurements. The timing script reads the archived geometry under verified.

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for band in quarter narrow wide high_index; do
    python operator_bank.py "$CHECKOUT" "$band" "rerun/verified/$band"
done
for band in quarter narrow; do
    for spec in base1 bank1 bank2 base2; do
        python timing.py "$CHECKOUT" "$band" "${spec%[12]}" "rerun/clean/$band-$spec"
    done
done
python summarize.py
```

The summarizer independently recalculates errors from the archived complex fields and verifies the direct public runs. Place it next to the new verified and clean directories to summarize a rerun.
