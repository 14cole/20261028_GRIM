# Independent bistatic field and RAM checks

The starting implementation was 14cole/20261028_GRIM at d648eab. The fixture builder accepts the repository checkout as its first argument. The numerical runs use its public `run_fresh` and `solve_bistatic_rcs_2d_survey` interfaces. Install the ordinary GHOST solver dependencies and psutil for the external sampler. Each command uses one solver thread. The exact radial reference requires NumPy and SciPy and never imports GHOST. `PLAN.md` records criteria and additions to the original plan.

Run in this evidence directory, substituting a checkout for /path/to/checkout. Output goes into a separate directory chosen by the caller.

```sh
python heldout.py /path/to/checkout data dense 2 dense --wide
python heldout.py /path/to/checkout data compressed 0.61 cmp_near --wide
python heldout.py /path/to/checkout data compressed 0.57 cmp_low --wide
python score.py data dense cmp_near
python heldout.py /path/to/checkout data dense 2 joint_dense --wide --junction
python heldout.py /path/to/checkout data compressed 0.61 joint_near --wide --junction
python score.py data joint_dense joint_near
python heldout.py /path/to/checkout data dense 2 radial_dense --rings 64
python heldout.py /path/to/checkout data compressed 0.59 radial_near --rings 64
python radial.py data
python heldout.py /path/to/checkout fine dense 2 radial_dense --rings 128
python heldout.py /path/to/checkout fine compressed 1.35 radial_near --rings 128
python radial.py fine
```

Each solve writes the exact generated geometry, execution record, complex fields in request order, and a JSON time/process-tree-RSS record. The executable checks assert every frequency/incidence/observation label. The peak sampler polls at 25 ms. The held-out cases on this host ran concurrently with other review work, including some of the other backend comparisons. These are correctness and memory checks; wall-clock results do not establish throughput. The host had a 16 GiB cgroup, a 4-CPU quota, and room beyond the selected software grants. A physical desktop near exhaustion was not tested.

The 64-sided radial layouts constructed a hierarchical object consisting exclusively of near blocks. Compare this against the nonradial geometries using score.py, which additionally requires low-rank far blocks in both channels at every frequency. radial.py checks the smooth-interface analytic target and independently scores the comparison with Dense.

## Findings

Both wide-grid fixtures published all 259,560 requested complex values at a 0.61 GiB grant. Seven tilted disconnected inclusions gave 3.35e-13 maximum difference from funded same-mesh Dense. Six bonded, different materials with two four-way junctions gave 1.89e-12. Actual low-rank far lists appeared in both examples for every polarization and frequency. The first peaked at 187 MiB for Compressed and 202 MiB for Dense. The second peaked at 170 MiB and 183 MiB. At 0.57 GiB the disconnected fixture assembled both channels of the first frequency, then a RAM check refused the second frequency while keeping the peak below the grant. In this two-frequency call with no recovery folder, the caller received the refusal.

The six-layer radial target produced worst analytic disagreement of 1.09e-4 at 64 boundary chords and 1.48e-5 at 128. The largest full-grid Compressed/Dense differences were 4.57e-14 and 6.54e-14, respectively. Both concentric tests retained entirely near-field blocks. Increasing to 3,072 system unknowns improved the agreement with the independent series by about sevenfold but did not introduce low-rank distant lists. The radial tests validate material transmission and mesh error for this particular fixture. The disconnected and bonded examples separately exercise low-rank distant interactions.

The ZIP stores literal meshes, complete complex fields, and per-run status and measurement records for every completed comparison. Extract it and run score.py or radial.py on the appropriate subset to check the fields without repeating solves. The smaller radial test is in `results/`, and the finer one is in `radial128/`. Physical 32 GB and cases approaching actual machine exhaustion remain untested.
