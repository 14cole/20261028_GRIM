# G2D-0019 v1 · Before and after the 8 GHz dense allocation

**A separate 8 GHz dense reference on Windows supplied the missing kind of counter. The original solver refused the disk workspace with a 2,105,594,266-byte shortfall. Preserve the refusal.** This is a scheduled C reference under 0019. It has the same dimensions and memory plan as [the earlier automatic fallback](G2D-0019-v001-admission.md), with different preceding work and a different process. The earlier preallocation value remains unknown. The observations are available to [0035](https://github.com/14cole/20261028_GRIM/blob/31ff5cd97f8cc70140a43b92581e10a445a9a892/ACCOUNTING.md) for independent assessment. No policy experiment was run.

21 December 2026, 06:11:42–06:12:00 UTC. Native Windows 11 build 26300.10251, AMD Ryzen 7 9800X3D, 31,849 MiB RAM, CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1 and psutil 7.2.2. [C 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4), stock airfoil in inches, snapshot SHA-256 `339683f54d182d3b9450963e605479197142cbfc957bbaa3cf9fde3cb109084d`. Global P1, 22,794 unknowns. Requested dense direct RHS at four threads, 361 angles, both polarizations, width 256, automatic residual storage, 12 GiB cap. The 18.035 s process spent 46.969 sampled CPU seconds. It stopped before factorization and produced no reference field. The parent saw at least 10,182 MiB free RAM and 8,717 MiB free commit over 168 complete polls.

## Evidence chain

An observer sampled private bytes and working set immediately around the actual NumPy zero allocation at regional assembly. Weak references to the owning object and active budget matched at the first original spool admission, together with the original address, strides, shape and type. No child process, retained compression worker or shared budget was observed at either point. The original live check ran without substitution. The observer inspected committed pages only after the decision. The clean timing processes contain no such observer.

| Instant | Private bytes | Working set bytes |
| --- | ---: | ---: |
| Budget baseline | 256,475,136 | 74,752,000 |
| Immediately before allocation | 322,318,336 | 145,502,208 |
| Immediately after allocation | 8,651,653,120 | 145,506,304 |
| Original live check | 8,801,959,936 | 8,474,157,056 |

- The immediate private increase was 8,329,334,784 bytes. This exceeds the matrix size of 8,313,062,976 by 16,271,808 bytes. The immediate working set increased by only 4,096 bytes. The private increase from before allocation to the decision was 8,479,641,600 bytes. The growth since budget creation was 8,545,484,800 bytes.
- The F-contiguous complex128 array owned its storage and had no base view. In one region 8,313,057,280 bytes of complete 4 KiB pages inside the array were MEM_PRIVATE and MEM_COMMIT. Omitted partial edges total 5,696 bytes. The page, growth and allocation counts overlap.
- Scratch available. Predicted peak 9,791,972,928 bytes. Stable reservation 12 GiB. Live physical limit 16.09019279 GiB. Live commit limit 7.080588913 GiB was binding. Existing resident and commit credits were 7.892173767 and 0.125 GiB. Numeric ownership was zero. Original available −871,432,601.6 bytes versus 1,234,161,664 needed. System commit headroom immediately before and after the decision was 8,818 and 8,816 MiB. There was no attempt to bypass the guard or shrink the request.
- At 7 GHz, the same instrument observed two **successful** disk checks for one allocation of 6,405,121,024 bytes. Private before and after were 314,265,600 and 6,731,923,456. The two checks saw 6,846,013,440 and 6,911,311,872. The second use of the same object is an observed reuse case. A repeated live check is insufficient evidence of a second incremental allocation.

Each sample describes one isolated run. Growth across a call site does not assign every private page to this request or exclude unrelated activity. A single page query cannot certify lifetime, exclusive use, or later factorization capacity. No new credit, admission rule, forecast or performance claim follows. Keep the original gates and refuse uncertain or overlapping ownership. The 8 GHz dense comparison remains unavailable. Direct all-row products provide a separate numerical check.

## Private record hashes

| SHA-256 | Record |
| --- | --- |
| `2b971af9dd674e379f540ffbbd1fa9906ae0da8f479b4814f40cfab71983cd77` | 8 GHz allocation and budget identity |
| `02633ac53bbf7da1bd0bf8c8ff2cd4eccc79972728189f054ec8aae42ae88d12` | 8 GHz admission and page count |
| `eaea25d1e2c4cf22091b19c74a0bbac177a2b1a6e1ccfc1b89c026bc86bbb9e1` | 8 GHz failure counters |
| `a7f21707331e01e8b1d18e08bc2194541f9ea288c08f8c67babe6e68b94fdd80` | 7 GHz allocation and reuse |
| `f667fb3ea0d95cea81b4c706ee60747fa189c56dcabb6c7be4fe454c05ffbc5a` | 7 GHz paired decisions |
