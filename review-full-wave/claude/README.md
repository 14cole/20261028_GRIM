# PO Solver patches for Claude

Tested against main `27fbd6c3fcc7b1edc1bdcc9ba1c10213bbf1dc29`. The build on `claude/dazzling-clarke-601v96` at `9f3ea0a0147df0587cea2e44eb8eae80a0510d09` has the same tree. The review branch contains diffs, drivers and measurements only. Each diff includes regression tests.

## 01 · Refresh the mesh after another export

[Download 01-refresh-mesh.patch](01-refresh-mesh.patch) using the Raw button. In a clean application checkout, with the downloaded file in its parent folder, use

```sh
git apply --check ../01-refresh-mesh.patch && git apply ../01-refresh-mesh.patch
```

This patch stands alone. It leaves trial scheduling and the file stamps saved with jobs unchanged.

- The tab checks the mesh before displaying a survey result or resuming a pending Solve. When it sees a new export it retires the old survey and reuses the existing refresh path.
- A one-second timer checks the visible, idle tab. The regular 150 ms updates cover active surveys. Hiding the tab stops the idle timer.
- Survey file stamps include device, file ID and change time as well as path, modification time and size. This catches an atomic replacement with the same length and modification time on the tested filesystem. An in-place rewrite preserving all observed fields can escape detection. Metadata access runs on the UI thread. Check latency on slow network shares and file ID behavior on Windows before release.

### Repeat D1.3

From the root of `codex/full-wave-review` with the [Linux D1 environment](../D1.md#reproduction), run `sh review-full-wave/handoff_run.sh stale`. It checks and applies 01 to a temporary export, runs the PO Solver suite, then exercises the patched tab and real Solve worker. The 69 tests passed, including replacement during an active trial and idle replacement, removal and recreation.

The [D1.2 defect](../D1-switching.md) left the previous geometry and estimate on screen in both directions. Codex built the closed inch STLs and test drivers outside GRIM. With the PO Solver tab still visible, the driver replaced the STL at the same path during Full wave remeshing at 1.0 GHz. Both runs used bare metal, 181 azimuths from 0° (+x) through 90° (+y) to 180° at elevation 0°.

|Replacement|Correct display before Solve|Estimated memory|Unknowns after Solve|
|---|---|---:|---:|
|Rocket to [sphere](../data/handoff/stale/sphere.png)|320 faces, 6.92 in|0.5 GB|1,920|
|Sphere to [four-fin rocket](../data/handoff/stale/rocket.png)|9,512 faces, 96 in|0.9 GB|7,002|

The saved mesh digest matched the replacement in both cases. The unpatched solver already used the correct input at Solve. These checks cover UI state and input identity. They make no RCS accuracy claim.

[Tests](../data/handoff/stale/tests.txt) · [Before](../data/priority/replacement.json) · [After](../data/handoff/stale/swap.json) · [Driver](../handoff_swap.py)
