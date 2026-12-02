# Windows and Linux deployment verification

The desktop frequency scheduler merged in PR 17 is shared by Windows x64 and Linux x86-64. Its CPU budget counts usable physical cores. The worker count can also decrease when the frequency reservations exceed available RAM. The change to Apple's Accelerate thread limit applies only on macOS.

## Airfoil results

The Windows Server 2025 runner executed the GUI Run button with the root airfoil.geo in inches, all ten integer frequencies from 1 to 10 GHz, 181 monostatic angles, both polarizations, Standard mesh certification and Automatic backend selection. Both Windows versions ran in fresh processes on the same machine with Python 3.11.9 and the pinned repository requirements. The shipped near, far and table DLLs loaded with identical hashes across the two trees. The near and far-tile native paths were available and every frequency reported native kernel-table evaluation.

| Host | Before PR 17 | With PR 17 | Peak simultaneous process-tree RSS |
|---|---:|---:|---:|
| Windows Server 2025 x64, two physical cores, four logical processors, 16 GiB | 2 workers, 432.36 s | 2 workers, 438.98 s | 5.13 and 5.10 GiB |
| Linux x86-64, four physical cores, 16 GiB | 2 workers, 366.05 s mean | 4 workers, 328.86 s mean | 6.49–6.55 and 8.27–8.31 GiB |

Windows detected two physical cores and used a total of two CPU slots in both sweeps. On merged main, two solver PIDs overlapped for 414.67 seconds. The largest combined reservation was 8.76 GiB under a 12.05 GiB budget. One pair of runs at the same worker count provides no Windows speedup estimate. A four-physical-core Windows host was unavailable for this comparison. The Linux comparison used two runs per version with identical packaged .so libraries. All runs completed the ten frequencies and passed the quality and mesh gates.

Every one of the 3,620 complex field values was bit-identical between Windows main at 3fef600 and its predecessor at 9160d4d. Compared directly with the four-worker Linux export, Windows main had a maximum difference of 2.501e-11 normalized to the Linux peak for each frequency and polarization. Both platforms published the same polynomial order, panel counts and backend choices at all ten frequencies. This measures agreement across platforms on this geometry.

[Windows run data and both normal .grim exports](windows-original.zip) · [Windows numerical job](https://github.com/14cole/20261028_GRIM/actions/runs/46794068926/job/143163634805) · [Cross-platform comparison](windows-vs-linux.json) · [Linux paired study](FINDINGS.md)

## Deployment regression checks

On merged main, 29 of 30 Windows tests passed. The remaining test simulated a Linux cgroup on Windows and used the host path separator when reading the simulated membership path. Production Windows never enters the Linux cgroup reader. On the clean Ubuntu 24.04 image, three Qt test modules could not import because libEGL.so.1 was missing. PR 18 addresses the path normalization and documents Ubuntu's libegl1 package. With that change, all 30 tests passed on each target using the pinned Python packages. The Windows numerical comparison above used the merged production tree.

[PR 18](https://github.com/14cole/20261028_GRIM/pull/18) · [Windows and Linux regression results](https://github.com/14cole/20261028_GRIM/actions/runs/46794617008)

To repeat the field comparison locally from this directory, extract both archives and run the checked-in verifier.

```sh
unzip windows-original.zip
unzip evidence.zip
python verify_study.py measured/release measured/release measured/main
python verify_study.py linux/candidate measured/main
```
