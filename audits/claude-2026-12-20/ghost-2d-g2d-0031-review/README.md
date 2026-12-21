# G2D-0031 independent review evidence

Research only. Linux x86-64, one host. Reviewed evidence tree b8477699 (95 of 95 hashes verified,
stream.patch 2b27e93e...). Trees are plain exports of tools/GHOST at main 9031e3af: k = two G2D-0023
overlays, b = k plus the earlier guard.patch, g = k plus stream.patch. `$S` is a private scratch root.

- `probe2.py` own driver (extends the G2D-0027 probe): fault injection in the HH or VV channel,
  direct, survey, single-polarization, multi-frequency, recovery and checkpoint layers; records
  exception class, notes, attribute, text, traceback and pickle round trip.
- `jobs.txt`, `one.sh` the scenarios; three later multi-frequency cases were run by hand
  (mf-mem-f2 on g and b, mf-vv2-first on g; WHERE=0 with HITCH=3 or 2).
- `res.jsonl`, `log.txt` 49 traces. The thread cases and the first single-polarization clean and
  certified rows are harness failures, noted in the record.
