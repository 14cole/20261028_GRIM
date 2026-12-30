# R12 · Six-run timing and numerical equivalence

**If all complex results must stay identical, only the caches passed. Keeping the cache across shapes saved too little additional work to justify its memory on these meshes.** The faster C calculation changed floating-point rounding.

## Measured study

The same [fixtures](study.py) ran through the [R13 window](../R13/README.md). Three isolated rectangular, tapered and swept fin solids 105 mm across, root chord 180 mm and thickness 5 mm. Each has 12 planar triangles. Tapered and swept tips have 55% chord, and the swept tip center is 45 mm aft. Each gets the two shipped 100 mil coatings in sequence. Default PO bounces. Each file contains 360 azimuths from 0° to 359°, four elevations 0° to 30° every 10°, 50 equally spaced frequencies from 1 through 10 GHz, VV, HH and VH. These are convex solids, so the workload misses the visibility and bounce cost of a complete vehicle. Do not scale these savings by triangle count.

The timer covers all six calls to the c7edff98 public entry point on Linux, one worker, one BLAS thread, reading meshes and materials, solving, writing and reading the GRIM archives and comparing all 1,296,000 complex samples. Setup, imports, C compilation and fixture creation are excluded. Stock also writes reference arrays to scratch. The separate window timer includes the handoff. Codex built the harness and experimental replacements outside GRIM.

| Six calls | First wall min | Repeat wall min | CPU min saved, first / repeat | Peak MiB, first / repeat | Changed complex values |
|---|---:|---:|---:|---:|---:|
| Stock | 2.035 | 0.918 | — | 167 / 166 | 0 |
| C phase | 1.221 | 0.680 | 0.373 / 0.237 | 170 / 168 | 906,175 |
| Cache between coatings | 1.774 | 0.894 | 0.128 / 0.023 | 214 / 212 | 0 |
| Keep that cache across shapes | 1.137 | 0.886 | 0.219 / 0.032 | 307 / 306 | 0 |

Each row starts a new process. The first batch ran sequentially with unrelated numerical jobs on the same four-core host. In the repeat the baseline ran first, then the three alternatives ran concurrently with a core available for each. The large wall differences between batches make a precise ranking by elapsed time unreliable. There are only two observations. In the less contended repeat, the total elapsed savings were 0.237 min for C, 0.024 min for the coating cache, and 0.032 min for the extended cache. These alternatives are not additive.

- **Coating reuse.** The cache holds the complete argument shape and bytes for each triangle phase call and its result. It clears before each new fin. The second coating hit 216,000 times across the three pairs. All six outputs were bit-identical. The price was about 46 MiB more process memory.
- **Shape reuse.** Retaining the same cache for the entire study added only 962 hits on 432,000 calls. The extended cache held 215,038 entries and used about 94 MiB above the coating cache. Its repeat CPU advantage over the smaller cache was only 0.0085 min. The trial does not reuse geometry preparation, edge tables or the ray calculation.
- **Survey.** In three paired trials for three mesh loads each, allowing the entire background survey instead of holding its speed probes added a median 0.022 CPU min. The median wall difference was 0.034 min if every survey was allowed to finish before continuing. The GUI overlaps or cancels these probes. This is an exposure estimate, not a measured saving to add to the six-call timer. The [window run](../R13/observations.json) finished the complete queue, transfer and checks in 1.254 min without a survey change.

## C check

The largest absolute complex discrepancy over the whole study was 1.40 × 10⁻¹⁷ m. No stored level changed by more than 3 dB. The largest dB change came from a cross-polarization null on the tapered magnetic case. At 3.755102 GHz, azimuth 0°, elevation 20°, VH, stock −376.385 dBsm, 325.317 dB below peak, became −374.410 dBsm (+1.975 dB). The largest VV and HH differences on that same fin and coating were below 4 × 10⁻¹³ dB. Stock is the exact comparison target for these checks. No physical uncertainty or accuracy improvement is inferred.

The [prototype](phase.c) uses a flat interleaved real/imaginary output and a size_t count. I built the Linux shared object with cc and cross-compiled the Windows x64 DLL with Zig 0.14.1. The resulting PE32+ DLL exported `phase` as verified by objdump. I did not execute it on Windows. With the ziglang Python package installed, the build command from the repository root is

```sh
python -m ziglang cc -target x86_64-windows-gnu -O2 -shared PO_REVIEW_2/R12/phase.c -o phase.dll
```

## Reproduction

Run `bash PO_REVIEW_2/R12/run.sh && bash PO_REVIEW_2/R12/parallel.sh` with GRIM dependencies, Linux and a C compiler.

[Stock](stock.csv) · [C](native.csv) · [Coatings](coats.csv) · [Shapes](shapes.csv) · [Second batch](repeat) · [Survey](survey.csv) · [Near-null check](weak.csv)
