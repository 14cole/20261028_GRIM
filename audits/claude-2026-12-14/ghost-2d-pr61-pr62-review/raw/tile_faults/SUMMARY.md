| campaign | rev | case | stage | target | stopped_integrity | stopped_other | SILENT | accepted_ok | clean_bitwise | not_applied | NO_RESULT | no_reference | worst accepted error | messages |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | main | rot | aftersolve | dense |  |  | 1 |  |  | 1 |  |  | 3.92e-05 |  |
| A | main | rot | aftersolve | left |  |  |  | 1 |  | 1 |  |  | 4.95e-13 |  |
| A | main | rot | aftersolve | right |  |  | 1 |  |  | 1 |  |  | 1.63e-06 |  |
| A | main | rot | infactor | dense |  |  | 1 |  |  |  |  |  | 3.92e-05 |  |
| A | main | rot | infactor | left |  |  |  | 1 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | infactor | right |  |  | 1 |  |  |  |  |  | 2.69e-06 |  |
| A | main | rot | matmul | dense |  |  | 2 |  |  |  |  |  | 3.92e-05 |  |
| A | main | rot | matmul | left |  |  |  | 2 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | matmul | right |  |  | 2 |  |  |  |  |  | 2.69e-06 |  |
| A | main | rot | postasm | dense |  |  | 1 |  |  |  |  |  | 3.92e-05 |  |
| A | main | rot | postasm | left |  |  |  | 1 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | postasm | right |  |  | 1 |  |  |  |  |  | 2.69e-06 |  |
| A | main | rot | postfactor | dense |  |  | 2 |  |  |  |  |  | 3.92e-05 |  |
| A | main | rot | postfactor | diag |  |  | 2 |  |  |  |  |  | 1.91e-03 |  |
| A | main | rot | postfactor | left |  |  |  | 2 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | postfactor | right |  |  | 2 |  |  |  |  |  | 2.69e-06 |  |
| A | main | rot | prefinal | dense |  |  | 1 |  |  |  |  |  | 4.22e-05 |  |
| A | main | rot | prefinal | left |  |  |  | 1 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | prefinal | right |  |  | 1 |  |  |  |  |  | 5.86e-06 |  |
| A | main | rot | release | dense |  |  | 1 |  |  |  |  |  | 3.92e-05 |  |
| A | main | rot | release | left |  |  |  | 1 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | release | right |  |  | 1 |  |  |  |  |  | 1.63e-06 |  |
| A | main | rot | solvecall | dense |  |  | 4 |  |  |  |  |  | 3.92e-05 |  |
| A | main | rot | solvecall | diag |  |  | 4 |  |  |  |  |  | 1.91e-03 |  |
| A | main | rot | solvecall | left |  |  |  | 4 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | solvecall | right |  |  | 4 |  |  |  |  |  | 2.69e-06 |  |
| A | main | rot | store | dense |  |  | 1 |  |  |  |  |  | 7.49e-05 |  |
| A | main | rot | store | left |  |  |  | 1 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | store | right |  |  | 1 |  |  |  |  |  | 7.03e-09 |  |
| A | main | rot | worker | dense |  |  | 1 |  |  |  |  |  | 7.49e-05 |  |
| A | main | rot | worker | left |  |  |  | 1 |  |  |  |  | 4.95e-13 |  |
| A | main | rot | worker | right |  |  | 1 |  |  |  |  |  | 7.03e-09 |  |
| A | p62 | rot | aftersolve | dense | 2 |  |  |  |  | 2 |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | aftersolve | diag | 2 |  |  |  |  | 2 |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | aftersolve | left | 2 |  |  |  |  | 2 |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | aftersolve | right | 2 |  |  |  |  | 2 |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | infactor | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | infactor | diag | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | infactor | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | infactor | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | matmul | dense | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | matmul | diag | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | matmul | left | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | matmul | right | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | postasm | dense | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | postasm | diag | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | postasm | left | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | postasm | right | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | postfactor | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | postfactor | diag | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | postfactor | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | postfactor | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | prefinal | dense | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| A | p62 | rot | prefinal | diag | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| A | p62 | rot | prefinal | left | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| A | p62 | rot | prefinal | right | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| A | p62 | rot | release | dense |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| A | p62 | rot | release | diag |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| A | p62 | rot | release | left |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| A | p62 | rot | release | right |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| A | p62 | rot | solvecall | dense | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | solvecall | diag | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| A | p62 | rot | solvecall | left | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | solvecall | right | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| A | p62 | rot | store | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| A | p62 | rot | store | diag | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| A | p62 | rot | store | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| A | p62 | rot | store | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| A | p62 | rot | worker | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| A | p62 | rot | worker | diag | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| A | p62 | rot | worker | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| A | p62 | rot | worker | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| B | main | rot | postfactor | dense |  |  | 2 | 2 |  |  |  |  | 3.42e-05 |  |
| B | p62 | rot | postasm | dense | 11 |  |  |  |  |  |  |  | 0.00e+00 | 11x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | postasm | left | 11 |  |  |  |  |  |  |  | 0.00e+00 | 11x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | postasm | right | 10 |  |  |  | 1 |  |  |  | 0.00e+00 | 10x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | postfactor | dense | 11 |  |  |  |  |  |  |  | 0.00e+00 | 9x OperatorIntegrityError: Compressed tile (i, j) changed before solution release.; 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | postfactor | left | 11 |  |  |  |  |  |  |  | 0.00e+00 | 9x OperatorIntegrityError: Compressed tile (i, j) changed before solution release.; 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | postfactor | right | 10 |  |  |  | 1 |  |  |  | 0.00e+00 | 8x OperatorIntegrityError: Compressed tile (i, j) changed before solution release.; 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | solvecall | dense | 11 |  |  |  |  |  |  |  | 0.00e+00 | 9x OperatorIntegrityError: Compressed tile (i, j) changed before solution release.; 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | solvecall | left | 11 |  |  |  |  |  |  |  | 0.00e+00 | 9x OperatorIntegrityError: Compressed tile (i, j) changed before solution release.; 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | solvecall | right | 10 |  |  |  | 1 |  |  |  | 0.00e+00 | 8x OperatorIntegrityError: Compressed tile (i, j) changed before solution release.; 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| B | p62 | rot | worker | dense | 11 |  |  |  |  |  |  |  | 0.00e+00 | 11x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| B | p62 | rot | worker | left | 11 |  |  |  |  |  |  |  | 0.00e+00 | 11x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| B | p62 | rot | worker | right | 11 |  |  |  |  |  |  |  | 0.00e+00 | 11x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| C | main | rot | postfactor | compression_rows |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | main | rot | postfactor | group_id |  |  |  |  | 1 | 1 |  |  | 0.00e+00 |  |
| C | main | rot | postfactor | groups |  | 1 | 1 |  |  |  |  |  | 1.20e-03 | 1x HierarchicalRejected: Compressed GMRES did not converge within its cap. Dense override for this mesh at angle  |
| C | main | rot | postfactor | local_id |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | main | rot | postfactor | order |  | 1 | 1 |  |  |  |  |  | 6.10e-02 | 1x HierarchicalRejected: Compressed GMRES did not converge within its cap. Dense override for this mesh at angle  |
| C | main | rot | postfactor | row_error |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | main | rot | postfactor | row_max |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | main | rot | postfactor | row_norm |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | main | rot | postfactor | tiledrop |  | 1 | 1 |  |  |  |  |  | 3.14e-01 | 1x LinAlgError: Diagonal number 2 is exactly zero. Singular matrix. Dense override for this mesh at angle batch s |
| C | main | rot | postfactor | tileorder |  |  |  | 1 | 1 |  |  |  | 4.95e-13 |  |
| C | main | rot | postfactor | tileswap |  |  | 2 |  |  |  |  |  | 3.03e+00 |  |
| C | p62 | rot | postasm | checksum | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| C | p62 | rot | postasm | compression_rows |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postasm | group_id | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | postasm | groups | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | postasm | local_id | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | postasm | order | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | postasm | row_error |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postasm | row_max |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postasm | row_norm |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postasm | tiledrop | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| C | p62 | rot | postasm | tileorder | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator placement changed before factorization. |
| C | p62 | rot | postasm | tileswap | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| C | p62 | rot | postfactor | checksum | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| C | p62 | rot | postfactor | compression_rows |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postfactor | group_id | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before solution release. |
| C | p62 | rot | postfactor | groups | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | postfactor | local_id | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before solution release. |
| C | p62 | rot | postfactor | order | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | postfactor | row_error |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postfactor | row_max |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postfactor | row_norm |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | postfactor | tiledrop | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| C | p62 | rot | postfactor | tileorder | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator placement changed before solution release. |
| C | p62 | rot | postfactor | tileswap | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| C | p62 | rot | solvecall | checksum | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| C | p62 | rot | solvecall | compression_rows |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | solvecall | group_id | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before solution release. |
| C | p62 | rot | solvecall | groups | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before solution release.; 1x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | solvecall | local_id | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before solution release. |
| C | p62 | rot | solvecall | order | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| C | p62 | rot | solvecall | row_error |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | solvecall | row_max |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | solvecall | row_norm |  |  |  |  | 2 |  |  |  | 0.00e+00 |  |
| C | p62 | rot | solvecall | tiledrop | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| C | p62 | rot | solvecall | tileorder | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Tiled operator placement changed before solution release. |
| C | p62 | rot | solvecall | tileswap | 4 |  |  |  |  |  |  |  | 0.00e+00 | 4x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| D | main | rot | precrc | dense |  |  | 3 | 3 |  |  |  |  | 2.81e-06 |  |
| D | main | rot | precrc | diag |  |  | 5 | 1 |  |  |  |  | 4.40e-03 |  |
| D | p62 | rot | precrc | dense |  |  | 11 | 7 |  |  |  |  | 2.44e-04 |  |
| D | p62 | rot | precrc | diag |  |  | 10 | 2 |  | 6 |  |  | 7.58e-03 |  |
| E | main | pec | postfactor | dense |  |  | 1 |  |  |  |  |  | 3.81e-07 |  |
| E | main | pec | postfactor | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | main | rot2 | postfactor | dense |  |  | 1 |  |  |  |  |  | 1.62e-04 |  |
| E | main | rot2 | postfactor | left |  |  |  | 1 |  |  |  |  | 1.10e-13 |  |
| E | main | sh | postfactor | dense |  |  | 1 |  |  |  |  |  | 1.21e-07 |  |
| E | main | sh | postfactor | left |  |  |  | 1 |  |  |  |  | 5.57e-12 |  |
| E | p62 | pec | aftersolve | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | aftersolve | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | aftersolve | right |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | infactor | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | infactor | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | infactor | right |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | matmul | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | matmul | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | matmul | right |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | postasm | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | pec | postasm | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | postasm | right |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | postfactor | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | postfactor | group_id | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before solution release. |
| E | p62 | pec | postfactor | left | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | postfactor | order | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| E | p62 | pec | postfactor | right | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | postfactor | row_max |  |  |  |  | 1 |  |  |  | 0.00e+00 |  |
| E | p62 | pec | postfactor | scaling |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | postfactor | tileswap | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | pec | solvecall | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | solvecall | left | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | solvecall | right | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | pec | store | dense | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | pec | store | left | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| E | p62 | pec | store | right | 1 |  |  |  |  | 1 |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| E | p62 | pec | worker | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | pec | worker | left |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | pec | worker | right |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | rot2 | aftersolve | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | aftersolve | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | aftersolve | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | infactor | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | infactor | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | infactor | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | matmul | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | matmul | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | matmul | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | postasm | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | rot2 | postasm | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | rot2 | postasm | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | rot2 | postfactor | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | postfactor | group_id |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | rot2 | postfactor | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | postfactor | order | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| E | p62 | rot2 | postfactor | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | postfactor | row_max |  |  |  |  | 1 |  |  |  | 0.00e+00 |  |
| E | p62 | rot2 | postfactor | scaling |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | rot2 | postfactor | tileswap | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | rot2 | solvecall | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | solvecall | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | solvecall | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | rot2 | store | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| E | p62 | rot2 | store | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| E | p62 | rot2 | store | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly.; 1x OperatorIntegrityError: Compressed tile (i, j) changed after partner reload. |
| E | p62 | rot2 | worker | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | rot2 | worker | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | rot2 | worker | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | sh | aftersolve | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | aftersolve | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | aftersolve | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | infactor | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | infactor | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | infactor | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | matmul | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | matmul | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | matmul | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | postasm | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | sh | postasm | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | sh | postasm | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | sh | postfactor | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | postfactor | group_id | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before solution release. |
| E | p62 | sh | postfactor | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | postfactor | order | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Tiled operator layout changed before factorization. |
| E | p62 | sh | postfactor | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | postfactor | row_max |  |  |  |  | 1 |  |  |  | 0.00e+00 |  |
| E | p62 | sh | postfactor | scaling |  |  |  |  |  | 1 |  |  | 0.00e+00 |  |
| E | p62 | sh | postfactor | tileswap | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed before factorization. |
| E | p62 | sh | solvecall | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | solvecall | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | solvecall | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed before solution release. |
| E | p62 | sh | store | dense | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | sh | store | left | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | sh | store | right | 2 |  |  |  |  |  |  |  | 0.00e+00 | 2x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | sh | worker | dense | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | sh | worker | left | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |
| E | p62 | sh | worker | right | 1 |  |  |  |  |  |  |  | 0.00e+00 | 1x OperatorIntegrityError: Compressed tile (i, j) changed during assembly. |

Totals:
('A', 'main') {'SILENT': 36, 'accepted_ok': 15, 'not_applied': 3}
('A', 'p62') {'stopped_integrity': 80, 'not_applied': 16, 'clean_bitwise': 8}
('B', 'main') {'SILENT': 2, 'accepted_ok': 2}
('B', 'p62') {'stopped_integrity': 129, 'clean_bitwise': 3}
('C', 'main') {'SILENT': 5, 'stopped_other': 3, 'not_applied': 1, 'clean_bitwise': 12, 'accepted_ok': 1}
('C', 'p62') {'stopped_integrity': 51, 'not_applied': 3, 'clean_bitwise': 24}
('D', 'main') {'SILENT': 8, 'accepted_ok': 4}
('D', 'p62') {'SILENT': 21, 'not_applied': 6, 'accepted_ok': 9}
('E', 'main') {'SILENT': 3, 'not_applied': 1, 'accepted_ok': 2}
('E', 'p62') {'stopped_integrity': 90, 'not_applied': 21, 'clean_bitwise': 3}

SILENT list:
  A_main_rot_worker_dense_i0 7.495e-05
  A_main_rot_worker_right_i0 7.028e-09
  A_main_rot_store_dense_i0 7.495e-05
  A_main_rot_store_right_i0 7.028e-09
  A_main_rot_prefinal_dense_i0 4.218e-05
  A_main_rot_prefinal_right_i0 5.856e-06
  A_main_rot_postasm_dense_i0 3.925e-05
  A_main_rot_postasm_right_i0 2.689e-06
  A_main_rot_infactor_dense_i0 3.925e-05
  A_main_rot_infactor_right_i0 2.689e-06
  A_main_rot_postfactor_dense_i0 3.925e-05
  A_main_rot_postfactor_dense_i1 4.064e-07
  A_main_rot_postfactor_right_i0 2.689e-06
  A_main_rot_postfactor_right_i1 9.088e-08
  A_main_rot_postfactor_diag_i0 1.914e-03
  A_main_rot_postfactor_diag_i1 6.956e-04
  A_main_rot_solvecall0_dense_i0 3.925e-05
  A_main_rot_solvecall0_dense_i1 4.064e-07
  A_main_rot_solvecall0_right_i0 2.689e-06
  A_main_rot_solvecall0_right_i1 9.088e-08
  A_main_rot_solvecall0_diag_i0 1.914e-03
  A_main_rot_solvecall0_diag_i1 6.956e-04
  A_main_rot_solvecall1_dense_i0 3.925e-05
  A_main_rot_solvecall1_dense_i1 2.179e-07
  A_main_rot_solvecall1_right_i0 1.628e-06
  A_main_rot_solvecall1_right_i1 9.088e-08
  A_main_rot_solvecall1_diag_i0 1.914e-03
  A_main_rot_solvecall1_diag_i1 6.956e-04
  A_main_rot_matmul0_dense_i0 3.925e-05
  A_main_rot_matmul0_right_i0 2.689e-06
  A_main_rot_matmul3_dense_i0 3.925e-05
  A_main_rot_matmul3_right_i0 1.628e-06
  A_main_rot_aftersolve0_dense_i0 3.925e-05
  A_main_rot_aftersolve0_right_i0 1.628e-06
  A_main_rot_release_dense_i0 3.925e-05
  A_main_rot_release_right_i0 1.628e-06
  C_main_rot_postfactor_orderx_0 6.104e-02
  C_main_rot_postfactor_groupsx_0 1.203e-03
  C_main_rot_postfactor_tileswapplain_0 3.033e+00
  C_main_rot_postfactor_tileswapplain_1 2.263e+00
  C_main_rot_postfactor_tiledropx_1 3.143e-01
  D_p62_rot_precrc_dense_entry1e-2_at0 8.247e-05
  D_p62_rot_precrc_diag_entry1e-2_at0 2.398e-03
  D_p62_rot_precrc_dense_entry1e-2_at7 1.187e-06
  D_p62_rot_precrc_diag_entry1e-2_at7 1.882e-03
  D_p62_rot_precrc_dense_entry1e-2_at30 1.753e-06
  D_p62_rot_precrc_dense_entry1e-6_at0 8.247e-09
  D_p62_rot_precrc_diag_entry1e-6_at0 2.404e-07
  D_p62_rot_precrc_diag_entry1e-6_at7 1.886e-07
  D_p62_rot_precrc_dense_row1e-4_at0 2.437e-04
  D_p62_rot_precrc_diag_row1e-4_at0 7.578e-03
  D_p62_rot_precrc_dense_row1e-4_at7 2.814e-06
  D_p62_rot_precrc_diag_row1e-4_at7 4.402e-03
  D_p62_rot_precrc_dense_row1e-4_at30 5.584e-06
  D_p62_rot_precrc_dense_rank11e-4_at0 1.145e-05
  D_p62_rot_precrc_diag_rank11e-4_at0 5.430e-04
  D_p62_rot_precrc_dense_rank11e-4_at7 3.491e-07
  D_p62_rot_precrc_diag_rank11e-4_at7 3.727e-04
  D_p62_rot_precrc_dense_rank11e-4_at30 4.154e-07
  D_p62_rot_precrc_dense_rank11e-8_at0 1.145e-09
  D_p62_rot_precrc_diag_rank11e-8_at0 5.431e-08
  D_p62_rot_precrc_diag_rank11e-8_at7 3.728e-08
  D_main_rot_precrc_dense_entry1e-2_at7 1.187e-06
  D_main_rot_precrc_diag_entry1e-2_at7 1.882e-03
  D_main_rot_precrc_diag_entry1e-6_at7 1.886e-07
  D_main_rot_precrc_dense_row1e-4_at7 2.814e-06
  D_main_rot_precrc_diag_row1e-4_at7 4.402e-03
  D_main_rot_precrc_dense_rank11e-4_at7 3.491e-07
  D_main_rot_precrc_diag_rank11e-4_at7 3.727e-04
  D_main_rot_precrc_diag_rank11e-8_at7 3.728e-08
  B_main_rot_postfactor_dense_row1e-3_1 3.425e-05
  B_main_rot_postfactor_dense_rank11e-3_1 1.227e-06
  E_main_pec_postfactor_dense 3.814e-07
  E_main_sh_postfactor_dense 1.210e-07
  E_main_rot2_postfactor_dense 1.618e-04

files left: []
