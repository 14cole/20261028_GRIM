# Short replays for the recorded validation samples

[Mechanism](../REBUILD.md) · [Checks](../results/replay/windows/checks.csv) · [Assembly events](../results/replay/windows/assembly.csv) · [All columns by reference](../results/replay/windows/columns)

The grid starts at the number after start and uses the count after x, in consecutive degrees. Omit and include refer to the original validation sample and row 2842. Each trial uses the same skewed P3 mesh at 1 GHz with four threads. The change column is the batch position where the operator was rebuilt. Prior shows how many basis vectors existed immediately before that solve when available. Retry counts HH columns retried as a complete batch. The P, E and F columns count both polarizations against this short request’s independent LU. The second field count compares the output with the archived full-grid LU at identical directions, using that channel’s full-grid peak.

| Capture | Grid | Width | Draw | Change | Prior | Retry | P / E / F | Full F |
|---|---|---:|---|---:|---:|---:|---:|---:|
| Somit128-w-off | start128x1 | 256 | omit | — | — | 0 | 0 / 0 / 0 | 0 |
| Somit129-w-off | start129x1 | 256 | omit | — | — | 0 | 1 / 0 / 0 | 0 |
| Somit205-w-off | start205x1 | 256 | omit | — | — | 0 | 1 / 0 / 0 | 0 |
| Sinclude128-w-off | start128x1 | 256 | include | — | — | 0 | 0 / 0 / 0 | 0 |
| Sinclude129-w-off | start129x1 | 256 | include | 0 | — | 0 | 0 / 0 / 0 | 0 |
| Sinclude205-w-off | start205x1 | 256 | include | 0 | — | 0 | 0 / 0 / 0 | 0 |
| S0n31w32-w-auto | start0x31 | 32 | include | — | — | 0 | 0 / 0 / 0 | 0 |
| S0n31w32-w-qr | start0x31 | 32 | include | — | — | 0 | 0 / 0 / 0 | 0 |
| S0n31w32-w-off | start0x31 | 32 | include | — | — | 0 | 0 / 0 / 0 | 0 |
| S0n32w32-w-auto | start0x32 | 32 | include | — | — | 0 | 0 / 31 / 0 | 0 |
| S0n32w32-w-qr | start0x32 | 32 | include | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| S0n32w32-w-off | start0x32 | 32 | include | — | — | 0 | 0 / 0 / 0 | 0 |
| S301n32w32-w-auto | start301x32 | 32 | include | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| S301n32w32-w-qr | start301x32 | 32 | include | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| S301n32w32-w-off | start301x32 | 32 | include | — | — | 0 | 0 / 0 / 0 | 0 |
| S0n129w34-w-auto | start0x129 | 34 | include | — | — | 0 | 0 / 65 / 0 | 0 |
| S0n129w34-w-qr | start0x129 | 34 | include | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| S0n129w34-w-off | start0x129 | 34 | include | — | — | 0 | 0 / 0 / 0 | 0 |
| S0n130w34-w-auto | start0x130 | 34 | include | 102 | 26 | 28 | 0 / 63 / 0 | 0 |
| S0n130w34-w-qr | start0x130 | 34 | include | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| S0n130w34-w-off | start0x130 | 34 | include | 102 | — | 0 | 0 / 0 / 0 | 0 |
| S0n136w34-w-auto | start0x136 | 34 | include | 102 | 26 | 34 | 0 / 63 / 0 | 0 |
| S0n136w34-w-qr | start0x136 | 34 | include | 0 | 0 | 0 | 0 / 0 / 0 | 0 |
| S0n136w34-w-off | start0x136 | 34 | include | 102 | — | 0 | 0 / 0 / 0 | 0 |
