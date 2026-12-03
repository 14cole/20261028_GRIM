# Fresh 5,998-unknown Compressed reload reproduction

Three independent Linux processes call the shipping single-frequency, non-certified `run_fresh` path on the public frozen dielectric pentagon. Inputs are 3 GHz, 2,999 fixed P1 panels, both polarizations, 180 monostatic incidences from 0 to 358 degrees, explicit Compressed, opt-in `verified_cur`, and automatic storage. Every process has a four-CPU product allocation and affinity to cores 0–3. The normal product scope selected two threads per BLAS library at entry. The Linux host has a four-CPU quota, 16 GiB cgroup limit, glibc 2.41 and Python 3.12.14. Shipped native far and table libraries were mapped.

The independent driver reads the RSS at entry to the real spool load and at its first admission. Its wrappers forward all calls unchanged, perform no garbage collection or heap trimming, and do not inject errors. Peak RSS comes from Linux `getrusage` for the fresh serial process. Each case is one observation. A repository test suite briefly overlapped the baseline, so the wall times are descriptive.

## Reproduce

From a full clone containing the study and product commits, place scripts from this directory in the current directory, then run:

```sh
set -e
mkdir -p base candidate refs runs
study=audits/claude-2026-12-03/pr29-and-reload
git archive b78da1fb830657bbc7eb55b3f19b343a4c6eec63 tools/GHOST | tar -x -C base
git archive cee12dacabe85c145a142050e3a20168aa7b3ef7 tools/GHOST | tar -x -C candidate
for file in diel3000.geo d3000_c_b9.json d3000_c_b9.npz d3000_dense.json d3000_dense.npz; do
    git show "f1c13cb:$study/results/$file" > "refs/$file"
done
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4
taskset -c 0-3 python run.py base refs/diel3000.geo 1.125 runs/baseline
taskset -c 0-3 python run.py candidate refs/diel3000.geo 1.125 runs/candidate
taskset -c 0-3 python run.py candidate refs/diel3000.geo 1.0 runs/underfunded
python score.py runs/candidate.npz refs
```

This run exported the baseline from 6d1b4e87609bd2c40b3fa4f56027002f77ba0b86, which has the identical full Git tree cf1f7b8a776d2f735c088bc38276340b9de91eda as b78da1f, the candidate's parent. The fixed-geometry hash is recorded in each result. The archived Dense and funded Compressed references were read from f1c13cb. Their unmodified source `reload.py` requests the same 180 incident angles in ascending order and saves VV as TE and HH as TM with no sorting. The reference NPZ files store the fields without an explicit angle column. The fresh driver checks the frequency and angle of every result row before saving it. The scoring script checks archive digests, shape, dtype, channel mapping, and reference metadata. Its normalized error is max absolute field difference divided by that channel's reference peak. The comparison tests agreement on the specified mesh.

## Measurements

On the unmodified baseline, VV reached its final 358-degree sample. HH stopped at its initial spool reload after 94.47 s, at a whole-process peak of 0.850 GiB. The ledger required 0.535 GiB and admitted 0.488 GiB. The spool contained 557,537,968 bytes.

With cee12da at the identical cap and on the same fixture, the process published 180 TE and 180 TM samples in 107.29 s, peaking at 0.856 GiB. At entry to the single spool load the process used 699.5 MiB; the first actual admission saw 127.0 MiB. The initial check plus 256 tile checks ran. Both discrete linear gates passed, with maximum residual 4.115e-10. The maximum normalized complex-field differences were 4.45e-15 TE and 6.65e-15 TM against archived same-mesh Dense, and 2.05e-16 TE and 1.18e-16 TM against funded Compressed. The fields agreed to rounding precision across these archived and local environments.

At 1.0 GiB, the same candidate refused on the earlier VV inverse retained-storage cap before reaching reload. No fields were published. Wall time was 81.23 s; peak RSS was 0.706 GiB.
