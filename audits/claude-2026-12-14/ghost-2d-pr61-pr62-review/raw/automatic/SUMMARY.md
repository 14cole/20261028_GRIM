| campaign | rev | case | stage | target | stopped_integrity | stopped_other | SILENT | accepted_ok | clean_bitwise | not_applied | NO_RESULT | no_reference | worst accepted error | messages |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| F | comb | auto | None | None |  | 5 |  | 4 |  |  |  |  | 4.52e-11 | 1x MemoryError: injected in tiled replay; 1x KeyboardInterrupt: injected cancel in tiled replay; 1x HMatrixRejected: injected in tiled replay Dense override for this mesh at angle batch size 24 is estimated at  |
| F | comb | auto | aftersolve | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | comb | auto | aftersolve | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | comb | auto | pilot | dense |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| F | comb | auto | pilot | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| F | comb | auto | postfactor | dense | 2 |  |  | 1 |  | 1 |  |  | 4.97e-13 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | comb | auto | postfactor | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | comb | auto | solvecall | dense | 1 |  |  | 1 |  |  |  |  | 4.97e-13 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | comb | auto | store | dense | 1 |  |  | 1 |  |  |  |  | 4.97e-13 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| F | comb | auto | worker | dense |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| F | comb | auto | worker | left |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| F | main | auto | None | None |  |  |  | 2 |  |  |  |  | 4.97e-13 |  |
| F | main | auto | aftersolve | dense |  |  | 1 | 1 |  |  |  |  | 3.92e-05 |  |
| F | main | auto | aftersolve | left |  |  |  | 2 |  |  |  |  | 4.97e-13 |  |
| F | main | auto | postfactor | dense |  |  | 1 |  |  |  |  |  | 3.92e-05 |  |
| F | main | auto | postfactor | left |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| F | main | auto | worker | dense |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| F | main | auto | worker | left |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| F | p62 | auto | None | None |  | 5 |  | 4 |  |  |  |  | 4.52e-11 | 1x MemoryError: injected in tiled replay; 1x KeyboardInterrupt: injected cancel in tiled replay; 1x HMatrixRejected: injected in tiled replay Dense override for this mesh at angle batch size 24 is estimated at  |
| F | p62 | auto | aftersolve | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | aftersolve | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | aftersolve | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | infactor | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | infactor | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | infactor | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | matmul | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | matmul | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | matmul | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | pilot | dense |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| F | p62 | auto | pilot | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| F | p62 | auto | postasm | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| F | p62 | auto | postasm | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| F | p62 | auto | postasm | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| F | p62 | auto | postfactor | dense | 3 |  |  | 1 |  | 1 |  |  | 4.97e-13 | 3x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | postfactor | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | postfactor | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | solvecall | dense | 2 |  |  | 1 |  |  |  |  | 4.97e-13 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | solvecall | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | solvecall | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| F | p62 | auto | store | dense | 3 |  |  | 1 |  |  |  |  | 4.97e-13 | 2x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload.; 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| F | p62 | auto | store | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| F | p62 | auto | store | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| F | p62 | auto | worker | dense |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| F | p62 | auto | worker | left |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| F | p62 | auto | worker | right |  |  |  | 1 |  |  |  |  | 4.97e-13 |  |
| G | comb | rot | aftersolve | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | comb | rot | aftersolve | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | comb | rot | postasm | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| G | comb | rot | postasm | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| G | comb | rot | postfactor | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | comb | rot | postfactor | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | comb | rot | solvecall | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | comb | rot | solvecall | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | comb | rot | store | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| G | comb | rot | store | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| G | main | rot | aftersolve | dense |  |  |  |  |  | 1 |  | 3 | 0.00e+00 |  |
| G | main | rot | matmul | dense |  |  |  |  |  |  |  | 1 | 0.00e+00 |  |
| G | main | rot | postfactor | dense |  |  |  |  |  |  |  | 1 | 0.00e+00 |  |
| G | main | rot | release | dense |  |  |  |  |  |  |  | 1 | 0.00e+00 |  |
| G | main | rot | solvecall | dense |  |  |  |  |  | 1 |  | 2 | 0.00e+00 |  |
| G | main | rot | store | dense |  |  |  |  |  |  |  | 1 | 0.00e+00 |  |
| G | p62 | rot | aftersolve | dense | 4 |  |  |  |  | 1 |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | aftersolve | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | matmul | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | postasm | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| G | p62 | rot | postasm | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| G | p62 | rot | postfactor | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | postfactor | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | release | dense | 1 |  |  | 1 |  |  |  |  | 4.83e-13 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | solvecall | dense | 3 |  |  |  |  | 1 |  |  | 0.00e+00 | 3x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | solvecall | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| G | p62 | rot | store | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| G | p62 | rot | store | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |

Totals:
('F', 'comb') {'accepted_ok': 9, 'stopped_integrity': 9, 'stopped_other': 5, 'not_applied': 3}
('F', 'main') {'accepted_ok': 8, 'SILENT': 2}
('F', 'p62') {'accepted_ok': 10, 'stopped_integrity': 33, 'stopped_other': 5, 'not_applied': 3}
('G', 'comb') {'stopped_integrity': 10}
('G', 'main') {'no_reference': 9, 'not_applied': 2}
('G', 'p62') {'stopped_integrity': 19, 'accepted_ok': 1, 'not_applied': 2}

SILENT list:
  F_main_auto_horder_postfactor_dense 3.925e-05
  F_main_auto_horder_aftersolve0_dense 3.925e-05

files left: []
