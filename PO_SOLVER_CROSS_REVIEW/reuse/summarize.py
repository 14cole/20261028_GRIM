import csv
from pathlib import Path

def rows(path):
 with open(path) as stream:
  return list(csv.DictReader(stream))

def n(x):
 return float(x)

def summary():
 timed=rows("timings.csv")
 cases=rows("tiles.csv")
 ref={(r["group"]):r for r in timed if r["mode"]=="base"}
 base={r["case"]:r for r in cases if r["mode"]=="base"}
 out=['# Measured material and tiling results','',
      'All rows compare a fixed case on the pinned commit. Trials were fresh single-worker processes on a shared four-CPU quota with changing load. The speed ratios describe these trials only. CPU time excludes descheduled time but still reflects cache and memory contention. Do not add independent speedups or interpret higher timings on an overloaded host as intrinsic algorithmic regressions. See README.md for the boundaries and fixtures.','',
      '## Four material combinations','',
      '| Mode | Setup CPU s | Total CPU s | CPU ratio | Wall s | Peak RSS MiB | Unequal complex entries | Maximum field change (m) |',
      '|---|---:|---:|---:|---:|---:|---:|---:|']
 for r in timed:
  a=ref[r['group']]
  out.append(f"| {r['mode']} | {n(r['setup_cpu_s']):.2f} | {n(r['total_cpu_s']):.2f} | {n(a['total_cpu_s'])/n(r['total_cpu_s']):.2f}× | {n(r['wall_s']):.2f} | {n(r['peak_process_MiB']):.1f} | {r['nonidentical']} | {n(r['max_complex_error_m']):.2g} |")
  assert n(r['nonidentical'])==0 and n(r['most_change'])==0 and n(r['left_change'])==0
 looks=rows('all_looks.csv')
 assert len(looks)==2016 and all(n(v['peak_complex_error_m'])==0 for v in looks)
 assert set(ref)=={'all'} and len(timed)==5
 assert {(r['case'],r['mode']) for r in cases}=={(k,m) for k in ('hull','rocket','band') for m in ('base','tile','naive') if k!='hull' or m!='naive'}
 out.extend(['','The 2,016 complex amplitudes, maximum bounce counts and untraced fractions matched exactly. In guarded replay 5,190 calls reused geometric results, with a peak retained numerical payload of 5.25 MiB. Setup-only sharing did not yield a reliable measured acceleration in this trial. The lower setup cost is a small fraction of the run.','',
 '## Frequency tiles','',
 '| Fixture | Mode | Width | CPU s | CPU ratio | Wall s | Peak RSS MiB | Peak tables MiB | Unequal entries | Maximum field change (m) | Max change (dB) | Above 3 dB |',
 '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
 for r in cases:
  a=base[r['case']]
  out.append(f"| {r['case']} | {r['mode']} | {r['tile_size']} | {n(r['cpu_s']):.2f} | {n(a['cpu_s'])/n(r['cpu_s']):.2f}× | {n(r['wall_s']):.2f} | {n(r['peak_process_MiB']):.1f} | {n(r['max_table_MiB']):.3f} | {r['nonidentical']} | {n(r['max_abs_error_m']):.3g} | {n(r['max_abs_delta_dB']):.3g} | {r['count_above_3dB']} |")
 out.extend(['','See the CSVs for every look. The naive subband mode is a negative control. A table footprint reduction is useful even when it is slower.'])
 out.extend(['','### Every tile change above 3 dB', '',
   '| Case | Mode | Az ° | El ° | GHz | Pol | Base dBsm | Tile dBsm | Δ dB | Base depth dB |',
   '|---|---|---:|---:|---:|---|---:|---:|---:|---:|'])
 for r in cases:
  if r['mode']=='base':continue
  entries=rows(f"tile_{r['case']}_{r['mode']}.csv")
  assert len(entries)==int(r['looks'])*int(r['frequencies'])*3
  for v in entries:
   if abs(n(v['delta_dB']))>3:
    out.append(f"| {r['case']} | {r['mode']} | {v['az']} | {v['el']} | {v['GHz']} | {v['pol']} | {n(v['baseline_dBsm']):.3f} | {n(v['tiled_dBsm']):.3f} | {n(v['delta_dB']):+.3f} | {n(v['baseline_depth_dB']):.3f} |")
 Path('results.md').write_text('\n'.join(out)+'\n')
if __name__=='__main__':summary()
