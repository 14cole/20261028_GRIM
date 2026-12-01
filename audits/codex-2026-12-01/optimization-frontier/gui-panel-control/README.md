# Panel construction in normal Automatic frequency sweeps

I ran two fresh GUI-equivalent backend jobs on main at 3087561 with the shipping automatic CPU and backend selection, Standard mesh policy, density of 24 panels per wavelength, four tones (2.0, 2.6, 3.2, 3.8 GHz), 180 monostatic incidences (−90° through 89°) and both polarizations. One fixture is a six-sided asymmetric conductor. The other is a 144-facet asymmetric lossy magnetic dielectric. I used the public GUI's two_d_request, recovery capture, check_run_setup and run_fresh worker sequence with frequency_workers='auto'. The per-run recovery directory was temporary. Both jobs certified every tone. No GUI window was opened.

| Fixture | Complete instrumented time | Panel constructions | Unique panel arrays | Time building arrays in the solve identical to its own preflight | Maximum time from all repeated arrays |
| --- | ---: | ---: | ---: | ---: | ---: |
| Asymmetric hexagon | 2.349 s | 16 | 7 | 19.7 ms (0.84%) | 22.6 ms (0.96%) |
| Faceted magnetic body | 5.927 s | 16 | 2 | 84.8 ms (1.43%) | 118.6 ms (2.00%) |

Each run made eight preflight calls and eight solve calls. In both jobs every solve call returned exactly the ordered panel data previously calculated for that same frequency-dependent geometry by the preflight. All construction calls ran in one process. The faceted input returned the same 144-panel or 216-panel mesh at each tone because the small facets kept the effective subdivisions constant. The conductor's panel counts did change across tones. Even so, its 2 GHz fine mesh happened to coincide with its 3.2 GHz coarse mesh. Input frequency is insufficient to predict safe equality; the traces compare *outputs*.

The share shown is an upper estimate for avoiding the measured panel construction. An actual cache would charge its lookups, copying, stored panels and possible re-emission of notices. Predicted memory and live submission admission still need to run. Nothing in either trace establishes a benefit from crossing process boundaries. Sites that regularly submit substantial panel construction can measure that cost on their own job before adding worker serialization. No result was carried across jobs.

A second run of each fixture through the API, without preflight and recovery, gave the same full complex field arrays bit for bit. The memory-output API times are not used as comparative timings; the shared host load differed. Single runs on Linux, no GUI rendering or output-file export. job.json's timer covers the GUI-equivalent calls and extraction of the resulting fields, not Python imports. Neither a physical 32 GB desktop nor Windows was tested.

## Reproduction

Run `bash run.sh /absolute/path/to/main-at-3087561 /new/output`. The Python startup hook runs in the parent and in spawned workers and wraps the original panel builder without changing its outputs. It records the real builder call duration and independently hashes every dataclass field of each returned panel, outside that timer. The complete job timer includes the hashing overhead. Each event includes PID, caller, frequency, snapshot hash, wavelengths, output hash and panel count. 'gui-hex' and 'gui-faceted' contain the actual GUI backend sequence, and 'results' and 'faceted' contain the corresponding API controls.

The measurements justify deferring a cross-process mesh cache for these ordinary desktop-sized jobs. Reusing a previously built mesh for an API sweep with an explicitly fixed reference wavelength is a separate case.
