Title: High-contrast sheet bridge for a fixed-mesh linear solver audit
# Metres, 1 GHz. The left attachment is junction limited in TE.
# Compare dense and compressed fields on this mesh only.

Segment: body0 3
properties: 3 64 0 1 0
-0.12 -0.022 -0.12 0.032
-0.12 0.032 -0.045 0.032
-0.045 0.032 -0.045 0.0
-0.045 0.0 -0.045 -0.022
-0.045 -0.022 -0.12 -0.022

Segment: body1 3
properties: 3 64 0 2 0
0.055 -0.025 0.055 0.0
0.055 0.0 0.055 0.028
0.055 0.028 0.115 0.028
0.115 0.028 0.115 -0.025
0.115 -0.025 0.055 -0.025

Segment: card 1
properties: 1 128 10 0 0
-0.045 0.0 0.055 0.0

IBCS_Resistances:
10 constant 120 -35 0 0

Dielectrics:
1 100 0 1 0
2 2.2 -0.18 1.1 -0.015
