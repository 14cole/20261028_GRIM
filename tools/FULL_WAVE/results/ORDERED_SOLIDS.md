# When different bulk materials overlap

At every point, retain the last named solid that contains it. Cut each intersection into shared faces. Check the occupied volume of each constituent by a separate rectangular cell count, or for the nested shells by differences of signed volumes of complete skins. Compare with [the input specification](../checks/ordered_solids.py).

* Split places the absorbing resin over the right end of the magnetic host. Back reverses the order. Drilled cuts a square passage through both halves.
* Metal passes a perfect conductor through a magnetic dielectric. The public [insert job](../examples/insert.json) specifies this case. Directional uses a dielectric with unequal principal values in place of the metal.
* Sphere embeds a PEC core under two layers. Use the complex series for the smooth sphere and include the error of representing it with triangles. Report exact cross-channel zeros as leakage.

The rectangular controls enumerate all rectangular subvolumes from the original coordinates, then draw a single triangulated interface wherever neighboring subvolumes have different materials. They do not use the polygon cutting algorithm. Solve the control with a tighter double-precision surface setting, or a volume grid across the long side of the directional case. Both share the field solver. This is a mesh and geometry comparison, with no absolute accuracy guarantee.

Linux x64 on AMD EPYC 9V74 80-Core Processor, one low-priority worker under a four-core quota with other simultaneous jobs. Use 0.76 GHz at 40 azimuths and 3 elevations in all four monostatic channels. Wall and CPU seconds cover one public solve. Peak MiB includes the interpreter. Report the maximum relative volume discrepancy with the geometric controls before remeshing. Residual is the final reported algebraic check. See the numerical differences below for field errors.

| Shape | Model | Currents | Wall s | CPU s | MiB | Volume | Residual | Alerts |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|
| split | control | 22984 | 193.66 | 137.25 | 1375.9 | — | 1.368e-14 | 0 |
| split | standard | 7848 | 23.60 | 16.59 | 335.4 | 2.22e-16 | 5.92e-15 | 0 |
| split | fine | 17160 | 181.71 | 69.59 | 843.5 | 2.22e-16 | 3.131e-10 | 0 |
| metal | control | 20664 | 238.64 | 108.36 | 1177.7 | — | 2.67e-13 | 0 |
| metal | standard | 6900 | 23.33 | 10.58 | 278.8 | 4.44e-16 | 8.369e-15 | 0 |
| metal | fine | 14788 | 85.61 | 54.92 | 723.2 | 4.44e-16 | 1.272e-14 | 0 |
| drilled | control | 22940 | 640.72 | 286.06 | 2768.1 | — | 1.566e-14 | 0 |
| drilled | standard | 7804 | 22.44 | 17.89 | 498.0 | 4.44e-16 | 5.797e-15 | 0 |
| drilled | fine | 16696 | 186.91 | 128.21 | 1403.7 | 4.44e-16 | 3.675e-10 | 0 |
| back | control | 23608 | 397.29 | 156.32 | 1439.1 | — | 1.176e-14 | 0 |
| back | standard | 8096 | 23.05 | 15.03 | 341.8 | 3.33e-16 | 5.835e-15 | 0 |
| back | fine | 16592 | 268.77 | 82.34 | 774.2 | 3.33e-16 | 3.812e-10 | 0 |
| directional | control | 46560 | 572.02 | 241.06 | 130.8 | — | 1.829e-07 | 2 |
| directional | standard | 6720 + 30312 | 411.78 | 211.91 | 112.1 | 4.44e-16 | 1.812e-07 | 1 |
| directional | fine | 24192 + 104616 | 1433.32 | 450.11 | 186.1 | 4.44e-16 | 1.881e-07 | 1 |
| sphere | standard | 6048 | 16.17 | 12.55 | 242.8 | 1.78e-14 | 8.146e-15 | 1 |
| sphere | fine | 12624 | 124.15 | 83.71 | 648.7 | 1.78e-14 | 6.642e-15 | 0 |

Through covers samples within 40 dB of the reference peak. Give every remaining nonzero sample in the weak group. [All discrepancies over 1 dB](ordered_misses.csv) include the signed dB change and phase. The sphere has no nonzero weak channels. The control solves for the boxes provide no independent error estimates of their own.

| Shape | Mesh | Through | ≤1 | >3 | Worst dB | Weak | >3 | Weak dB | Max ΔF / peak | Leakage m |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| split | standard | 452 | 100% | 0 | 0.002559 | 28 | 0 | 0.0042856 | 0.00019548 | — |
| split | fine | 452 | 100% | 0 | 0.00055023 | 28 | 0 | 0.00085663 | 4.1174e-05 | — |
| metal | standard | 428 | 100% | 0 | 0.035434 | 52 | 0 | 0.023293 | 0.0061536 | — |
| metal | fine | 428 | 100% | 0 | 0.0071379 | 52 | 0 | 0.0063102 | 0.0011843 | — |
| drilled | standard | 440 | 100% | 0 | 0.009004 | 40 | 0 | 0.019271 | 0.00024505 | — |
| drilled | fine | 440 | 100% | 0 | 0.0050971 | 40 | 0 | 0.011919 | 5.2906e-05 | — |
| back | standard | 454 | 100% | 0 | 0.002852 | 26 | 0 | 0.0018387 | 0.0002037 | — |
| back | fine | 454 | 100% | 0 | 0.0007472 | 26 | 0 | 0.0011482 | 5.1216e-05 | — |
| directional | standard | 452 | 100% | 0 | 0.33315 | 28 | 0 | 0.17981 | 0.014162 | — |
| directional | fine | 452 | 100% | 0 | 0.25577 | 28 | 0 | 0.15977 | 0.0108 | — |
| sphere | standard | 240 | 100% | 0 | 0.12925 | 0 | 0 | 0 | 0.015529 | 5.2751e-05 |
| sphere | fine | 240 | 100% | 0 | 0.088223 | 0 | 0 | 0 | 0.011716 | 9.2703e-06 |

## Original refusal

The first standard directional solve stopped after 43.85 s and 37.39 CPU s at 78.1 MiB. “Volume regions overlap. Split the interfaces” The old volume rule chose different transverse sample densities on the two sides of a shared interface. [Integrating the clipped volume](CELL_FLUX.md) admitted the same geometry. The first file retains that refusal and [the repeat](ordered_exact.jsonl) provides the new standard result.

## Repeat

For the original surface results use the dense solver settings at 2fe335d. The sampled directional failure is available through the test driver. Use the current clipping code for the remaining directional runs.

~~~sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest checks.test_solids checks.test_cells
for mode in standard control fine; do
  for name in split metal drilled back directional sphere; do
    if test "$name:$mode" = sphere:control; then continue; fi
    arg=""
    if test "$name:$mode" = directional:standard; then arg=--sampled; fi
    nice -n 19 python -m checks.ordered_solids "$name" "$mode" $arg || exit
  done
done >results/ordered_solids.jsonl
nice -n 19 python -m checks.ordered_solids directional standard >results/ordered_exact.jsonl
python -m checks.ordered_report
~~~
