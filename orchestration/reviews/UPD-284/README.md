# UPD-284, 285 and 286: PO Solver and Full Wave in tabs of their own

PO Solver session, `ead93e17`, `1fe80036` and `66b81949` on `claude/dazzling-clarke-601v96`, each on top of the one before, starting at `main` fd2fc961. The owner asked for it on 2027-01-02.

**State: in review.** The three were checked together.

## What they do

1. **Full Wave is a tab of its own,** right behind PO Solver and before Assembly. Both tabs have the same layout. Only PO Solver has the **Method** list (**PO** and **PO with GHOST's round body**), **Advanced**, **Show bounces** and the rows for flipping normals.
2. **Each tab has its own entries, runs and plot.** A run can go on in each at the same time. Both tabs open the results of both.
3. **One button in each tab takes over the setup of the other:** **Mimic PO tab setup** in Full Wave, **Mimic Full Wave tab setup** in PO Solver. One click enters the mesh, the units, the materials with their colors, the radar looks, and a folder that was chosen for results. There is no window and no question. The method, the bounces, flipped normals, a name that was typed and the runs stay as they are. Without a mesh in the other tab the button is gray, and its tooltip says so.
4. **The guide of full wave has a page of its own,** [`FULL_WAVE.md`](https://github.com/14cole/20261028_GRIM/blob/main/GRIM_Backend/docs/FULL_WAVE.md).

No result changes. After the update PO Solver begins with the last entries, by PO if they were for full wave, and Full Wave begins empty.
