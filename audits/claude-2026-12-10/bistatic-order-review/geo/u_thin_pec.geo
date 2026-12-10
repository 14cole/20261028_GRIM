Title: u_thin_pec.geo

Segment: pec_body 2
properties: 2 0 0 0 0
-0.05 -0.05 -0.05 0.05
-0.05 0.05 0.05 0.05
0.05 0.05 0.05 -0.05
0.05 -0.05 -0.05 -0.05

Segment: thin_strip 1
properties: 1 0 10 0 0
-0.06 0.09 0.04 0.11

IBCS_Resistances:
10 thin_dielectric 0.0005 2

Dielectrics:
2 3.0 -0.02 1.0 0.0

