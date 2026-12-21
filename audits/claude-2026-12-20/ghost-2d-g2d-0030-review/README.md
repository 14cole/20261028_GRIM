# G2D-0030 independent review evidence

Research only, Linux, mock telemetry through main's own ledger (`memory_budget.py`) and spool admission
(`dense_memory.py`) at 9031e3af. No large allocation, no Windows run, no product change.

- `ledger.py` replays the two Windows admissions (records c2187d4f and 97e00387), applies the published
  `bounded` rule from evidence tree bf8455f9 (`scripts/ownership.py`, unmodified) and a deliberately
  unsafe growth-only comparison, runs 20,000 random states, and checks the narrowing boundary.
- `ledger.json` the output.
