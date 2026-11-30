# What the shipping presets do with the detected mesh

These fresh jobs used the production tree merged as `cfd8b3f`, the ordinary double-precision public Automatic entry, and the unmodified named Standard and Tight presets. Both channels were requested at 180 monostatic directions. The file either contained Claude’s original 20 PPW twin or the geometry-only detector’s PEC boundary partition at λ/12 with six dyadic layers. Shipping subsequently constructed the actual solver mesh. The detector did not see any currents, fields or policy outcomes. Complete-job time starts before process launch. The generation time is included.

| GHz | Named preset | Original input | Detector-supplied input | Published TE / TM error as % of respective reference peak |
|---:|---|---|---|---:|
| 4.0 | Standard and Tight | Both refused | Both refused | — |
| 4.2 | Standard | Refused | Refused | — |
| 4.3 | Standard | Refused | Published P1 | 0.1600% / 0.000195% |
| 4.4 | Standard and Tight | Both refused | Both published P1 | 0.08237% / 0.000292% |
| 4.5 | Standard | Refused | Published P1 | 0.05134% / 0.000288% |

The 4.4 GHz named presets returned identical complex fields on a 368-panel fine P1 mesh. Their largest measured mesh change was `0.003553` (0.3553%). These runs took 4.19 and 2.96 s respectively at about 105 MiB; the original input took 1.45 and 1.69 s to refuse. These are single runs under shared load. The same frequency and automatic mesh can also be used by the separate research P2/P3 route; that route publishes a different degree and is measured in `../solver/`. Shipping Standard and Tight gate changes between meshes. Their configured complex maximum thresholds on the P1 path are 5% and 1% respectively. Independently observed absolute field errors are reported in the table.

We independently scored the fields at 4.4 GHz against matching-boundary Nyström and Galerkin references from `22f04f5`, including each family’s independent prior refinement. Raw references for the 4.0 GHz control are included even though the named jobs refused. The 4.2, 4.3 and 4.5 GHz neighboring controls use Claude’s single-code reference and stated uncertainty in `../claude-review/upstream/`. Timings and references for unpublished fields carry no field-error claim. The file rewrite on this eight-edge case typically took a few milliseconds. This experiment measured one Linux host, not Windows or a physical 32 GB desktop.

Run `python run.py "$MAIN" --cpu 2`, then `python score.py > summary.json`. The runner launches one fresh process for each preset and input; it overwrites the measured records in this study directory. The per-job JSON contains all native mesh and quality metadata for successful jobs and the exact refusal reason otherwise. The `.host.json` stores externally measured wall time, exit status and sampled process high-water RSS. The public angle fields and the generated literal input are retained for each applicable job.
