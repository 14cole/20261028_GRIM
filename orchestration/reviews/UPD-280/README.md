# UPD-280, PO Solver: up to which frequency the mesh is fine enough, and the mesh table in the guide

The owner said yes to both on 2027-01-01. First commit `966524be`, returned once: its code was right, but the mesh table and the limit that goes with it were too coarse. Both came from me. The table was measured with a mesher that lays its triangles in even rows, and Cubit's lie irregularly. The measurements are in [mesh_fineness.md](../accuracy_goal/mesh_fineness.md).

## What it does

- **In the tab**, behind the size of the mesh: "12.9 × 60 × 12.9 in, good to 7.3 GHz". Without round skin, or from 100 GHz on, "good past 100 GHz". While a mesh is read the size shows first and the number about a second later. If a higher frequency is entered, the row below says "The mesh is too coarse above 7.3 GHz."
- **A run's warning** names the same number, from the same function.
- **The guide** has the table of size, angle and smallest size by frequency, its picture, and the Cubit commands.
- No computed field changes.

Before, the tab spoke up far too late: a tube 8 in across with 24 flat sides passed up to 21.6 GHz. Now it is good to 1.3 GHz.

## How the number is made

The distance of the flats below the round skin that 1% of that skin exceeds may be 1/250 of a wavelength. Creases between flat faces don't count, and neither do the sides of a body that really has flat ones, once the mesh shows corners inside them. The request had 5% of the round skin; the session's 1% is better, since it also finds a blunt nose drawn in few steps (4% of the round skin of a tube 8 in across and 96 in long).

## The first commit, as checked

- **Against `main`:** every value of `MeshShape` but the new number is the same to the last bit on 108 meshes with 1,502,837 triangles ([`same_shape.py`](same_shape.py)). Files and words of whole runs are the same too: the example rocket and a box, bare, with a bounce, coated, with blocks, with GHOST, and in Full wave at 0.4, 1 and 1.5 GHz ([`same_files.py`](../UPD-274/same_files.py)).
- **The number** on 30 shapes with a known right one: 29 right, the CAD export with twisted bevels too low, as its guide says ([`says.py`](../accuracy_goal/mesh_limit/says.py)).
- **The coarse nose**, solved again by GHOST: 70.5, 99.2 and 100% of the looks within 3 dB at 3 GHz with 3, 4 and 6 steps, as the session has it ([`coarse_nose.py`](coarse_nose.py)).
- **Tests:** 129 of 129 files on Linux. On Windows all of them, one only when run alone: the known test of several processes that needs about 1.2 GB. Random use of the windows without an error.
- **The window**, here and on Windows: two sizes of the window, four units, silent at the number and speaking right above it ([`on_windows.py`](on_windows.py)).
- **Do the tests notice a loss?** Nine deliberate faults were noticed, one was not: the 1% taken of the whole skin instead of the round skin ([`mutants.py`](mutants.py)).

## Scripts

[`other_meshers.py`](other_meshers.py) makes the vehicles by the table with five methods of gmsh and prints their number, [`at_the_number.py`](at_the_number.py) solves them the tab's way, [`at_the_number_table.py`](at_the_number_table.py) compares, [`true_distance.py`](true_distance.py) measures the distance from the true curve.
