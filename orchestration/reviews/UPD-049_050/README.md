# UPD-049 and UPD-050: operations in the Datasets tab match channels by name

**Right, merged on 2026-12-24.** Coherent and incoherent operations, Support Ref and Δ dB used to pair VV, HH, VH and HV by their place in the file. Files with another order gave wrong results. Now the names decide.

`random_operations.py OLD NEW [SEED [COUNT]]` compares them with an older version that gets the files in the same order: 6,000 random operations on two to five files with channels in random order, V up, down or undeclared, gaps and missing channels. In 4,365 of them the order differed. Samples, units, the record of the operation and the
refusals were the same every time, and no input was changed.
