Title: Horizontal impedance card between two dielectric blocks
# Coordinates in metres. Start at 1 GHz with both polarizations.
# The card spans 100 mm of air. Each endpoint is an explicit vertex
# on a clockwise solid. Use mesh refinement to check convergence.

Segment: body0 3
properties: 3 16 0 1 0
-0.12 -0.022 -0.12 0.032
-0.12 0.032 -0.045 0.032
-0.045 0.032 -0.045 0.0
-0.045 0.0 -0.045 -0.022
-0.045 -0.022 -0.12 -0.022

Segment: body1 3
properties: 3 16 0 2 0
0.055 -0.025 0.055 0.0
0.055 0.0 0.055 0.028
0.055 0.028 0.115 0.028
0.115 0.028 0.115 -0.025
0.115 -0.025 0.055 -0.025

Segment: card 1
properties: 1 32 10 0 0
-0.045 0.0 0.055 0.0

IBCS_Resistances:
10 constant 120 -35 0 0

Dielectrics:
1 3.4 -0.08 1 0
2 2.2 -0.18 1.1 -0.015
